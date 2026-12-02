from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError, PermissionDenied
from apps.catalog.models import Activity, Destination, SafetyRequirement, Tour, TourImage, TourImageContent, TourItinerary, TourPackage
from apps.catalog.safety import verify_destination, verify_safety, destination_verified
from apps.identity.models import UserRole
from apps.identity.admin_access import CatalogAdminAccess
from apps.identity.permissions import record_security_audit
import hashlib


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
class DestinationAdmin(CatalogAdminAccess, admin.ModelAdmin):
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
class ActivityAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ("name", "slug", "is_demo_data")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

class TourImageForm(forms.ModelForm):
    upload = forms.ImageField(required=False, label='Ảnh gốc lưu DB (JPEG/PNG/WebP, tối đa 5 MB)')
    image_url = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = TourImage
        fields = '__all__'

    def clean(self):
        data = super().clean()
        upload = data.get('upload')
        if upload:
            if upload.size > 5 * 1024 * 1024 or upload.image.format not in ('JPEG', 'PNG', 'WEBP') or upload.image.width * upload.image.height > 16000000:
                self.add_error('upload', 'Ảnh phải là JPEG/PNG/WebP, tối đa 5 MB và 16 triệu pixel.')
            data['image_url'] = f'/api/v1/catalog/images/{self.instance.pk}/'
            data['width'], data['height'] = upload.image.size
        elif not data.get('image_url'):
            self.add_error('upload', 'Chọn ảnh để lưu vào cơ sở dữ liệu.')
        return data


class TourImageInline(CatalogAdminAccess, admin.TabularInline):
    model = TourImage
    form = TourImageForm
    extra = 0

class TourItineraryInline(CatalogAdminAccess, admin.TabularInline):
    model = TourItinerary
    extra = 0

class TourPackageInline(CatalogAdminAccess, admin.TabularInline):
    model = TourPackage
    extra = 0

@admin.register(Tour)
class TourAdmin(CatalogAdminAccess, admin.ModelAdmin):
    readonly_fields = ('rating_avg', 'review_count')
    list_display = ("title", "destination", "partner", "status", "base_price_vnd", "is_demo_data")
    list_filter = ("status", "fitness_level", "is_demo_data")
    search_fields = ("title", "slug", "code", "destination__name")
    prepopulated_fields = {"slug": ("title",)}
    inlines = (TourImageInline, TourItineraryInline, TourPackageInline)

    def save_model(self, request, obj, form, change):
        previous = Tour.objects.filter(pk=obj.pk).values('base_price_vnd', 'status').first() or {}
        if obj.status == "PUBLISHED":
            require_admin_reviewer(request)
        obj.save(actor=request.user)
        record_security_audit(request, 'ADMIN_TOUR_UPDATED', 'Tour', str(obj.pk), {
            'old_price_vnd': previous.get('base_price_vnd'), 'new_price_vnd': obj.base_price_vnd,
            'from': previous.get('status'), 'to': obj.status})

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        if formset.model in (TourItinerary, TourPackage) and any(f.has_changed() for f in formset.forms) and form.instance.status == 'PUBLISHED':
            tour = form.instance
            tour.status = 'PENDING_REVIEW'
            tour.save(actor=request.user)
            SafetyRequirement.objects.filter(tour=tour).update(verified_snapshot='', verified_at=None, verified_by=None)
            record_security_audit(request, 'CATALOG_REVIEW_REQUIRED', 'Tour', str(tour.pk), {'from': 'PUBLISHED', 'to': 'PENDING_REVIEW'})
        if formset.model == TourImage:
            for image_form in formset.forms:
                upload = image_form.cleaned_data.get('upload')
                if upload and not image_form.cleaned_data.get('DELETE'):
                    upload.seek(0)
                    data = upload.read()
                    mime = {'JPEG': 'image/jpeg', 'PNG': 'image/png', 'WEBP': 'image/webp'}[upload.image.format]
                    TourImageContent.objects.update_or_create(image=image_form.instance, defaults={'data': data, 'content_type': mime, 'sha256': hashlib.sha256(data).hexdigest()})
                    record_security_audit(request, 'TOUR_IMAGE_STORED', 'TourImage', str(image_form.instance.pk), {'bytes': len(data)})

@admin.register(SafetyRequirement)
class SafetyRequirementAdmin(CatalogAdminAccess, admin.ModelAdmin):
    form = SafetyForm
    readonly_fields = ("verified_by", "verified_at", "verified_snapshot")
    list_display = ("tour", "verified_organizer", "weather_alert_active", "verified_at")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.verified_organizer and not obj.weather_alert_active:
            require_admin_reviewer(request)
            verify_safety(obj.tour, actor=request.user, evidence=obj.verification_evidence)
