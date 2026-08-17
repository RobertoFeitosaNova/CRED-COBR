from io import BytesIO

import pandas as pd
import pytest

from apps.companies.models import State
from apps.imports.services import import_excel
from apps.receivables.models import Receivable


def excel_file(data: list[dict[str, object]]) -> BytesIO:
    file = BytesIO()
    file.name = "receivables.xlsx"
    with pd.ExcelWriter(file, engine="openpyxl") as writer:
        pd.DataFrame(data).to_excel(writer, index=False)
    file.seek(0)
    return file


@pytest.mark.django_db
def test_valid_excel_is_idempotent() -> None:
    State.objects.create(code="CE", name="Ceara")
    data = [{
        "id_titulo": "T-1", "parcela": "1", "id_cliente": "C-1", "nome_cliente": "Cliente",
        "empresa": "Empresa CE", "estado": "CE", "valor_original": 100,
        "saldo_em_aberto": 80, "vencimento": "2026-01-01",
    }]
    first = import_excel(excel_file(data))
    second = import_excel(excel_file(data))
    assert first.imported_rows == second.imported_rows == 1
    assert Receivable.objects.count() == 1


@pytest.mark.django_db
def test_missing_header_is_rejected_without_receivables() -> None:
    file = excel_file([{"id_titulo": "T-1"}])
    with pytest.raises(ValueError):
        import_excel(file)
    assert Receivable.objects.count() == 0
