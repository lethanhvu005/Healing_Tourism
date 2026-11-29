from django.contrib import admin
from apps.catalog.models import Activity, Destination, SafetyRequirement, Tour, TourImage, TourItinerary, TourPackage

@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ("name", "province", "is_featured", "is_verified_safe", "is_demo_data")
    list_filter = ("region", "is_featured", "is_verified_safe", "is_demo_data")
    search_fields = ("name", "province", "slug")
    prepopulated_fields = {"slug": ("name",)}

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

admin.site.register(SafetyRequirement)
