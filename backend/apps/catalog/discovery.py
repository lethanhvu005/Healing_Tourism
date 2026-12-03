from django.conf import settings
from django.db.models import Count, F, OuterRef, Q, Subquery, Prefetch, IntegerField
from django.db.models.functions import Coalesce
from rest_framework import serializers
from apps.catalog.models import Tour, Destination
from apps.inventory.services import bookable_departures


def public_tours():
    qs = Tour.objects.filter(status='PUBLISHED', partner__verification_status='VERIFIED', partner__user__is_active=True, partner__user__is_deleted=False)
    return qs if settings.ALLOW_DEMO_DATA else qs.filter(is_demo_data=False)


def destinations_with_counts(queryset=None):
    departures = bookable_departures().filter(max_capacity__gt=F('confirmed_seats') + F('active_hold_seats'))
    counts = public_tours().filter(destination_id=OuterRef('pk'), pk__in=departures.values('tour_id')).order_by().values(
        'destination_id').annotate(n=Count('pk')).values('n')
    return (queryset if queryset is not None else Destination.objects.all()).annotate(
        open_tour_count=Coalesce(Subquery(counts, output_field=IntegerField()), 0))


class DiscoveryFilters(serializers.Serializer):
    q = serializers.CharField(max_length=200, required=False, allow_blank=True)
    destination = serializers.CharField(max_length=200, required=False, allow_blank=True)
    province = serializers.CharField(max_length=100, required=False, allow_blank=True)
    departureCity = serializers.CharField(max_length=100, required=False, allow_blank=True)
    activity = serializers.CharField(max_length=200, required=False, allow_blank=True)
    minPriceVnd = serializers.IntegerField(min_value=0, max_value=10**12, required=False)
    maxPriceVnd = serializers.IntegerField(min_value=0, max_value=10**12, required=False)
    durationDays = serializers.IntegerField(min_value=1, max_value=365, required=False)
    date = serializers.DateField(required=False)
    age = serializers.IntegerField(min_value=0, max_value=120, required=False)
    rating = serializers.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=5, required=False)
    fitnessLevel = serializers.ChoiceField(choices=['EASY', 'MODERATE', 'CHALLENGING'], required=False)
    availableOnly = serializers.BooleanField(required=False)
    minSeats = serializers.IntegerField(min_value=1, max_value=1000, required=False)
    featured = serializers.BooleanField(required=False)
    sort = serializers.ChoiceField(choices=['popular', 'price_asc', 'price_desc', 'rating_desc', 'newest', 'departure_asc'], default='popular')

    def validate(self, data):
        if data.get('minPriceVnd', 0) > data.get('maxPriceVnd', 10**12):
            raise serializers.ValidationError('Khoảng giá không hợp lệ.')
        return data


def search_tours(params):
    # Keep existing URL aliases while validating all effective filter values.
    data = params.copy()
    aliases = {'search': 'q', 'min_price_vnd': 'minPriceVnd', 'minPrice': 'minPriceVnd', 'max_price_vnd': 'maxPriceVnd',
        'maxPrice': 'maxPriceVnd', 'duration_days': 'durationDays', 'duration': 'durationDays', 'fitness_level': 'fitnessLevel', 'fitness': 'fitnessLevel', 'min_seats': 'minSeats'}
    for source, target in aliases.items():
        if source in data and target not in data:
            data[target] = data[source]
    form = DiscoveryFilters(data=data)
    form.is_valid(raise_exception=True)
    p = form.validated_data
    qs = public_tours().select_related('partner__user', 'safety_requirement').prefetch_related(
        'images', 'activities', Prefetch('destination', queryset=destinations_with_counts()),
        Prefetch('departures', queryset=bookable_departures().order_by('start_date', 'pk'), to_attr='_open_departures'))
    if p.get('q'):
        q = p['q']
        qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(destination__name__icontains=q) | Q(destination__province__icontains=q) | Q(code__icontains=q))
    for key, field in [('destination', 'destination__slug'), ('province', 'destination__province__icontains'), ('departureCity', 'departure_city__icontains'), ('activity', 'activities__slug'), ('fitnessLevel', 'fitness_level'), ('durationDays', 'duration_days')]:
        if p.get(key): qs = qs.filter(**{field: p[key]})
    for key, field in [('minPriceVnd', 'base_price_vnd__gte'), ('maxPriceVnd', 'base_price_vnd__lte'), ('rating', 'rating_avg__gte')]:
        if key in p: qs = qs.filter(**{field: p[key]})
    if 'age' in p:
        qs = qs.filter(min_age__lte=p['age'], max_age__gte=p['age'])
    if p.get('featured'):
        qs = qs.filter(is_featured=True)
    departures = bookable_departures().filter(tour_id=OuterRef('pk'))
    qs = qs.annotate(next_date=Subquery(departures.order_by('start_date', 'pk').values('start_date')[:1]))
    if p.get('date') or p.get('availableOnly') or p.get('minSeats'):
        valid = bookable_departures().filter(max_capacity__gte=F('confirmed_seats')+F('active_hold_seats')+p.get('minSeats', 1))
        if p.get('date'): valid = valid.filter(start_date=p['date'])
        qs = qs.filter(pk__in=valid.values('tour_id'))
    qs = qs.annotate(popularity=Count('departures__bookings', filter=Q(departures__bookings__status__in=['CONFIRMED', 'IN_PROGRESS', 'COMPLETED']), distinct=True))
    sorts = {'popular': ['-popularity', '-review_count', '-rating_avg', 'id'], 'price_asc': ['base_price_vnd', 'id'],
        'price_desc': ['-base_price_vnd', 'id'], 'rating_desc': ['-rating_avg', '-review_count', 'id'],
        'newest': ['-created_at', 'id'], 'departure_asc': [F('next_date').asc(nulls_last=True), 'id']}
    return qs.order_by(*sorts[p['sort']]).distinct()
