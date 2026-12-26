from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APIClient

from apps.content.models import CommunityComment, CommunityCommentImage, CommunityPost, CommunityPostStatus
from apps.identity.models import AuditLog, User, UserRole


def _make_png(name: str = "forest.png") -> SimpleUploadedFile:
    buf = BytesIO()
    Image.new("RGB", (64, 64), color=(34, 139, 34)).save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def _mfa_admin_client(admin: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=admin)
    session = client.session
    session["mfa_verified"] = True
    session.save()
    return client


@pytest.fixture
def community_users(db):
    author = User.objects.create_user(email="comm-author@example.test", role=UserRole.CUSTOMER)
    other = User.objects.create_user(email="comm-other@example.test", role=UserRole.CUSTOMER)
    admin = User.objects.create_user(email="comm-admin@example.test", role=UserRole.ADMIN)
    return {"author": author, "other": other, "admin": admin}


@pytest.mark.django_db
def test_community_post_create_image_validation_and_visibility(community_users):
    author_client = APIClient()
    author_client.force_authenticate(user=community_users["author"])
    other_client = APIClient()
    other_client.force_authenticate(user=community_users["other"])
    anon_client = APIClient()

    # Invalid image MIME rejected with 400
    bad_file = SimpleUploadedFile("evil.png", b"not-a-real-image-script", content_type="image/png")
    res_bad = author_client.post(
        "/api/v1/community/posts/",
        {"title": "Test bad", "body": "Nội dung bài viết hợp lệ dài hơn năm ký tự.", "images": [bad_file]},
        format="multipart",
    )
    assert res_bad.status_code == 400
    assert res_bad.data["code"] == "INVALID_IMAGE"

    # Regular user cannot set PUBLISHED directly
    res_pub_attempt = author_client.post(
        "/api/v1/community/posts/",
        {"title": "Sneaky", "body": "Cố tình xuất bản trực tiếp không qua kiểm duyệt.", "status": "PUBLISHED"},
        format="json",
    )
    assert res_pub_attempt.status_code == 400
    assert res_pub_attempt.data["code"] == "INVALID_POST_STATUS"

    # Valid creation with PNG image -> 201, status PENDING
    res_ok = author_client.post(
        "/api/v1/community/posts/",
        {
            "title": "<b>Sáng sớm Đà Lạt</b>",
            "body": "Trải nghiệm tắm rừng tuyệt vời giữa đồi thông <script>alert(1)</script>.",
            "topic": "healing",
            "hashtags": "DaLat,TamRung",
            "images": [_make_png()],
        },
        format="multipart",
    )
    assert res_ok.status_code == 201, res_ok.data
    post_id = res_ok.data["id"]
    assert res_ok.data["status"] == CommunityPostStatus.PENDING
    assert "<script>" not in res_ok.data["body"]
    assert "<b>" not in res_ok.data["title"]
    assert len(res_ok.data["images"]) == 1
    img_url = res_ok.data["images"][0]["url"]

    # Pending post & its image are hidden from public and other users
    assert anon_client.get("/api/v1/community/posts/").data["count"] == 0
    assert anon_client.get(f"/api/v1/community/posts/{post_id}/").status_code == 404
    assert anon_client.get(img_url).status_code == 404
    assert other_client.get(img_url).status_code == 404

    # Author can view own pending post & image
    assert author_client.get(f"/api/v1/community/posts/{post_id}/").status_code == 200
    assert author_client.get(img_url).status_code == 200
    assert author_client.get("/api/v1/community/posts/", {"mine": "true"}).data["count"] == 1

    # Non-owner cannot PATCH or DELETE -> 403
    assert other_client.patch(f"/api/v1/community/posts/{post_id}/", {"title": "Hacked"}, format="json").status_code == 403
    assert other_client.delete(f"/api/v1/community/posts/{post_id}/").status_code == 403

    # Owner can PATCH
    res_edit = author_client.patch(
        f"/api/v1/community/posts/{post_id}/", {"title": "Sáng sớm Hồ Tuyền Lâm"}, format="json"
    )
    assert res_edit.status_code == 200
    assert res_edit.data["title"] == "Sáng sớm Hồ Tuyền Lâm"


