#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline static integrity validator for synapse-linux.github.io."""

from __future__ import annotations

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
REQUIRED_HTML = [
    "index.html",
    "layers.html",
    "install-manual.html",
    "ecosystem.html",
    "hardware.html",
    "template-spec.html",
]


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[tuple[str, str]] = []
        self.imgs: list[str] = []
        self.has_prerelease = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if attr_map.get("data-maturity") == "pre-release":
            self.has_prerelease = True
        if tag in ("a", "link") and attr_map.get("href"):
            self.refs.append((tag, attr_map["href"] or ""))
        if tag == "script" and attr_map.get("src"):
            self.refs.append((tag, attr_map["src"] or ""))
        if tag == "img" and attr_map.get("src"):
            src = attr_map["src"] or ""
            self.refs.append((tag, src))
            self.imgs.append(src)


def check() -> list[str]:
    errors: list[str] = []

    if not (ROOT / ".nojekyll").is_file():
        errors.append("missing .nojekyll")
    if not (ROOT / "LICENSE").is_file():
        errors.append("missing MIT LICENSE")
    for font_rel in (
        "assets/fonts/JetBrainsMonoNL-Regular.ttf",
        "assets/fonts/JetBrainsMonoNL-SemiBold.ttf",
        "assets/fonts/OFL.txt",
    ):
        if not (ROOT / font_rel).is_file():
            errors.append(f"missing bundled font asset: {font_rel}")

    # Validate data/ecosystem.json and manifest-generated data/layers-catalog.json
    eco_path = ROOT / "data/ecosystem.json"
    try:
        eco = json.loads(eco_path.read_text(encoding="utf-8"))
        assert eco.get("schema") == "synapse.website.ecosystem/v1"
        assert isinstance(eco.get("components"), list) and len(eco["components"]) >= 15
    except Exception as exc:
        errors.append(f"invalid data/ecosystem.json: {exc}")

    cat_path = ROOT / "data/layers-catalog.json"
    try:
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
        assert cat.get("schema") == "synapse.website.layers-catalog/v1"
        assert cat.get("layerCount") == 17 and len(cat.get("layers", [])) == 17
        assert cat.get("compositionCount") == 11 and len(cat.get("compositions", [])) == 11
        assert cat.get("z13DesktopProfileLayerCount") == 12
        assert cat.get("graphicalPluginV1CompliantCount") == 9
    except Exception as exc:
        errors.append(f"invalid data/layers-catalog.json: {exc}")

    # Validate CSS/JS/DSL SPDX and zero external CDN references
    for rel in ("assets/synapse-retro.css", "assets/synapse-retro.js", "data/c4-architecture.dsl", "tools/check-site.py", "README.md"):
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"missing {rel}")
            continue
        text = p.read_text(encoding="utf-8")
        if "SPDX-License-Identifier: MIT" not in text[:400]:
            errors.append(f"missing MIT SPDX marker in {rel}")
        if rel.startswith("assets/") and re.search(r"https?://", text):
            errors.append(f"external URL forbidden in local asset: {rel}")

    # Validate HTML pages
    for name in REQUIRED_HTML:
        p = ROOT / name
        if not p.is_file():
            errors.append(f"missing page: {name}")
            continue
        text = p.read_text(encoding="utf-8")
        if "SPDX-License-Identifier: MIT" not in text[:300]:
            errors.append(f"missing MIT SPDX marker in {name}")
        parser = LinkCollector()
        parser.feed(text)
        if name == "install-manual.html" and not parser.has_prerelease:
            errors.append("install-manual.html missing data-maturity=\"pre-release\" testing blocks")
        for tag, target in parser.refs:
            if target.startswith(("http://", "https://", "mailto:", "#")):
                if tag in ("link", "script", "img") and target.startswith(("http://", "https://")):
                    errors.append(f"{name}: external CDN/resource forbidden in <{tag}>: {target}")
                continue
            rel_part = target.split("#", 1)[0].split("?", 1)[0]
            if not rel_part:
                continue
            resolved = ROOT / rel_part
            if not resolved.is_file():
                errors.append(f"{name}: broken local reference in <{tag}>: {target}")
        for img in parser.imgs:
            img_path = ROOT / img
            if img_path.is_file() and img_path.suffix.lower() == ".png":
                if img_path.read_bytes()[:8] != PNG_MAGIC:
                    errors.append(f"{name}: invalid PNG header in {img}")

    return errors


def main() -> int:
    errs = check()
    if errs:
        for e in errs:
            print(f"FAIL: {e}", file=sys.stderr)
        return 1
    print(f"check-site=PASS pages={len(REQUIRED_HTML)} zero-external-cdns=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
