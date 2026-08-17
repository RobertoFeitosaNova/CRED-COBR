import hashlib
import hmac
from datetime import date

import httpx
import pytest
from django.core import mail
from django.test import override_settings

from apps.notifications.email import send_report_email
from apps.notifications.models import Notification, Recipient
from apps.notifications.whatsapp import WhatsAppClient, validate_webhook_signature
from apps.reports.models import ReportExecution
from apps.companies.models import State


@pytest.mark.django_db
@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
def test_email_is_idempotent() -> None:
    recipient = Recipient.objects.create(name="Gestor", email="gestor@example.test", profile="manager")
    report = ReportExecution.objects.create(report_date=date(2026, 1, 1), status="completed")
    first = send_report_email(report=report, recipients=[recipient])
    second = send_report_email(report=report, recipients=[recipient])
    assert len(first) == len(second) == 1
    assert len(mail.outbox) == 1
    assert Notification.objects.get().attempts == 1


def test_webhook_signature_validation() -> None:
    body = b'{"entry":[]}'
    digest = hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    assert validate_webhook_signature(body, f"sha256={digest}", "secret")
    assert not validate_webhook_signature(body, "sha256=invalid", "secret")


@pytest.mark.django_db
def test_whatsapp_client_maps_provider_message_id(monkeypatch) -> None:
    monkeypatch.setenv("META_PHONE_NUMBER_ID", "phone-id")
    monkeypatch.setenv("META_WHATSAPP_TOKEN", "token")
    recipient = Recipient.objects.create(name="Gestor", phone_number="5511999999999", profile="manager")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"messages": [{"id": "wamid.1"}]}, request=request)

    client = WhatsAppClient(httpx.Client(transport=httpx.MockTransport(handler)))
    notification = client.send_template(recipient=recipient, template_name="summary", idempotency_key="wa:1")
    assert notification.provider_message_id == "wamid.1"
