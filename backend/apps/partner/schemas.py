from rest_framework import serializers as s

from apps.partner.serializers import PartnerSerializer, PartnerSettlementSerializer
from config.schema_helpers import Boolean, Integer, Text, dual, shape

PartnerEnvelope = dual("PartnerEnvelope", PartnerSerializer)

PartnerDashboardSummary = shape(
    "PartnerDashboardSummary",
    verificationStatus=Text(),
    commissionRateBps=Integer(),
    tourCount=Integer(),
    publishedTourCount=Integer(),
    bookingCount=Integer(),
    grossReceivedVnd=Integer(),
    refundedVnd=Integer(),
    commissionAmountVnd=Integer(),
    netPayableVnd=Integer(),
    pendingSettlementCount=Integer(),
)

PartnerDepartureItem = shape(
    "PartnerDepartureItem",
    id=s.UUIDField(),
    tourId=s.UUIDField(),
    tourTitle=Text(),
    startDate=s.DateField(),
    endDate=s.DateField(),
    maxCapacity=Integer(),
    confirmedSeats=Integer(),
    activeHoldSeats=Integer(),
    remainingSeats=Integer(),
    priceModifierVnd=Integer(),
    status=Text(),
)
PartnerDepartureList = shape(
    "PartnerDepartureList",
    data=PartnerDepartureItem(many=True),
    results=PartnerDepartureItem(many=True),
    count=Integer(),
)
PartnerDepartureEnvelope = dual("PartnerDepartureEnvelope", PartnerDepartureItem)

PartnerReviewItem = shape(
    "PartnerReviewItem",
    id=s.UUIDField(),
    tourId=s.UUIDField(),
    tourTitle=Text(),
    authorName=Text(),
    rating=Integer(),
    comment=Text(),
    partnerReply=Text(),
    status=Text(),
    createdAt=s.DateTimeField(),
)
PartnerReviewList = shape(
    "PartnerReviewList",
    data=PartnerReviewItem(many=True),
    results=PartnerReviewItem(many=True),
    count=Integer(),
)
PartnerReviewEnvelope = dual("PartnerReviewEnvelope", PartnerReviewItem)

PartnerSettlementList = shape(
    "PartnerSettlementList",
    data=PartnerSettlementSerializer(many=True),
    results=PartnerSettlementSerializer(many=True),
    count=Integer(),
)
PartnerSettlementEnvelope = dual("PartnerSettlementEnvelope", PartnerSettlementSerializer)

PartnerTourCreateRequest = shape(
    "PartnerTourCreateRequest",
    destinationId=s.UUIDField(),
    title=s.CharField(max_length=220),
    summary=s.CharField(max_length=1000, required=False, allow_blank=True),
    description=s.CharField(required=False, allow_blank=True),
    durationDays=s.IntegerField(min_value=1, max_value=60, required=False, default=2),
    durationNights=s.IntegerField(min_value=0, max_value=60, required=False, default=1),
    basePriceVnd=s.IntegerField(min_value=0),
    fitnessLevel=s.ChoiceField(choices=["EASY", "MODERATE", "CHALLENGING"], required=False, default="EASY"),
    minAge=s.IntegerField(min_value=0, max_value=120, required=False, default=10),
    maxAge=s.IntegerField(min_value=0, max_value=120, required=False, default=70),
    maxGroupSize=s.IntegerField(min_value=1, max_value=100, required=False, default=16),
    departureCity=s.CharField(max_length=100, required=False, allow_blank=True, default=""),
    pickupPoint=s.CharField(max_length=255, required=False, allow_blank=True, default="Trung tâm thành phố"),
    dropoffPoint=s.CharField(max_length=255, required=False, allow_blank=True, default="Trung tâm thành phố"),
)

PartnerDepartureCreateRequest = shape(
    "PartnerDepartureCreateRequest",
    startDate=s.DateField(),
    endDate=s.DateField(),
    maxCapacity=s.IntegerField(min_value=1, max_value=200),
    priceModifierVnd=s.IntegerField(required=False, default=0),
)

PartnerDepartureUpdateRequest = shape(
    "PartnerDepartureUpdateRequest",
    maxCapacity=s.IntegerField(min_value=1, max_value=200, required=False),
    priceModifierVnd=s.IntegerField(required=False),
    status=s.ChoiceField(choices=["DRAFT", "OPEN", "FULL", "CANCELLED"], required=False),
)

PartnerSettlementRequest = shape(
    "PartnerSettlementRequest",
    periodStart=s.DateField(),
    periodEnd=s.DateField(),
)

PartnerReviewReplyRequest = shape(
    "PartnerReviewReplyRequest",
    replyText=s.CharField(max_length=1000),
)

AdminPartnerVerifyRequest = shape(
    "AdminPartnerVerifyRequest",
    verificationStatus=s.ChoiceField(choices=["PENDING", "VERIFIED", "SUSPENDED"]),
    reason=s.CharField(max_length=500, required=False, allow_blank=True, default=""),
)

AdminSettlementActionRequest = shape(
    "AdminSettlementActionRequest",
    action=s.ChoiceField(choices=["APPROVE", "MARK_PAID", "REJECT"]),
    note=s.CharField(max_length=500, required=False, allow_blank=True, default=""),
)
