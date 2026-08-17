from decimal import Decimal

import pytest
from django.db import IntegrityError

from tests.factories import ReceivableFactory


@pytest.mark.django_db
def test_receivable_identity_is_unique() -> None:
    first = ReceivableFactory(title_number="same", installment="1")
    with pytest.raises(IntegrityError):
        ReceivableFactory(title_number="same", installment="1", company=first.company)
