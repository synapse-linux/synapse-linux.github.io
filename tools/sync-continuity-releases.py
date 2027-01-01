#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Synchronize /continuity/ (EN + IT) HTML pages from verified JSON contracts:
  - data/continuity-releases.json     (synapse.continuity.releases/v1)
  - data/continuity-capabilities.json (synapse.continuity.capability-matrix/v2)
"""

from __future__ import annotations

import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def replace_block(content: str, marker: str, body: str) -> str:
    begin = f"<!-- BEGIN:{marker} -->"
    end = f"<!-- END:{marker} -->"
    pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.DOTALL)
    if not pattern.search(content):
        raise ValueError(f"Missing marker pair {begin} ... {end}")
    replacement = f"{begin}\n{body}\n{end}"
    return pattern.sub(lambda _m: replacement, content, count=1)


def category_badge(category: str, lang: str) -> str:
    labels_en = {
        "available": ("tag-ok", "✓ AVAILABLE"),
        "partial": ("tag-amber", "◐ PARTIAL"),
        "experimental": ("tag-info", "◈ EXPERIMENTAL"),
        "in-development": ("tag-amber", "◌ IN DEV"),
        "planned": ("", "○ PLANNED"),
        "unavailable": ("", "— DEFERRED"),
    }
    labels_it = {
        "available": ("tag-ok", "✓ DISPONIBILE"),
        "partial": ("tag-amber", "◐ PARZIALE"),
        "experimental": ("tag-info", "◈ SPERIMENTALE"),
        "in-development": ("tag-amber", "◌ IN SVILUPPO"),
        "planned": ("", "○ PIANIFICATA"),
        "unavailable": ("", "— DIFFERITA"),
    }
    cls, txt = (labels_it if lang == "it" else labels_en).get(category, ("", category))
    extra = f" {cls}" if cls else ""
    dot = '<span class="tag-dot" aria-hidden="true"></span>' if cls in ("tag-ok", "tag-amber") else ""
    return f'<span class="tag{extra}">{dot}{esc(txt)}</span>'


def state_chip(state: str, kind: str, lang: str) -> str:
    if state in ("TODO", "DEFERRED", "none"):
        cls = ""
    elif state in ("AUTOMATED TESTS PASSED", "PHYSICALLY VERIFIED", "RELEASE QUALIFIED"):
        cls = "tag-ok"
    elif state in ("IMPLEMENTED", "BUILD VERIFIED", "PHYSICAL TEST PENDING"):
        cls = "tag-amber"
    else:
        cls = "tag-info"
    prefix_en = {"impl": "Impl: ", "qual": "Test: ", "phys": "HW: "}
    prefix_it = {"impl": "Impl: ", "qual": "Test: ", "phys": "HW: "}
    prefix = (prefix_it if lang == "it" else prefix_en).get(kind, "")
    extra = f" {cls}" if cls else ""
    return f'<span class="tag{extra}">{esc(prefix + state)}</span>'


def render_hero_downloads(rel: dict, lang: str) -> str:
    by_id = {a["id"]: a for a in rel["artifacts"]}
    win_exe = by_id["windows-user-setup-exe"]
    win_zip = by_id["windows-portable-zip"]
    lnx_ai = by_id["linux-appimage"]
    lnx_tar = by_id["linux-portable-tar-zst"]
    ver = esc(rel["version"])
    if lang == "it":
        return f"""      <div class="hero-actions">
        <a class="cta-link cta-primary" href="{esc(win_exe['downloadUrl'])}">⬇ Windows 10/11 Setup ({esc(win_exe['sizeHuman'])})</a>
        <a class="cta-link cta-primary" href="{esc(lnx_ai['downloadUrl'])}">⬇ Linux Universal AppImage ({esc(lnx_ai['sizeHuman'])})</a>
        <a class="cta-link" href="{esc(win_zip['downloadUrl'])}">Windows Portable .zip ({esc(win_zip['sizeHuman'])})</a>
        <a class="cta-link" href="{esc(lnx_tar['downloadUrl'])}">Linux CLI/Daemon .tar.zst ({esc(lnx_tar['sizeHuman'])})</a>
        <a class="cta-link" href="downloads.html">Tutti i pacchetti &amp; SHA-256 ({ver}) →</a>
      </div>"""
    return f"""      <div class="hero-actions">
        <a class="cta-link cta-primary" href="{esc(win_exe['downloadUrl'])}">⬇ Windows 10/11 Setup ({esc(win_exe['sizeHuman'])})</a>
        <a class="cta-link cta-primary" href="{esc(lnx_ai['downloadUrl'])}">⬇ Linux Universal AppImage ({esc(lnx_ai['sizeHuman'])})</a>
        <a class="cta-link" href="{esc(win_zip['downloadUrl'])}">Windows Portable .zip ({esc(win_zip['sizeHuman'])})</a>
        <a class="cta-link" href="{esc(lnx_tar['downloadUrl'])}">Linux CLI/Daemon .tar.zst ({esc(lnx_tar['sizeHuman'])})</a>
        <a class="cta-link" href="downloads.html">All Packages &amp; SHA-256 ({ver}) →</a>
      </div>"""


def render_capabilities_checklist(caps_doc: dict, lang: str) -> str:
    s = caps_doc["summary"]
    total = int(s["total"])
    avail = int(s["available"])
    partial = int(s["partial"])
    exp = int(s["experimental"])
    dev = int(s["inDevelopment"])
    planned = int(s["planned"])
    unavail = int(s["unavailable"])

    pct = lambda n: round((n / total) * 100, 1)
    pct_avail = pct(avail)
    pct_partial = pct(partial)
    pct_exp = pct(exp)
    pct_dev = pct(dev)
    pct_plan = pct(planned)
    pct_unavail = round(max(0.0, 100.0 - pct_avail - pct_partial - pct_exp - pct_dev - pct_plan), 1)

    short_labels = {
        "linux-synapse": "Synapse Linux",
        "linux-other": "Other Linux" if lang == "en" else "Altre Linux",
        "windows": "Win 10/11",
        "macos": "macOS 13+",
        "android": "Android",
        "ios-ipados": "iOS/iPadOS",
    }

    if lang == "it":
        prog_title = (
            f"Matrice Completa Multi-Dispositivo: <strong>{avail} / {total} Disponibili</strong> · "
            f"{partial} parziali · {exp} sperimentale · {dev} in sviluppo · {planned} pianificate · {unavail} differite"
        )
        src_lbl = "Dispositivo Sorgente (A)"
        dst_lbl = "Dispositivo Destinazione (B)"
        all_os_lbl = "Tutti i sistemi"
        swap_lbl = "⇄ Scambia"
        pair_init = f"Selezione attiva: {all_os_lbl} → {all_os_lbl} · {total} / {total} capacità compatibili con il filtro."
        pair_tpl = "Coppia selezionata: {src} → {dst} · {shown} capacità visualizzate ({avail} disponibili, {partial} parziali, {planned} pianificate)."
        btn_labels = [
            ("all", f"Tutte ({total})"),
            ("available", f"Disponibili ({avail})"),
            ("partial", f"Parziali ({partial})"),
            ("experimental", f"Sperimentale ({exp})"),
            ("in-development", f"In Sviluppo ({dev})"),
            ("planned", f"Pianificate ({planned})"),
            ("unavailable", f"Non Disponibili ({unavail})"),
        ]
        cnt_tpl = "Visualizzate {shown} / {total} capacità"
        cnt_init = f"Visualizzate {total} / {total} capacità"
        th_cap = "Capacità &amp; Contratto"
        th_state = "Stato &amp; Verifica"
        th_plat = "Piattaforme &amp; Link"
        lbl_req = "Requisiti"
        lbl_lim = "Limiti"
        lbl_det = "Requisiti, limiti e versione"
        lbl_guide = "Guida"
        lbl_ev = "Evidenza"
        pg_prev = "Precedente"
        pg_next = "Successiva"
        pg_tpl = "Pagina {page} di {pages}"
        pg_all = "Mostra tutte ({total})"
        pg_paged = "8 per pagina"
    else:
        prog_title = (
            f"Complete Cross-Device Matrix: <strong>{avail} / {total} Available</strong> · "
            f"{partial} partial · {exp} experimental · {dev} in dev · {planned} planned · {unavail} deferred"
        )
        src_lbl = "Source Device (A)"
        dst_lbl = "Target Device (B)"
        all_os_lbl = "All platforms"
        swap_lbl = "⇄ Swap"
        pair_init = f"Active selection: {all_os_lbl} → {all_os_lbl} · {total} / {total} capabilities match current filter."
        pair_tpl = "Selected pair: {src} → {dst} · {shown} capabilities shown ({avail} available, {partial} partial, {planned} planned)."
        btn_labels = [
            ("all", f"All ({total})"),
            ("available", f"Available ({avail})"),
            ("partial", f"Partial ({partial})"),
            ("experimental", f"Experimental ({exp})"),
            ("in-development", f"In Development ({dev})"),
            ("planned", f"Planned ({planned})"),
            ("unavailable", f"Unavailable ({unavail})"),
        ]
        cnt_tpl = "Showing {shown} / {total} capabilities"
        cnt_init = f"Showing {total} / {total} capabilities"
        th_cap = "Capability &amp; Contract"
        th_state = "Status &amp; Verification"
        th_plat = "Platforms &amp; Links"
        lbl_req = "Requirements"
        lbl_lim = "Limitations"
        lbl_det = "Requirements, limits &amp; version"
        lbl_guide = "Guide"
        lbl_ev = "Evidence"
        pg_prev = "Previous"
        pg_next = "Next"
        pg_tpl = "Page {page} of {pages}"
        pg_all = "Show all ({total})"
        pg_paged = "8 per page"

    opts = [f'<option value="all">{esc(all_os_lbl)}</option>']
    for pl in caps_doc["platforms"]:
        pl_lbl = pl["labelIt"] if lang == "it" else pl["labelEn"]
        opts.append(f'<option value="{esc(pl["id"])}">{esc(pl_lbl)}</option>')
    opts_html = "\n            ".join(opts)

    pills_html = "\n        ".join(
        f'<button class="ui-btn" type="button" data-cap-filter="{esc(k)}" aria-pressed="{"true" if k == "all" else "false"}">{esc(lbl)}</button>'
        for k, lbl in btn_labels
    )

    rows: list[str] = []
    for c in caps_doc["capabilities"]:
        cid = c["id"]
        cat = c["category"]
        title = c["titleIt"] if lang == "it" else c["titleEn"]
        desc = c["userDescriptionIt"] if lang == "it" else c["userDescriptionEn"]
        req = c["requirementsIt"] if lang == "it" else c["requirementsEn"]
        lim = c["limitationsIt"] if lang == "it" else c["limitationsEn"]
        srcs = c.get("sourcePlatforms", [])
        dsts = c.get("targetPlatforms", [])
        src_attr = ",".join(srcs)
        dst_attr = ",".join(dsts)
        src_pills = " ".join(f'<span class="tag cap-tag-sm">{esc(short_labels.get(p, p))}</span>' for p in srcs) or '<span class="muted">—</span>'
        dst_pills = " ".join(f'<span class="tag cap-tag-sm">{esc(short_labels.get(p, p))}</span>' for p in dsts) or '<span class="muted">—</span>'
        contract_html = f'<code>{esc(c["contract"])}</code>' if c.get("contract") and c["contract"] != "none" else '<span class="muted">none</span>'
        dir_txt = esc(c.get("directions", "none"))
        ver_txt = esc(c.get("verifiedVersion", "none"))
        date_txt = esc(c.get("lastVerified", ""))

        qual_st = c.get("qualificationState", "TODO")
        phys_st = c.get("physicalState", "TODO")
        qual_chip = '<span class="tag tag-ok cap-tag-sm">Auto-Tests ✓</span>' if qual_st == "AUTOMATED TESTS PASSED" else f'<span class="tag cap-tag-sm">{esc(qual_st)}</span>'
        phys_chip = (
            '<span class="tag tag-amber cap-tag-sm">HW Pending</span>'
            if phys_st == "PHYSICAL TEST PENDING"
            else ('<span class="tag tag-ok cap-tag-sm">HW Verified</span>' if phys_st == "PHYSICALLY VERIFIED" else "")
        )

        rows.append(
            f"""            <tr class="cap-check-row" data-cap-status="{esc(cat)}" data-cap-sources="{esc(src_attr)}" data-cap-targets="{esc(dst_attr)}" id="cap-{esc(cid)}">
              <td><code>{esc(cid)}</code></td>
              <td>
                <strong>{esc(title)}</strong><br>
                {contract_html}
                <div class="muted" style="margin-top:4px;font-size:12px;">{esc(desc)}</div>
                <details class="cap-details">
                  <summary>{lbl_det}</summary>
                  <div class="cap-details-body">
                    <span><strong>{lbl_req}:</strong> {esc(req)}</span>
                    <span><strong>{lbl_lim}:</strong> {esc(lim)}</span>
                    <span><code>{ver_txt}</code> · {date_txt} · <code>{dir_txt}</code></span>
                  </div>
                </details>
              </td>
              <td>
                <div class="cap-badge-stack">
                  {category_badge(cat, lang)}
                  {qual_chip}
                  {phys_chip}
                </div>
              </td>
              <td>
                <div class="cap-meta-list">
                  <div class="cap-plat-line"><strong>A:</strong> {src_pills}</div>
                  <div class="cap-plat-line"><strong>B:</strong> {dst_pills}</div>
                  <span class="cap-links"><a href="{esc(c['guideHref'])}">{lbl_guide}</a> · <a href="{esc(c['evidenceHref'])}">{lbl_ev} ↗</a></span>
                </div>
              </td>
            </tr>"""
        )

    rows_html = "\n".join(rows)
    return f"""    <div class="cap-progress-wrap">
      <div class="cap-progress-head">
        <span>{prog_title}</span>
        <span><code>schema: {esc(caps_doc['schema'])}</code> · <code>{esc(caps_doc['updated'])}</code></span>
      </div>
      <div class="cap-progress-bar" role="img" aria-label="{avail} available, {partial} partial, {exp} experimental, {dev} in development, {planned} planned, {unavail} deferred out of {total}">
        <span class="cap-seg-ready" style="width:{pct_avail}%"></span>
        <span class="cap-seg-partial" style="width:{pct_partial}%"></span>
        <span class="cap-seg-experimental" style="width:{pct_exp}%"></span>
        <span class="cap-seg-dev" style="width:{pct_dev}%"></span>
        <span class="cap-seg-planned" style="width:{pct_plan}%"></span>
        <span class="cap-seg-unavailable" style="width:{pct_unavail}%"></span>
      </div>
    </div>

    <div id="device-selector" class="cap-device-selector" role="region" aria-label="Two-device compatibility selector">
      <div class="cap-select-group">
        <label for="cap-source-os">{esc(src_lbl)}</label>
        <select id="cap-source-os">
            {opts_html}
        </select>
      </div>
      <button id="cap-swap-os" class="ui-btn" type="button">{esc(swap_lbl)}</button>
      <div class="cap-select-group">
        <label for="cap-target-os">{esc(dst_lbl)}</label>
        <select id="cap-target-os">
            {opts_html}
        </select>
      </div>
    </div>
    <div id="cap-pair-summary" class="cap-pair-summary" role="status" aria-live="polite" data-summary-template="{esc(pair_tpl)}" data-all-label="{esc(all_os_lbl)}">{esc(pair_init)}</div>

    <div class="cap-filter-bar" role="toolbar" aria-label="Filter continuity capabilities">
      <div class="cap-filter-pills">
        {pills_html}
      </div>
      <span id="cap-visible-count" class="muted" style="font-size:12px;" data-count-template="{esc(cnt_tpl)}">{esc(cnt_init)}</span>
    </div>

    <div class="table-wrap">
      <table class="cap-matrix-table">
        <colgroup>
          <col class="col-id">
          <col class="col-cap">
          <col class="col-state">
          <col class="col-plat">
        </colgroup>
        <thead>
          <tr>
            <th>ID</th>
            <th>{th_cap}</th>
            <th>{th_state}</th>
            <th>{th_plat}</th>
          </tr>
        </thead>
        <tbody>
{rows_html}
        </tbody>
      </table>
    </div>
    <div id="cap-pagination" class="cap-pagination" hidden data-prev-label="{esc(pg_prev)}" data-next-label="{esc(pg_next)}" data-page-template="{esc(pg_tpl)}" data-show-all-template="{esc(pg_all)}" data-paged-label="{esc(pg_paged)}"></div>"""


def render_download_cards(rel: dict, lang: str) -> str:
    win_cards: list[str] = []
    lnx_cards: list[str] = []
    for a in rel["artifacts"]:
        lbl = a["labelIt"] if lang == "it" else a["labelEn"]
        req = a["requirementsIt"] if lang == "it" else a["requirementsEn"]
        rec_tag = (
            '<span class="tag tag-ok">Consigliato</span>'
            if (a["recommended"] and lang == "it")
            else ('<span class="tag tag-ok">Recommended</span>' if a["recommended"] else f'<span class="tag">{esc(a["format"])}</span>')
        )
        cta_cls = "cta-link cta-primary" if a["recommended"] else "cta-link"
        dl_verb = "Scarica" if lang == "it" else "Download"
        verify_cmd = a["verifyCmdWindows"] if a["os"] == "windows" else a["verifyCmdLinux"]
        shell_lbl = "PowerShell SHA-256" if a["os"] == "windows" else "POSIX sha256sum"
        card = f"""      <div class="card" id="pkg-{esc(a['id'])}">
        <div class="card-head"><span>{esc(a['os'].upper())} · {esc(a['arch'])}</span>{rec_tag}</div>
        <h3 style="margin-top:0;">{esc(lbl)}</h3>
        <p class="muted" style="font-size:12.5px;">{esc(req)}</p>
        <p style="font-size:12px;"><strong>File:</strong> <code>{esc(a['fileName'])}</code> ({esc(a['sizeHuman'])})</p>
        <div class="hero-actions" style="margin-top:10px;margin-bottom:12px;">
          <a class="{cta_cls}" href="{esc(a['downloadUrl'])}">⬇ {dl_verb} ({esc(a['sizeHuman'])})</a>
        </div>
        <div class="cmd-block" style="margin-bottom:0;">
          <div class="cmd-top">
            <span>{shell_lbl}</span>
            <button class="ui-btn ui-btn-subtle" type="button" data-action="copy-code">Copy</button>
          </div>
          <pre><code>{esc(verify_cmd)}</code></pre>
        </div>
      </div>"""
        if a["os"] == "windows":
            win_cards.append(card)
        else:
            lnx_cards.append(card)

    w_head = "Pacchetti Pronti Windows 10 / 11 (x86_64 · Zero DLL Esterne)" if lang == "it" else "Ready-to-Use Windows 10 / 11 Packages (x86_64 · Zero External DLLs)"
    l_head = "Pacchetti Pronti Linux (x86_64 · Qualsiasi Distro + Nativo Synapse/Arch)" if lang == "it" else "Ready-to-Use Linux Packages (x86_64 · Any Distro + Native Synapse/Arch)"
    return (
        f'    <h3>{w_head}</h3>\n    <div class="grid-2">\n'
        + "\n".join(win_cards)
        + f'\n    </div>\n    <h3>{l_head}</h3>\n    <div class="grid-2">\n'
        + "\n".join(lnx_cards)
        + "\n    </div>"
    )


def render_sha256_table(rel: dict, lang: str) -> str:
    rows: list[str] = []
    for a in rel["artifacts"]:
        rows.append(
            f"""          <tr>
            <td><a href="{esc(a['downloadUrl'])}"><code>{esc(a['fileName'])}</code></a></td>
            <td>{esc(a['os'])} / {esc(a['arch'])}</td>
            <td>{esc(a['sizeHuman'])} (<code>{a['sizeBytes']}</code> B)</td>
            <td class="sha-digest"><code>{esc(a['sha256'])}</code></td>
          </tr>"""
        )
    th_file = "File Rilasciato" if lang == "it" else "Release Artifact"
    th_plat = "Piattaforma" if lang == "it" else "Platform"
    th_size = "Dimensione" if lang == "it" else "Size"
    meta_links = (
        f'<p style="font-size:12.5px;">Manifesto firmato: '
        f'<a href="{esc(rel["checksumsUrl"])}"><code>SHA256SUMS</code></a> · '
        f'<a href="{esc(rel["signatureUrl"])}"><code>SHA256SUMS.ed25519.sig</code></a> · '
        f'<a href="{esc(rel["publicKeyUrl"])}"><code>release-signing-ed25519.pub</code></a> · '
        f'<a href="{esc(rel["noticesUrl"])}"><code>THIRD-PARTY-NOTICES.txt</code></a> · '
        f'Commit sorgente: <code>{esc(rel["sourceCommit"][:12])}</code></p>'
        if lang == "it"
        else f'<p style="font-size:12.5px;">Signed release metadata: '
        f'<a href="{esc(rel["checksumsUrl"])}"><code>SHA256SUMS</code></a> · '
        f'<a href="{esc(rel["signatureUrl"])}"><code>SHA256SUMS.ed25519.sig</code></a> · '
        f'<a href="{esc(rel["publicKeyUrl"])}"><code>release-signing-ed25519.pub</code></a> · '
        f'<a href="{esc(rel["noticesUrl"])}"><code>THIRD-PARTY-NOTICES.txt</code></a> · '
        f'Source commit: <code>{esc(rel["sourceCommit"][:12])}</code></p>'
    )
    return f"""    {meta_links}
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{th_file}</th>
            <th>{th_plat}</th>
            <th>{th_size}</th>
            <th>SHA-256 Digest</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(rows)}
        </tbody>
      </table>
    </div>"""


def render_pubkey_verify(rel: dict, lang: str) -> str:
    pem = esc(rel["publicKeyPem"].strip())
    title = (
        "Verifica firma detached Ed25519 + SHA256SUMS (OpenSSL)"
        if lang == "it"
        else "Verify Ed25519 detached signature + SHA256SUMS (OpenSSL)"
    )
    return f"""    <div class="cmd-block">
      <div class="cmd-top">
        <span>{title}</span>
        <button class="ui-btn ui-btn-subtle" type="button" data-action="copy-code">Copy</button>
      </div>
      <pre><code>cat &lt;&lt;'EOF' &gt; release-signing-ed25519.pub
{pem}
EOF
openssl pkeyutl -verify -pubin -inkey release-signing-ed25519.pub \\
  -rawin -in SHA256SUMS -sigfile SHA256SUMS.ed25519.sig
