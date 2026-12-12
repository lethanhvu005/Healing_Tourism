"""Independent security/persistence checks for community and guide-owner editing."""
import io

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.content.models import CommunityComment, CommunityPost, CommunityPostImage
from apps.identity.models import Profile, User
from tests.test_operations import client_for


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def reset_rates():
    cache.clear()


@pytest.fixture
def users():
    owner = User.objects.create_user(email="owner-edit-qa@example.test")
    stranger = User.objects.create_user(email="stranger-edit-qa@example.test")
    Profile.objects.create(user=owner, full_name="Synthetic owner profile")
    Profile.objects.create(user=stranger, full_name="Synthetic second profile")
    return owner, stranger


def png_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (32, 24), "green").save(buffer, format="PNG")
    return buffer.getvalue()


def upload(name="synthetic-original.png"):
    return SimpleUploadedFile(name, png_bytes(), content_type="image/png")


def data(response):
    return response.json().get("data", response.json())


def test_image_only_post_keeps_original_bytes_and_pending_privacy(users):
    owner, stranger = users
    client = client_for(owner)
    response = client.post("/api/v1/community/posts/", {"images": [upload()]}, format="multipart")
    assert response.status_code == 201, response.data
    saved = data(response)
    post = CommunityPost.objects.get(pk=saved["id"])
    assert post.author_id == owner.pk and post.status == "PENDING"
    assert post.body == "" and post.title == ""
    image = CommunityPostImage.objects.get(post=post)
    assert bytes(image.data) == png_bytes()
    image_url = saved["images"][0]["url"]
    assert client.get(image_url).content == png_bytes()
    assert APIClient().get(image_url).status_code == 404
    assert client_for(stranger).get(image_url).status_code == 404
    assert client.get(f"/api/v1/community/posts/{post.pk}/").status_code == 200


@pytest.mark.parametrize("body", [{}, {"title": "Only a title"}, {"body": "   "}])
def test_post_without_text_or_images_is_rejected_atomically(users, body):
    response = client_for(users[0]).post("/api/v1/community/posts/", body, format="json")
    assert response.status_code == 400, response.data
    assert not CommunityPost.objects.exists()


def test_image_only_post_rejects_disguised_upload_without_creating_rows(users):
    bad = SimpleUploadedFile("payload.png", b"<script>alert(1)</script>", content_type="image/png")
    response = client_for(users[0]).post("/api/v1/community/posts/", {"images": [bad]}, format="multipart")
    assert response.status_code == 400
    assert not CommunityPost.objects.exists() and not CommunityPostImage.objects.exists()


def test_owner_can_edit_image_post_caption_and_existing_image_allows_empty_body(users):
    owner, stranger = users
    client = client_for(owner)
    response = client.post("/api/v1/community/posts/", {"images": [upload()]}, format="multipart")
    assert response.status_code == 201, response.data
    post_id = data(response)["id"]
    url = f"/api/v1/community/posts/{post_id}/"
    assert client_for(stranger).patch(url, {"body": "Foreign edit"}, format="json").status_code == 403
    assert client.patch(url, {"body": "A stored image caption"}, format="json").status_code == 200
    assert CommunityPost.objects.get(pk=post_id).body == "A stored image caption"
    assert client.patch(url, {"body": "", "title": ""}, format="json").status_code == 200
    post = CommunityPost.objects.get(pk=post_id)
    assert post.body == "" and post.images.count() == 1


def test_comment_reply_edit_delete_enforce_ownership_and_post_parent_consistency(users):
    owner, stranger = users
    post = CommunityPost.objects.create(author=owner, body="Synthetic public journey", status="PUBLISHED")
    second_post = CommunityPost.objects.create(author=owner, body="A different synthetic journey", status="PUBLISHED")
    client = client_for(owner)
    response = client.post(f"/api/v1/community/posts/{post.pk}/comments/", {"body": "First stored comment"}, format="json")
    assert response.status_code == 201, response.data
    comment_id = data(response)["id"]
    reply = client.post(f"/api/v1/community/posts/{post.pk}/comments/", {"body": "Stored reply", "parentId": comment_id}, format="json")
    assert reply.status_code == 201, reply.data
    assert CommunityComment.objects.get(pk=data(reply)["id"]).parent_id == CommunityComment.objects.get(pk=comment_id).pk
    wrong_parent = client.post(f"/api/v1/community/posts/{second_post.pk}/comments/", {"body": "Cross post reply", "parentId": comment_id}, format="json")
    assert wrong_parent.status_code == 400
    url = f"/api/v1/community/comments/{comment_id}/"
    outsider = client_for(stranger)
    assert outsider.patch(url, {"body": "Cannot edit"}, format="json").status_code == 403
    assert outsider.delete(url).status_code == 403
    assert client.patch(url, {"body": "Owner edited comment"}, format="json").status_code == 200
    assert CommunityComment.objects.get(pk=comment_id).body == "Owner edited comment"
    assert client.delete(url).status_code == 200
    assert CommunityComment.objects.get(pk=comment_id).status == "DELETED"


def test_community_create_still_requires_cookie_csrf(users):
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(users[0])
    denied = client.post("/api/v1/community/posts/", {"body": "CSRF protected text post"}, format="json")
    assert denied.status_code == 403
    token = client.get("/api/v1/auth/csrf/").json()["csrfToken"]
    allowed = client.post("/api/v1/community/posts/", {"body": "CSRF protected text post"}, format="json", HTTP_X_CSRFTOKEN=token)
    assert allowed.status_code == 201, allowed.data


def test_guide_owner_profile_photos_and_privilege_boundaries(users):
    from apps.partner.models import GuideProfile, GuideImage
    owner, stranger = users
    client = client_for(owner)
    created = client.post('/api/v1/guides/me/', {'fullName': 'Owner Guide', 'bio': 'My original introduction'}, format='json')
    assert created.status_code == 201, created.data
    guide = GuideProfile.objects.get(user=owner)
    assert guide.verification_status == 'UNVERIFIED'
    assert client.patch('/api/v1/guides/me/', {'verificationStatus':'VERIFIED'}, format='json').status_code == 400
    photo = upload()
    original = photo.read(); photo.seek(0)
    response = client.post('/api/v1/guides/me/images/', {'image':photo,'kind':'COVER'}, format='multipart')
    assert response.status_code == 201, response.data
    image = GuideImage.objects.get(guide=guide)
    assert bytes(image.data) == original
    guide.refresh_from_db()
    assert guide.cover_image_url == data(response)['url']
    assert client.get(guide.cover_image_url).content == original
    assert client_for(stranger).delete(f'/api/v1/guides/me/images/{image.pk}/').status_code == 404
    assert client.patch('/api/v1/guides/me/', {'bio':'Updated stored introduction'}, format='json').status_code == 200
    guide.refresh_from_db(); assert guide.bio == 'Updated stored introduction'
    assert client.delete(f'/api/v1/guides/me/images/{image.pk}/').status_code == 200
    guide.refresh_from_db(); assert not guide.cover_image_url
