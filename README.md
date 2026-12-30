<!-- SPDX-License-Identifier: MIT -->
# Synapse Linux Portal (`synapse-linux.github.io`)

Static GitHub Pages site for the Synapse Linux ecosystem and canonical home of
the shared **`synapse-retro-ui/v1`** functional retrocomputing template
(JetBrains Mono, orthogonal 1px hairlines, Dark/Light themes, keyboard
navigation, zero external CDNs, and `data-maturity="pre-release"` blocks).

## Structure

- `index.html` — System overview (`SYNAPSE(7)`), 4-stage authority chain, real captures.
- `layers.html` — ADR B0 (OCI + `bootc` + `composefs`), bidirectional `Synapse layer <-> Docker/OCI` engine (`B1`/`B2`).
- `install-manual.html` — Installation & first-owner OOBE manual with real VM screenshots, explicit `TODO: CAPTURE SCREENSHOT` slots, and marked `[PRE-RELEASE TESTING ONLY]` blocks removable at GA (`[P]` toggles GA preview).
- `ecosystem.html` — Data-driven searchable inventory rendered from `data/ecosystem.json`.
- `hardware.html` — DMI-gated hardware support matrix.
- `continuity/` (`index.html`, `downloads.html`, `security.html`, `manual.html` + `continuity/it/*.html`) — Cross-platform Synapse Continuity product sub-site (`/continuity/`), 15-capability multi-OS checklist (`data/continuity-capabilities.json`), and verified Windows 10/11 & Linux downloads (`data/continuity-releases.json`).
- `template-spec.html` — Normative `synapse-retro-ui/v1` contract for later unifying `synapse-lie` and per-project user manuals.
- `assets/synapse-retro.css`, `assets/synapse-retro.js`, `assets/captures/` — Shared static assets.

## Validation

```bash
python3 -B tools/sync-continuity-releases.py
python3 -B tools/check-site.py
```

Preview locally without any build step:

```bash
python3 -m http.server 8080
```

## License

First-party site HTML, CSS, JS, JSON, and validation tools are licensed under
the [MIT License](LICENSE). Optional offline JetBrains Mono WOFF2 font drops in
`assets/fonts/` carry SIL OFL-1.1 (`assets/fonts/OFL.txt`).
