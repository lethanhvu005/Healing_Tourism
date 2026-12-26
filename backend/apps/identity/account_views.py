from apps.identity import schemas as api_schemas
from config.schema_helpers import StatusResponse, DetailResponse
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from django.contrib.auth import logout
from django.http import HttpResponse
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.identity.account_actions import request_action, consume_action, change_password
from apps.identity.models import Profile, ProfileAvatar, User
from uuid import uuid4
from apps.identity.permissions import IsAuthenticatedUser
from config.exceptions import DomainError


class EmailRequest(serializers.Serializer):
    email = serializers.EmailField()


class TokenRequest(serializers.Serializer):
    token = serializers.CharField(max_length=1000, write_only=True)
    password = serializers.CharField(min_length=8, max_length=128, required=False, write_only=True)


class PasswordRequest(serializers.Serializer):
    currentPassword = serializers.CharField(max_length=128, write_only=True)
    newPassword = serializers.CharField(min_length=8, max_length=128, write_only=True)


@method_decorator(csrf_protect, name='dispatch')
class AccountActionRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth_recovery'
    purpose = 'RESET'

    @extend_schema(request=EmailRequest, responses={202: DetailResponse})
    def post(self, request):
        data = EmailRequest(data=request.data)
        data.is_valid(raise_exception=True)
        request_action(data.validated_data['email'], self.purpose)
        return Response({'detail': 'Nếu tài khoản phù hợp, hệ thống sẽ gửi hướng dẫn qua email.'}, status=202)


@method_decorator(csrf_protect, name='dispatch')
class AccountActionConsumeView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth_recovery'
    purpose = 'RESET'

    @extend_schema(request=TokenRequest, responses=StatusResponse)
    def post(self, request):
        data = TokenRequest(data=request.data)
        data.is_valid(raise_exception=True)
        if self.purpose == 'RESET' and not data.validated_data.get('password'):
            raise DomainError(detail='Vui lòng nhập mật khẩu mới.', code='PASSWORD_REQUIRED', status_code=400)
        consume_action(data.validated_data['token'], self.purpose, data.validated_data.get('password'))
        if self.purpose == 'RESET':
            logout(request)
        return Response({'status': 'COMPLETED'})


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth_recovery'

    @extend_schema(request=PasswordRequest, responses=StatusResponse)
    def post(self, request):
        data = PasswordRequest(data=request.data)
        data.is_valid(raise_exception=True)
        change_password(request.user, data.validated_data['currentPassword'], data.validated_data['newPassword'])
        logout(request)
        return Response({'status': 'PASSWORD_CHANGED_RELOGIN_REQUIRED'})


class AvatarView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @extend_schema(responses={(200, 'image/jpeg'): bytes, 404: None})
    def get(self, request):
        avatar = ProfileAvatar.objects.filter(user=request.user).first()
        if not avatar:
            return Response(status=404)
        response = HttpResponse(bytes(avatar.data), content_type='image/jpeg')
        response['Cache-Control'] = 'private, no-store'
        return response

    @extend_schema(request={'multipart/form-data': api_schemas.AvatarInput}, responses=api_schemas.Avatar)
    @transaction.atomic
    def post(self, request):
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if not user.is_active or user.is_deleted:
            raise DomainError(detail='Tài khoản không còn hoạt động.', code='ACCOUNT_INACTIVE', status_code=403)
        upload = request.FILES.get('avatar')
        if not upload or upload.size > 2 * 1024 * 1024:
            raise DomainError(detail='Chọn ảnh JPEG/PNG tối đa 2 MB.', code='INVALID_AVATAR', status_code=400)
        try:
            with Image.open(upload) as img:
                if img.format not in ('JPEG', 'PNG') or img.width * img.height > 16_000_000:
                    raise ValueError('Invalid image')
                img.load()
                img.thumbnail((512, 512))
                buffer = BytesIO()
                img.convert('RGB').save(buffer, format='JPEG', quality=85)
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
            raise DomainError(detail='Ảnh không hợp lệ.', code='INVALID_AVATAR', status_code=400)
        ProfileAvatar.objects.update_or_create(user=request.user, defaults={'data': buffer.getvalue()})
        prefix = f"/api/v1/auth/avatars/{user.pk}/"
        Profile.objects.filter(user=user, avatar_url__startswith=prefix).update(avatar_url=f"{prefix}{uuid4()}/")
        return Response({'avatarUrl': '/api/v1/auth/me/avatar/'})


class SharedAvatarView(APIView):
    """Serve only the version explicitly shared by an active account."""
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses={(200, 'image/jpeg'): bytes, 404: None})
    def get(self, request, user_id, version):
        avatar = ProfileAvatar.objects.filter(
            user_id=user_id, user__is_active=True, user__is_deleted=False,
            user__profile__avatar_url=f"/api/v1/auth/avatars/{user_id}/{version}/",
        ).first()
        if not avatar:
            return Response(status=404)
        response = HttpResponse(bytes(avatar.data), content_type="image/jpeg")
        response["Cache-Control"] = "private, no-store"
        return response
