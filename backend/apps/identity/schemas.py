from rest_framework import serializers as s
from config.schema_helpers import shape, dual, Text, Integer, Boolean
from apps.identity.serializers import UserMeSerializer

UserEnvelope = dual('UserEnvelope', UserMeSerializer)
LoginEnvelope = type('LoginEnvelope', (UserEnvelope,), {'mfa_verified': Boolean(),
    'Meta': type('Meta', (UserEnvelope.Meta,), {'fields': [*UserEnvelope.Meta.fields, 'mfa_verified']})})
Csrf = shape('CsrfResponse', csrfToken=Text(), csrf_token=Text())
Deletion = shape('AccountDeletionResponse', status=Text(), deletedAt=s.DateTimeField())
DeletionEnvelope = dual('AccountDeletionEnvelope', Deletion)
MfaEnrollment = shape('MfaEnrollmentResponse', secret=Text(), otpauthUri=Text(), mfaEnabled=Boolean())
MfaVerified = shape('MfaVerifiedResponse', mfaVerified=Boolean(), mfaEnabled=Boolean())
AvatarInput = shape('AvatarUpload', avatar=s.FileField())
Avatar = shape('AvatarResponse', avatarUrl=Text())
ExportBooking = shape('ExportBooking', booking_code=Text(), status=Text(), total_amount_vnd=Integer(), final_amount_vnd=Integer(), created_at=s.DateTimeField(),
    contact_name=Text(), contact_email=Text(), contact_phone=Text(), price_snapshot_jsonb=s.DictField(), policy_snapshot_jsonb=s.DictField())
ExportReview = shape('ExportReview', id=s.UUIDField(), rating=Integer(), comment=Text(), created_at=s.DateTimeField())
ExportTicket = shape('ExportTicket', id=s.UUIDField(), subject=Text(), status=Text(), created_at=s.DateTimeField())
ExportGuest = shape('ExportGuest', booking__booking_code=Text(), full_name=Text(), age=Integer(), guardian_name=Text(), guardian_consent_confirmed=Boolean(), medical_notes=Text())
ExportRefund = shape('ExportRefund', booking__booking_code=Text(), amount_vnd=Integer(), status=Text(), created_at=s.DateTimeField())
ExportMessage = shape('ExportTicketMessage', ticket_id=s.UUIDField(), body=Text(), from_status=Text(), to_status=Text(), created_at=s.DateTimeField())
ExportImage = shape('ExportReviewImage', reviewId=s.UUIDField(), contentType=Text(), base64=Text())
ExportReport = shape('ExportReviewReport', review_id=s.UUIDField(), reason=Text(), status=Text())
ExportNewsletter = shape('ExportNewsletter', status=Text(), consent_at=s.DateTimeField(), confirmed_at=s.DateTimeField(allow_null=True))
Export = shape('PrivacyExportResponse', user=UserMeSerializer(), bookings=ExportBooking(many=True), reviews=ExportReview(many=True), supportTickets=ExportTicket(many=True),
    exportedAt=s.DateTimeField(), guests=ExportGuest(many=True), refunds=ExportRefund(many=True), avatarJpegBase64=Text(allow_null=True),
    ticketMessages=ExportMessage(many=True), reviewImages=ExportImage(many=True), reviewReports=ExportReport(many=True), newsletter=ExportNewsletter(many=True))
ExportEnvelope = dual('PrivacyExportEnvelope', Export)
