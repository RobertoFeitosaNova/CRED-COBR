from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

import pytest
from django.core.management import call_command

from tests.factories import ReceivableFactory


class TestRunCollectionPipelineCommand:
    @pytest.mark.django_db
    @patch("apps.reports.services.generate_all_reports")
    def test_command_outputs_states(self, mock_generate) -> None:
        mock_generate.return_value = []
        out = StringIO()
        call_command(
            "run_collection_pipeline",
            "--skip-collection",
            "--state=CE",
            stdout=out,
        )
        output = out.getvalue()
        assert "CE" in output
        assert "Pipeline" in output

    @pytest.mark.django_db
    @patch("apps.reports.services.generate_all_reports")
    def test_command_supports_send_flag(self, mock_generate) -> None:
        mock_generate.return_value = []
        out = StringIO()
        call_command(
            "run_collection_pipeline",
            "--skip-collection",
            "--state=CE",
            stdout=out,
        )
        output = out.getvalue()
        assert "Pipeline concluido" in output

    @pytest.mark.django_db
    @patch("apps.reports.services.generate_all_reports")
    def test_command_source_all_invokes_both_adapters(self, mock_generate) -> None:
        mock_generate.return_value = []
        out = StringIO()
        with patch("apps.imports.management.commands.run_collection_pipeline.LegacySqlAdapter") as mock_legacy, \
             patch("apps.imports.management.commands.run_collection_pipeline.ItecnoveAdapter") as mock_itecnove:
            mock_legacy_instance = mock_legacy.return_value
            mock_legacy_instance.fetch.return_value = []
            mock_itecnove_instance = mock_itecnove.return_value
            mock_itecnove_instance.fetch.return_value = []

            call_command(
                "run_collection_pipeline",
                "--state=CE",
                stdout=out,
            )

            mock_legacy.assert_called_once()
            mock_itecnove.assert_called_once()

    @pytest.mark.django_db
    @patch("apps.reports.services.generate_all_reports")
    def test_command_handles_collection_failure_gracefully(self, mock_generate) -> None:
        mock_generate.return_value = []
        out = StringIO()
        with patch("apps.imports.management.commands.run_collection_pipeline.LegacySqlAdapter") as mock_adapter:
            mock_adapter_instance = mock_adapter.return_value
            mock_adapter_instance.fetch.side_effect = RuntimeError("connection refused")

            call_command(
                "run_collection_pipeline",
                "--source=legacy",
                "--state=CE",
                stdout=out,
            )

            output = out.getvalue()
            assert "Falha no banco legado" in output
            assert "Pipeline concluido" in output


class TestGenerateCollectionReportsCommand:
    @pytest.mark.django_db
    def test_command_generates_reports_for_all_states(self) -> None:
        out = StringIO()
        ReceivableFactory(company__state__code="CE")
        ReceivableFactory(company__state__code="BA")
        ReceivableFactory(company__state__code="PE")

        call_command(
            "generate_collection_reports",
            "--date=2026-08-03",
            stdout=out,
        )
        output = out.getvalue()

        assert "CE" in output
        assert "BA" in output
        assert "PE" in output
        assert "completed" in output

    @pytest.mark.django_db
    def test_command_generates_reports_for_single_state(self) -> None:
        out = StringIO()
        ReceivableFactory(company__state__code="CE")

        call_command(
            "generate_collection_reports",
            "--date=2026-08-03",
            "--state=CE",
            stdout=out,
        )
        output = out.getvalue()

        assert "CE" in output
        assert "BA" not in output

    @pytest.mark.django_db
    def test_command_pdf_flag_generates_executive_report(self) -> None:
        out = StringIO()

        call_command(
            "generate_collection_reports",
            "--date=2026-08-03",
            "--pdf",
            stdout=out,
        )
        output = out.getvalue()

        assert "PDF executivo" in output

    @pytest.mark.django_db
    def test_command_defaults_to_today_when_no_date_provided(self) -> None:
        out = StringIO()

        call_command(
            "generate_collection_reports",
            stdout=out,
        )
        output = out.getvalue()
        today_iso = date.today().isoformat()

        assert today_iso in output
