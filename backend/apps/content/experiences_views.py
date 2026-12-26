import json
import re
import uuid
from typing import Any

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F, Prefetch, Value, Q
from django.db.models.functions import Greatest
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import strip_tags
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from config.schema_helpers import shape, PageMeta, Text, Integer, Boolean

CommunityPagedResponse = shape(
    "CommunityPagedResponse",
    data=serializers.ListField(child=serializers.DictField()),
    results=serializers.ListField(child=serializers.DictField()),
    count=Integer(),
    meta=PageMeta(),
)
CommunityItemEnvelope = shape("CommunityItemEnvelope", data=serializers.DictField(), id=serializers.UUIDField(required=False), status=Text(required=False))
CommunityPostInputSchema = shape(
    "CommunityPostInput",
    title=Text(required=False),
    body=Text(required=False),
    topic=Text(required=False),
    hashtags=serializers.ListField(child=Text(), required=False),
    status=Text(required=False),
    destinationId=serializers.UUIDField(required=False, allow_null=True),
    tourId=serializers.UUIDField(required=False, allow_null=True),
)
CommunityCommentInputSchema = shape("CommunityCommentInput", body=Text(), parentId=serializers.UUIDField(required=False, allow_null=True))
CommunityReactionInputSchema = shape("CommunityReactionInput", kind=Text(required=False))
CommunityReactionResponse = shape("CommunityReactionResponse", data=serializers.DictField(), liked=Boolean(), likesCount=Integer(), reactionKind=Text(required=False))
CommunityBookmarkResponse = shape("CommunityBookmarkResponse", data=serializers.DictField(), bookmarked=Boolean(), bookmarksCount=Integer())
CommunityReportInputSchema = shape("CommunityReportInput", reason=Text(), commentId=serializers.UUIDField(required=False, allow_null=True))
CommunityFollowResponse = shape("CommunityFollowResponse", data=serializers.DictField(), following=Boolean())
ModerationActionInputSchema = shape("ModerationActionInput", action=Text(), reason=Text(required=False))
ModerationResolveInputSchema = shape("ModerationResolveInput", status=Text(required=False), resolutionNote=Text(required=False))
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.catalog.models import Destination, Tour
from apps.content.models import (
    CommunityBookmark,
    CommunityComment,
    CommunityCommentImage,
    CommunityCommentStatus,
    CommunityPost,
    CommunityPostImage,
    CommunityPostStatus,
    CommunityReaction,
    CommunityReport,
    CommunityReportStatus,
    UserFollow,
)
from apps.content.services import image_bytes
from apps.identity.models import User, UserRole
from apps.identity.permissions import (
    IsAuthenticatedUser,
    record_security_audit,
    require_authenticated,
)
from config.exceptions import DomainError
from config.pagination import BoundedPageNumberPagination
from config.public_reads import PublicReadAuthenticationMixin
from config.text_utils import normalize_vietnamese

REACTION_KINDS = {"LIKE", "LOVE", "CARE", "HAHA", "WOW", "SAD", "ANGRY"}

MAX_COMMUNITY_IMAGES = 6
MAX_COMMENT_IMAGES = 4


def _assert_demo_post_visible(post: CommunityPost, user) -> None:
    if post.is_demo_data and not getattr(settings, "ALLOW_DEMO_DATA", False) and not _is_moderator(user):
        raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)



def _assert_post_readable(post, request, *, public_only=False):
    """One visibility policy for detail, post photos, comments and comment photos."""
    if post.status == CommunityPostStatus.DELETED:
        raise DomainError(detail='Không tìm thấy bài viết.', code='RESOURCE_NOT_FOUND', status_code=404)
    public = (post.status == CommunityPostStatus.PUBLISHED and post.author.is_active
        and not post.author.is_deleted and (settings.ALLOW_DEMO_DATA or not post.is_demo_data))
    if public:
        return
    if public_only:
        raise DomainError(detail='Không tìm thấy bài viết.', code='RESOURCE_NOT_FOUND', status_code=404)
    user = request.user
    if user.is_authenticated:
        require_authenticated(request)
        if post.author_id == user.pk and (settings.ALLOW_DEMO_DATA or not post.is_demo_data):
            return
        if _is_moderator(user):
            IsModerationStaffOrMfaAdminUser().has_permission(request, None)
            return
    raise DomainError(detail='Không tìm thấy bài viết.', code='RESOURCE_NOT_FOUND', status_code=404)


def _assert_comment_readable(comment, request):
    if comment.status == CommunityCommentStatus.DELETED:
        raise DomainError(detail='Không tìm thấy bình luận.', code='RESOURCE_NOT_FOUND', status_code=404)
    _assert_post_readable(comment.post, request)
    public = comment.status == CommunityCommentStatus.PUBLISHED and comment.author.is_active and not comment.author.is_deleted
    if public:
        return
    if request.user.is_authenticated:
        require_authenticated(request)
        if comment.author_id == request.user.pk:
            return
        if _is_moderator(request.user):
            IsModerationStaffOrMfaAdminUser().has_permission(request, None)
            return
    raise DomainError(detail='Không tìm thấy bình luận.', code='RESOURCE_NOT_FOUND', status_code=404)


def _clean_plain_text(value: str | None) -> str:
    if not value:
        return ""
    cleaned = strip_tags(str(value)).strip()
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", cleaned)


