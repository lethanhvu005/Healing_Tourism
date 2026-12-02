import hashlib
from django import forms
from django.contrib import admin
from django.utils.html import format_html_join
from apps.identity.admin_access import CatalogAdminAccess
from apps.identity.permissions import record_security_audit
from apps.content.models import ContentAsset, ContentCategory, ContentEntry, ContentRevision, Review, ReviewReport
from apps.content.services import image_bytes
from config.exceptions import DomainError


class AssetForm(forms.ModelForm):
    upload = forms.FileField(required=False, label='Ảnh gốc (JPEG/PNG/WebP, tối đa 5 MB)')
    class Meta:
        model = ContentAsset
        fields = ['label', 'upload']
    def clean(self):
        data = super().clean()
        upload = data.get('upload')
        if not upload and self.instance._state.adding:
            self.add_error('upload', 'Chọn ảnh để lưu DB.')
        if upload:
            try:
                self.image_data, self.image_type = image_bytes(upload)
            except DomainError as exc:
                self.add_error('upload', str(exc.detail))
        return data


@admin.register(ContentAsset)
class AssetAdmin(CatalogAdminAccess, admin.ModelAdmin):
    form = AssetForm
    list_display = ['label', 'content_type', 'created_at']
    def save_model(self, request, obj, form, change):
        if hasattr(form, 'image_data'):
            obj.data, obj.content_type = form.image_data, form.image_type
            obj.sha256 = hashlib.sha256(form.image_data).hexdigest()
        super().save_model(request, obj, form, change)


@admin.register(ContentCategory)
class CategoryAdmin(CatalogAdminAccess, admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}


@admin.register(ContentEntry)
class EntryAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ['slug', 'title', 'kind', 'status', 'updated_at']
    list_filter = ['kind', 'status', 'category']
    search_fields = ['title', 'slug']
    prepopulated_fields = {'slug': ('title',)}
    def save_model(self, request, obj, form, change):
        previous = ContentEntry.objects.filter(pk=obj.pk).values('status').first()
        obj.full_clean()
        super().save_model(request, obj, form, change)
        ContentRevision.objects.create(entry=obj, actor=request.user, snapshot={
            key: str(getattr(obj, key)) if key.endswith('_id') else getattr(obj, key)
            for key in ['kind', 'slug', 'title', 'summary', 'blocks', 'category_id', 'image_id', 'status', 'seo_title', 'seo_description', 'sort_order']})
        record_security_audit(request, 'CMS_SAVED', 'ContentEntry', str(obj.pk), {'from': previous['status'] if previous else '', 'to': obj.status})


@admin.register(ContentRevision)
class RevisionAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ['entry', 'actor', 'created_at']
    readonly_fields = ['entry', 'actor', 'snapshot', 'created_at']
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Review)
class ReviewAdmin(CatalogAdminAccess, admin.ModelAdmin):
    search_fields = ['booking__booking_code', 'comment', 'tour__title']
    list_display = ['tour', 'rating', 'status', 'created_at']
    list_filter = ['status']
    readonly_fields = ['tour', 'user', 'booking', 'rating', 'comment', 'photos', 'provider_reply', 'replied_by', 'created_at']
    def photos(self, obj):
        return format_html_join(' ', '<a href="/api/v1/content/review-images/{}/" target="_blank" rel="noopener">Xem ảnh {}</a>', ((image.pk, i+1) for i, image in enumerate(obj.images.only('id', 'review_id'))))
    def has_add_permission(self, request):
        return False
    def save_model(self, request, obj, form, change):
        obj.save(update_fields=['status'])
        obj.tour.recalculate_rating()
        record_security_audit(request, 'REVIEW_MODERATED', 'Review', str(obj.pk), {'status': obj.status})


@admin.register(ReviewReport)
class ReviewReportAdmin(CatalogAdminAccess, admin.ModelAdmin):
    list_display = ['review', 'status', 'created_at']
    readonly_fields = ['review', 'reporter', 'reason', 'created_at']
    def has_add_permission(self, request):
        return False
