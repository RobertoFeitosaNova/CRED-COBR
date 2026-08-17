from datetime import date
from decimal import Decimal

import httpx
import pytest

from apps.imports.adapters.itecnove import ItecnoveAdapter
from apps.imports.adapters.sql import LegacySqlAdapter


def test_sql_adapter_rejects_multiple_statements() -> None:
    with pytest.raises(ValueError):
        LegacySqlAdapter(database_url="postgresql://user:pass@localhost/db", query="SELECT 1; DROP TABLE x")


def test_sql_adapter_maps_a_normalized_record() -> None:
    record = LegacySqlAdapter._to_record(
        ("T-1", "1", "C-1", "Cliente", "Nova", "PE", 10, 8, date(2026, 1, 1), None, 1, 1, "Grupo")
    )
    assert record.state == "PE"
    assert record.outstanding_amount == Decimal("8")


def test_itecnove_adapter_uses_timeout_client_and_normalizes_payload() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer token"
        return httpx.Response(
            200,
            json={
                "data": [{
                    "title_number": "T-1", "customer_identifier": "C-1", "customer_name": "Cliente",
                    "company": "Multi", "state": "PE", "original_amount": "10.00",
                    "outstanding_amount": "8.00", "due_date": "2026-01-01",
                }],
            },
            request=request,
        )

    adapter = ItecnoveAdapter(
        base_url="https://bi.example.test",
        token="token",
        client=httpx.Client(transport=httpx.MockTransport(handler), timeout=1),
    )
    records = adapter.fetch()
    assert len(records) == 1
    assert records[0].title_number == "T-1"
