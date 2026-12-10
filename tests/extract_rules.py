#!/usr/bin/env python3
"""Write the Prometheus files embedded in deploy/prometheus/configmap.yaml to a
directory, so that promtool can check them.

Usage: python tests/extract_rules.py <output-directory>
"""

import pathlib
import sys

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def main(out_dir):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    configmap = yaml.safe_load((REPO_ROOT / "deploy" / "prometheus" / "configmap.yaml").read_text())
    for name, content in configmap["data"].items():
        (out / name).write_text(content)
        print(f"wrote {out / name}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
