#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline static integrity validator for synapse-linux.github.io (including /continuity/)."""

from __future__ import annotations

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_HTML = [
    "index.html",
    "layers.html",
    "install-manual.html",
    "ecosystem.html",
    "hardware.html",
    "template-spec.html",
    "continuity/index.html",
    "continuity/downloads.html",
    "continuity/security.html",
    "continuity/manual.html",
    "continuity/it/index.html",
    "continuity/it/downloads.html",
    "continuity/it/security.html",
    "continuity/it/manual.html",
]
FORBIDDEN_PROPRIETARY_TERMS_RE = re.compile(
    r"\b(airdrop|sidecar|universal\s+control|continuity\s+camera|iphone\s+mirroring|airplay|macos\s+clone|apple\s+clone)\b",
    re.IGNORECASE,
)


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[tuple[str, str]] = []
        self.imgs: list[str] = []
        self.has_prerelease = False
        self.cap_row_count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if attr_map.get("data-maturity") == "pre-release":
            self.has_prerelease = True
        if tag == "tr" and "cap-check-row" in (attr_map.get("class") or "").split():
            self.cap_row_count += 1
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

    # Validate Continuity releases & 24-capability interactive matrix (v2)
    rel_path = ROOT / "data/continuity-releases.json"
    try:
        rel_doc = json.loads(rel_path.read_text(encoding="utf-8"))
        assert rel_doc.get("schema") == "synapse.continuity.releases/v1"
        arts = rel_doc.get("artifacts", [])
        assert len(arts) == 6, f"expected 6 release artifacts, got {len(arts)}"
        for a in arts:
            assert HEX64_RE.match(a.get("sha256", "")), f"invalid sha256 for {a.get('id')}"
            assert int(a.get("sizeBytes", 0)) > 0, f"zero sizeBytes for {a.get('id')}"
            assert str(a.get("downloadUrl", "")).startswith("https://github.com/synapse-linux/synapse-continuity/releases/download/")
        assert "BEGIN PUBLIC KEY" in rel_doc.get("publicKeyPem", "")
        if FORBIDDEN_PROPRIETARY_TERMS_RE.search(rel_path.read_text(encoding="utf-8")):
            errors.append("forbidden proprietary comparison term in data/continuity-releases.json")
    except Exception as exc:
        errors.append(f"invalid data/continuity-releases.json: {exc}")

    cap_path = ROOT / "data/continuity-capabilities.json"
    expected_caps = 24
    try:
        cap_doc = json.loads(cap_path.read_text(encoding="utf-8"))
        assert cap_doc.get("schema") == "synapse.continuity.capability-matrix/v2"
        assert len(cap_doc.get("platforms", [])) == 6
        summ = cap_doc.get("summary", {})
        assert summ.get("total") == expected_caps
        caps = cap_doc.get("capabilities", [])
        assert len(caps) == expected_caps
        for key, cat in (
            ("available", "available"),
            ("partial", "partial"),
            ("experimental", "experimental"),
            ("inDevelopment", "in-development"),
            ("planned", "planned"),
            ("unavailable", "unavailable"),
        ):
            actual = sum(1 for c in caps if c.get("category") == cat)
            assert summ.get(key) == actual, f"summary.{key}={summ.get(key)} != actual={actual}"
        if FORBIDDEN_PROPRIETARY_TERMS_RE.search(cap_path.read_text(encoding="utf-8")):
            errors.append("forbidden proprietary comparison term in data/continuity-capabilities.json")
    except Exception as exc:
        errors.append(f"invalid data/continuity-capabilities.json: {exc}")

    # Validate CSS/JS/DSL/tools SPDX and zero external CDN references
    for rel in (
        "assets/synapse-retro.css",
        "assets/synapse-retro.js",
        "data/c4-architecture.dsl",
        "tools/check-site.py",
        "tools/sync-continuity-releases.py",
        "README.md",
    ):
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
        if name.startswith("continuity/") or name in ("index.html", "hardware.html"):
            m = FORBIDDEN_PROPRIETARY_TERMS_RE.search(text)
            if m:
                errors.append(f"{name}: forbidden proprietary term per AGENTS.md: {m.group(0)!r}")
        parser = LinkCollector()
        parser.feed(text)
        if name == "hardware.html" and 'id="arm-roadmap"' not in text:
            errors.append('hardware.html missing id="arm-roadmap" section')
        if name in ("install-manual.html", "continuity/index.html", "continuity/it/index.html") and not parser.has_prerelease:
            errors.append(f"{name} missing data-maturity=\"pre-release\" testing blocks")
        if name in ("continuity/index.html", "continuity/it/index.html"):
            if parser.cap_row_count != expected_caps:
                errors.append(f"{name}: expected {expected_caps} capability checklist rows, found {parser.cap_row_count}")
            for req_id in ('id="cap-source-os"', 'id="cap-target-os"'):
                if req_id not in text:
                    errors.append(f"{name}: missing two-device selector {req_id}")
            anim_count = text.count('class="cap-anim"')
            if anim_count != 8:
                errors.append(f"{name}: expected 8 animated capability explainers, found {anim_count}")
        for tag, target in parser.refs:
            if target.startswith(("http://", "https://", "mailto:", "#")):
                if tag in ("link", "script", "img") and target.startswith(("http://", "https://")):
                    errors.append(f"{name}: external CDN/resource forbidden in <{tag}>: {target}")
                continue
            rel_part = target.split("#", 1)[0].split("?", 1)[0]
            if not rel_part:
                continue
            resolved = (p.parent / rel_part).resolve()
            if not resolved.is_file():
                errors.append(f"{name}: broken local reference in <{tag}>: {target}")
        for img in parser.imgs:
            img_path = (p.parent / img.split("#", 1)[0].split("?", 1)[0]).resolve()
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
    print(f"check-site=PASS pages={len(REQUIRED_HTML)} zero-external-cdns=true continuity-checklist=24/24")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
