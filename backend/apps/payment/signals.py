from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from apps.payment.models import Refund
from apps.booking.models import Booking


@receiver(post_save, sender=Refund)
def refund_notification(sender, instance, **kwargs):
    if instance.status not in ('REQUESTED', 'APPROVED', 'REJECTED', 'COMPLETED'):
        return
    if instance.status == 'COMPLETED' and not instance.provider_refund_ref:
        return
    from apps.content.services import emit_event
    booking = instance.booking
    emit_event(key=f'refund:{instance.pk}:{instance.status}', event=f'REFUND_{instance.status}', user=booking.user,
        email=booking.contact_email, payload={'bookingId': str(booking.pk), 'bookingCode': booking.booking_code})


@receiver(pre_save, sender=Booking)
def remember_departure(sender, instance, **kwargs):
    instance._previous_departure = Booking.objects.filter(pk=instance.pk).values_list('departure_id', flat=True).first() if not instance._state.adding else None


@receiver(post_save, sender=Booking)
def schedule_notification(sender, instance, created, **kwargs):
    previous = getattr(instance, '_previous_departure', None)
    if created or not previous or previous == instance.departure_id or not instance.departure_id:
        return
    from apps.content.services import emit_event
    emit_event(key=f'schedule:{instance.pk}:{instance.updated_at.isoformat()}', event='SCHEDULE_CHANGED', user=instance.user,
        email=instance.contact_email, payload={'bookingId': str(instance.pk), 'bookingCode': instance.booking_code})
