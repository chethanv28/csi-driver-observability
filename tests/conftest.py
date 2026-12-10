"""Shared helpers for the test suite."""

import importlib
import pathlib
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "mock" / "mock-exporter"))


@pytest.fixture
def repo_root():
    return REPO_ROOT


@pytest.fixture
def load_exporter(monkeypatch):
    """Import a fresh copy of the mock exporter under the given configuration.

    The exporter reads its configuration from the environment at import time,
    so every call re-imports it and gets brand new metric registries.
    """

    def _load(scenario="normal", driver="generic", seed=None, driver_name=None):
        monkeypatch.setenv("SCENARIO", scenario)
        monkeypatch.setenv("DRIVER", driver)
        for key, value in (("SEED", seed), ("DRIVER_NAME", driver_name)):
            if value is None:
                monkeypatch.delenv(key, raising=False)
            else:
                monkeypatch.setenv(key, str(value))
        sys.modules.pop("exporter", None)
        return importlib.import_module("exporter")

    return _load


def samples(registry):
    """Return {(sample name, sorted labels): value}, ignoring creation timestamps."""
    out = {}
    for family in registry.collect():
        for s in family.samples:
            if s.name.endswith("_created"):
                continue
            out[(s.name, tuple(sorted(s.labels.items())))] = s.value
    return out
