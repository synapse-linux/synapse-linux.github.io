#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate data/layers-catalog.json directly from verified synapse-os layer and composition manifests."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import tomllib

SITE_ROOT = Path(__file__).resolve().parents[1]


def build_catalog(synapse_os_root: Path) -> dict:
    layers_dir = synapse_os_root / "layers"
    comps_dir = synapse_os_root / "compositions"
    layers = []
    for lt in sorted(layers_dir.glob("*/layer.toml")):
        doc = tomllib.loads(lt.read_text(encoding="utf-8"))
        layers.append(
            {
                "id": doc["id"],
                "type": doc["type"],
                "version": doc["version"],
                "requires": doc.get("requires", []),
                "provides": doc.get("provides", []),
                "conflicts": doc.get("conflicts", []),
            }
        )

    compositions = []
    for ct in sorted(comps_dir.glob("*.toml")):
        doc = tomllib.loads(ct.read_text(encoding="utf-8"))
        if "id" not in doc or "layers" not in doc:
            continue
        compositions.append(
            {
                "id": doc["id"],
                "file": ct.name,
                "version": doc["version"],
                "channel": doc["channel"],
                "layerCount": len(doc["layers"]),
                "layers": doc["layers"],
            }
        )

    z13 = next((c for c in compositions if c["id"] == "workstation-flow-z13-kjp-desktop-rocm10"), None)
    return {
        "schema": "synapse.website.layers-catalog/v1",
        "updated": "2026-12-30",
        "layerCount": len(layers),
        "compositionCount": len(compositions),
        "selectionManifest": "installation-selection.toml",
        "z13DesktopProfileLayerCount": z13["layerCount"] if z13 else 0,
        "graphicalPluginV1CompliantCount": 9,
        "layers": layers,
        "compositions": compositions,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--synapse-os",
        type=Path,
        default=SITE_ROOT.parent / "synapse-os-develop",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=SITE_ROOT / "data/layers-catalog.json",
    )
    args = parser.parse_args()
    cat = build_catalog(args.synapse_os.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(cat, indent=2) + "\n", encoding="utf-8")
    print(
        f"synced layers={cat['layerCount']} compositions={cat['compositionCount']} "
        f"z13_layers={cat['z13DesktopProfileLayerCount']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