def _parse_hashtags(raw: Any) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, str):
        raw_str = raw.strip()
        if raw_str.startswith("["):
            try:
                parsed = json.loads(raw_str)
                if isinstance(parsed, list):
                    raw = parsed
                else:
                    raw = [raw_str]
            except json.JSONDecodeError:
                raw = [x.strip() for x in raw_str.split(",")]
        else:
            raw = [x.strip() for x in raw_str.split(",")]
    if not isinstance(raw, list):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        tag = _clean_plain_text(str(item)).lstrip("#").strip()
        if not tag:
            continue
        tag = tag[:40]
        key = tag.lower()
        if key not in seen:
            seen.add(key)
            result.append(tag)
        if len(result) >= 10:
            break
    return result


def _is_moderator(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and user.role in (UserRole.STAFF, UserRole.ADMIN, UserRole.SUPER_ADMIN)
    )


class IsModerationStaffOrMfaAdminUser(BasePermission):
    """Allow STAFF or MFA-verified ADMIN/SUPER_ADMIN for community moderation."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        require_authenticated(request)
        role = request.user.role
        if role == UserRole.STAFF:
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
                    detail="Tài khoản quản trị phải hoàn tất xác thực MFA trước khi kiểm duyệt.",
                    code="MFA_REQUIRED",
                    status_code=status.HTTP_403_FORBIDDEN,
                    title="Yêu cầu xác thực MFA",
                )
            return True
        record_security_audit(
            request,
            action="RBAC_DENIED_COMMUNITY_MODERATION",
            target_type="ENDPOINT",
            target_id=request.path,
            metadata={"role": role},
        )
        raise DomainError(
            detail="Bạn không có quyền kiểm duyệt nội dung cộng đồng.",
            code="FORBIDDEN_ROLE",
            status_code=status.HTTP_403_FORBIDDEN,
        )


def _author_display(user: User) -> dict[str, Any]:
    profile = getattr(user, "profile", None)
    name = (profile.full_name if profile and profile.full_name else "Thành viên")
    avatar = (profile.avatar_url if profile and getattr(profile, "avatar_url", "") else "")
    return {
        "id": str(user.id),
        "fullName": name,
        "avatarUrl": avatar,
        "role": user.role,
    }


def public_community_posts_queryset():
    qs = (
        CommunityPost.objects.filter(
            status=CommunityPostStatus.PUBLISHED,
            author__is_deleted=False,
            author__is_active=True,
        )
        .select_related("author__profile", "destination", "tour")
        .prefetch_related(
            Prefetch(
                "images",
                queryset=CommunityPostImage.objects.only("id", "post_id", "alt_text", "sort_order").order_by(
                    "sort_order", "created_at"
                ),
            )
        )
    )
    if not getattr(settings, "ALLOW_DEMO_DATA", False):
        qs = qs.filter(is_demo_data=False)
    return qs


def serialize_community_post(
    post: CommunityPost,
    *,
    viewer: User | None = None,
    liked_ids: dict | set | None = None,
    bookmarked_ids: set | None = None,
    following_ids: set | None = None,
) -> dict[str, Any]:
    is_auth = bool(viewer and viewer.is_authenticated)
    is_owner = bool(is_auth and post.author_id == viewer.id)
    is_liked = bool(liked_ids is not None and post.id in liked_ids)
    is_bookmarked = bool(bookmarked_ids is not None and post.id in bookmarked_ids)
    is_following = bool(following_ids is not None and post.author_id in following_ids)
    author_data = _author_display(post.author)
    author_data["isFollowing"] = is_following
    return {
        "id": str(post.id),
        "title": post.title,
        "body": post.body,
        "topic": post.topic,
        "hashtags": post.hashtags or [],
        "status": post.status,
        "moderationReason": post.moderation_reason if (is_owner or _is_moderator(viewer)) else "",
        "author": author_data,
        "destination": (
            {"id": str(post.destination.id), "slug": post.destination.slug, "name": post.destination.name}
            if post.destination_id and post.destination
            else None
        ),
        "tour": (
            {"id": str(post.tour.id), "slug": post.tour.slug, "title": post.tour.title}
            if post.tour_id and post.tour
            else None
        ),
        "images": [
            {
                "id": str(img.id),
                "url": f"/api/v1/community/images/{img.id}/",
                "altText": img.alt_text,
                "sortOrder": img.sort_order,
            }
            for img in post.images.all()
        ],
        "likesCount": post.likes_count,
        "commentsCount": post.comments_count,
        "bookmarksCount": post.bookmarks_count,
        "likedByMe": is_liked,
        "isLiked": is_liked,
        "reactionKind": (liked_ids.get(post.id) if isinstance(liked_ids, dict) else "LIKE") if is_liked else None,
        "bookmarkedByMe": is_bookmarked,
        "isBookmarked": is_bookmarked,
        "followingAuthor": is_following,
        "isOwner": is_owner,
        "isDemoData": post.is_demo_data,
        "createdAt": post.created_at.isoformat(),
        "updatedAt": post.updated_at.isoformat(),
    }


def _viewer_sets(viewer, posts: list[CommunityPost]) -> tuple[dict, set, set]:
    if not viewer or not viewer.is_authenticated or not posts:
        return {}, set(), set()
    post_ids = [p.id for p in posts]
    author_ids = list({p.author_id for p in posts})
    liked = dict(
        CommunityReaction.objects.filter(user=viewer, post_id__in=post_ids).values_list("post_id", "kind")
    )
    bookmarked = set(
        CommunityBookmark.objects.filter(user=viewer, post_id__in=post_ids).values_list("post_id", flat=True)
    )
    following = set(
        UserFollow.objects.filter(follower=viewer, following_id__in=author_ids).values_list("following_id", flat=True)
    )
    return liked, bookmarked, following


def _serialize_comment(comment: CommunityComment, viewer) -> dict[str, Any]:
    return {
        "id": str(comment.id),
        "postId": str(comment.post_id),
        "parentId": str(comment.parent_id) if comment.parent_id else None,
        "body": comment.body,
        "status": comment.status,
        "author": _author_display(comment.author),
        "images": [
            {
                "id": str(img.id),
                "url": f"/api/v1/community/comment-images/{img.id}/",
                "altText": img.alt_text,
                "sortOrder": img.sort_order,
            }
            for img in comment.images.all()
        ],
        "isOwner": bool(viewer and viewer.is_authenticated and comment.author_id == viewer.id),
        "createdAt": comment.created_at.isoformat(),
        "updatedAt": comment.updated_at.isoformat(),
    }


class CommunityPostListCreateView(APIView):
    permission_classes = [AllowAny]

    def get_throttles(self):
        if self.request.method == "POST":
            self.throttle_scope = "community_write"
            return [ScopedRateThrottle()]
        return []

    @extend_schema(
        operation_id="community_posts_list",
        parameters=[
            OpenApiParameter("tab", str),
            OpenApiParameter("topic", str),
            OpenApiParameter("mine", bool),
            OpenApiParameter("bookmarked", bool),
            OpenApiParameter("q", str),
            OpenApiParameter("post", str),
        ],
        responses={200: CommunityPagedResponse},
    )
    def get(self, request: Request) -> Response:
        tab = (request.query_params.get("tab") or "latest").strip().lower()
        topic = (request.query_params.get("topic") or "").strip().lower()
        mine = (request.query_params.get("mine") or "").strip().lower() in ("true", "1", "yes")
        bookmarked = (request.query_params.get("bookmarked") or "").strip().lower() in ("true", "1", "yes")
        q_norm = normalize_vietnamese(request.query_params.get("q"))

        if mine:
            require_authenticated(request)
            qs = (
                CommunityPost.objects.filter(author=request.user)
                .exclude(status=CommunityPostStatus.DELETED)
                .select_related("author__profile", "destination", "tour")
                .prefetch_related(
                    Prefetch(
                        "images",
                        queryset=CommunityPostImage.objects.only("id", "post_id", "alt_text", "sort_order").order_by(
                            "sort_order", "created_at"
                        ),
                    )
                )
            )
        elif bookmarked:
            require_authenticated(request)
            qs = public_community_posts_queryset().filter(bookmarks__user=request.user)
        else:
            qs = public_community_posts_queryset()
            if tab == "following":
                if not request.user or not request.user.is_authenticated:
                    qs = qs.none()
                else:
                    following_ids = UserFollow.objects.filter(follower=request.user).values_list("following_id", flat=True)
                    qs = qs.filter(author_id__in=following_ids)

        post_id = request.query_params.get("post")
        if post_id:
            try:
                qs = qs.filter(id=uuid.UUID(post_id))
            except (ValueError, AttributeError):
                qs = qs.none()

        if topic:
            topic_norm = normalize_vietnamese(topic)
            topic_aliases = {
                "tam rung": {"healing", "tam rung"},
                "thien & yoga": {"mindfulness", "thien & yoga", "thien & chanh niem"},
                "cam trai": {"camping", "cam trai"},
                "trekking": {"trekking"},
            }
            accepted = topic_aliases.get(topic_norm, {topic_norm})
            matched_topic_ids = [
                p.id for p in qs if normalize_vietnamese(p.topic) in accepted
            ]
            qs = qs.filter(id__in=matched_topic_ids)

        if q_norm:
            matched_ids = []
            for post in qs:
                haystack = " ".join(
                    [
                        normalize_vietnamese(post.title),
                        normalize_vietnamese(post.body),
                        normalize_vietnamese(post.topic),
                        " ".join(normalize_vietnamese(h) for h in (post.hashtags or [])),
                        normalize_vietnamese(post.destination.name if post.destination_id and post.destination else ""),
                    ]
                )
                if q_norm in haystack:
                    matched_ids.append(post.id)
            qs = qs.filter(id__in=matched_ids)

        if tab == "featured":
            qs = qs.order_by("-likes_count", "-comments_count", "-created_at", "id")
        else:
            qs = qs.order_by("-created_at", "id")

        pager = BoundedPageNumberPagination()
        page = list(pager.paginate_queryset(qs, request))
        liked, saved, following = _viewer_sets(request.user, page)
        data = [
            serialize_community_post(
                p,
                viewer=request.user,
                liked_ids=liked,
                bookmarked_ids=saved,
                following_ids=following,
            )
            for p in page
        ]
        return pager.get_paginated_response(data)

    @extend_schema(request=CommunityPostInputSchema, responses={201: CommunityItemEnvelope})
    @transaction.atomic
    def post(self, request: Request) -> Response:
        require_authenticated(request)
        uploads = list(request.FILES.getlist("images")) + list(request.FILES.getlist("image"))
        if len(uploads) > MAX_COMMUNITY_IMAGES:
            raise DomainError(
                detail=f"Tối đa {MAX_COMMUNITY_IMAGES} ảnh cho mỗi bài viết.",
                code="TOO_MANY_IMAGES",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        validated_images: list[tuple[bytes, str]] = [image_bytes(up) for up in uploads]

        title = _clean_plain_text(request.data.get("title", ""))[:220]
        body = _clean_plain_text(request.data.get("body", ""))
        if validated_images:
            if len(body) > 10000:
                raise DomainError(
                    detail="Nội dung bài viết tối đa 10.000 ký tự.",
                    code="VALIDATION_ERROR",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
        else:
            if len(body) < 5 or len(body) > 10000:
                raise DomainError(
                    detail="Nội dung bài viết phải từ 5 đến 10.000 ký tự hoặc kèm ít nhất 1 hình ảnh.",
                    code="VALIDATION_ERROR",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
        topic = (_clean_plain_text(request.data.get("topic", "healing")) or "healing").lower()[:64]
        hashtags = _parse_hashtags(request.data.get("hashtags"))

        requested_status = str(request.data.get("status", CommunityPostStatus.PENDING)).strip().upper()
        if requested_status not in (CommunityPostStatus.DRAFT, CommunityPostStatus.PENDING):
            raise DomainError(
                detail="Trạng thái khởi tạo chỉ được phép là DRAFT hoặc PENDING.",
                code="INVALID_POST_STATUS",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        dest = None
        dest_ref = request.data.get("destinationId") or request.data.get("destination_id")
        if dest_ref:
            dest = Destination.objects.filter(id=dest_ref).first()
            if not dest:
                raise DomainError(detail="Điểm đến không tồn tại.", code="VALIDATION_ERROR", status_code=400)

        tour = None
        tour_ref = request.data.get("tourId") or request.data.get("tour_id")
        if tour_ref:
            tour = Tour.objects.filter(id=tour_ref).first()
            if not tour:
                raise DomainError(detail="Tour không tồn tại.", code="VALIDATION_ERROR", status_code=400)

        post = CommunityPost.objects.create(
            author=request.user,
            title=title,
            body=body,
            topic=topic,
            hashtags=hashtags,
            destination=dest,
            tour=tour,
            status=requested_status,
        )
        for idx, (img_data, mime) in enumerate(validated_images):
            CommunityPostImage.objects.create(
                post=post,
                data=img_data,
                content_type=mime,
                alt_text=title or f"Community photo {idx + 1}",
                sort_order=idx,
            )

        post = (
            CommunityPost.objects.select_related("author__profile", "destination", "tour")
            .prefetch_related("images")
            .get(pk=post.pk)
        )
        payload = serialize_community_post(post, viewer=request.user)
        return Response({"data": payload, **payload}, status=status.HTTP_201_CREATED)


class CommunityPostDetailView(APIView):
    permission_classes = [AllowAny]

    def _get_visible_post(self, request: Request, post_id) -> CommunityPost:
        post = (
            CommunityPost.objects.select_related("author__profile", "destination", "tour")
            .prefetch_related(
                Prefetch(
                    "images",
                    queryset=CommunityPostImage.objects.only("id", "post_id", "alt_text", "sort_order").order_by(
                        "sort_order", "created_at"
                    ),
                )
            )
            .filter(id=post_id)
            .exclude(status=CommunityPostStatus.DELETED)
            .first()
        )
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        _assert_post_readable(post, request)
        return post

    @extend_schema(operation_id="community_posts_detail", responses={200: CommunityItemEnvelope})
    def get(self, request: Request, post_id) -> Response:
        post = self._get_visible_post(request, post_id)
        liked, saved, following = _viewer_sets(request.user, [post])
        payload = serialize_community_post(
            post,
            viewer=request.user,
            liked_ids=liked,
            bookmarked_ids=saved,
            following_ids=following,
        )
        return Response({"data": payload, **payload})

    @extend_schema(request=CommunityPostInputSchema, responses={200: CommunityItemEnvelope})
    @transaction.atomic
    def patch(self, request: Request, post_id) -> Response:
        require_authenticated(request)
        post = CommunityPost.objects.select_for_update().filter(id=post_id).exclude(status=CommunityPostStatus.DELETED).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        if post.author_id != request.user.id:
            raise DomainError(
                detail="Bạn chỉ được chỉnh sửa bài viết của chính mình.",
                code="FORBIDDEN_OWNER",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        uploads = list(request.FILES.getlist("images")) + list(request.FILES.getlist("image"))
        existing_count = post.images.count()
        if uploads:
            if existing_count + len(uploads) > MAX_COMMUNITY_IMAGES:
                raise DomainError(
                    detail=f"Tối đa {MAX_COMMUNITY_IMAGES} ảnh cho mỗi bài viết.",
                    code="TOO_MANY_IMAGES",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            validated_images = [image_bytes(up) for up in uploads]
        else:
            validated_images = []

        has_images = (existing_count + len(validated_images)) > 0
        content_changed = bool(validated_images)

        if "title" in request.data:
            new_title = _clean_plain_text(request.data.get("title", ""))[:220]
            if new_title != post.title:
                content_changed = True
            post.title = new_title
        if "body" in request.data:
            body = _clean_plain_text(request.data.get("body", ""))
            if has_images:
                if len(body) > 10000:
                    raise DomainError(detail="Nội dung bài viết tối đa 10.000 ký tự.", code="VALIDATION_ERROR", status_code=400)
            else:
                if len(body) < 5 or len(body) > 10000:
                    raise DomainError(detail="Nội dung bài viết phải từ 5 đến 10.000 ký tự.", code="VALIDATION_ERROR", status_code=400)
            if body != post.body:
                content_changed = True
            post.body = body
        if "topic" in request.data:
            new_topic = (_clean_plain_text(request.data.get("topic", "healing")) or "healing").lower()[:64]
            if new_topic != post.topic:
                content_changed = True
            post.topic = new_topic
        if "hashtags" in request.data:
            new_tags = _parse_hashtags(request.data.get("hashtags"))
            if new_tags != (post.hashtags or []):
                content_changed = True
            post.hashtags = new_tags

        if "destinationId" in request.data or "destination_id" in request.data:
            dest_ref = request.data.get("destinationId") or request.data.get("destination_id")
            if dest_ref:
                dest = Destination.objects.filter(id=dest_ref).first()
                if not dest:
                    raise DomainError(detail="Điểm đến không tồn tại.", code="VALIDATION_ERROR", status_code=400)
                if post.destination_id != dest.id:
                    content_changed = True
                post.destination = dest
            else:
                if post.destination_id is not None:
                    content_changed = True
                post.destination = None
        if "tourId" in request.data or "tour_id" in request.data:
            tour_ref = request.data.get("tourId") or request.data.get("tour_id")
            if tour_ref:
                tour = Tour.objects.filter(id=tour_ref).first()
                if not tour:
                    raise DomainError(detail="Tour không tồn tại.", code="VALIDATION_ERROR", status_code=400)
                if post.tour_id != tour.id:
                    content_changed = True
                post.tour = tour
            else:
                if post.tour_id is not None:
                    content_changed = True
                post.tour = None

        if "status" in request.data:
            req_status = str(request.data.get("status")).strip().upper()
            if req_status not in (CommunityPostStatus.DRAFT, CommunityPostStatus.PENDING):
                raise DomainError(
                    detail="Người dùng chỉ được chuyển bài viết sang trạng thái DRAFT hoặc PENDING.",
                    code="INVALID_POST_STATUS",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            post.status = req_status
        elif post.status == CommunityPostStatus.PUBLISHED and content_changed:
            # Prevent moderation bypass: editing a published post returns it to PENDING review.
            post.status = CommunityPostStatus.PENDING
            post.moderation_reason = ""
            post.moderated_by = None
            post.moderated_at = None

        for offset, (img_data, mime) in enumerate(validated_images):
            CommunityPostImage.objects.create(
                post=post,
                data=img_data,
                content_type=mime,
                alt_text=post.title or f"Community photo {existing_count + offset + 1}",
                sort_order=existing_count + offset,
            )

        post.save()
        post = (
            CommunityPost.objects.select_related("author__profile", "destination", "tour")
            .prefetch_related("images")
            .get(pk=post.pk)
        )
        payload = serialize_community_post(post, viewer=request.user)
        return Response({"data": payload, **payload})

    @extend_schema(responses={200: CommunityItemEnvelope})
    @transaction.atomic
    def delete(self, request: Request, post_id) -> Response:
        require_authenticated(request)
        post = CommunityPost.objects.select_for_update().filter(id=post_id).exclude(status=CommunityPostStatus.DELETED).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        if post.author_id != request.user.id:
            raise DomainError(
                detail="Bạn chỉ được xóa bài viết của chính mình.",
                code="FORBIDDEN_OWNER",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        post.status = CommunityPostStatus.DELETED
        post.save(update_fields=["status", "updated_at"])
        return Response({"data": {"id": str(post.id), "status": post.status}, "status": post.status})


class CommunityImageView(PublicReadAuthenticationMixin, APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses={(200, mime): bytes for mime in ("image/jpeg", "image/png", "image/webp")})
    def get(self, request: Request, image_id) -> HttpResponse:
        # Fetch approved public bytes in a single SQL statement. For any
        # other image, retain the owner/moderator authorization path.
        public = CommunityPostImage.objects.filter(
            id=image_id, post__status=CommunityPostStatus.PUBLISHED,
            post__author__is_active=True, post__author__is_deleted=False,
        )
        if not getattr(settings, "ALLOW_DEMO_DATA", False):
            public = public.filter(post__is_demo_data=False)
        img = public.only("data", "content_type").first()
        if img is None:
            img = CommunityPostImage.objects.defer('data').select_related('post__author').filter(id=image_id).first()
            if not img:
                raise DomainError(detail='Không tìm thấy hình ảnh.', code='RESOURCE_NOT_FOUND', status_code=404)
            _assert_post_readable(img.post, request)
        response = HttpResponse(bytes(img.data), content_type=img.content_type)
        response["Cache-Control"] = "private, no-cache"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class CommunityCommentImageView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="community_comment_image_read",
        responses={(200, mime): bytes for mime in ("image/jpeg", "image/png", "image/webp")},
    )
    def get(self, request: Request, image_id) -> HttpResponse:
        img = CommunityCommentImage.objects.defer('data').select_related('comment__post__author', 'comment__author').filter(id=image_id).first()
        if not img:
            raise DomainError(detail='Không tìm thấy hình ảnh.', code='RESOURCE_NOT_FOUND', status_code=404)
        _assert_comment_readable(img.comment, request)
        response = HttpResponse(bytes(img.data), content_type=img.content_type)
        response["Cache-Control"] = "private, no-cache"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class CommunityCommentListCreateView(APIView):
    permission_classes = [AllowAny]

    def get_throttles(self):
        if self.request.method == "POST":
            self.throttle_scope = "community_interact"
            return [ScopedRateThrottle()]
        return []

    @extend_schema(responses={200: CommunityPagedResponse})
    def get(self, request: Request, post_id) -> Response:
        post = CommunityPost.objects.filter(id=post_id).exclude(status=CommunityPostStatus.DELETED).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        _assert_post_readable(post, request)
        qs = (
            CommunityComment.objects.filter(post=post, status=CommunityCommentStatus.PUBLISHED, author__is_deleted=False, author__is_active=True)
            .select_related("author__profile")
            .prefetch_related(
                Prefetch(
                    "images",
                    queryset=CommunityCommentImage.objects.only("id", "comment_id", "alt_text", "sort_order").order_by(
                        "sort_order", "created_at"
                    ),
                )
            )
            .order_by("created_at", "id")
        )
        pager = BoundedPageNumberPagination()
        page = pager.paginate_queryset(qs, request)
        return pager.get_paginated_response([_serialize_comment(c, request.user) for c in page])

    @extend_schema(request=CommunityCommentInputSchema, responses={201: CommunityItemEnvelope})
    @transaction.atomic
    def post(self, request: Request, post_id) -> Response:
        require_authenticated(request)
        post = CommunityPost.objects.select_for_update().filter(id=post_id, status=CommunityPostStatus.PUBLISHED).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết đã xuất bản.", code="RESOURCE_NOT_FOUND", status_code=404)
        _assert_post_readable(post, request, public_only=True)

        uploads = list(request.FILES.getlist("images")) + list(request.FILES.getlist("image"))
        if len(uploads) > MAX_COMMENT_IMAGES:
            raise DomainError(
                detail=f"Tối đa {MAX_COMMENT_IMAGES} ảnh cho mỗi bình luận.",
                code="TOO_MANY_IMAGES",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        validated_images: list[tuple[bytes, str]] = [image_bytes(up) for up in uploads]

        body = _clean_plain_text(request.data.get("body", ""))
        if validated_images:
            if len(body) > 3000:
                raise DomainError(detail="Bình luận tối đa 3.000 ký tự.", code="VALIDATION_ERROR", status_code=400)
        else:
            if len(body) < 1 or len(body) > 3000:
                raise DomainError(
                    detail="Bình luận phải từ 1 đến 3.000 ký tự hoặc kèm ít nhất 1 hình ảnh.",
                    code="VALIDATION_ERROR",
                    status_code=400,
                )

        parent = None
        parent_id = request.data.get("parentId") or request.data.get("parent_id")
        if parent_id:
            parent_id = serializers.UUIDField().run_validation(parent_id)
            parent = CommunityComment.objects.filter(
                id=parent_id, post=post, status=CommunityCommentStatus.PUBLISHED, author__is_active=True, author__is_deleted=False
            ).first()
            if not parent:
                raise DomainError(detail="Bình luận cha không tồn tại.", code="VALIDATION_ERROR", status_code=400)

        comment = CommunityComment.objects.create(
            post=post,
            author=request.user,
            parent=parent,
            body=body,
            status=CommunityCommentStatus.PUBLISHED,
        )
        for idx, (img_data, mime) in enumerate(validated_images):
            CommunityCommentImage.objects.create(
                comment=comment,
                data=img_data,
                content_type=mime,
                alt_text=f"Comment photo {idx + 1}",
                sort_order=idx,
            )
        CommunityPost.objects.filter(pk=post.pk).update(comments_count=F("comments_count") + 1)
        comment = (
            CommunityComment.objects.select_related("author__profile")
            .prefetch_related(
                Prefetch(
                    "images",
                    queryset=CommunityCommentImage.objects.only("id", "comment_id", "alt_text", "sort_order").order_by(
                        "sort_order", "created_at"
                    ),
                )
            )
            .get(pk=comment.pk)
        )
        payload = _serialize_comment(comment, request.user)
        return Response({"data": payload, **payload}, status=status.HTTP_201_CREATED)


class CommunityCommentDetailView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_interact"

    @extend_schema(request=CommunityCommentInputSchema, responses={200: CommunityItemEnvelope})
    @transaction.atomic
    def patch(self, request: Request, comment_id) -> Response:
        comment = (
            CommunityComment.objects.select_for_update(of=("self",))
            .select_related("author__profile")
            .filter(id=comment_id)
            .exclude(status=CommunityCommentStatus.DELETED)
            .first()
        )
        if not comment:
            raise DomainError(detail="Không tìm thấy bình luận.", code="RESOURCE_NOT_FOUND", status_code=404)
        if comment.author_id != request.user.id:
            raise DomainError(
                detail="Bạn chỉ được chỉnh sửa bình luận của chính mình.",
                code="FORBIDDEN_OWNER",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        body = _clean_plain_text(request.data.get("body", ""))
        has_images = comment.images.exists()
        if has_images:
            if len(body) > 3000:
                raise DomainError(detail="Bình luận tối đa 3.000 ký tự.", code="VALIDATION_ERROR", status_code=400)
        elif len(body) < 1 or len(body) > 3000:
            raise DomainError(detail="Bình luận phải từ 1 đến 3.000 ký tự.", code="VALIDATION_ERROR", status_code=400)
        comment.body = body
        comment.save(update_fields=["body", "updated_at"])
        payload = _serialize_comment(comment, request.user)
        return Response({"data": payload, **payload})

    @extend_schema(responses={200: CommunityItemEnvelope})
    @transaction.atomic
    def delete(self, request: Request, comment_id) -> Response:
        comment = (
            CommunityComment.objects.select_for_update()
            .filter(id=comment_id)
            .exclude(status=CommunityCommentStatus.DELETED)
            .first()
        )
        if not comment:
            raise DomainError(detail="Không tìm thấy bình luận.", code="RESOURCE_NOT_FOUND", status_code=404)
        if comment.author_id != request.user.id:
            raise DomainError(
                detail="Bạn chỉ được xóa bình luận của chính mình.",
                code="FORBIDDEN_OWNER",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        was_published = comment.status == CommunityCommentStatus.PUBLISHED
        comment.status = CommunityCommentStatus.DELETED
        comment.save(update_fields=["status", "updated_at"])
        if was_published:
            CommunityPost.objects.filter(pk=comment.post_id).update(
                comments_count=Greatest(F("comments_count") - 1, Value(0))
            )
        return Response({"data": {"id": str(comment.id), "status": comment.status}, "status": comment.status})


class CommunityReactionView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_interact"

    @extend_schema(request=CommunityReactionInputSchema, responses={200: CommunityReactionResponse})
    @transaction.atomic
    def post(self, request: Request, post_id) -> Response:
        post = CommunityPost.objects.select_for_update().filter(id=post_id, status=CommunityPostStatus.PUBLISHED).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        _assert_post_readable(post, request, public_only=True)
        kind = str(request.data.get("kind", "LIKE")).strip().upper() or "LIKE"
        if kind not in REACTION_KINDS:
            raise DomainError(detail="Cảm xúc không hợp lệ.", code="INVALID_REACTION", status_code=400)
        reaction, created = CommunityReaction.objects.get_or_create(
            post=post,
            user=request.user,
            defaults={"kind": kind},
        )
        if created:
            CommunityPost.objects.filter(pk=post.pk).update(likes_count=F("likes_count") + 1)
            post.refresh_from_db(fields=["likes_count"])
        elif reaction.kind != kind:
            reaction.kind = kind
            reaction.save(update_fields=["kind"])
        result = {"liked": True, "likesCount": post.likes_count, "reactionKind": kind}
        return Response({"data": result, **result})

    @extend_schema(responses={200: CommunityReactionResponse})
    @transaction.atomic
    def delete(self, request: Request, post_id) -> Response:
        post = CommunityPost.objects.select_for_update().filter(id=post_id).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        deleted, _ = CommunityReaction.objects.filter(post=post, user=request.user).delete()
        if deleted:
            CommunityPost.objects.filter(pk=post.pk).update(likes_count=Greatest(F("likes_count") - 1, Value(0)))
            post.refresh_from_db(fields=["likes_count"])
        return Response({"data": {"liked": False, "likesCount": post.likes_count}, "liked": False, "likesCount": post.likes_count})


class CommunityBookmarkView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_interact"

    @extend_schema(request=None, responses={200: CommunityBookmarkResponse})
    @transaction.atomic
    def post(self, request: Request, post_id) -> Response:
        post = CommunityPost.objects.select_for_update().filter(id=post_id, status=CommunityPostStatus.PUBLISHED).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        _assert_post_readable(post, request, public_only=True)
        _, created = CommunityBookmark.objects.get_or_create(post=post, user=request.user)
        if created:
            CommunityPost.objects.filter(pk=post.pk).update(bookmarks_count=F("bookmarks_count") + 1)
            post.refresh_from_db(fields=["bookmarks_count"])
        return Response(
            {
                "data": {"bookmarked": True, "bookmarksCount": post.bookmarks_count},
                "bookmarked": True,
                "bookmarksCount": post.bookmarks_count,
            }
        )

    @extend_schema(responses={200: CommunityBookmarkResponse})
    @transaction.atomic
    def delete(self, request: Request, post_id) -> Response:
        post = CommunityPost.objects.select_for_update().filter(id=post_id).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        deleted, _ = CommunityBookmark.objects.filter(post=post, user=request.user).delete()
        if deleted:
            CommunityPost.objects.filter(pk=post.pk).update(
                bookmarks_count=Greatest(F("bookmarks_count") - 1, Value(0))
            )
            post.refresh_from_db(fields=["bookmarks_count"])
        return Response(
            {
                "data": {"bookmarked": False, "bookmarksCount": post.bookmarks_count},
                "bookmarked": False,
                "bookmarksCount": post.bookmarks_count,
            }
        )


class CommunityReportCreateView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_interact"

    @extend_schema(request=CommunityReportInputSchema, responses={201: CommunityItemEnvelope})
    @transaction.atomic
    def post(self, request: Request, post_id) -> Response:
        post = CommunityPost.objects.filter(id=post_id, status=CommunityPostStatus.PUBLISHED).first()
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)
        _assert_post_readable(post, request, public_only=True)
        reason = _clean_plain_text(request.data.get("reason", ""))
        if len(reason) < 3 or len(reason) > 1000:
            raise DomainError(detail="Lý do báo cáo phải từ 3 đến 1.000 ký tự.", code="VALIDATION_ERROR", status_code=400)

        comment = None
        comment_id = request.data.get("commentId") or request.data.get("comment_id")
        if comment_id:
            comment = CommunityComment.objects.filter(id=comment_id, post=post).first()
            if not comment:
                raise DomainError(detail="Bình luận không tồn tại.", code="VALIDATION_ERROR", status_code=400)

        report = CommunityReport.objects.create(
            post=post,
            comment=comment,
            reporter=request.user,
            reason=reason,
            status=CommunityReportStatus.OPEN,
        )
        return Response(
            {"data": {"id": str(report.id), "status": report.status}, "id": str(report.id), "status": report.status},
            status=status.HTTP_201_CREATED,
        )


class UserFollowView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_interact"

    @extend_schema(request=None, responses={200: CommunityFollowResponse})
    def post(self, request: Request, user_id) -> Response:
        if str(request.user.id) == str(user_id):
            raise DomainError(detail="Không thể tự theo dõi chính mình.", code="VALIDATION_ERROR", status_code=400)
        target = User.objects.filter(id=user_id, is_active=True, is_deleted=False).first()
        if not target:
            raise DomainError(detail="Không tìm thấy người dùng.", code="RESOURCE_NOT_FOUND", status_code=404)
        try:
            UserFollow.objects.get_or_create(follower=request.user, following=target)
        except IntegrityError:
            raise DomainError(detail="Không thể tự theo dõi chính mình.", code="VALIDATION_ERROR", status_code=400)
        return Response({"data": {"following": True, "userId": str(target.id)}, "following": True})

    @extend_schema(responses={200: CommunityFollowResponse})
    def delete(self, request: Request, user_id) -> Response:
        UserFollow.objects.filter(follower=request.user, following_id=user_id).delete()
        return Response({"data": {"following": False, "userId": str(user_id)}, "following": False})


class ModerationPostListView(APIView):
    permission_classes = [IsModerationStaffOrMfaAdminUser]

    @extend_schema(parameters=[OpenApiParameter("status", str)], responses={200: CommunityPagedResponse})
    def get(self, request: Request) -> Response:
        qs = (
            CommunityPost.objects.exclude(status=CommunityPostStatus.DELETED)
            .select_related("author__profile", "destination", "tour")
            .prefetch_related("images")
            .order_by("-created_at", "id")
        )
        status_filter = (request.query_params.get("status") or "").strip().upper()
        if status_filter:
            qs = qs.filter(status=status_filter)
        pager = BoundedPageNumberPagination()
        page = list(pager.paginate_queryset(qs, request))
        return pager.get_paginated_response([serialize_community_post(p, viewer=request.user) for p in page])


class ModerationPostActionView(APIView):
    permission_classes = [IsModerationStaffOrMfaAdminUser]

    @extend_schema(request=ModerationActionInputSchema, responses={200: CommunityItemEnvelope})
    @transaction.atomic
    def post(self, request: Request, post_id) -> Response:
        post = (
            CommunityPost.objects.select_for_update(of=("self",))
            .select_related("author__profile", "destination", "tour")
            .prefetch_related("images")
            .filter(id=post_id)
            .exclude(status=CommunityPostStatus.DELETED)
            .first()
        )
        if not post:
            raise DomainError(detail="Không tìm thấy bài viết.", code="RESOURCE_NOT_FOUND", status_code=404)

        action = str(request.data.get("action", "")).strip().upper()
        reason = _clean_plain_text(request.data.get("reason", ""))[:500]
        action_map = {
            "APPROVE": CommunityPostStatus.PUBLISHED,
            "REJECT": CommunityPostStatus.REJECTED,
            "HIDE": CommunityPostStatus.HIDDEN,
            "RESTORE": CommunityPostStatus.PUBLISHED,
        }
        if action not in action_map:
            raise DomainError(
                detail="Hành động kiểm duyệt phải là APPROVE, REJECT, HIDE hoặc RESTORE.",
                code="VALIDATION_ERROR",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        old_status = post.status
        post.status = action_map[action]
        post.moderation_reason = reason
        post.moderated_by = request.user
        post.moderated_at = timezone.now()
        post.save(update_fields=["status", "moderation_reason", "moderated_by", "moderated_at", "updated_at"])

        record_security_audit(
            request,
            action=f"COMMUNITY_POST_{action}",
            target_type="CommunityPost",
            target_id=str(post.id),
            metadata={"old_status": old_status, "new_status": post.status, "reason": reason},
        )
        payload = serialize_community_post(post, viewer=request.user)
        return Response({"data": payload, **payload})


class ModerationReportListView(APIView):
    permission_classes = [IsModerationStaffOrMfaAdminUser]

    @extend_schema(parameters=[OpenApiParameter("status", str)], responses={200: CommunityPagedResponse})
    def get(self, request: Request) -> Response:
        qs = CommunityReport.objects.select_related("post", "comment", "reporter__profile", "resolved_by").order_by(
            "-created_at", "id"
        )
        status_filter = (request.query_params.get("status") or "").strip().upper()
        if status_filter:
            qs = qs.filter(status=status_filter)
        pager = BoundedPageNumberPagination()
        page = pager.paginate_queryset(qs, request)
        data = [
            {
                "id": str(r.id),
                "postId": str(r.post_id) if r.post_id else None,
                "postTitle": r.post.title if r.post_id and r.post else "",
                "commentId": str(r.comment_id) if r.comment_id else None,
                "reporter": _author_display(r.reporter),
                "reporterName": _author_display(r.reporter)["fullName"],
                "reason": r.reason,
                "status": r.status,
                "resolutionNote": r.resolution_note,
                "createdAt": r.created_at.isoformat(),
            }
            for r in page
        ]
        return pager.get_paginated_response(data)


class ModerationReportResolveView(APIView):
    permission_classes = [IsModerationStaffOrMfaAdminUser]

    @extend_schema(request=ModerationResolveInputSchema, responses={200: CommunityItemEnvelope})
    @transaction.atomic
    def post(self, request: Request, report_id) -> Response:
        report = CommunityReport.objects.select_for_update().filter(id=report_id).first()
        if not report:
            raise DomainError(detail="Không tìm thấy báo cáo.", code="RESOURCE_NOT_FOUND", status_code=404)
        new_status = str(
            request.data.get("status") or request.data.get("resolution") or CommunityReportStatus.RESOLVED
        ).strip().upper()
        if new_status not in (CommunityReportStatus.RESOLVED, CommunityReportStatus.DISMISSED):
            raise DomainError(detail="Trạng thái phải là RESOLVED hoặc DISMISSED.", code="VALIDATION_ERROR", status_code=400)
        note = _clean_plain_text(request.data.get("resolutionNote", request.data.get("note", "")))[:1000]
        report.status = new_status
        report.resolved_by = request.user
        report.resolution_note = note
        report.save(update_fields=["status", "resolved_by", "resolution_note"])
        record_security_audit(
            request,
            action="COMMUNITY_REPORT_RESOLVED",
            target_type="CommunityReport",
            target_id=str(report.id),
            metadata={"status": new_status, "note": note},
        )
        return Response(
            {
                "data": {"id": str(report.id), "status": report.status, "resolutionNote": report.resolution_note},
                "status": report.status,
            }
        )


