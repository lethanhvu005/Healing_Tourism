from config.public_reads import PublicReadAuthenticationMixin, cache_public_data
from apps.content import schemas as api_schemas
from config.schema_helpers import StatusResponse, IdStatusResponse
from config.schema_parameters import PAGES, CONTENT_PARAMETERS
import uuid
from django.db import transaction
from django.db.models import Prefetch
from django.http import HttpResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.booking.models import Booking
from apps.catalog.discovery import public_tours
from apps.content.models import ContentEntry, ContentAsset, ContentCategory, Review, ReviewImage, ReviewReport, NewsletterSubscription
from apps.content.services import image_bytes, emit_event, consume_newsletter
from apps.identity.permissions import IsAuthenticatedUser, IsAdminOrSuperAdminUser, IsPartnerUser, record_security_audit
from apps.payment.models import NotificationOutbox
from config.exceptions import DomainError
from config.pagination import BoundedPageNumberPagination


def missing():
    raise DomainError(detail='Không tìm thấy nội dung.', code='NOT_FOUND', status_code=404)


def entry_data(row):
    return {'id': str(row.pk), 'kind': row.kind, 'slug': row.slug, 'title': row.title, 'summary': row.summary,
        'blocks': row.blocks, 'category': row.category.slug if row.category else None,
        'imageUrl': f'/api/v1/content/assets/{row.image_id}/' if row.image_id else '',
        'seoTitle': row.seo_title, 'seoDescription': row.seo_description, 'updatedAt': row.updated_at.isoformat()}


class ContentView(PublicReadAuthenticationMixin, APIView):
    permission_classes = [AllowAny]
    @extend_schema(responses=api_schemas.Entries, parameters=CONTENT_PARAMETERS)
    @cache_public_data
    def get(self, request, slug=None):
        qs = ContentEntry.objects.filter(status='PUBLISHED').select_related('category')
        if slug:
            if request.query_params.get('kind'):
                qs = qs.filter(kind=request.query_params['kind'])
            row = qs.filter(slug=slug).first()
            if not row:
                missing()
            return Response(entry_data(row))
        kind = request.query_params.get('kind', 'POST')
        if kind not in ('PAGE', 'POST', 'BANNER', 'CONFIG'):
            raise serializers.ValidationError('Loại nội dung không hợp lệ.')
        qs = qs.filter(kind=kind)
        if request.query_params.get('category'):
            qs = qs.filter(category__slug=request.query_params['category'][:100])
        pager = BoundedPageNumberPagination()
        return pager.get_paginated_response([entry_data(row) for row in pager.paginate_queryset(qs, request)])


class ContentCategoriesView(PublicReadAuthenticationMixin, APIView):
    permission_classes = [AllowAny]
    @extend_schema(responses=api_schemas.Categories, parameters=PAGES)
    @cache_public_data
    def get(self, request):
        qs = ContentCategory.objects.filter(contententry__status='PUBLISHED', contententry__kind='POST').distinct().order_by('name', 'id')
        pager = BoundedPageNumberPagination()
        return pager.get_paginated_response([{'slug': c.slug, 'name': c.name} for c in pager.paginate_queryset(qs, request)])


class ContentAssetView(PublicReadAuthenticationMixin, APIView):
    permission_classes = [AllowAny]
    @extend_schema(responses={(200, mime): bytes for mime in ('image/jpeg', 'image/png', 'image/webp')})
    def get(self, request, pk):
        row = ContentAsset.objects.filter(pk=pk, entries__status='PUBLISHED').first()
        if not row:
            missing()
        response = HttpResponse(bytes(row.data), content_type=row.content_type)
        response['Cache-Control'] = 'no-cache'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


@extend_schema_view(get=extend_schema(operation_id='content_entry_detail', responses=api_schemas.Entry, parameters=CONTENT_PARAMETERS[-2:-1]))
class ContentDetailView(ContentView):
    pass


def reviews_public():
    return Review.objects.filter(status='PUBLISHED', tour__in=public_tours(), user__is_deleted=False)


