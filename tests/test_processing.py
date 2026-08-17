from datetime import date
from decimal import Decimal

import pytest

from apps.processing.services import (
    OverdueBand,
    calculate_indicators,
    classify_overdue_days,
    consolidate_by_state,
    top_general_customers,
)
from tests.factories import CustomerFactory, ReceivableFactory


@pytest.mark.parametrize(
    ("days", "band"),
    [
        (10, OverdueBand.DAYS_1_10),
        (11, OverdueBand.DAYS_11_30),
        (30, OverdueBand.DAYS_11_30),
        (31, OverdueBand.DAYS_31_90),
        (90, OverdueBand.DAYS_31_90),
        (91, OverdueBand.DAYS_91_360),
        (360, OverdueBand.DAYS_91_360),
        (361, OverdueBand.OVER_360),
    ],
)
def test_overdue_band_boundaries(days: int, band: OverdueBand) -> None:
    assert classify_overdue_days(days) == band


@pytest.mark.django_db
def test_indicators_use_decimal_and_exclude_ten_days_from_delinquency() -> None:
    reference = date(2026, 1, 31)
    ReceivableFactory(due_date=date(2026, 1, 21), outstanding_amount=Decimal("100"))
    ReceivableFactory(due_date=date(2026, 1, 20), outstanding_amount=Decimal("300"))
    indicators = calculate_indicators(
        ReceivableFactory._meta.model.objects.all(),
        reference,
    )
    assert indicators["portfolio_total"] == Decimal("400")
    assert indicators["overdue_over_ten"] == Decimal("300")
    assert indicators["delinquency_percentage"] == Decimal("75.00")


@pytest.mark.django_db
def test_pe_consolidates_companies_by_state_and_general_customers() -> None:
    customer = CustomerFactory(economic_group__name="CLIENTES GERAL")
    first = ReceivableFactory(customer=customer, company__state__code="PE", company__name="Nova")
    second = ReceivableFactory(customer=customer, company__state=first.company.state, company__name="Multi")
    result = consolidate_by_state([first, second], date(2026, 1, 2))
    assert result["PE"]["title_count"] == 2
    assert top_general_customers([first, second])[0]["amount"] == Decimal("200.00")
