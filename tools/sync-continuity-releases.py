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


def _anim_svg(kind: str, lang: str) -> str:
    it = lang == "it"
    if kind == "file-sharing":
        return f"""<svg viewBox="0 0 320 92" role="img" aria-label="Animated file chunk transfer with SHA-256 verification">
          <rect x="12" y="18" width="66" height="56" rx="6" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.4"/>
          <text x="45" y="43" text-anchor="middle" fill="var(--ink)" font-size="10" font-weight="600">Linux</text>
          <text x="45" y="57" text-anchor="middle" fill="var(--muted)" font-size="8.5">64 KiB</text>
          <line x1="80" y1="46" x2="240" y2="46" stroke="var(--border-strong)" stroke-width="1.5" stroke-dasharray="4 4"/>
          <g class="anim-glide">
            <rect x="82" y="34" width="38" height="24" rx="4" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1.3"/>
            <text x="101" y="49" text-anchor="middle" fill="var(--accent)" font-size="8.5" font-weight="600">FILE</text>
          </g>
          <rect x="242" y="18" width="66" height="56" rx="6" fill="var(--c4-core-bg)" stroke="var(--c4-core-stroke)" stroke-width="1.4"/>
          <text x="275" y="41" text-anchor="middle" fill="var(--ink)" font-size="10" font-weight="600">Win 11</text>
          <g class="anim-pop">
            <rect x="248" y="48" width="54" height="16" rx="3" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1"/>
            <text x="275" y="59" text-anchor="middle" fill="var(--ok)" font-size="7.5" font-weight="600">SHA-256 ✓</text>
          </g>
        </svg>"""
    if kind == "clipboard":
        copy_lbl = "Copia" if it else "Copy"
        paste_lbl = "Incolla ✓" if it else "Paste ✓"
        return f"""<svg viewBox="0 0 320 92" role="img" aria-label="Animated encrypted clipboard transfer">
          <rect x="12" y="18" width="66" height="56" rx="6" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.4"/>
          <text x="45" y="42" text-anchor="middle" fill="var(--ink)" font-size="9.5" font-weight="600">PC A</text>
          <text x="45" y="56" text-anchor="middle" fill="var(--accent)" font-size="8.5">{copy_lbl}</text>
          <line x1="80" y1="46" x2="240" y2="46" stroke="var(--border-strong)" stroke-width="1.5" stroke-dasharray="4 4"/>
          <g class="anim-glide">
            <rect x="82" y="34" width="44" height="24" rx="4" fill="var(--surface-elevated)" stroke="var(--info)" stroke-width="1.3"/>
            <text x="104" y="49" text-anchor="middle" fill="var(--info)" font-size="8" font-weight="600">memfd</text>
          </g>
          <rect x="242" y="18" width="66" height="56" rx="6" fill="var(--c4-core-bg)" stroke="var(--c4-core-stroke)" stroke-width="1.4"/>
          <text x="275" y="42" text-anchor="middle" fill="var(--ink)" font-size="9.5" font-weight="600">PC B</text>
          <g class="anim-pop">
            <text x="275" y="57" text-anchor="middle" fill="var(--ok)" font-size="8.5" font-weight="600">{paste_lbl}</text>
          </g>
        </svg>"""
    if kind == "activity-handoff":
        res_lbl = "Riprendi ✓" if it else "Resume ✓"
        return f"""<svg viewBox="0 0 320 92" role="img" aria-label="Animated activity handoff resuming at exact line">
          <rect x="12" y="14" width="76" height="64" rx="6" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.4"/>
          <rect x="20" y="24" width="42" height="5" rx="2" fill="var(--border-strong)"/>
          <rect x="20" y="36" width="60" height="8" rx="2" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1"/>
          <text x="50" y="43" text-anchor="middle" fill="var(--accent)" font-size="6.5" font-weight="600">L42 · rev</text>
          <rect x="20" y="51" width="48" height="5" rx="2" fill="var(--border-strong)"/>
          <line x1="90" y1="40" x2="230" y2="40" stroke="var(--border-strong)" stroke-width="1.4" stroke-dasharray="4 4"/>
          <g class="anim-glide">
            <rect x="92" y="29" width="40" height="22" rx="4" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1.2"/>
            <text x="112" y="43" text-anchor="middle" fill="var(--accent)" font-size="8" font-weight="600">L42</text>
          </g>
          <rect x="232" y="14" width="76" height="64" rx="6" fill="var(--c4-core-bg)" stroke="var(--c4-core-stroke)" stroke-width="1.4"/>
          <rect x="240" y="24" width="42" height="5" rx="2" fill="var(--border-strong)"/>
          <rect x="240" y="36" width="60" height="8" rx="2" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1"/>
          <text x="270" y="43" text-anchor="middle" fill="var(--ok)" font-size="6.5" font-weight="600">L42 · rev</text>
          <g class="anim-pop">
            <text x="270" y="64" text-anchor="middle" fill="var(--ok)" font-size="8" font-weight="600">{res_lbl}</text>
          </g>
        </svg>"""
    if kind == "input-sharing":
        return """<svg viewBox="0 0 320 92" role="img" aria-label="Animated mouse cursor crossing between two monitors">
          <rect x="22" y="16" width="134" height="60" rx="5" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.4"/>
          <rect x="164" y="16" width="134" height="60" rx="5" fill="var(--c4-core-bg)" stroke="var(--c4-core-stroke)" stroke-width="1.4"/>
          <line class="anim-seam" x1="160" y1="12" x2="160" y2="80" stroke="var(--accent)" stroke-width="3" stroke-linecap="round"/>
          <text x="89" y="34" text-anchor="middle" fill="var(--muted)" font-size="8.5">Monitor A</text>
          <text x="231" y="34" text-anchor="middle" fill="var(--muted)" font-size="8.5">Monitor B</text>
          <g class="anim-cursor">
            <path d="M 86 44 L 86 64 L 92 59 L 97 67 L 101 65 L 96 57 L 103 56 Z" fill="var(--accent)" stroke="var(--code-bg)" stroke-width="1"/>
          </g>
        </svg>"""
    if kind == "touch-and-display":
        focus_lbl = "Focus OK ✓" if it else "Focus Kept ✓"
        return f"""<svg viewBox="0 0 320 92" role="img" aria-label="Animated touch deck tap without stealing focus">
          <rect x="14" y="14" width="176" height="64" rx="5" fill="var(--c4-container-bg)" stroke="var(--ok)" stroke-width="1.6"/>
          <text x="102" y="42" text-anchor="middle" fill="var(--ink)" font-size="9.5" font-weight="600">Main Window</text>
          <text x="102" y="57" text-anchor="middle" fill="var(--ok)" font-size="8.5" font-weight="600">{focus_lbl}</text>
          <rect x="206" y="20" width="100" height="52" rx="6" fill="var(--surface-elevated)" stroke="var(--c4-container-stroke)" stroke-width="1.4"/>
          <text x="256" y="33" text-anchor="middle" fill="var(--muted)" font-size="7.5">Touch Deck</text>
          <rect x="220" y="40" width="28" height="22" rx="3" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1"/>
          <rect x="258" y="40" width="34" height="22" rx="3" fill="var(--bg)" stroke="var(--border-strong)" stroke-width="1"/>
          <circle class="anim-ripple" cx="234" cy="51" r="4" fill="none" stroke="var(--accent)" stroke-width="1.8"/>
        </svg>"""
    if kind == "mobile-roadmap":
        return """<svg viewBox="0 0 320 92" role="img" aria-label="Animated phone document scan sent to desktop">
          <rect x="22" y="14" width="46" height="64" rx="7" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.4"/>
          <rect x="30" y="24" width="30" height="40" rx="2" fill="var(--bg)" stroke="var(--border-strong)" stroke-width="1"/>
          <line class="anim-scan" x1="31" y1="24" x2="59" y2="24" stroke="var(--accent)" stroke-width="2"/>
          <line x1="72" y1="46" x2="232" y2="46" stroke="var(--border-strong)" stroke-width="1.4" stroke-dasharray="4 4"/>
          <g class="anim-glide">
            <rect x="74" y="34" width="34" height="24" rx="4" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1.2"/>
            <text x="91" y="49" text-anchor="middle" fill="var(--accent)" font-size="8" font-weight="600">PDF</text>
          </g>
          <rect x="234" y="18" width="68" height="56" rx="6" fill="var(--c4-core-bg)" stroke="var(--c4-core-stroke)" stroke-width="1.4"/>
          <text x="268" y="43" text-anchor="middle" fill="var(--ink)" font-size="9.5" font-weight="600">Desktop</text>
          <g class="anim-pop">
            <text x="268" y="57" text-anchor="middle" fill="var(--ok)" font-size="8" font-weight="600">M10 Plan</text>
          </g>
        </svg>"""
    if kind == "privacy-and-grants":
        return """<svg viewBox="0 0 320 92" role="img" aria-label="Animated QR pairing scan and capability grant switches">
          <rect x="18" y="16" width="58" height="58" rx="4" fill="var(--surface-elevated)" stroke="var(--border-strong)" stroke-width="1.3"/>
          <rect x="24" y="22" width="16" height="16" fill="var(--ink)"/>
          <rect x="54" y="22" width="16" height="16" fill="var(--ink)"/>
          <rect x="24" y="52" width="16" height="16" fill="var(--ink)"/>
          <rect x="44" y="42" width="10" height="10" fill="var(--ink)"/>
          <rect x="58" y="56" width="10" height="10" fill="var(--ink)"/>
          <line class="anim-scan" x1="18" y1="22" x2="76" y2="22" stroke="var(--accent)" stroke-width="2"/>
          <rect x="98" y="34" width="64" height="24" rx="12" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1.2"/>
          <text x="130" y="49" text-anchor="middle" fill="var(--ok)" font-size="8.5" font-weight="600">SAS ✓</text>
          <text x="184" y="29" fill="var(--muted)" font-size="8.5">files</text>
          <rect x="244" y="19" width="32" height="14" rx="7" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1"/>
          <circle class="anim-toggle" cx="252" cy="26" r="5" fill="var(--ok)"/>
          <text x="184" y="50" fill="var(--muted)" font-size="8.5">handoff</text>
          <rect x="244" y="40" width="32" height="14" rx="7" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1"/>
          <circle class="anim-toggle" cx="252" cy="47" r="5" fill="var(--ok)"/>
          <text x="184" y="71" fill="var(--muted)" font-size="8.5">clip</text>
          <rect x="244" y="61" width="32" height="14" rx="7" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1"/>
          <circle class="anim-toggle" cx="252" cy="68" r="5" fill="var(--accent)"/>
        </svg>"""
    return """<svg viewBox="0 0 320 92" role="img" aria-label="Animated reactive JSON SDK event stream into SYC4 hub">
      <rect x="18" y="14" width="52" height="18" rx="4" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.2"/>
      <text x="44" y="26" text-anchor="middle" fill="var(--ink)" font-size="8.5">IDE</text>
      <rect x="18" y="38" width="52" height="18" rx="4" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.2"/>
      <text x="44" y="50" text-anchor="middle" fill="var(--ink)" font-size="8.5">PDF</text>
      <rect x="18" y="62" width="52" height="18" rx="4" fill="var(--c4-container-bg)" stroke="var(--c4-container-stroke)" stroke-width="1.2"/>
      <text x="44" y="74" text-anchor="middle" fill="var(--ink)" font-size="8.5">Media</text>
      <line x1="72" y1="23" x2="152" y2="46" stroke="var(--border-strong)" stroke-width="1.2"/>
      <line x1="72" y1="47" x2="152" y2="46" stroke="var(--border-strong)" stroke-width="1.2"/>
      <line x1="72" y1="71" x2="152" y2="46" stroke="var(--border-strong)" stroke-width="1.2"/>
      <circle class="anim-dot" cx="76" cy="23" r="3" fill="var(--accent)"/>
      <circle class="anim-dot-d2" cx="76" cy="47" r="3" fill="var(--info)"/>
      <circle class="anim-dot-d3" cx="76" cy="71" r="3" fill="var(--ok)"/>
      <rect x="156" y="22" width="84" height="48" rx="8" fill="var(--c4-core-bg)" stroke="var(--c4-core-stroke)" stroke-width="1.5"/>
      <text x="198" y="43" text-anchor="middle" fill="var(--ink)" font-size="9.5" font-weight="600">SYC4 SDK</text>
      <text x="198" y="57" text-anchor="middle" fill="var(--ok)" font-size="8">0-fork/min</text>
      <rect x="256" y="34" width="46" height="24" rx="4" fill="var(--surface-elevated)" stroke="var(--info)" stroke-width="1.2"/>
      <text x="279" y="49" text-anchor="middle" fill="var(--info)" font-size="8">JSON</text>
    </svg>"""