@pytest.mark.django_db
def test_community_moderation_interactions_and_audit_log(community_users):
    author = community_users["author"]
    other = community_users["other"]
    admin = community_users["admin"]

    author_client = APIClient()
    author_client.force_authenticate(user=author)
    other_client = APIClient()
    other_client.force_authenticate(user=other)
    admin_no_mfa = APIClient()
    admin_no_mfa.force_authenticate(user=admin)
    admin_client = _mfa_admin_client(admin)

    post = CommunityPost.objects.create(
        author=author,
        title="Hành trình Yên Tử",
        body="Đi bộ chậm trong rừng trúc thật nhẹ nhàng và yên bình.",
        topic="mindfulness",
        hashtags=["YenTu"],
        status=CommunityPostStatus.PENDING,
    )

    # Admin without MFA denied 403
    assert (
        admin_no_mfa.post(
            f"/api/v1/community/moderation/posts/{post.id}/action/",
            {"action": "APPROVE"},
            format="json",
        ).status_code
        == 403
    )

    # Admin with MFA approves -> PUBLISHED + AuditLog
    res_app = admin_client.post(
        f"/api/v1/community/moderation/posts/{post.id}/action/",
        {"action": "APPROVE", "reason": "Nội dung tích cực"},
        format="json",
    )
    assert res_app.status_code == 200
    assert res_app.data["status"] == CommunityPostStatus.PUBLISHED
    assert AuditLog.objects.filter(action="COMMUNITY_POST_APPROVE", target_id=str(post.id)).exists()

    # Now visible publicly
    assert APIClient().get("/api/v1/community/posts/").data["count"] == 1

    # Like & unlike
    res_like = other_client.post(f"/api/v1/community/posts/{post.id}/reactions/", {}, format="json")
    assert res_like.status_code == 200
    assert res_like.data["likesCount"] == 1
    changed = other_client.post(
        f"/api/v1/community/posts/{post.id}/reactions/", {"kind": "LOVE"}, format="json"
    )
    assert changed.status_code == 200
    assert changed.data["likesCount"] == 1
    assert changed.data["reactionKind"] == "LOVE"
    shared = other_client.get("/api/v1/community/posts/", {"post": str(post.id)})
    assert shared.data["count"] == 1
    assert shared.data["data"][0]["reactionKind"] == "LOVE"
    assert APIClient().get("/api/v1/community/posts/", {"post": "invalid"}).data["count"] == 0
    res_unlike = other_client.delete(f"/api/v1/community/posts/{post.id}/reactions/")
    assert res_unlike.status_code == 200
    assert res_unlike.data["likesCount"] == 0

    # Bookmark
    res_bm = other_client.post(f"/api/v1/community/posts/{post.id}/bookmarks/", {}, format="json")
    assert res_bm.status_code == 200
    assert res_bm.data["bookmarksCount"] == 1
    assert other_client.get("/api/v1/community/posts/", {"bookmarked": "true"}).data["count"] == 1

    # Comment + owner-only edit/delete
    res_cmt = other_client.post(
        f"/api/v1/community/posts/{post.id}/comments/", {"body": "Bài chia sẻ rất hữu ích!"}, format="json"
    )
    assert res_cmt.status_code == 201
    comment_id = res_cmt.data["id"]
    post.refresh_from_db()
    assert post.comments_count == 1

    # Author of post is NOT owner of other's comment -> 403
    assert (
        author_client.patch(f"/api/v1/community/comments/{comment_id}/", {"body": "Tamper"}, format="json").status_code
        == 403
    )
    assert author_client.delete(f"/api/v1/community/comments/{comment_id}/").status_code == 403

    # Comment owner can edit and delete
    assert (
        other_client.patch(f"/api/v1/community/comments/{comment_id}/", {"body": "Cập nhật bình luận"}, format="json").status_code
        == 200
    )
    assert other_client.delete(f"/api/v1/community/comments/{comment_id}/").status_code == 200
    post.refresh_from_db()
    assert post.comments_count == 0

    # Follow user + self-follow rejected + tab=following
    assert other_client.post(f"/api/v1/community/users/{other.id}/follow/", {}, format="json").status_code == 400
    assert other_client.post(f"/api/v1/community/users/{author.id}/follow/", {}, format="json").status_code == 200
    assert other_client.get("/api/v1/community/posts/", {"tab": "following"}).data["count"] == 1

    # Report + resolve
    res_rep = other_client.post(
        f"/api/v1/community/posts/{post.id}/reports/", {"reason": "Kiểm tra lại thông tin địa điểm"}, format="json"
    )
    assert res_rep.status_code == 201
    report_id = res_rep.data["id"]
    res_resolve = admin_client.post(
        f"/api/v1/community/moderation/reports/{report_id}/resolve/",
        {"status": "RESOLVED", "resolutionNote": "Đã kiểm tra hợp lệ"},
        format="json",
    )
    assert res_resolve.status_code == 200
    assert AuditLog.objects.filter(action="COMMUNITY_REPORT_RESOLVED", target_id=report_id).exists()

    # Hide -> excluded from public; Restore -> visible again
    admin_client.post(f"/api/v1/community/moderation/posts/{post.id}/action/", {"action": "HIDE"}, format="json")
    assert APIClient().get("/api/v1/community/posts/").data["count"] == 0
    admin_client.post(f"/api/v1/community/moderation/posts/{post.id}/action/", {"action": "RESTORE"}, format="json")
    assert APIClient().get("/api/v1/community/posts/").data["count"] == 1

    # Owner soft-deletes post -> excluded from public
    assert author_client.delete(f"/api/v1/community/posts/{post.id}/").status_code == 200
    assert APIClient().get("/api/v1/community/posts/").data["count"] == 0


