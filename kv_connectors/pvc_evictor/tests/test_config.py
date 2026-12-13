"""Unit tests for Config.from_env()."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evictor as evictor_module  # noqa: E402
from config import (  # noqa: E402
    DEFAULT_CLEANUP_THRESHOLD,
    DEFAULT_ENABLE_DIR_CLEANUP,
    DEFAULT_NUM_CRAWLER_PROCESSES,
    Config,
)

ENV_VARS = [
    "PVC_MOUNT_PATH",
    "CLEANUP_THRESHOLD",
    "TARGET_THRESHOLD",
    "CACHE_DIRECTORY",
    "DRY_RUN",
    "LOG_LEVEL",
    "NUM_CRAWLER_PROCESSES",
    "LOGGER_INTERVAL_SECONDS",
    "FILE_QUEUE_MAXSIZE",
    "FILE_QUEUE_MIN_SIZE",
    "DELETION_BATCH_SIZE",
    "LOG_FILE_PATH",
    "FILE_ACCESS_TIME_THRESHOLD_MINUTES",
    "HEX_BUCKET_LEN",
    "STORAGE_EVENTS_ENDPOINT",
    "ENABLE_DIR_CLEANUP",
    "DIR_CLEANUP_TTL_SECONDS",
]


def test_from_env_defaults(monkeypatch):
    """With no env vars set, from_env() must fall back to the module defaults."""
    for key in ENV_VARS:
        monkeypatch.delenv(key, raising=False)

    config = Config.from_env()
    assert config.cleanup_threshold == DEFAULT_CLEANUP_THRESHOLD
    assert config.num_crawler_processes == DEFAULT_NUM_CRAWLER_PROCESSES
    assert config.dry_run is False
    assert config.enable_dir_cleanup == DEFAULT_ENABLE_DIR_CLEANUP
    assert config.log_file_path is None


def test_from_env_overrides_and_numeric_coercion(monkeypatch):
    """Env vars override defaults, and numeric fields coerce a float-looking string."""
    monkeypatch.setenv("CLEANUP_THRESHOLD", "90")
    monkeypatch.setenv("NUM_CRAWLER_PROCESSES", "4.0")
    monkeypatch.setenv("DRY_RUN", "true")
    monkeypatch.setenv("ENABLE_DIR_CLEANUP", "false")

    config = Config.from_env()
    assert config.cleanup_threshold == 90.0
    assert config.num_crawler_processes == 4
    assert config.dry_run is True
    assert config.enable_dir_cleanup is False


def _clear_env(monkeypatch, env):
    for key in ENV_VARS:
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)


@pytest.mark.parametrize(
    ("env", "names"),
    [
        pytest.param(
            {"CLEANUP_THRESHOLD": "75", "TARGET_THRESHOLD": "80"},
            ["TARGET_THRESHOLD", "CLEANUP_THRESHOLD"],
            id="target-above-cleanup",
        ),
        pytest.param(
            {"CLEANUP_THRESHOLD": "80", "TARGET_THRESHOLD": "80"},
            ["TARGET_THRESHOLD", "CLEANUP_THRESHOLD"],
            id="target-equals-cleanup",
        ),
        pytest.param({"CLEANUP_THRESHOLD": "185"}, ["CLEANUP_THRESHOLD"], id="cleanup-above-100"),
        pytest.param({"TARGET_THRESHOLD": "-1"}, ["TARGET_THRESHOLD"], id="target-negative"),
        pytest.param({"LOGGER_INTERVAL_SECONDS": "0"}, ["LOGGER_INTERVAL_SECONDS"], id="zero-logger-interval"),
        pytest.param({"LOGGER_INTERVAL_SECONDS": "nan"}, ["LOGGER_INTERVAL_SECONDS"], id="nan-logger-interval"),
        pytest.param({"FILE_QUEUE_MAXSIZE": "0"}, ["FILE_QUEUE_MAXSIZE"], id="zero-queue-maxsize"),
        pytest.param({"FILE_QUEUE_MIN_SIZE": "0"}, ["FILE_QUEUE_MIN_SIZE"], id="zero-queue-min-size"),
        pytest.param({"DELETION_BATCH_SIZE": "0"}, ["DELETION_BATCH_SIZE"], id="zero-batch-size"),
        pytest.param(
            {"FILE_ACCESS_TIME_THRESHOLD_MINUTES": "-5"},
            ["FILE_ACCESS_TIME_THRESHOLD_MINUTES"],
            id="negative-access-time",
        ),
        pytest.param(
            {"FILE_ACCESS_TIME_THRESHOLD_MINUTES": "nan"}, ["FILE_ACCESS_TIME_THRESHOLD_MINUTES"], id="nan-access-time"
        ),
        pytest.param({"DIR_CLEANUP_TTL_SECONDS": "-1"}, ["DIR_CLEANUP_TTL_SECONDS"], id="negative-dir-ttl"),
        pytest.param({"DIR_CLEANUP_TTL_SECONDS": "inf"}, ["DIR_CLEANUP_TTL_SECONDS"], id="inf-dir-ttl"),
    ],
)
def test_main_rejects_invalid_config_before_startup(monkeypatch, capsys, env, names):
    """A value outside the valid range exits 1 naming the setting, before logging setup or PVCEvictor."""
    _clear_env(monkeypatch, env)

    def reached(*_args):
        pytest.fail("startup continued past an invalid config")

    monkeypatch.setattr(evictor_module, "setup_logging", reached)
    monkeypatch.setattr(evictor_module, "PVCEvictor", reached)

    with pytest.raises(SystemExit) as exc:
        evictor_module.main()

    assert exc.value.code == 1
    errors = [line for line in capsys.readouterr().out.splitlines() if line.startswith("ERROR:")]
    assert len(errors) == 1 and all(name in errors[0] for name in names)


@pytest.mark.parametrize(
    "env",
    [
        pytest.param({}, id="defaults"),
        pytest.param({"TARGET_THRESHOLD": "0", "CLEANUP_THRESHOLD": "100"}, id="threshold-endpoints"),
        pytest.param({"TARGET_THRESHOLD": "70.25", "CLEANUP_THRESHOLD": "85.5"}, id="fractional-thresholds"),
        pytest.param({"FILE_ACCESS_TIME_THRESHOLD_MINUTES": "0", "DIR_CLEANUP_TTL_SECONDS": "0"}, id="zero-ages"),
        pytest.param(
            {
                "LOGGER_INTERVAL_SECONDS": "0.01",
                "FILE_QUEUE_MAXSIZE": "1",
                "FILE_QUEUE_MIN_SIZE": "1",
                "DELETION_BATCH_SIZE": "1",
            },
            id="smallest-positive",
        ),
    ],
)
def test_main_runs_evictor_with_valid_config(monkeypatch, env):
    _clear_env(monkeypatch, env)
    ran = []

    class FakeEvictor:
        def __init__(self, config):
            self.config = config

        def run(self):
            ran.append(self.config)

    monkeypatch.setattr(evictor_module, "setup_logging", lambda *args: None)
    monkeypatch.setattr(evictor_module, "PVCEvictor", FakeEvictor)

    evictor_module.main()

    assert len(ran) == 1
