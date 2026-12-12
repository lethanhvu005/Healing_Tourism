from rest_framework import serializers as s
from config.schema_helpers import shape, dual, Text, Integer, Boolean

Payment = shape('PaymentResponse', id=s.UUIDField(), bookingId=s.UUIDField(), provider=Text(), paymentCode=Text(), amountDueVnd=Integer(),
    amountPaidVnd=Integer(), currency=Text(), isDeposit=Boolean(), status=Text(), checkoutUrl=Text(), createdAt=s.DateTimeField())
PaymentEnvelope = dual('PaymentEnvelope', Payment)
Webhook = shape('WebhookResult', duplicate=Boolean(), outcome=Text(), bookingStatus=Text(), paymentStatus=Text())
WebhookEnvelope = dual('WebhookEnvelope', Webhook)
WebhookInput = shape('InternalWebhookInput', event_id=s.CharField(max_length=128), payment_code=s.CharField(max_length=64), booking_code=Text(),
    merchant_id=Text(), currency=Text(), amount_vnd=Integer(min_value=0), event_type=Text(), provider_txn_ref=Text())
Cancellation = shape('CancellationResponse', status=Text(), refundPercent=Integer(allow_null=True), expectedRefundVnd=Integer(), refundReviewRequired=Boolean())
CancellationEnvelope = dual('CancellationEnvelope', Cancellation)
Refund = shape('RefundResponse', id=s.UUIDField(), bookingId=s.UUIDField(), amountVnd=Integer(), status=Text(), providerRefundRef=Text(), reason=Text())
RefundEnvelope = dual('RefundEnvelope', Refund)
WeatherCancel = shape('WeatherCancellationResponse', departureId=s.UUIDField(), status=Text(), cancelledBookingsCount=Integer(), refundsCreatedCount=Integer())
WeatherEnvelope = dual('WeatherCancellationEnvelope', WeatherCancel)
IPN = shape('VNPayIPNResponse', RspCode=Text(), Message=Text())
ReconcileResult = shape('ReconcileResultResponse', bookingStatus=Text(), resolution=Text(), refundId=s.UUIDField(allow_null=True))
ReconcileEnvelope = dual('ReconcileEnvelope', ReconcileResult)
ReconcilePayment = shape('ReconcilePaymentResponse', paymentId=s.UUIDField(), status=Text(), outcome=Text(), bookingStatus=Text(required=False))
ReconcilePaymentEnvelope = dual('ReconcilePaymentEnvelope', ReconcilePayment)
RescheduleResult = shape('RescheduleResultResponse', bookingId=s.UUIDField(), oldDepartureId=s.UUIDField(), newDepartureId=s.UUIDField(), newStartDate=s.DateField(), priceDeltaVnd=Integer(), status=Text())
RescheduleEnvelope = dual('RescheduleEnvelope', RescheduleResult)
