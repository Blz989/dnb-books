"""Every restore drill keeps its result (Task 5 of the parallel month and cutover plan)."""
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from backup.models import DrillRun
from backup.service import restore_drill, run_backup


def test_a_passed_drill_is_saved(file_db_with_entries, tmp_path, settings):
    settings.DNB_BACKUP_DIR = tmp_path
    run = run_backup()
    restore_drill()
    drill = DrillRun.objects.get()
    assert drill.passed and drill.backup_file == run.filename
    assert drill.message.startswith("Restore drill passed")
    assert drill.ran_at is not None


def test_a_failed_drill_is_saved(file_db_with_entries, tmp_path, settings):
    settings.DNB_BACKUP_DIR = tmp_path
    run = run_backup()
    (tmp_path / run.filename).unlink()
    restore_drill()
    drill = DrillRun.objects.get()
    assert not drill.passed and run.filename in drill.message


def test_no_backup_yet_is_saved_as_failed(db):
    restore_drill()
    drill = DrillRun.objects.get()
    assert not drill.passed and drill.backup_file == ""


def test_the_command_still_fails_and_still_saves(file_db_with_entries, tmp_path, settings):
    settings.DNB_BACKUP_DIR = tmp_path
    with pytest.raises(CommandError):
        call_command("restore_drill")
    assert DrillRun.objects.filter(passed=False).count() == 1
