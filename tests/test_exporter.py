"""Tests for the mock CSI metrics exporter."""

import pytest

from conftest import samples

TICKS = 300


def _run(exporter, ticks=TICKS):
    for tick in range(1, ticks + 1):
        exporter.generate_tick(tick)


def _sidecar_counts(exporter):
    """Return (total operations, failed operations) recorded so far."""
    total = failed = 0
    for (name, labels), value in samples(exporter.sidecar_reg).items():
        if name != "csi_sidecar_operations_seconds_count":
            continue
        total += value
        if dict(labels)["grpc_status_code"] != "OK":
            failed += value
    return total, failed


def _error_rate(exporter):
    total, failed = _sidecar_counts(exporter)
    return failed / total


def test_generic_emits_standard_sidecar_metric_for_every_method(load_exporter):
    exporter = load_exporter(driver="generic", seed=1)
    _run(exporter, ticks=5)

    seen = samples(exporter.sidecar_reg)
    methods = {
        dict(labels)["method_name"]
        for (name, labels) in seen
        if name == "csi_sidecar_operations_seconds_count"
    }
    assert methods == set(exporter._METHODS)

    drivers = {dict(labels)["driver_name"] for (_, labels) in seen}
    assert drivers == {"csi.example.com"}


def test_generic_does_not_emit_vsphere_metrics(load_exporter):
    exporter = load_exporter(driver="generic", seed=1)
    _run(exporter, ticks=5)
    assert samples(exporter.vsphere_reg) == {}
    assert samples(exporter.syncer_reg) == {}


def test_vsphere_emits_driver_specific_metrics(load_exporter):
    exporter = load_exporter(driver="vsphere", seed=1)
    _run(exporter, ticks=30)  # full sync is recorded every 30th tick

    controller = {name for (name, _) in samples(exporter.vsphere_reg)}
    syncer = {name for (name, _) in samples(exporter.syncer_reg)}

    assert "vsphere_csi_info" in controller
    assert "vsphere_csi_volume_ops_histogram_count" in controller
    assert "vsphere_cns_volume_ops_histogram_count" in controller
    assert "vsphere_request_ops_seconds_count" in controller
    assert "vsphere_volume_health_gauge" in controller
    assert "vsphere_syncer_info" in syncer
    assert "vsphere_full_sync_ops_histogram_count" in syncer
    assert "vsphere_cns_volume_pv_missing" in syncer


def test_driver_name_defaults_and_override(load_exporter):
    assert load_exporter(driver="vsphere").DRIVER_NAME == "csi.vsphere.vmware.com"
    assert load_exporter(driver_name="ebs.csi.aws.com").DRIVER_NAME == "ebs.csi.aws.com"


def test_empty_values_are_treated_as_unset(load_exporter):
    exporter = load_exporter(seed="", driver_name="")
    assert exporter.SEED is None
    assert exporter.DRIVER_NAME == "csi.example.com"


@pytest.mark.parametrize("driver", ["generic", "vsphere"])
def test_same_seed_reproduces_the_same_observations(load_exporter, driver):
    first = load_exporter(scenario="degraded", driver=driver, seed=42)
    _run(first, ticks=60)
    expected = [samples(r) for r in (first.sidecar_reg, first.vsphere_reg, first.syncer_reg)]

    second = load_exporter(scenario="degraded", driver=driver, seed=42)
    _run(second, ticks=60)
    actual = [samples(r) for r in (second.sidecar_reg, second.vsphere_reg, second.syncer_reg)]

    assert actual == expected


def test_different_seeds_produce_different_observations(load_exporter):
    first = load_exporter(seed=1)
    _run(first, ticks=20)
    expected = samples(first.sidecar_reg)

    second = load_exporter(seed=2)
    _run(second, ticks=20)

    assert samples(second.sidecar_reg) != expected


@pytest.mark.parametrize(
    "scenario, low, high",
    [("normal", 0.005, 0.03), ("degraded", 0.04, 0.09), ("failing", 0.25, 0.35)],
)
def test_scenario_error_rate_matches_documentation(load_exporter, scenario, low, high):
    exporter = load_exporter(scenario=scenario, seed=7)
    _run(exporter)
    assert low < _error_rate(exporter) < high


def test_latency_grows_with_scenario_severity(load_exporter):
    def mean_latency(scenario):
        exporter = load_exporter(scenario=scenario, seed=7)
        _run(exporter)
        total = count = 0.0
        for (name, _), value in samples(exporter.sidecar_reg).items():
            if name == "csi_sidecar_operations_seconds_sum":
                total += value
            elif name == "csi_sidecar_operations_seconds_count":
                count += value
        return total / count

    normal, degraded, failing = (mean_latency(s) for s in ("normal", "degraded", "failing"))
    assert normal < degraded < failing


def test_vsphere_volume_health_reflects_scenario(load_exporter):
    def inaccessible(scenario):
        exporter = load_exporter(scenario=scenario, driver="vsphere", seed=3)
        _run(exporter, ticks=1)
        key = ("vsphere_volume_health_gauge", (("volume_health_type", "inaccessible-volumes"),))
        return samples(exporter.vsphere_reg)[key]

    assert inaccessible("normal") == 0
    assert inaccessible("degraded") >= 1
    assert inaccessible("failing") >= 6


@pytest.mark.parametrize(
    "env",
    [{"scenario": "bogus"}, {"driver": "bogus"}, {"seed": "not-a-number"}],
)
def test_invalid_configuration_is_rejected(load_exporter, env):
    with pytest.raises(SystemExit):
        load_exporter(**env)
