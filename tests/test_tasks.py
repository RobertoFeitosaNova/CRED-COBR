from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest
from celery.exceptions import Retry

from apps.collections.models import PaymentPromise
from core.locking import acquire_lock, release_lock, task_lock
from tests.factories import ReceivableFactory, UserFactory


class TestTaskLocking:
    def test_acquire_lock_returns_true_when_free(self) -> None:
        result = acquire_lock("test_lock_1", timeout=60)
        assert result is True
        release_lock("test_lock_1")

    def test_acquire_lock_returns_false_when_held(self) -> None:
        acquire_lock("test_lock_2", timeout=60)
        result = acquire_lock("test_lock_2", timeout=60)
        release_lock("test_lock_2")
        assert result is False

    def test_context_manager_acquires_and_holds_lock(self) -> None:
        release_lock("test_lock_3")
        with task_lock("test_lock_3", timeout=60) as acquired:
            assert acquired is True
        second_result = acquire_lock("test_lock_3", timeout=5)
        assert second_result is False
        release_lock("test_lock_3")


class TestCollectionTasks:
    @pytest.mark.django_db
    def test_collect_all_sources_calls_subtasks(self) -> None:
        from apps.imports.tasks import collect_all_sources

        with patch("apps.imports.tasks.collect_from_legacy_database") as mock_legacy, \
             patch("apps.imports.tasks.collect_from_itecnove") as mock_itecnove:
            mock_legacy.return_value = {"batch_id": 1, "status": "completed"}
            mock_itecnove.return_value = {"batch_id": 2, "status": "completed"}

            result = collect_all_sources()

            mock_legacy.assert_called_once()
            mock_itecnove.assert_called_once()
            assert result["legacy"]["status"] == "completed"
            assert result["itecnove"]["status"] == "completed"

    @pytest.mark.django_db
    def test_collect_all_sources_handles_partial_failure(self) -> None:
        from apps.imports.tasks import collect_all_sources

        with patch("apps.imports.tasks.collect_from_legacy_database") as mock_legacy, \
             patch("apps.imports.tasks.collect_from_itecnove") as mock_itecnove:
            mock_legacy.side_effect = RuntimeError("connection refused")
            mock_itecnove.return_value = {"batch_id": 2, "status": "completed"}

            result = collect_all_sources()

            assert result["legacy"]["status"] == "failed"
            assert result["itecnove"]["status"] == "completed"


class TestReportTasks:
    @pytest.mark.django_db
    def test_generate_reports_creates_executions(self) -> None:
        from apps.reports.tasks import generate_reports

        ReceivableFactory(company__state__code="CE")
        ReceivableFactory(company__state__code="BA")
        ReceivableFactory(company__state__code="PE")

        result = generate_reports(reference_date="2026-08-03")

        assert result["count"] >= 3
        assert result["reference_date"] == "2026-08-03"
        for execution in result["executions"]:
            assert execution["status"] == "completed"


class TestNotificationTasks:
    @pytest.mark.django_db
    def test_send_emails_for_state_succeeds(self) -> None:
        from apps.notifications.models import Recipient
        from apps.reports.generators.excel import generate_state_excel
        from apps.notifications.tasks import send_emails_for_state

        from apps.companies.models import State
        State.objects.get_or_create(code="CE", defaults={"name": "Ceara"})

        ReceivableFactory(company__state=State.objects.get(code="CE"))
        execution = generate_state_excel("CE", date(2026, 8, 3))

        recipient = Recipient.objects.create(
            name="Test User",
            email="test@example.com",
            profile=Recipient.Profile.OPERATOR,
            active=True,
        )

        result = send_emails_for_state(execution.pk)

        assert result["sent"] >= 0
        assert result["report_id"] == execution.pk


class TestVerificationTasks:
    @pytest.mark.django_db
    def test_verify_expired_promises_marks_broken(self) -> None:
        from core.locking import release_lock

        release_lock("verify_expired_promises")

        user = UserFactory()
        receivable = ReceivableFactory()

        promise = PaymentPromise.objects.create(
            receivable=receivable,
            promised_date=date(2026, 1, 1),
            promised_amount=Decimal("100.00"),
            status=PaymentPromise.Status.PENDING,
            created_by=user,
        )

        from core.tasks import verify_expired_promises
        result = verify_expired_promises()

        promise.refresh_from_db()
        assert result["status"] == "completed"
        assert promise.status == PaymentPromise.Status.BROKEN


class TestFullPipelineTask:
    @pytest.mark.django_db
    def test_full_pipeline_respects_lock(self) -> None:
        from core.tasks import run_full_collection_pipeline
        from core.locking import release_lock

        release_lock("full_collection_pipeline")

        with patch("apps.imports.tasks.collect_all_sources") as mock_collect, \
             patch("apps.reports.tasks.generate_reports") as mock_reports, \
             patch("apps.notifications.tasks.send_all_reports") as mock_send:
            mock_collect.return_value = {"status": "completed"}
            mock_reports.return_value = {"status": "completed", "count": 0}
            mock_send.return_value = {"status": "completed"}

            result = run_full_collection_pipeline()

            assert result["status"] == "completed"

            second_result = run_full_collection_pipeline()
            assert second_result["status"] == "skipped"

        release_lock("full_collection_pipeline")

    @pytest.mark.django_db
    def test_supplementary_collection_respects_lock(self) -> None:
        from core.tasks import run_supplementary_collection
        from core.locking import release_lock

        release_lock("supplementary_collection")

        with patch("apps.imports.tasks.collect_all_sources") as mock_collect:
            mock_collect.return_value = {"status": "completed"}

            result1 = run_supplementary_collection()
            assert result1["status"] == "completed"

            result2 = run_supplementary_collection()
            assert result2["status"] == "skipped"

        release_lock("supplementary_collection")


class TestBackupTasks:
    @pytest.mark.django_db
    def test_daily_backup_sqlite_creates_copy(self, tmp_path) -> None:
        from core.tasks import run_daily_backup
        from core.locking import release_lock
        import os

        release_lock("daily_backup")

        with patch("django.conf.settings.BASE_DIR", tmp_path), \
             patch.dict(os.environ, {"BACKUPS_DIR": str(tmp_path / "backups")}):
            result = run_daily_backup()

            assert result["status"] == "completed"

        release_lock("daily_backup")


class TestTaskFailureHandler:
    @pytest.mark.django_db
    def test_task_failure_records_audit_log(self) -> None:
        from core.tasks import _record_task_failure
        from apps.audit.models import AuditLog

        _record_task_failure("task-uuid-123", "test.task.name", ValueError("test error"))

        log = AuditLog.objects.filter(
            model_name="celery_task",
            object_id="task-uuid-123",
        ).first()

        assert log is not None
        assert log.action == "TASK_FAILURE"
        assert "test error" in str(log.new_value)
