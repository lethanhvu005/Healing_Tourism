from config.public_reads import PublicReadAuthenticationMixin, cache_public_data
from decimal import Decimal, InvalidOperation
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from django.utils.text import slugify
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from config.schema_helpers import shape, PageMeta, Text, Integer, Boolean

GuideListResponse = shape(
    "GuideListResponse",
    data=serializers.ListField(child=serializers.DictField()),
    results=serializers.ListField(child=serializers.DictField()),
    count=Integer(),
    meta=PageMeta(),
)
GuideDetailEnvelope = shape("GuideDetailEnvelope", data=serializers.DictField(), id=serializers.UUIDField(), slug=Text())
DepartureGuidesResponse = shape(
    "DepartureGuidesResponse",
    data=serializers.ListField(child=serializers.DictField()),
    results=serializers.ListField(child=serializers.DictField()),
    count=Integer(),
)
GuideStatusEnvelope = shape("GuideStatusEnvelope", data=serializers.DictField(), status=Text())
DepartureGuideAssignEnvelope = shape(
    "DepartureGuideAssignEnvelope",
    data=serializers.DictField(),
    assignmentId=serializers.UUIDField(),
    departureId=serializers.UUIDField(),
    role=Text(),
    status=Text(),
)
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.discovery import public_tours
from apps.catalog.serializers import TourListSerializer
from apps.identity.models import UserRole
from apps.identity.permissions import record_security_audit, require_authenticated
from apps.inventory.models import (
    DepartureGuide,
    DepartureGuideRole,
    DepartureGuideStatus,
    DepartureStatus,
    TourDeparture,
)
from apps.partner.guide_services import (
    assign_guide_to_departure,
    public_guides_queryset,
    serialize_guide_review,
    serialize_public_guide_brief,
    serialize_public_guide_detail,
    unassign_guide_from_departure,
)
from apps.partner.models import (
    GuideCertification,
    GuideProfile,
    GuideReview,
    GuideReviewStatus,
    GuideSpecialty,
    GuideVerificationStatus,
    Partner,
)
from config.exceptions import DomainError
from config.pagination import BoundedPageNumberPagination
from config.text_utils import normalize_vietnamese, parse_multi_param