sha256sum --ignore-missing -c SHA256SUMS</code></pre>
    </div>"""


def main() -> int:
    rel_path = ROOT / "data/continuity-releases.json"
    cap_path = ROOT / "data/continuity-capabilities.json"
    if not rel_path.is_file() or not cap_path.is_file():
        print("ERROR: missing data/continuity-releases.json or data/continuity-capabilities.json", file=sys.stderr)
        return 1

    rel = json.loads(rel_path.read_text(encoding="utf-8"))
    caps = json.loads(cap_path.read_text(encoding="utf-8"))

    targets = [
        ("continuity/index.html", "en", "index"),
        ("continuity/it/index.html", "it", "index"),
        ("continuity/downloads.html", "en", "downloads"),
        ("continuity/it/downloads.html", "it", "downloads"),
    ]
    updated = 0
    for rel_file, lang, kind in targets:
        p = ROOT / rel_file
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8")
        if kind == "index":
            txt = replace_block(txt, "CONTINUITY-HERO-DOWNLOADS", render_hero_downloads(rel, lang))
            txt = replace_block(txt, "CONTINUITY-CAPABILITIES-CHECKLIST", render_capabilities_checklist(caps, lang))
        elif kind == "downloads":
            txt = replace_block(txt, "CONTINUITY-DOWNLOAD-CARDS", render_download_cards(rel, lang))
            txt = replace_block(txt, "CONTINUITY-SHA256-TABLE", render_sha256_table(rel, lang))
            txt = replace_block(txt, "CONTINUITY-PUBKEY-VERIFY", render_pubkey_verify(rel, lang))
        p.write_text(txt, encoding="utf-8")
        updated += 1

    print(
        f"sync-continuity-releases=OK pages_synced={updated} "
        f"artifacts={len(rel['artifacts'])} capabilities={len(caps['capabilities'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
