from rest_framework import serializers as s
from config.schema_helpers import shape, dual, listing, Text, Integer, Boolean

Guest = shape('BookingGuestResponse', fullName=Text(), age=Integer(), guardianName=Text(), guardianConsentConfirmed=Boolean())
History = shape('BookingHistoryResponse', status=Text(), reason=Text(), createdAt=s.DateTimeField())
Payment = shape('BookingPaymentResponse', id=s.UUIDField(), paymentCode=Text(), amountDueVnd=Integer(), amountPaidVnd=Integer(),
    isDeposit=Boolean(), status=Text(), checkoutUrl=Text(), createdAt=s.DateTimeField())
Refund = shape('BookingRefundResponse', id=s.UUIDField(), amountVnd=Integer(), status=Text(), reason=Text(), providerRefundRef=Text(), createdAt=s.DateTimeField())
Booking = shape('BookingResponse', id=s.UUIDField(), bookingCode=Text(), status=Text(), guestCount=Integer(),
    totalAmountVnd=Integer(), discountAmountVnd=Integer(), finalAmountVnd=Integer(), priceSnapshot=s.DictField(), policySnapshot=s.DictField(),
    contactName=Text(), contactEmail=Text(), contactPhone=Text(), holdExpiresAt=s.DateTimeField(allow_null=True), createdAt=s.DateTimeField(),
    guests=Guest(many=True), history=History(many=True), payments=Payment(many=True, required=False), refunds=Refund(many=True, required=False),
    paymentAvailable=Boolean(), paymentSimulation=Boolean())
BookingEnvelope = dual('BookingEnvelope', Booking)
BookingConfirmation = shape('BookingConfirmation', bookingCode=Text(), status=Text(), tourTitle=Text(), startDate=Text(allow_null=True), endDate=Text(allow_null=True), guestCount=Integer(), finalAmountVnd=Integer(), issuedAt=Text(), verificationToken=Text(), qrPayload=Text(required=False), bookingId=s.UUIDField(required=False), contactName=Text(required=False), contactEmail=Text(required=False), contactPhone=Text(required=False))
BookingConfirmationEnvelope = dual('BookingConfirmationEnvelope', BookingConfirmation)
PublicBookingConfirmation = shape('PublicBookingConfirmation', bookingCode=Text(), status=Text(), tourTitle=Text(), startDate=Text(allow_null=True), endDate=Text(allow_null=True), guestCount=Integer(), finalAmountVnd=Integer(), issuedAt=Text(), verificationToken=Text())
PublicBookingConfirmationEnvelope = dual('PublicBookingConfirmationEnvelope', PublicBookingConfirmation)
Hold = type('BookingHoldResponse', (Booking,), {'idempotentReplay': Boolean()})
HoldEnvelope = dual('BookingHoldEnvelope', Hold)
Bookings = listing('MyBookingsResponse', Booking, count=True)
PricingRules = shape('QuotePricingRules', basePriceVnd=Integer(), departureModifierVnd=Integer(), packageDeltaVnd=Integer(),
    childMaxAge=Integer(), childPricePercent=Integer(), taxBasisPoints=Integer(), depositBasisPoints=Integer(), rounding=Text())
PackageConditions = shape('QuotePackageConditions', text=Text(), minPartySize=Integer(), maxPartySize=Integer(), minAge=Integer(), quota=Integer(allow_null=True))
Quote = shape('QuoteResponse', currency=Text(), adultUnitVnd=Integer(), childUnitVnd=Integer(), adultCount=Integer(), childCount=Integer(),
    guestCount=Integer(), subtotalAmountVnd=Integer(), surchargeVnd=Integer(), taxAmountVnd=Integer(), totalAmountVnd=Integer(),
    discountAmountVnd=Integer(), finalAmountVnd=Integer(), depositAmountVnd=Integer(), pricingRules=PricingRules(),
    packageConditions=PackageConditions(allow_null=True), voucher=s.DictField(allow_null=True))
QuoteEnvelope = dual('QuoteEnvelope', Quote)
OrderRow = shape('OperationOrderRow', id=s.UUIDField(), bookingCode=Text(), status=Text(), tourTitle=Text(), guestCount=Integer(), finalAmountVnd=Integer(), createdAt=s.DateTimeField())
OrderPage = listing('OperationOrdersPage', OrderRow, paged=True)
CustomerRow = shape('OperationCustomerRow', id=s.UUIDField(), name=Text(), email=Text(), active=Boolean(), deleted=Boolean(), createdAt=s.DateTimeField())
CustomerPage = listing('OperationCustomersPage', CustomerRow, paged=True)
CustomerDetail = shape('OperationCustomerDetail', customer=CustomerRow(), bookings=OrderPage())
AuditRow = shape('OperationAuditRow', id=Text(), actorId=Text(), action=Text(), targetType=Text(), targetId=Text(), correlationId=Text(), createdAt=s.DateTimeField(), changes=s.DictField())
AuditPage = listing('OperationAuditPage', AuditRow, paged=True)
Bestseller = shape('OperationBestseller', tourId=Text(), title=Text(), orders=Integer(), guests=Integer())
