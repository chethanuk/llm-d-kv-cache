"""Unit tests for activator process configuration handling."""

import multiprocessing
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from processes.activator import activator_process  # noqa: E402
from utils.system import DiskUsage  # noqa: E402


def test_activator_uses_config_log_level():
    """Activator must honour config_dict["log_level"], not hardcode 'INFO'."""
    with (
        patch("processes.activator.setup_logging") as mock_setup_logging,
        patch("processes.activator.get_disk_usage_from_statvfs"),
    ):
        shutdown_event = multiprocessing.Event()
        shutdown_event.set()  # exit loop immediately

        config_dict = {"log_level": "DEBUG", "log_file_path": None}
        activator_process(
            process_num=9,
            mount_path="/tmp",
            cleanup_threshold=85.0,
            target_threshold=70.0,
            logger_interval=0.5,
            deletion_event=multiprocessing.Event(),
            result_queue=multiprocessing.Queue(),
            shutdown_event=shutdown_event,
            config_dict=config_dict,
        )

        mock_setup_logging.assert_called_once_with("DEBUG", 9, None)


def test_activator_uses_config_log_file_path():
    """Activator must pass log_file_path from config_dict to setup_logging."""
    with (
        patch("processes.activator.setup_logging") as mock_setup_logging,
        patch("processes.activator.get_disk_usage_from_statvfs"),
    ):
        shutdown_event = multiprocessing.Event()
        shutdown_event.set()

        config_dict = {"log_level": "WARNING", "log_file_path": "/tmp/evictor.log"}
        activator_process(
            process_num=9,
            mount_path="/tmp",
            cleanup_threshold=85.0,
            target_threshold=70.0,
            logger_interval=0.5,
            deletion_event=multiprocessing.Event(),
            result_queue=multiprocessing.Queue(),
            shutdown_event=shutdown_event,
            config_dict=config_dict,
        )

        mock_setup_logging.assert_called_once_with("WARNING", 9, "/tmp/evictor.log")


def _usage(percent: float) -> DiskUsage:
    return DiskUsage(
        total_bytes=100, used_bytes=int(percent), available_bytes=100 - int(percent), usage_percent=percent
    )


@pytest.mark.parametrize(
    ("inherited_on", "usages", "expected_states"),
    [
        # A replacement activator starts while the deletion flag is still set
        # (the previous activator was SIGKILLed before its finally block ran).
        pytest.param(True, [60.0], [False], id="inherited_on_below_target_turns_off"),
        pytest.param(True, [75.0, 70.0], [True, False], id="inherited_on_stops_at_target"),
        pytest.param(True, [75.0], [True], id="inherited_on_between_thresholds_keeps_deleting"),
        pytest.param(True, [90.0, 75.0], [True, True], id="inherited_on_above_cleanup_keeps_deleting"),
        pytest.param(False, [75.0], [False], id="fresh_between_thresholds_stays_off"),
        pytest.param(False, [85.0, 70.0], [True, False], id="fresh_full_cycle_at_thresholds"),
    ],
)
def test_activator_deletion_flag_follows_usage(inherited_on, usages, expected_states):
    """The deletion flag must turn off at the target threshold, even when it was already set at startup."""
    deletion_event = multiprocessing.Event()
    if inherited_on:
        deletion_event.set()
    shutdown_event = multiprocessing.Event()
    states = []
    samples = iter(usages)

    def fake_usage(_mount_path):
        # Each call sees the flag left by the previous loop iteration.
        states.append(deletion_event.is_set())
        try:
            return _usage(next(samples))
        except StopIteration:
            shutdown_event.set()
            return None

    with (
        patch("processes.activator.setup_logging"),
        patch("processes.activator.get_disk_usage_from_statvfs", side_effect=fake_usage),
        patch("processes.activator.time.sleep"),
    ):
        activator_process(
            process_num=9,
            mount_path="/unused",
            cleanup_threshold=85.0,
            target_threshold=70.0,
            logger_interval=0.0,
            deletion_event=deletion_event,
            result_queue=multiprocessing.Queue(),
            shutdown_event=shutdown_event,
            config_dict={"log_level": "INFO", "log_file_path": None},
        )

    assert states[1:] == expected_states
