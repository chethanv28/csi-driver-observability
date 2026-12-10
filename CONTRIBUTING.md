# Contributing

Contributions are welcome: bug reports, new driver profiles, dashboard panels,
recording or alerting rules, documentation fixes and tests.

## Getting help and reporting problems

- **Questions and bugs:** open an issue at
  <https://github.com/chethanv28/csi-driver-observability/issues>. Include the
  scenario, driver profile and `SEED` (if set) so the problem can be reproduced.
- **Driver profiles:** use the "Driver profile request" issue template, whether
  you want one or want to contribute one.
- **Security problems:** please do not open a public issue. Use GitHub's
  "Report a vulnerability" option on the repository's Security tab.

Support is best effort. The maintainer aims to reply to issues and pull
requests within about a week.

## Development setup

You need Python 3.10 or newer. Docker is needed only for the mock stack, and
Node.js 20 or newer only for the React UI.

```bash
git clone https://github.com/chethanv28/csi-driver-observability
cd csi-driver-observability
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

## Running the checks

```bash
# Unit and consistency tests
.venv/bin/python -m pytest tests

# Recording rules (needs Docker, or a local promtool)
.venv/bin/python tests/extract_rules.py tests/rules
docker run --rm -v "$PWD/tests/rules:/work" -w /work --entrypoint promtool \
  prom/prometheus:v2.54.1 test rules recording_rules_test.yml

# Kubernetes manifests
kubectl kustomize . > /dev/null

# UI
cd ui && npm ci && npm run build
```

The same checks run in GitHub Actions on every pull request.

To see a change in a dashboard or rule, start the mock stack:

```bash
cd mock
SEED=1 SCENARIO=degraded docker compose up --build
```

## Making a change

1. Open an issue first for anything larger than a small fix, so the approach
   can be agreed before you spend time on it.
2. Create a branch from `main` and keep the change focused on one thing.
3. Add or update tests. Changes to the exporter belong in
   `tests/test_exporter.py`; changes to recording rules need a case in
   `tests/rules/recording_rules_test.yml`.
4. Add a line to `CHANGELOG.md` under "Unreleased".
5. Open a pull request and describe how you checked the change.

### Adding a driver profile

Create `driver-profiles/<driver>/` with a README that lists the driver's
metrics endpoints and metric names, the extra Prometheus scrape jobs, and any
dashboards. The generic dashboard in `dashboards/` must keep working with only
`csi_sidecar_operations_seconds`; a test enforces this.

## Governance and releases

The project is maintained by [chethanv28](https://github.com/chethanv28), who
reviews and merges pull requests and makes the final call on scope.
Contributors with a record of good pull requests may be invited as
co-maintainers.

Releases follow [Semantic Versioning](https://semver.org/). Each release is a
Git tag with a matching GitHub release and `CHANGELOG.md` entry.

## Licence

By contributing you agree that your contribution is licensed under the
[Apache License 2.0](LICENSE).