@pytest.mark.django_db
def test_comment_images_moderation_bypass_and_demo_guard(community_users):
    author = community_users["author"]
    other = community_users["other"]
    admin = community_users["admin"]

    author_client = APIClient()
    author_client.force_authenticate(user=author)
    other_client = APIClient()
    other_client.force_authenticate(user=other)
    admin_client = _mfa_admin_client(admin)

    post = CommunityPost.objects.create(
        author=author,
        title="Hồ Tuyền Lâm sáng sớm",
        body="Trải nghiệm thiên nhiên rất dịu nhẹ và trong lành.",
        topic="healing",
        status=CommunityPostStatus.PUBLISHED,
    )

    # 1. Invalid MIME on comment image rejected atomically without creating comment
    bad_img = SimpleUploadedFile("bad.png", b"<script>alert(1)</script>", content_type="image/png")
    res_bad = other_client.post(
        f"/api/v1/community/posts/{post.id}/comments/",
        {"body": "", "images": [bad_img]},
        format="multipart",
    )
    assert res_bad.status_code == 400
    assert res_bad.data["code"] == "INVALID_IMAGE"
    assert not CommunityComment.objects.filter(post=post).exists()

    # 2. Image-only comment succeeds and serves original bytes with nosniff
    valid_png = _make_png("comment-photo.png")
    expected_bytes = valid_png.read()
    valid_png.seek(0)
    res_img_cmt = other_client.post(
        f"/api/v1/community/posts/{post.id}/comments/",
        {"images": [valid_png]},
        format="multipart",
    )
    assert res_img_cmt.status_code == 201, res_img_cmt.data
    cmt_id = res_img_cmt.data["id"]
    assert res_img_cmt.data["body"] == ""
    assert len(res_img_cmt.data["images"]) == 1
    cmt_img_url = res_img_cmt.data["images"][0]["url"]

    img_res = APIClient().get(cmt_img_url)
    assert img_res.status_code == 200
    assert img_res.content == expected_bytes
    assert img_res["X-Content-Type-Options"] == "nosniff"

    # List comments returns prefetched image metadata
    list_res = APIClient().get(f"/api/v1/community/posts/{post.id}/comments/")
    assert list_res.status_code == 200
    assert list_res.data["data"][0]["images"][0]["url"] == cmt_img_url

    # Deleting comment hides its image from public (404)
    assert other_client.delete(f"/api/v1/community/comments/{cmt_id}/").status_code == 200
    assert APIClient().get(cmt_img_url).status_code == 404

    # 3. [P2-SEC-02] Editing a PUBLISHED post automatically resets status to PENDING
    res_patch = author_client.patch(
        f"/api/v1/community/posts/{post.id}/",
        {"body": "Nội dung đã chỉnh sửa sau khi được duyệt."},
        format="json",
    )
    assert res_patch.status_code == 200
    assert res_patch.data["status"] == CommunityPostStatus.PENDING
    assert APIClient().get("/api/v1/community/posts/").data["count"] == 0

    # Re-approve via admin
    assert (
        admin_client.post(
            f"/api/v1/community/moderation/posts/{post.id}/action/",
            {"action": "APPROVE"},
            format="json",
        ).status_code
        == 200
    )

    # 4. [P2-SEC-01] ALLOW_DEMO_DATA=False blocks comments, reactions, bookmarks, reports on demo posts
    post.is_demo_data = True
    post.save(update_fields=["is_demo_data"])
    with override_settings(ALLOW_DEMO_DATA=False):
        assert APIClient().get(f"/api/v1/community/posts/{post.id}/comments/").status_code == 404
        assert (
            other_client.post(
                f"/api/v1/community/posts/{post.id}/comments/", {"body": "Demo comment"}, format="json"
            ).status_code
            == 404
        )
        assert other_client.post(f"/api/v1/community/posts/{post.id}/reactions/", {}, format="json").status_code == 404
        assert other_client.post(f"/api/v1/community/posts/{post.id}/bookmarks/", {}, format="json").status_code == 404
        assert (
            other_client.post(
                f"/api/v1/community/posts/{post.id}/reports/", {"reason": "Demo report"}, format="json"
            ).status_code
            == 404
        )