def review_data(row, request):
    verified = bool(row.booking_id and row.booking.user_id == row.user_id and row.booking.status == 'COMPLETED' and row.booking.departure and row.booking.departure.tour_id == row.tour_id)
    return {'id': str(row.pk), 'rating': row.rating, 'comment': row.comment, 'verifiedParticipant': verified,
        'providerReply': row.provider_reply, 'createdAt': row.created_at.isoformat(),
        'canReply': bool(request.user.is_authenticated and request.user.role == 'PARTNER' and row.tour.partner.user_id == request.user.pk),
        'images': [f'/api/v1/content/review-images/{image.pk}/' for image in row.images.all()]}


class ReviewInput(serializers.Serializer):
    bookingId = serializers.UUIDField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(min_length=3, max_length=5000)


class ReviewListView(APIView):
    permission_classes = [AllowAny]
    @extend_schema(responses=api_schemas.Reviews, parameters=PAGES)
    def get(self, request, slug):
        if not public_tours().filter(slug=slug).exists():
            missing()
        qs = reviews_public().filter(tour__slug=slug).select_related('booking__departure', 'tour__partner').prefetch_related(
            Prefetch('images', queryset=ReviewImage.objects.only('id', 'review_id'))
        ).order_by('-created_at', 'id')
        pager = BoundedPageNumberPagination()
        return pager.get_paginated_response([review_data(row, request) for row in pager.paginate_queryset(qs, request)])


class ReviewCreateView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'
    @extend_schema(request={'application/json': ReviewInput, 'multipart/form-data': api_schemas.ReviewUpload}, responses={201: IdStatusResponse})
    @transaction.atomic
    def post(self, request):
        form = ReviewInput(data=request.data)
        form.is_valid(raise_exception=True)
        p = form.validated_data
        booking = Booking.objects.select_for_update(of=('self',)).select_related('departure').filter(pk=p['bookingId'], user=request.user, status='COMPLETED').first()
        if not booking or not booking.departure_id:
            missing()
        if Review.objects.filter(booking=booking).exists():
            raise DomainError(detail='Đơn này đã có đánh giá.', code='DUPLICATE_REVIEW', status_code=409)
        uploads = request.FILES.getlist('images')
        if len(uploads) > 3:
            raise serializers.ValidationError('Tối đa 3 ảnh cho mỗi đánh giá.')
        images = [image_bytes(upload) for upload in uploads]
        review = Review.objects.create(booking=booking, tour_id=booking.departure.tour_id, user=request.user, rating=p['rating'], comment=p['comment'])
        for data, mime in images:
            ReviewImage.objects.create(review=review, data=data, content_type=mime)
        return Response({'id': str(review.pk), 'status': review.status}, status=201)


class TextInput(serializers.Serializer):
    text = serializers.CharField(min_length=3, max_length=1000)


class ReviewReportView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'
    @extend_schema(request=TextInput, responses={202: StatusResponse})
    def post(self, request, pk):
        form = TextInput(data=request.data); form.is_valid(raise_exception=True)
        review = reviews_public().filter(pk=pk).first()
        if not review:
            missing()
        ReviewReport.objects.get_or_create(review=review, reporter=request.user, defaults={'reason': form.validated_data['text']})
        return Response({'status': 'RECEIVED'}, status=202)


class ReviewReplyView(APIView):
    permission_classes = [IsPartnerUser]
    @extend_schema(request=TextInput, responses=StatusResponse)
    @transaction.atomic
    def post(self, request, pk):
        form = TextInput(data=request.data); form.is_valid(raise_exception=True)
        qs = reviews_public().select_for_update(of=('self',))
        if request.user.role == 'PARTNER':
            qs = qs.filter(tour__partner__user=request.user)
        else:
            IsAdminOrSuperAdminUser().has_permission(request, self)
        review = qs.filter(pk=pk).first()
        if not review:
            missing()
        review.provider_reply = form.validated_data['text']
        review.replied_by = request.user
        review.save(update_fields=['provider_reply', 'replied_by'])
        record_security_audit(request, 'REVIEW_REPLIED', 'Review', str(pk))
        return Response({'status': 'SAVED'})


