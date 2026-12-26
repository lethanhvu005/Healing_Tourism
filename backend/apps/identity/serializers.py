from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.identity.models import AuditLog, Profile, User


class ProfileSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name", required=False)
    avatarUrl = serializers.CharField(source="avatar_url", required=False, allow_blank=True)
    birthDate = serializers.DateField(source="birth_date", required=False, allow_null=True)
    marketingConsent = serializers.BooleanField(source="marketing_consent", required=False)
    transactionalConsent = serializers.BooleanField(source="transactional_consent", read_only=True)

    class Meta:
        model = Profile
        fields = [
            "full_name",
            "fullName",
            "phone",
            "avatar_url",
            "avatarUrl",
            "birth_date",
            "birthDate",
            "emergency_contact_name",
            "emergency_contact_phone",
            "marketing_consent",
            "marketingConsent",
            "transactional_consent",
            "transactionalConsent",
            "marketing_consent_updated_at",
        ]


class UserMeSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True, allow_null=True)
    full_name = serializers.SerializerMethodField()
    fullName = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    marketing_consent = serializers.SerializerMethodField()
    marketingConsentAccepted = serializers.SerializerMethodField()
    transactional_consent = serializers.SerializerMethodField()
    avatarUrl = serializers.SerializerMethodField()

    def get_avatarUrl(self, obj) -> str:
        from apps.identity.models import ProfileAvatar
        changed = ProfileAvatar.objects.filter(user=obj).values_list("updated_at", flat=True).first()
        return f"/api/v1/auth/me/avatar/?v={int(changed.timestamp() * 1000000)}" if changed else ""

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "role",
            "mfa_enabled",
            "is_deleted",
            "is_demo_data",
            "full_name",
            "fullName",
            "phone",
            "marketing_consent",
            "marketingConsentAccepted",
            "transactional_consent",
            "profile",
            "email_verified_at",
            "avatarUrl",
            "created_at",
        ]

    def get_full_name(self, obj: User) -> str:
        return obj.profile.full_name if hasattr(obj, "profile") else ""

    def get_fullName(self, obj: User) -> str:
        return self.get_full_name(obj)

    def get_phone(self, obj: User) -> str:
        return obj.profile.phone if hasattr(obj, "profile") else ""

    def get_marketing_consent(self, obj: User) -> bool:
        return obj.profile.marketing_consent if hasattr(obj, "profile") else False

    def get_marketingConsentAccepted(self, obj: User) -> bool:
        return self.get_marketing_consent(obj)

    def get_transactional_consent(self, obj: User) -> bool:
        return obj.profile.transactional_consent if hasattr(obj, "profile") else True


class RegisterRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    full_name = serializers.CharField(max_length=150, required=False)
    fullName = serializers.CharField(max_length=150, required=False)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    marketing_consent = serializers.BooleanField(required=False, default=False)
    marketingConsentAccepted = serializers.BooleanField(required=False, default=False)

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value


class MfaVerifyRequestSerializer(serializers.Serializer):
    code = serializers.CharField(min_length=6, max_length=6, trim_whitespace=True)


class LoginRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ProfilePatchSerializer(serializers.Serializer):
    publishAvatar = serializers.BooleanField(required=False)
    full_name = serializers.CharField(max_length=150, required=False)
    fullName = serializers.CharField(max_length=150, required=False)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    avatar_url = serializers.URLField(max_length=500, required=False, allow_blank=True)
    birth_date = serializers.DateField(required=False, allow_null=True)
    birthDate = serializers.DateField(required=False, allow_null=True)
    emergency_contact_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    emergency_contact_phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    marketing_consent = serializers.BooleanField(required=False)
    marketingConsentAccepted = serializers.BooleanField(required=False)


class DeleteAccountRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=250, required=False, allow_blank=True, default="")
    currentPassword = serializers.CharField(write_only=True)


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "action",
            "target_type",
            "target_id",
            "correlation_id",
            "ip_address",
            "metadata_jsonb",
            "created_at",
        ]
