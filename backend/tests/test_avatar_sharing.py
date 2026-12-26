from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.identity.models import User


@pytest.mark.django_db
def test_avatar_requires_opt_in_and_revokes_old_links():
    owner = APIClient()
    guest = APIClient()
    user = User.objects.create_user(email="avatar-owner@example.test")
    owner.force_authenticate(user=user)
    me = "/api/v1/auth/me/"

    def upload():
        buf = BytesIO()
        Image.new("RGB", (16, 16)).save(buf, format="PNG")
        file = SimpleUploadedFile("avatar.png", buf.getvalue(), content_type="image/png")
        assert owner.post(me + "avatar/", {"avatar": file}, format="multipart").status_code == 200

    def share(enabled):
        result = owner.patch(me, {"publishAvatar": enabled}, format="json")
        assert result.status_code == 200
        return result.json()["data"]["profile"]["avatarUrl"]

    upload()
    assert guest.get(me + "avatar/").status_code in (401, 403)
    first = share(True)
    assert guest.get(first).status_code == 200
    upload()
    second = owner.get(me).json()["data"]["profile"]["avatarUrl"]
    assert guest.get(first).status_code == 404
    assert guest.get(second).status_code == 200
    assert share(False) == ""
    assert guest.get(second).status_code == 404
