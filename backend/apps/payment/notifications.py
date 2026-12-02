from datetime import timedelta
from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone
from apps.identity.account_actions import action_token
from apps.identity.models import AccountAction
from apps.payment.models import NotificationOutbox


def deliver_notifications(batch_size=50):
    sent = 0
    for _ in range(batch_size):
        with transaction.atomic():
            row = NotificationOutbox.objects.select_for_update(skip_locked=True).filter(
                status__in=['PENDING', 'RETRY'], next_attempt_at__lte=timezone.now(), attempts__lt=5).order_by('created_at').first()
            if not row:
                break
            body = f"Healing Tourism\n{row.event_type}\nMã đơn: {row.payload_jsonb.get('bookingCode', '')}"
            if row.event_type.startswith('SUPPORT_'):
                from apps.support.models import TicketMessage
                message = TicketMessage.objects.select_related('ticket').filter(pk=row.payload_jsonb.get('messageId'), ticket_id=row.payload_jsonb.get('ticketId')).first()
                if not message:
                    row.status = 'CANCELLED'
                    row.save(update_fields=['status', 'updated_at'])
                    continue
                body = f"Healing Tourism\nYêu cầu hỗ trợ: {message.ticket_id}\n{message.ticket.subject}\n\n{message.body}\n\n"
                body += f"Xem trong tài khoản: {settings.PUBLIC_APP_URL}/support/{message.ticket_id}" if message.ticket.user_id else f"Gửi yêu cầu bổ sung tại {settings.PUBLIC_APP_URL}/contact và ghi mã yêu cầu trên."
            if row.event_type in ('NEWSLETTER_CONFIRM', 'NEWSLETTER_ACTIVE'):
                from apps.content.models import NewsletterSubscription
                from apps.content.services import newsletter_token
                subscription = NewsletterSubscription.objects.filter(pk=row.payload_jsonb.get('subscriptionId')).first()
                expected = 'PENDING' if row.event_type == 'NEWSLETTER_CONFIRM' else 'ACTIVE'
                if not subscription or subscription.status != expected or row.payload_jsonb.get('version') != str(subscription.token_version):
                    row.status = 'CANCELLED'
                    row.save(update_fields=['status', 'updated_at'])
                    continue
                action = 'CONFIRM' if expected == 'PENDING' else 'UNSUBSCRIBE'
                body = f"Healing Tourism\n{'Xác nhận nhận bản tin' if action == 'CONFIRM' else 'Đã xác nhận. Hủy đăng ký bất cứ lúc nào'}:\n{settings.PUBLIC_APP_URL}/newsletter#action={action}&token={newsletter_token(subscription, action)}"
            if row.event_type == 'ACCOUNT_ACTION':
                action = AccountAction.objects.select_related('user').filter(pk=row.payload_jsonb.get('actionId')).first()
                if not action or action.used_at or action.expires_at <= timezone.now() or not action.user.is_active:
                    row.status = 'CANCELLED'
                    row.save(update_fields=['status', 'updated_at'])
                    continue
                route = 'reset-password' if action.purpose == 'RESET' else 'verify-email'
                body = f"Healing Tourism\nLiên kết chỉ dùng một lần:\n{settings.PUBLIC_APP_URL}/{route}#token={action_token(action)}\nNếu bạn không yêu cầu, hãy bỏ qua email này."
            row.attempts += 1
            try:
                delivered = EmailMessage('Healing Tourism — thông báo', body, settings.DEFAULT_FROM_EMAIL,
                    [row.recipient_email], headers={'Message-ID': f'<ht-{row.pk}@notifications.healingtourism.local>'}).send(fail_silently=False)
                if delivered != 1:
                    raise RuntimeError('MAIL_NOT_ACCEPTED')
                row.status, row.last_error = 'SENT', ''
                sent += 1
            except Exception as exc:
                row.status = 'RETRY' if row.attempts < 5 else 'FAILED'
                row.last_error = type(exc).__name__[:80]
                row.next_attempt_at = timezone.now()+timedelta(seconds=min(3600, 30 * 2**row.attempts))
            row.save(update_fields=['attempts', 'status', 'last_error', 'next_attempt_at', 'updated_at'])
    return sent
