from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from apps.companies.models import Company, State
from apps.customers.models import Customer
from apps.receivables.models import Receivable
from apps.reports.generators.excel import generate_state_excel
from apps.reports.generators.pdf import generate_executive_pdf


@pytest.mark.django_db
def test_state_excel_has_summary_and_four_operational_bands(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    state = State.objects.create(code="CE", name="Ceara")
    company = Company.objects.create(name="Empresa CE", state=state)
    customer = Customer.objects.create(identifier="C-1", name="Cliente")
    Receivable.objects.create(
        company=company,
        customer=customer,
        title_number="T-1",
        installment="1",
        original_amount=Decimal("100"),
        outstanding_amount=Decimal("80"),
        due_date=date(2026, 1, 1),
    )
    execution = generate_state_excel("CE", date(2026, 1, 11))
    workbook = load_workbook(execution.file_path)
    assert workbook.sheetnames == ["Resumo", "1_10", "11_30", "31_90", "91_360"]
    assert workbook["1_10"].max_row == 2
    assert execution.checksum


@pytest.mark.django_db
def test_executive_pdf_is_generated_with_checksum(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    State.objects.create(code="CE", name="Ceara")
    execution = generate_executive_pdf(date(2026, 1, 11))
    assert execution.file_path.endswith(".pdf")
    assert execution.checksum
    assert b"%PDF" in open(execution.file_path, "rb").read(4)
