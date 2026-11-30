from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError, PermissionDenied
from apps.catalog.models import Activity, Destination, SafetyRequirement, Tour, TourImage, TourItinerary, TourPackage
from apps.catalog.safety import verify_destination, verify_safety, destination_verified
from apps.identity.models import UserRole


def require_admin_reviewer(request):
    if request.user.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
        raise PermissionDenied("Chỉ quản trị viên được xác minh và xuất bản tour.")


class DestinationForm(forms.ModelForm):
    class Meta:
        model = Destination
        fields = "__all__"

    def clean(self):
        data = super().clean()
        if data.get("is_verified_safe") and (not data.get("verification_evidence") or data.get("latitude") is None or data.get("longitude") is None):
            raise ValidationError("Xác minh cần bằng chứng và tọa độ thực tế.")
        lat, lng = data.get("latitude"), data.get("longitude")
        if lat is not None and not -90 <= lat <= 90 or lng is not None and not -180 <= lng <= 180:
            raise ValidationError("Tọa độ không hợp lệ.")
        return data


class SafetyForm(forms.ModelForm):
    class Meta:
        model = SafetyRequirement
        fields = "__all__"

    def clean(self):
        data = super().clean()
        if data.get("verified_organizer") and not data.get("weather_alert_active"):
            for field in ("verification_evidence", "supervisor_ratio", "emergency_contact"):
                if not data.get(field):
                    self.add_error(field, "Thông tin này cần có trước khi xác minh.")
            tour = data.get("tour")
            if tour and (not destination_verified(tour.destination) or tour.partner.verification_status != "VERIFIED"):
                raise ValidationError("Điểm đến và đối tác phải được xác minh trước.")
            if tour and data.get("insurance_included") and not tour.insurance_info.strip():
                raise ValidationError("Cập nhật hồ sơ bảo hiểm của tour trước khi xác nhận.")
        return data

@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    form = DestinationForm
    readonly_fields = ("verified_by", "verified_at", "verified_snapshot")
    list_display = ("name", "province", "is_featured", "is_verified_safe", "is_demo_data")
    list_filter = ("region", "is_featured", "is_verified_safe", "is_demo_data")
    search_fields = ("name", "province", "slug")
    prepopulated_fields = {"slug": ("name",)}

    def save_model(self, request, obj, form, change):
        if obj.is_verified_safe:
            require_admin_reviewer(request)
            verify_destination(obj, actor=request.user, evidence=obj.verification_evidence)
        else:
            super().save_model(request, obj, form, change)

@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_demo_data")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

class TourImageInline(admin.TabularInline):
    model = TourImage
    extra = 0

class TourItineraryInline(admin.TabularInline):
    model = TourItinerary
    extra = 0

class TourPackageInline(admin.TabularInline):
    model = TourPackage
    extra = 0

@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    list_display = ("title", "destination", "partner", "status", "base_price_vnd", "is_demo_data")
    list_filter = ("status", "fitness_level", "is_demo_data")
    search_fields = ("title", "slug", "code", "destination__name")
    prepopulated_fields = {"slug": ("title",)}
    inlines = (TourImageInline, TourItineraryInline, TourPackageInline)

    def save_model(self, request, obj, form, change):
        if obj.status == "PUBLISHED":
            require_admin_reviewer(request)
        obj.save(actor=request.user)

@admin.register(SafetyRequirement)
class SafetyRequirementAdmin(admin.ModelAdmin):
    form = SafetyForm
    readonly_fields = ("verified_by", "verified_at", "verified_snapshot")
    list_display = ("tour", "verified_organizer", "weather_alert_active", "verified_at")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.verified_organizer and not obj.weather_alert_active:
            require_admin_reviewer(request)
            verify_safety(obj.tour, actor=request.user, evidence=obj.verification_evidence)
