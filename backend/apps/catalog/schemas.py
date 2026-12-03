from rest_framework import serializers as s
from config.schema_helpers import shape, dual, listing, Text, Integer
from apps.catalog.serializers import TourListSerializer, TourDetailSerializer, DestinationSerializer, ActivitySerializer

TourEnvelope = dual('TourDetailEnvelope', TourDetailSerializer)
TourListEnvelope = dual('TourListItemEnvelope', TourListSerializer)
Related = listing('RelatedToursResponse', TourListSerializer)
AdminTours = listing('AdminToursResponse', TourListSerializer, count=True)
Destination = type('DestinationDetailResponse', (DestinationSerializer,), {'tours': TourListSerializer(many=True),
    'Meta': type('Meta', (DestinationSerializer.Meta,), {'fields': [*DestinationSerializer.Meta.fields, 'tours']})})
DestinationEnvelope = dual('DestinationEnvelope', Destination)
Activity = type('ActivityDetailResponse', (ActivitySerializer,), {'tours': TourListSerializer(many=True),
    'Meta': type('Meta', (ActivitySerializer.Meta,), {'fields': [*ActivitySerializer.Meta.fields, 'tours']})})
ActivityEnvelope = dual('ActivityEnvelope', Activity)
Poi = shape('DestinationPoi', id=s.UUIDField(), name=Text(), slug=Text(), province=Text(), latitude=s.FloatField(), longitude=s.FloatField(),
    isVerifiedSafe=s.BooleanField(), isSafetyVerifiedPoi=s.BooleanField())
Pois = listing('DestinationPoisResponse', Poi)
HomeReview = shape('HomeReview', id=s.UUIDField(), rating=Integer(), comment=Text(), tourTitle=Text(), tourSlug=Text(), destinationName=Text())
HomeData = shape('HomeOverviewData', tourCount=Integer(), destinationCount=Integer(), activityCount=Integer(), reviewCount=Integer(), ratingAvg=s.FloatField(allow_null=True), reviews=HomeReview(many=True))
Home = shape('HomeOverviewResponse', data=HomeData())
