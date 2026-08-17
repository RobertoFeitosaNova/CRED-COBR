from datetime import date
from decimal import Decimal

import pytest

from apps.collections.services import create_agreement, update_status
from tests.factories import ReceivableFactory, UserFactory


@pytest.mark.django_db
def test_agreement_installments_reconcile_decimal_remainder() -> None:
    user = UserFactory()
    receivable = ReceivableFactory()
    agreement = create_agreement(
        receivable=receivable,
        user=user,
        negotiated_amount=Decimal("100"),
        installment_count=3,
        first_due_date=date(2026, 2, 1),
    )
    assert agreement.installments.count() == 3
    assert sum((item.amount for item in agreement.installments.all()), Decimal("0")) == Decimal("100.00")


@pytest.mark.django_db
def test_collection_update_creates_immutable_audit() -> None:
    user = UserFactory()
    receivable = ReceivableFactory()
    from apps.collections.models import CollectionStatus
    from apps.audit.models import AuditLog

    collection = CollectionStatus.objects.create(receivable=receivable)
    update_status(collection, status=CollectionStatus.Status.CONTACTED, user=user, notes="Contato realizado")
    assert AuditLog.objects.filter(action="collection_status_updated").count() == 1
