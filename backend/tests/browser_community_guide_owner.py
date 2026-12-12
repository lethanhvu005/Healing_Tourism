"""Synthetic browser fixtures restricted to a local isolated test database."""
import json
import hashlib
import os
import sys
import time
import uuid

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.test"
import django
django.setup()

from django.conf import settings
from apps.content.models import CommunityComment, CommunityPost
from apps.identity.mfa import _hotp, generate_totp_secret
from apps.identity.models import Profile, User
from apps.partner.models import GuideProfile

database = settings.DATABASES["default"]
assert database["HOST"] in ("127.0.0.1", "localhost"), "Only local PostgreSQL fixtures are allowed"
assert "e2e" in database["NAME"] or "test" in database["NAME"], "Refusing application database"
sys.stdout.reconfigure(encoding="utf-8")

if sys.argv[1] == "setup":
    token = uuid.uuid4().hex[:12]
    users = {}
    for role in ("CUSTOMER", "ADMIN"):
        email = f"owner-e2e-{role.lower()}-{token}@example.test"
        user = User.objects.create_user(email=email, password="SyntheticOwner!2098", role=role, is_demo_data=True,
            mfa_enabled=role == "ADMIN", mfa_secret=generate_totp_secret() if role == "ADMIN" else "")
        Profile.objects.create(user=user, full_name=f"Synthetic {role.title()} {token}")
        users[role.lower()] = {"id": str(user.pk), "email": email}
    guide_owner = User.objects.get(pk=users["customer"]["id"])
    guide = GuideProfile.objects.create(user=guide_owner, full_name=f"Synthetic guide owner {token}",
        short_bio="Synthetic original guide introduction", experience_years=4,
        languages=["Tiếng Việt"], is_demo_data=True, private_phone="PRIVATE-SYNTHETIC-CONTACT")
    post = CommunityPost.objects.create(author=guide_owner, title=f"Synthetic comment journey {token}",
        body="Synthetic public content for comment and reply testing.", status="PUBLISHED", is_demo_data=True)
    print(json.dumps({**users, "guide": {"id": str(guide.pk), "slug": guide.slug, "fullName": guide.full_name},
        "post": {"id": str(post.pk), "title": post.title}}))
elif sys.argv[1] == "otp":
    email = sys.argv[2]
    assert email.startswith("owner-e2e-admin-") and email.endswith("@example.test")
    user = User.objects.get(email=email, role="ADMIN", is_demo_data=True)
    print(json.dumps({"code": _hotp(user.mfa_secret, int(time.time() // 30))}))
elif sys.argv[1] == "post":
    post = CommunityPost.objects.get(pk=sys.argv[2], author__email__startswith="owner-e2e-")
    print(json.dumps({"id": str(post.pk), "status": post.status, "body": post.body, "title": post.title, "imageCount": post.images.count()}))
elif sys.argv[1] == "comment":
    comment = CommunityComment.objects.get(pk=sys.argv[2], author__email__startswith="owner-e2e-")
    print(json.dumps({"id": str(comment.pk), "body": comment.body, "status": comment.status,
        "parentId": str(comment.parent_id) if comment.parent_id else None,
        "imageCount": comment.images.count()}))
elif sys.argv[1] == "guide":
    guide = GuideProfile.objects.get(pk=sys.argv[2], user__email__startswith="owner-e2e-")
    print(json.dumps({"id": str(guide.pk), "fullName": guide.full_name, "bio": guide.bio, "shortBio": guide.short_bio,
        "avatarUrl": guide.avatar_url, "coverImageUrl": guide.cover_image_url, "galleryUrls": guide.gallery_urls,
        "verificationStatus": guide.verification_status,
        "images": [{"kind": image.kind, "sha256": hashlib.sha256(bytes(image.data)).hexdigest()}
                   for image in guide.stored_images.all()]}))
else:
    raise ValueError("Unknown guarded fixture action")