class IsPartnerOrMfaAdminUser(BasePermission):
    """Allow PARTNER (tenant-scoped) or ADMIN/SUPER_ADMIN with MFA verified."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        require_authenticated(request)
        role = request.user.role
        if role == UserRole.PARTNER:
            return True
        if role in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
            session = getattr(request, "session", None)
            if not session or session.get("mfa_verified") is not True:
                record_security_audit(
                    request,
                    action="MFA_REQUIRED_DENIED",
                    target_type="ENDPOINT",
                    target_id=request.path,
                    metadata={"role": role},
                )
                raise DomainError(
                    detail="Tài khoản quản trị phải hoàn tất xác thực MFA trước khi thực hiện thao tác này.",
                    code="MFA_REQUIRED",
                    status_code=status.HTTP_403_FORBIDDEN,
                    title="Yêu cầu xác thực MFA",
                )
            return True
        record_security_audit(
            request,
            action="RBAC_DENIED_GUIDE_MANAGE",
            target_type="ENDPOINT",
            target_id=request.path,
            metadata={"role": role},
        )
        raise DomainError(
            detail="Chỉ Đối tác hoặc Quản trị viên mới được phép quản lý hướng dẫn viên.",
            code="FORBIDDEN_ROLE",
            status_code=status.HTTP_403_FORBIDDEN,
            title="Không đủ thẩm quyền",
        )


def _guide_public_tours_queryset(guide: GuideProfile):
    tour_ids = (
        DepartureGuide.objects.filter(
            guide=guide,
            status=DepartureGuideStatus.ASSIGNED,
        )
        .exclude(departure__status=DepartureStatus.CANCELLED)
        .values_list("departure__tour_id", flat=True)
        .distinct()
    )
    return (
        public_tours()
        .filter(id__in=tour_ids)
        .select_related("destination", "partner__user", "safety_requirement")
        .prefetch_related(
            "images",
            "activities",
            Prefetch(
                "departures",
                queryset=TourDeparture.objects.filter(
                    status__in=[DepartureStatus.OPEN, DepartureStatus.FULL, DepartureStatus.COMPLETED]
                ).prefetch_related(
                    Prefetch(
                        "departure_guides",
                        queryset=DepartureGuide.objects.filter(status=DepartureGuideStatus.ASSIGNED)
                        .select_related("guide")
                        .prefetch_related("guide__specialties"),
                        to_attr="_active_departure_guides",
                    )
                ),
            ),
        )
    )


class PublicGuideListView(PublicReadAuthenticationMixin, APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="guides_list",
        parameters=[
            OpenApiParameter("region", str),
            OpenApiParameter("specialty", str),
            OpenApiParameter("language", str),
            OpenApiParameter("tourType", str),
            OpenApiParameter("minRating", float),
            OpenApiParameter("activeOnly", bool),
            OpenApiParameter("q", str),
        ],
        responses={200: GuideListResponse},
    )
    @cache_public_data
    def get(self, request: Request) -> Response:
        qs = public_guides_queryset()

        specialties = parse_multi_param(request.query_params, "specialty")
        if specialties:
            spec_norms = [normalize_vietnamese(s) for s in specialties if normalize_vietnamese(s)]
            matched_spec_ids = [
                sp.id
                for sp in GuideSpecialty.objects.all()
                if sp.slug in specialties
                or any(sn in normalize_vietnamese(sp.name) or sn == normalize_vietnamese(sp.slug) for sn in spec_norms)
            ]
            qs = qs.filter(specialties__id__in=matched_spec_ids)

        tour_types = parse_multi_param(request.query_params, "tourType")
        if tour_types:
            qs = qs.filter(
                departure_assignments__status=DepartureGuideStatus.ASSIGNED,
                departure_assignments__departure__tour__activities__slug__in=tour_types,
            )

        min_rating_raw = request.query_params.get("minRating")
        if min_rating_raw not in (None, ""):
            try:
                min_rating = Decimal(str(min_rating_raw))
                if min_rating < 0 or min_rating > 5:
                    raise InvalidOperation()
                qs = qs.filter(rating_avg__gte=min_rating)
            except InvalidOperation:
                raise DomainError(detail="minRating phải từ 0 đến 5.", code="VALIDATION_ERROR", status_code=400)

        active_only = (request.query_params.get("activeOnly") or "").strip().lower()
        if active_only in ("true", "1", "yes"):
            qs = qs.filter(is_active=True, verification_status=GuideVerificationStatus.VERIFIED)

        qs = qs.distinct()

        regions = [normalize_vietnamese(r) for r in parse_multi_param(request.query_params, "region")]
        languages = [normalize_vietnamese(lang) for lang in parse_multi_param(request.query_params, "language")]
        q_norm = normalize_vietnamese(request.query_params.get("q"))

        if regions or languages or q_norm:
            matched_ids = []
            for guide in qs:
                if regions:
                    guide_regions = [normalize_vietnamese(r) for r in (guide.operating_regions or [])]
                    if not any(any(req in gr for gr in guide_regions) for req in regions):
                        continue
                if languages:
                    guide_langs = [normalize_vietnamese(l) for l in (guide.languages or [])]
                    if not any(any(req in gl for gl in guide_langs) for req in languages):
                        continue
                if q_norm:
                    haystack = " ".join(
                        [
                            normalize_vietnamese(guide.full_name),
                            normalize_vietnamese(guide.title),
                            normalize_vietnamese(guide.short_bio),
                            " ".join(normalize_vietnamese(r) for r in (guide.operating_regions or [])),
                            " ".join(normalize_vietnamese(s.name) for s in guide.specialties.all()),
                        ]
                    )
                    if q_norm not in haystack:
                        continue
                matched_ids.append(guide.id)
            qs = qs.filter(id__in=matched_ids)

        pager = BoundedPageNumberPagination()
        page = pager.paginate_queryset(qs, request)
        items = [serialize_public_guide_brief(g) for g in page]
        return pager.get_paginated_response(items)


class PublicGuideDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(operation_id="guides_detail", responses={200: GuideDetailEnvelope})
    def get(self, request: Request, slug: str) -> Response:
        guide = public_guides_queryset().filter(slug=slug).first()
        if not guide:
            raise DomainError(
                detail="Không tìm thấy hồ sơ hướng dẫn viên.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        reviews_qs = (
            GuideReview.objects.filter(guide=guide, status=GuideReviewStatus.PUBLISHED, user__is_deleted=False)
            .select_related("user__profile")
            .order_by("-created_at")[:20]
        )
        tours_qs = _guide_public_tours_queryset(guide)[:12]
        today = timezone.localdate()
        assignments_qs = (
            DepartureGuide.objects.filter(
                guide=guide,
                status=DepartureGuideStatus.ASSIGNED,
                departure__tour__in=public_tours(),
            )
            .exclude(departure__status=DepartureStatus.CANCELLED)
            .select_related("departure__tour__destination")
            .prefetch_related("departure__tour__images")
            .order_by("departure__start_date", "id")
        )
        upcoming_tours: list[dict[str, Any]] = []
        completed_tours: list[dict[str, Any]] = []
        for a in assignments_qs:
            dep = a.departure
            tour = dep.tour
            first_img = tour.images.first()
            ref = {
                "id": str(tour.id),
                "slug": tour.slug,
                "title": tour.title,
                "coverImageUrl": first_img.image_url if first_img else (tour.destination.hero_image_url if tour.destination else ""),
                "destinationName": tour.destination.name if tour.destination else "",
                "startDate": dep.start_date.isoformat(),
                "endDate": dep.end_date.isoformat(),
                "basePriceVnd": tour.base_price_vnd,
                "remainingSeats": dep.remaining_seats,
                "role": a.role,
            }
            if dep.status == DepartureStatus.COMPLETED or dep.end_date < today:
                completed_tours.append(ref)
            else:
                upcoming_tours.append(ref)

        payload = serialize_public_guide_detail(
            guide,
            tours=TourListSerializer(tours_qs, many=True).data,
            reviews=[serialize_guide_review(r) for r in reviews_qs],
            upcoming_tours=upcoming_tours,
            completed_tours=completed_tours,
        )
        payload['canEdit'] = bool(request.user.is_authenticated and guide.user_id == request.user.pk)
        response = Response({"data": payload, **payload})
        response['Cache-Control'] = 'private, no-store'
        return response


class PublicGuideToursView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(operation_id="guides_tours_list", responses={200: GuideListResponse})
    def get(self, request: Request, slug: str) -> Response:
        guide = public_guides_queryset().filter(slug=slug).first()
        if not guide:
            raise DomainError(
                detail="Không tìm thấy hồ sơ hướng dẫn viên.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        tours_qs = _guide_public_tours_queryset(guide)
        pager = BoundedPageNumberPagination()
        page = pager.paginate_queryset(tours_qs, request)
        data = TourListSerializer(page, many=True).data
        return pager.get_paginated_response(data)


class PublicDepartureGuidesView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(operation_id="departure_guides_list", responses={200: DepartureGuidesResponse})
    def get(self, request: Request, departure_id) -> Response:
        departure = (
            TourDeparture.objects.select_related("tour")
            .filter(id=departure_id, tour__in=public_tours())
            .first()
        )
        if not departure:
            raise DomainError(
                detail="Không tìm thấy lịch khởi hành.",
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        assignments = (
            DepartureGuide.objects.filter(
                departure=departure,
                status=DepartureGuideStatus.ASSIGNED,
                guide__is_active=True,
            )
            .exclude(guide__verification_status=GuideVerificationStatus.SUSPENDED)
            .select_related("guide__partner")
            .prefetch_related("guide__specialties")
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            assignments = assignments.filter(guide__is_demo_data=False)
        data = [
            serialize_public_guide_brief(a.guide, role=a.role, assignment_id=str(a.id))
            for a in assignments
        ]
        return Response({"data": data, "results": data, "count": len(data)})


class GuideManageInputSerializer(serializers.Serializer):
    fullName = serializers.CharField(max_length=200, required=False)
    full_name = serializers.CharField(max_length=200, required=False)
    slug = serializers.SlugField(max_length=200, required=False, allow_blank=True)
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    shortBio = serializers.CharField(max_length=500, required=False, allow_blank=True)
    short_bio = serializers.CharField(max_length=500, required=False, allow_blank=True)
    bio = serializers.CharField(max_length=10000, required=False, allow_blank=True)
    avatarUrl = serializers.CharField(max_length=500, required=False, allow_blank=True)
    avatar_url = serializers.CharField(max_length=500, required=False, allow_blank=True)
    coverImageUrl = serializers.CharField(max_length=500, required=False, allow_blank=True)
    cover_image_url = serializers.CharField(max_length=500, required=False, allow_blank=True)
    operatingRegions = serializers.ListField(child=serializers.CharField(max_length=100), required=False)
    operating_regions = serializers.ListField(child=serializers.CharField(max_length=100), required=False)
    languages = serializers.ListField(child=serializers.CharField(max_length=60), required=False)
    experienceYears = serializers.IntegerField(min_value=0, max_value=80, required=False)
    experience_years = serializers.IntegerField(min_value=0, max_value=80, required=False)
    skills = serializers.ListField(child=serializers.CharField(max_length=120), required=False)
    galleryUrls = serializers.ListField(child=serializers.CharField(max_length=500), required=False)
    gallery_urls = serializers.ListField(child=serializers.CharField(max_length=500), required=False)
    specialtySlugs = serializers.ListField(child=serializers.SlugField(max_length=120), required=False)
    specialties = serializers.ListField(child=serializers.CharField(max_length=120), required=False)
    verificationStatus = serializers.ChoiceField(choices=GuideVerificationStatus.choices, required=False)
    verification_status = serializers.ChoiceField(choices=GuideVerificationStatus.choices, required=False)
    isActive = serializers.BooleanField(required=False)
    is_active = serializers.BooleanField(required=False)
    privatePhone = serializers.CharField(max_length=40, required=False, allow_blank=True)
    private_phone = serializers.CharField(max_length=40, required=False, allow_blank=True)
    privateIdNumber = serializers.CharField(max_length=64, required=False, allow_blank=True)
    private_id_number = serializers.CharField(max_length=64, required=False, allow_blank=True)
    partnerId = serializers.UUIDField(required=False, allow_null=True)
    certifications = serializers.ListField(child=serializers.DictField(), required=False)


def _serialize_manage_guide(guide: GuideProfile) -> dict[str, Any]:
    data = serialize_public_guide_detail(guide)
    data["partnerId"] = str(guide.partner_id) if guide.partner_id else None
    data["privatePhone"] = guide.private_phone
    data["privateIdNumber"] = guide.private_id_number
    data["certifications"] = [
        {
            "id": str(c.id),
            "name": c.name,
            "issuer": c.issuer,
            "issuedYear": c.issued_year,
            "isPublic": c.is_public,
        }
        for c in guide.certifications.all()
    ]
    return data


def _extract_guide_fields(validated: dict[str, Any], is_admin: bool) -> dict[str, Any]:
    mapping = {
        "full_name": ("full_name", "fullName"),
        "slug": ("slug",),
        "title": ("title",),
        "short_bio": ("short_bio", "shortBio"),
        "bio": ("bio",),
        "avatar_url": ("avatar_url", "avatarUrl"),
        "cover_image_url": ("cover_image_url", "coverImageUrl"),
        "operating_regions": ("operating_regions", "operatingRegions"),
        "languages": ("languages",),
        "experience_years": ("experience_years", "experienceYears"),
        "skills": ("skills",),
        "gallery_urls": ("gallery_urls", "galleryUrls"),
        "is_active": ("is_active", "isActive"),
        "private_phone": ("private_phone", "privatePhone"),
        "private_id_number": ("private_id_number", "privateIdNumber"),
    }
    if is_admin:
        mapping["verification_status"] = ("verification_status", "verificationStatus")
    result: dict[str, Any] = {}
    for target, keys in mapping.items():
        for key in keys:
            if key in validated:
                result[target] = validated[key]
                break
    return result


class GuideManageListCreateView(APIView):
    permission_classes = [IsPartnerOrMfaAdminUser]

    @extend_schema(operation_id="guides_manage_list", responses={200: GuideListResponse})
    def get(self, request: Request) -> Response:
        qs = GuideProfile.objects.select_related("partner").prefetch_related("specialties", "certifications")
        if request.user.role == UserRole.PARTNER:
            partner = Partner.objects.filter(user=request.user).first()
            if not partner:
                return Response({"data": [], "results": [], "count": 0})
            qs = qs.filter(partner=partner)
        q_norm = normalize_vietnamese(request.query_params.get("q"))
        if q_norm:
            matched_ids = [
                g.id
                for g in qs
                if q_norm in normalize_vietnamese(f"{g.full_name} {g.title} {' '.join(g.operating_regions or [])}")
            ]
            qs = qs.filter(id__in=matched_ids)
        pager = BoundedPageNumberPagination()
        page = pager.paginate_queryset(qs, request)
        return pager.get_paginated_response([_serialize_manage_guide(g) for g in page])

    @extend_schema(request=GuideManageInputSerializer, responses={201: GuideDetailEnvelope})
    @transaction.atomic
    def post(self, request: Request) -> Response:
        form = GuideManageInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        validated = form.validated_data
        is_admin = request.user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN)
        fields = _extract_guide_fields(validated, is_admin=is_admin)
        if not fields.get("full_name"):
            raise DomainError(detail="Họ tên hướng dẫn viên là bắt buộc.", code="VALIDATION_ERROR", status_code=400)

        if is_admin:
            partner_id = validated.get("partnerId")
            partner = Partner.objects.filter(id=partner_id).first() if partner_id else None
        else:
            partner = Partner.objects.filter(user=request.user).first()
            if not partner:
                raise DomainError(detail="Tài khoản chưa có hồ sơ đối tác.", code="FORBIDDEN_TENANT_SCOPE", status_code=403)

        guide = GuideProfile.objects.create(partner=partner, **fields)
        if "specialtySlugs" in validated:
            specs = list(GuideSpecialty.objects.filter(slug__in=validated["specialtySlugs"]))
            guide.specialties.set(specs)
        elif "specialties" in validated:
            specs = []
            for raw_sp in validated["specialties"]:
                name = str(raw_sp).strip()[:120]
                if not name:
                    continue
                sp_slug = slugify(normalize_vietnamese(name))[:120] or "specialty"
                sp_obj, _ = GuideSpecialty.objects.get_or_create(slug=sp_slug, defaults={"name": name})
                specs.append(sp_obj)
            guide.specialties.set(specs)
        for cert in validated.get("certifications", []):
            if cert.get("name"):
                GuideCertification.objects.create(
                    guide=guide,
                    name=str(cert["name"])[:200],
                    issuer=str(cert.get("issuer", ""))[:200],
                    issued_year=cert.get("issuedYear") or cert.get("issued_year"),
                    is_public=bool(cert.get("isPublic", cert.get("is_public", False))),
                )

        record_security_audit(
            request,
            action="GUIDE_PROFILE_CREATED",
            target_type="GuideProfile",
            target_id=str(guide.id),
            metadata={"partner_id": str(partner.id) if partner else None},
        )
        data = _serialize_manage_guide(guide)
        return Response({"data": data, **data}, status=status.HTTP_201_CREATED)


class GuideManageDetailView(APIView):
    permission_classes = [IsPartnerOrMfaAdminUser]

    def _get_scoped_guide(self, request: Request, guide_id) -> GuideProfile:
        guide = GuideProfile.objects.select_related("partner").prefetch_related("specialties", "certifications").filter(id=guide_id).first()
        if not guide:
            raise DomainError(detail="Không tìm thấy hướng dẫn viên.", code="RESOURCE_NOT_FOUND", status_code=404)
        if request.user.role == UserRole.PARTNER:
            partner = Partner.objects.filter(user=request.user).first()
            if not partner or guide.partner_id != partner.id:
                record_security_audit(
                    request,
                    action="GUIDE_MANAGE_TENANT_DENIED",
                    target_type="GuideProfile",
                    target_id=str(guide.id),
                )
                raise DomainError(
                    detail="Bạn không có quyền thao tác trên hướng dẫn viên thuộc đối tác khác.",
                    code="FORBIDDEN_TENANT_SCOPE",
                    status_code=status.HTTP_403_FORBIDDEN,
                )
        return guide

    @extend_schema(request=GuideManageInputSerializer, responses={200: GuideDetailEnvelope})
    @transaction.atomic
    def patch(self, request: Request, guide_id) -> Response:
        guide = self._get_scoped_guide(request, guide_id)
        form = GuideManageInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        validated = form.validated_data
        is_admin = request.user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN)
        fields = _extract_guide_fields(validated, is_admin=is_admin)
        for attr, value in fields.items():
            setattr(guide, attr, value)
        guide.save()
        if "specialtySlugs" in validated:
            specs = list(GuideSpecialty.objects.filter(slug__in=validated["specialtySlugs"]))
            guide.specialties.set(specs)
        elif "specialties" in validated:
            specs = []
            for raw_sp in validated["specialties"]:
                name = str(raw_sp).strip()[:120]
                if not name:
                    continue
                sp_slug = slugify(normalize_vietnamese(name))[:120] or "specialty"
                sp_obj, _ = GuideSpecialty.objects.get_or_create(slug=sp_slug, defaults={"name": name})
                specs.append(sp_obj)
            guide.specialties.set(specs)
        record_security_audit(
            request,
            action="GUIDE_PROFILE_UPDATED",
            target_type="GuideProfile",
            target_id=str(guide.id),
            metadata={"updated_fields": list(fields.keys())},
        )
        data = _serialize_manage_guide(guide)
        return Response({"data": data, **data})

    @extend_schema(operation_id="guides_manage_deactivate", responses={200: GuideStatusEnvelope})
    @transaction.atomic
    def delete(self, request: Request, guide_id) -> Response:
        guide = self._get_scoped_guide(request, guide_id)
        guide.is_active = False
        guide.save(update_fields=["is_active", "updated_at"])
        record_security_audit(
            request,
            action="GUIDE_PROFILE_DEACTIVATED",
            target_type="GuideProfile",
            target_id=str(guide.id),
        )
        return Response({"data": {"id": str(guide.id), "isActive": False}, "status": "DEACTIVATED"})


class DepartureGuideAssignSerializer(serializers.Serializer):
    guideId = serializers.UUIDField(required=False)
    guide_id = serializers.UUIDField(required=False)
    role = serializers.ChoiceField(choices=DepartureGuideRole.choices, default=DepartureGuideRole.LEAD)
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        gid = attrs.get("guideId") or attrs.get("guide_id")
        if not gid:
            raise serializers.ValidationError({"guideId": "Vui lòng chọn hướng dẫn viên (guideId)."})
        attrs["resolved_guide_id"] = gid
        return attrs


class DepartureGuideAssignView(APIView):
    permission_classes = [IsPartnerOrMfaAdminUser]

    @extend_schema(request=DepartureGuideAssignSerializer, responses={201: DepartureGuideAssignEnvelope})
    def post(self, request: Request, departure_id) -> Response:
        form = DepartureGuideAssignSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        assignment = assign_guide_to_departure(
            request=request,
            departure_id=departure_id,
            guide_id=form.validated_data["resolved_guide_id"],
            role=form.validated_data["role"],
            notes=form.validated_data.get("notes", ""),
        )
        payload = {
            "assignmentId": str(assignment.id),
            "departureId": str(assignment.departure_id),
            "role": assignment.role,
            "status": assignment.status,
            "guide": serialize_public_guide_brief(
                assignment.guide,
                role=assignment.role,
                assignment_id=str(assignment.id),
            ),
        }
        return Response({"data": payload, **payload}, status=status.HTTP_201_CREATED)


class DepartureGuideUnassignView(APIView):
    permission_classes = [IsPartnerOrMfaAdminUser]

    @extend_schema(operation_id="departure_guides_unassign", responses={200: GuideStatusEnvelope})
    def delete(self, request: Request, departure_id, assignment_id) -> Response:
        assignment = unassign_guide_from_departure(
            request=request,
            departure_id=departure_id,
            assignment_id=assignment_id,
        )
        return Response(
            {
                "data": {"assignmentId": str(assignment.id), "status": assignment.status},
                "status": assignment.status,
            }
        )

