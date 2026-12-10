"""Consistency checks for dashboards, Kubernetes manifests and Prometheus config."""

import json
import re

import pytest
import yaml

STANDARD_METRIC = "csi_sidecar_operations_seconds"


def _dashboards(repo_root):
    return sorted((repo_root / "dashboards").glob("*.json"))


def _panel_exprs(dashboard):
    for panel in dashboard.get("panels", []):
        for target in panel.get("targets", []):
            if target.get("expr"):
                yield panel.get("title"), target["expr"]


def _configmap_data(repo_root):
    doc = yaml.safe_load((repo_root / "deploy" / "prometheus" / "configmap.yaml").read_text())
    return doc["data"]


def test_dashboards_are_valid_json_with_unique_uids(repo_root):
    paths = _dashboards(repo_root)
    assert paths, "no dashboards found"
    uids = []
    for path in paths:
        dashboard = json.loads(path.read_text())
        assert dashboard.get("title"), f"{path.name} has no title"
        assert dashboard.get("uid"), f"{path.name} has no uid"
        uids.append(dashboard["uid"])
    assert len(uids) == len(set(uids))


def test_operations_dashboard_only_queries_the_standard_metric(repo_root):
    """The generic dashboard must work for any CSI driver, so it may only use
    the metric every sidecar emits."""
    path = repo_root / "dashboards" / "CSI-Operations-Dashboard-v1.0.json"
    exprs = list(_panel_exprs(json.loads(path.read_text())))
    assert exprs, "dashboard has no queries"
    for title, expr in exprs:
        metrics = set(re.findall(r"\b([a-z_]+_(?:bucket|count|sum))\b", expr))
        assert metrics, f"panel {title!r} queries no histogram series"
        for metric in metrics:
            assert metric.startswith(STANDARD_METRIC), f"panel {title!r} uses {metric}"


def test_operations_dashboard_queries_only_labels_the_exporter_emits(repo_root, load_exporter):
    exporter = load_exporter(seed=1)
    exporter.generate_tick(1)
    emitted = set()
    for family in exporter.sidecar_reg.collect():
        for sample in family.samples:
            emitted.update(sample.labels)

    path = repo_root / "dashboards" / "CSI-Operations-Dashboard-v1.0.json"
    for title, expr in _panel_exprs(json.loads(path.read_text())):
        used = set(re.findall(r"(\w+)\s*(?:=~|!~|!=|=)\s*\"", expr))
        for group in re.findall(r"by\s*\(([^)]*)\)", expr):
            used.update(label.strip() for label in group.split(",") if label.strip())
        assert used <= emitted, f"panel {title!r} uses unknown labels {used - emitted}"


def test_kustomization_references_existing_files(repo_root):
    kustomization = yaml.safe_load((repo_root / "kustomization.yaml").read_text())
    referenced = list(kustomization["resources"])
    for generator in kustomization.get("configMapGenerator", []):
        referenced.extend(generator.get("files", []))
    missing = [name for name in referenced if not (repo_root / name).is_file()]
    assert not missing


def test_every_dashboard_is_bundled_by_kustomize(repo_root):
    kustomization = yaml.safe_load((repo_root / "kustomization.yaml").read_text())
    bundled = {
        name
        for generator in kustomization.get("configMapGenerator", [])
        for name in generator.get("files", [])
    }
    on_disk = {f"dashboards/{path.name}" for path in _dashboards(repo_root)}
    assert on_disk <= bundled


def test_manifests_are_valid_yaml_with_kind_and_name(repo_root):
    paths = sorted((repo_root / "deploy").rglob("*.yaml"))
    assert paths
    for path in paths:
        for doc in yaml.safe_load_all(path.read_text()):
            if doc is None:
                continue
            assert doc.get("kind"), f"{path} has a document without kind"
            assert doc.get("metadata", {}).get("name"), f"{path} has a document without a name"


def test_embedded_prometheus_config_parses(repo_root):
    data = _configmap_data(repo_root)
    config = yaml.safe_load(data["prometheus.yml"])
    jobs = [job["job_name"] for job in config["scrape_configs"]]
    assert "csi-driver-sidecars" in jobs


def test_recording_rules_use_the_standard_metric(repo_root):
    rules = yaml.safe_load(_configmap_data(repo_root)["rules.yml"])
    records = [rule for group in rules["groups"] for rule in group["rules"]]
    assert records
    names = [rule["record"] for rule in records]
    assert len(names) == len(set(names))
    for rule in records:
        assert STANDARD_METRIC in rule["expr"]


@pytest.mark.parametrize("name", ["docker-compose.yml", "prometheus-mock.yml"])
def test_mock_stack_files_parse(repo_root, name):
    assert yaml.safe_load((repo_root / "mock" / name).read_text())