def render_core_capability_cards(lang: str) -> str:
    if lang == "it":
        cards = [
            ("file-sharing", "CONT-01 · file-stream/v2", "tag-ok", "M05 Verificato",
             "Trasferimento File e Cartelle a Flusso",
             "Streaming a memoria costante (64 KiB) verificato a 24 MiB bidirezionali (~1,2 MiB delta RSS) con ripresa <code>.part</code>, guardia spazio libero, alberi ricorsivi, verifica SHA-256 e permesso <code>files</code> M04."),
            ("clipboard", "CONT-02 · clipboard/v1", "tag-amber", "Parziale · M06 Next",
             "Appunti Sigillati",
             "Invio e ricezione manuale sigillati (<code>memfd</code>) su ChaCha20-Poly1305 senza file temporanei. La sincronizzazione automatica continua multi-MIME su consenso (<code>clipboard-sync/v2</code>) è prevista in <code>M06</code>."),
            ("activity-handoff", "CONT-03 · activity-handoff/v2", "tag-ok", "M07 Verificato",
             "Activity Handoff al Punto Esatto",
             "Riprendi documenti, file sorgente o media alla stessa revisione, pagina, riga/colonna, selezione o minuto con handler locali dichiarativi (non-shell) e controllo conflitti. Verificato <code>linux-vs-portable</code> e <code>linux-vs-windows-wine</code>."),
            ("input-sharing", "CONT-04 · input-sharing/v1", "tag-amber", "Parziale · M08 Topologia",
             "Controllo Tastiera e Mouse",
             "Ricevitore in modalità protetta (<code>--crypto-mode required</code>) corretto in <code>M01</code>; Wayland <code>libei</code> / portali XDG e interoperabilità Deskflow 1.27+ disponibili con rilascio tasti in 2 s. Topologia bordi multi-monitor in <code>M08</code>."),
            ("touch-and-display", "SYN-04 vs CONT-05", "tag-info", "Hardware vs Wireless",
             "Dashboard Touch &amp; Schermo Esteso Wireless",
             "La <strong>Dashboard Touch Ausiliaria</strong> (<code>SYN-04</code>) funziona già oggi su monitor touch collegati senza furto di focus. Lo schermo esteso virtuale wireless (<code>CONT-05</code>, PipeWire + VAAPI/Vulkan) è progettato separatamente per <code>M11</code>."),
            ("mobile-roadmap", "CONT-07..14 · M10", "", "Pianificata",
             "Companion Android e Limiti iOS",
             "Android è il companion mobile prioritario (<code>M10</code>) per pairing QR, file, scansione documenti (<code>CONT-09</code>), notifiche e squillo. Le restrizioni API di iOS limitano inoltro SMS, hotspot e mirroring."),
            ("privacy-and-grants", "SYN-01 · M04", "tag-ok", "Fail-Closed",
             "Pairing QR e 8 Permessi per Dispositivo",
             "Associazione tramite QR <code>synapse://pair/v1</code> (ISO/IEC 18004, verificato contro <code>libqrencode</code>) e 8 permessi indipendenti per peer: <code>files</code>, <code>clipboard</code>, <code>clipboard-sync</code>, <code>handoff</code>, <code>input</code>, <code>media</code>, <code>ring</code> e <code>ai-agent</code>."),
            ("roadmap-and-sdk", "SYN-03 &amp; SYN-05", "tag-ok", "M03 + M07",
             "SDK Pubblico C17 Handoff &amp; IPC Reattivo",
             "SDK C17 zero-dipendenze (<code>include/synapse/continuity_handoff_sdk.h</code>) per editor e IDE terzi, abbinato all'IPC reattivo 0-fork/min <code>snapshot</code>/<code>watch</code> (<code>M03</code>) e al permesso <code>ai-agent</code> (<code>M04</code>)."),
        ]
    else:
        cards = [
            ("file-sharing", "CONT-01 · file-stream/v2", "tag-ok", "M05 Verified",
             "Streaming File &amp; Directory Transfer",
             "Constant-memory 64 KiB chunk streaming verified at 24 MiB bidirectional (~1.2 MiB RSS delta) with <code>.part</code> resume, free-space guard, recursive directory trees, SHA-256 verification, and M04 <code>files</code> grant."),
            ("clipboard", "CONT-02 · clipboard/v1", "tag-amber", "Partial · M06 Next",
             "Sealed Clipboard Transfer",
             "Manual sealed-<code>memfd</code> clipboard send/receive works today over ChaCha20-Poly1305 with zero temp files. Automatic opt-in multi-MIME continuous sync (<code>clipboard-sync/v2</code>) is scheduled in <code>M06</code>."),
            ("activity-handoff", "CONT-03 · activity-handoff/v2", "tag-ok", "M07 Verified",
             "Activity Handoff at the Exact Spot",
             "Resume documents, source files, or media at the exact revision, page, cursor line/column, selection, or timestamp via declarative local non-shell handlers and explicit conflict prompts. Verified <code>linux-vs-portable</code> and <code>linux-vs-windows-wine</code>."),
            ("input-sharing", "CONT-04 · input-sharing/v1", "tag-amber", "Partial · M08 Topology",
             "Keyboard &amp; Pointer Control",
             "Protected-mode (<code>--crypto-mode required</code>) receiver fixed in <code>M01</code>; Wayland <code>libei</code> / XDG portals and Deskflow 1.27+ interop are available with 2-second key release. Multi-monitor edge topology lands in <code>M08</code>."),
            ("touch-and-display", "SYN-04 vs CONT-05", "tag-info", "Hardware vs Wireless",
             "Auxiliary Touch Deck &amp; Wireless Display",
             "The attached non-activating <strong>Auxiliary Touch Deck</strong> (<code>SYN-04</code>) works today without stealing focus from fullscreen apps. Wireless virtual extended display streaming (<code>CONT-05</code>, PipeWire + VAAPI/Vulkan) is designed separately for <code>M11</code>."),
            ("mobile-roadmap", "CONT-07..14 · M10", "", "Planned",
             "Android Companion &amp; iOS Limits",
             "Android is the priority mobile companion (<code>M10</code>) for QR pairing, files, photo/document scan (<code>CONT-09</code>), notifications, and locator ring. Platform API restrictions on iOS limit SMS relay, hotspot control, and mirroring."),
            ("privacy-and-grants", "SYN-01 · M04", "tag-ok", "Fail-Closed",
             "QR Pairing &amp; 8 Per-Peer Capability Grants",
             "Pair via <code>synapse://pair/v1</code> QR codes (ISO/IEC 18004, verified against <code>libqrencode</code>) and manage 8 independent per-peer grants: <code>files</code>, <code>clipboard</code>, <code>clipboard-sync</code>, <code>handoff</code>, <code>input</code>, <code>media</code>, <code>ring</code>, and <code>ai-agent</code>."),
            ("roadmap-and-sdk", "SYN-03 &amp; SYN-05", "tag-ok", "M03 + M07",
             "Public C17 Handoff SDK &amp; Reactive IPC",
             "Zero-dependency C17 SDK (<code>include/synapse/continuity_handoff_sdk.h</code>) for third-party editors/IDEs, paired with the <code>M03</code> 0-fork/min <code>snapshot</code>/<code>watch</code> IPC and <code>M04</code> <code>ai-agent</code> consent grant."),
        ]
    out: list[str] = ['    <div class="grid-2">']
    for cid, meta, tag_cls, tag_txt, title, body in cards:
        cls = f"tag {tag_cls}" if tag_cls else "tag"
        out.append(
            f"""      <div class="card" id="{cid}">
        <div class="cap-anim">{_anim_svg(cid, lang)}</div>
        <div class="card-head"><span>{meta}</span><span class="{cls}">{tag_txt}</span></div>
        <h3 style="margin-top:0;">{title}</h3>
        <p class="muted" style="margin-bottom:0;">{body}</p>
      </div>"""
        )
    out.append("    </div>")
    return "\n".join(out)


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
            txt = replace_block(txt, "CONTINUITY-CORE-CARDS", render_core_capability_cards(lang))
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