class ReviewImageView(APIView):
    permission_classes = [AllowAny]
    @extend_schema(responses={(200, mime): bytes for mime in ('image/jpeg', 'image/png', 'image/webp')})
    def get(self, request, pk):
        image = ReviewImage.objects.filter(pk=pk, review__in=reviews_public()).first()
        if not image and request.user.is_authenticated and request.user.role in ('ADMIN', 'SUPER_ADMIN'):
            IsAdminOrSuperAdminUser().has_permission(request, self)
            image = ReviewImage.objects.filter(pk=pk).first()
        if not image:
            missing()
        response = HttpResponse(bytes(image.data), content_type=image.content_type)
        response['Cache-Control'] = 'no-cache'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class InboxView(APIView):
    permission_classes = [IsAuthenticatedUser]
    http_method_names = ['get', 'head', 'options']
    @extend_schema(responses=api_schemas.Inbox, parameters=PAGES)
    def get(self, request, pk=None):
        qs = NotificationOutbox.objects.filter(recipient_user=request.user).exclude(event_type='ACCOUNT_ACTION').order_by('-created_at', 'id')
        if pk:
            qs = qs.filter(pk=pk)
        pager = BoundedPageNumberPagination()
        rows = pager.paginate_queryset(qs, request)
        return pager.get_paginated_response([{'id': str(r.pk), 'event': r.event_type, 'read': bool(r.read_at),
            'emailStatus': r.status, 'createdAt': r.created_at.isoformat(),
            'bookingId': r.payload_jsonb.get('bookingId'), 'ticketId': r.payload_jsonb.get('ticketId')} for r in rows])
    @extend_schema(request=None, responses=StatusResponse)
    def post(self, request, pk=None):
        if not NotificationOutbox.objects.filter(pk=pk, recipient_user=request.user).update(read_at=timezone.now()):
            missing()
        return Response({'status': 'READ'})


@extend_schema_view(get=extend_schema(operation_id='content_inbox_detail'), post=extend_schema(operation_id='content_inbox_read'))
class InboxDetailView(InboxView):
    http_method_names = ['get', 'post', 'head', 'options']


class NewsletterInput(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    consent = serializers.BooleanField()


class NewsletterTokenInput(serializers.Serializer):
    token = serializers.CharField(max_length=1000)
    action = serializers.ChoiceField(choices=['CONFIRM', 'UNSUBSCRIBE'])


@method_decorator(csrf_protect, name='dispatch')
class NewsletterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'
    @extend_schema(request=NewsletterInput, responses={202: api_schemas.Newsletter})
    @transaction.atomic
    def post(self, request):
        form = NewsletterInput(data=request.data); form.is_valid(raise_exception=True)
        if not form.validated_data['consent']:
            raise serializers.ValidationError('Cần đồng ý riêng để nhận bản tin.')
        row, created = NewsletterSubscription.objects.get_or_create(email=form.validated_data['email'].lower(), defaults={'consent_at': timezone.now()})
        row = NewsletterSubscription.objects.select_for_update().get(pk=row.pk)
        if row.status != 'ACTIVE' and (created or (timezone.now()-row.updated_at).total_seconds() >= 3600):
            row.status, row.token_version, row.consent_at = 'PENDING', uuid.uuid4(), timezone.now()
            row.save()
            emit_event(key=f'newsletter:{row.pk}:{row.token_version}', event='NEWSLETTER_CONFIRM', email=row.email, payload={'subscriptionId': str(row.pk), 'version': str(row.token_version)})
        return Response({'status': 'PENDING_CONFIRMATION', 'detail': 'Nếu địa chỉ phù hợp, yêu cầu xác nhận sẽ được xử lý qua email.'}, status=202)


@method_decorator(csrf_protect, name='dispatch')
class NewsletterTokenView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'community_write'
    @extend_schema(request=NewsletterTokenInput, responses=StatusResponse)
    def post(self, request):
        form = NewsletterTokenInput(data=request.data); form.is_valid(raise_exception=True)
        row = consume_newsletter(form.validated_data['token'], form.validated_data['action'])
        return Response({'status': row.status})

