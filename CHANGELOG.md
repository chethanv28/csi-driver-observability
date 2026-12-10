# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `SEED` environment variable for the mock exporter, so a scenario can be
  replayed with exactly the same observations.
- Automated tests for the mock exporter, dashboards, manifests and Prometheus
  configuration, plus promtool unit tests for the recording rules.
- Continuous integration on GitHub Actions.
- `LICENSE` file, contribution guide, code of conduct, issue and pull request
  templates, `CITATION.cff` and this changelog.

### Changed
- The mock exporter now exits with an error on an unknown `SCENARIO` or
  `DRIVER` instead of silently falling back to defaults.

### Fixed
- `SCENARIO`, `DRIVER` and `DRIVER_NAME` given on the command line were ignored
  by `docker compose` because the compose file hard-coded them. They are now
  passed through, with the previous values as defaults.
- The `job:csi_sidecar_error_rate:rate5m` recording rule divided each error
  series by itself and therefore always evaluated to 1. It now divides by all
  calls for the same driver and method.

## [0.1.0] - 2026-05-18

### Added
- Prometheus and Grafana deployment for Kubernetes (Kustomize).
- Driver-agnostic CSI operations dashboard and a template for driver-specific
  dashboards.
- vSphere CSI driver profile.
- Docker Compose mock stack with a synthetic metrics exporter and three
  scenarios (normal, degraded, failing).
- Standalone React dashboard.

[Unreleased]: https://github.com/chethanv28/csi-driver-observability/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/chethanv28/csi-driver-observability/releases/tag/v0.1.0
