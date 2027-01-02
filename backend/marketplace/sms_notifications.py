import logging
import os

import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import InAppNotification, Profile, SMSNotification

logger = logging.getLogger(__name__)
SMS_LIMIT = 5
SMS_TEXT = "You have a booking update. Open Nearby Services to view it."


@transaction.atomic
def create_notification(recipient, booking, kind, message):
    notification = InAppNotification.objects.create(
        recipient=recipient, booking=booking, kind=kind, message=message
    )
    if (
        settings.SMS_NOTIFICATIONS_ENABLED
        and kind in (InAppNotification.Kind.BOOKING, InAppNotification.Kind.DISPUTE)
        and Profile.objects.filter(
            user=recipient, booking_sms_enabled=True, phone_verified=True
        ).exists()
    ):
        SMSNotification.objects.create(notification=notification)
    return notification


def claim_next():
    with transaction.atomic():
        delivery = (
            SMSNotification.objects.select_for_update(skip_locked=True, of=("self",))
            .filter(status=SMSNotification.Status.PENDING)
            .select_related("notification__recipient")
            .order_by("id")
            .first()
        )
        if delivery is None:
            return None
        recipient = delivery.notification.recipient
        profile = Profile.objects.select_for_update().filter(user=recipient).first()
        if (
            not profile
            or not recipient.is_active
            or not profile.booking_sms_enabled
            or not profile.phone_verified
            or (
                profile.booking_sms_opted_out_at
                and delivery.notification.created_at <= profile.booking_sms_opted_out_at
            )
            or timezone.localtime(delivery.notification.created_at).date()
            != timezone.localdate()
        ):
            delivery.status = SMSNotification.Status.SKIPPED
            delivery.save(update_fields=["status"])
            return delivery.pk, None
        attempts_today = SMSNotification.objects.filter(
            notification__recipient=recipient, attempted_at__date=timezone.localdate()
        ).count()
        if attempts_today >= SMS_LIMIT:
            delivery.status = SMSNotification.Status.SKIPPED
            delivery.save(update_fields=["status"])
            return delivery.pk, None
        delivery.status = SMSNotification.Status.SENDING
        delivery.attempted_at = timezone.now()
        delivery.save(update_fields=["status", "attempted_at"])
        return delivery.pk, profile.phone


def send_claimed(delivery_id, phone, api_key, sender_id):
    payload = {"to": phone, "text": SMS_TEXT}
    if sender_id:
        payload["sender_id"] = sender_id
    status = SMSNotification.Status.UNKNOWN
    provider_id = ""
    try:
        response = requests.post(
            "https://sms.esmsafrica.io/api/messages/send",
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=15,
        )
        if 400 <= response.status_code < 500:
            status = SMSNotification.Status.FAILED
        elif response.ok:
            data = response.json()
            candidate = data.get("id") if isinstance(data, dict) else None
            if isinstance(candidate, str) and 0 < len(candidate) <= 100:
                status = SMSNotification.Status.ACCEPTED
                provider_id = candidate
    except (requests.RequestException, ValueError):
        logger.warning("SMS delivery %s has an unknown outcome.", delivery_id)
    SMSNotification.objects.filter(
        pk=delivery_id, status=SMSNotification.Status.SENDING
    ).update(status=status, provider_id=provider_id)
    if status != SMSNotification.Status.ACCEPTED:
        logger.warning("SMS delivery %s ended with status %s.", delivery_id, status)


def send_pending(limit):
    if not settings.SMS_NOTIFICATIONS_ENABLED:
        raise ValueError("SMS notifications are disabled.")
    if not 1 <= limit <= 500:
        raise ValueError("SMS batch limit must be between 1 and 500.")
    api_key = os.environ.get("ESMS_SMS_API_KEY", "")
    if not api_key.startswith("esms_test_") and not (
        not settings.DEBUG and api_key.startswith("esms_live_")
    ):
        raise ValueError("An eSMS SMS API key for the current environment is required.")
    sender_id = os.environ.get("ESMS_SMS_SENDER_ID", "")
    for _ in range(limit):
        claimed = claim_next()
        if claimed is None:
            break
        delivery_id, phone = claimed
        if phone:
            send_claimed(delivery_id, phone, api_key, sender_id)
