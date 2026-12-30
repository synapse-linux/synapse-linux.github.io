#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Synchronize /continuity/ (EN + IT) HTML pages from verified JSON contracts:
  - data/continuity-releases.json     (synapse.continuity.releases/v1)
  - data/continuity-capabilities.json (synapse.continuity.capabilities/v1)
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


def platform_badge(state: str, lang: str) -> str:
    labels_en = {
        "ready": ("tag-ok", "✓ Ready"),
        "core-ready": ("tag-info", "● Core Ready"),
        "adapter-ready": ("tag-info", "● Adapter Ready"),
        "partial": ("tag-amber", "◐ Partial"),
        "in-development": ("tag-amber", "◐ In Dev"),
        "planned": ("", "○ Planned"),
        "n/a": ("", "— Desktop Only"),
    }
    labels_it = {
        "ready": ("tag-ok", "✓ Pronta"),
        "core-ready": ("tag-info", "● Core Pronto"),
        "adapter-ready": ("tag-info", "● Adapter Pronto"),
        "partial": ("tag-amber", "◐ Parziale"),
        "in-development": ("tag-amber", "◐ In Sviluppo"),
        "planned": ("", "○ Pianificata"),
        "n/a": ("", "— Solo Desktop"),
    }
    cls, txt = (labels_it if lang == "it" else labels_en).get(state, ("", state))
    extra = f" {cls}" if cls else ""
    return f'<span class="tag{extra}">{esc(txt)}</span>'


def status_badge(status: str, lang: str) -> str:
    if status == "ready":
        lbl = "✓ PRONTA ORA" if lang == "it" else "✓ READY NOW"
        return f'<span class="tag tag-ok"><span class="tag-dot" aria-hidden="true"></span>{lbl}</span>'
    if status == "in-development":
        lbl = "◐ DA SVILUPPARE · DESKTOP" if lang == "it" else "◐ IN ROADMAP · DESKTOP"
        return f'<span class="tag tag-amber"><span class="tag-dot" aria-hidden="true"></span>{lbl}</span>'
    lbl = "○ PIANIFICATA · MOBILE" if lang == "it" else "○ PLANNED · MOBILE"
    return f'<span class="tag">{lbl}</span>'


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
    ready = int(s["ready"])
    dev = int(s["inDevelopmentDesktop"])
    planned = int(s["plannedMobile"])
    pct_ready = round((ready / total) * 100, 1)
    pct_dev = round((dev / total) * 100, 1)
    pct_plan = round(100.0 - pct_ready - pct_dev, 1)

    if lang == "it":
        prog_title = f"Avanzamento Suite Completa Multi-Dispositivo: <strong>{ready} / {total} Capacità Pronte</strong> ({dev} in sviluppo Desktop · {planned} pianificate Companion Mobile)"
        btn_all = f"Tutte ({total})"
        btn_ready = f"Già Pronte ({ready})"
        btn_dev = f"Da Fare · Desktop ({dev})"
        btn_plan = f"Pianificate · Mobile ({planned})"
        cnt_tpl = "Visualizzate {shown} / {total} capacità"
        cnt_init = f"Visualizzate {total} / {total} capacità"
        th_cap = "Capacità &amp; Contratto JSON"
        th_state = "Stato Suite"
    else:
        prog_title = f"Complete Cross-Device Suite Progress: <strong>{ready} / {total} Capabilities Ready Today</strong> ({dev} Desktop in Development · {planned} Mobile Companion Planned)"
        btn_all = f"All ({total})"
        btn_ready = f"Ready Today ({ready})"
        btn_dev = f"In Development · Desktop ({dev})"
        btn_plan = f"Planned · Mobile ({planned})"
        cnt_tpl = "Showing {shown} / {total} capabilities"
        cnt_init = f"Showing {total} / {total} capabilities"
        th_cap = "Capability &amp; Versioned Contract"
        th_state = "Suite Status"

    rows: list[str] = []
    for c in caps_doc["capabilities"]:
        cid = int(c["id"])
        st = c["status"]
        title = c["titleIt"] if lang == "it" else c["titleEn"]
        desc = c["summaryIt"] if lang == "it" else c["summaryEn"]
        plats = c["platforms"]
        rows.append(
            f"""            <tr class="cap-check-row" data-cap-status="{esc(st)}" id="cap-{cid:02d}">
              <td><code>#{cid:02d}</code></td>
              <td>
                <strong>{esc(title)}</strong><br>
                <code>{esc(c['contract'])}</code>
                <div class="muted" style="margin-top:4px;font-size:12px;">{esc(desc)}</div>
              </td>
              <td>{status_badge(st, lang)}</td>
              <td>{platform_badge(plats['linux'], lang)}</td>
              <td>{platform_badge(plats['windows'], lang)}</td>
              <td>{platform_badge(plats['macos'], lang)}</td>
              <td>{platform_badge(plats['mobile'], lang)}</td>
            </tr>"""
        )

    rows_html = "\n".join(rows)
    return f"""    <div class="cap-progress-wrap">
      <div class="cap-progress-head">
        <span>{prog_title}</span>
        <span><code>schema: {esc(caps_doc['schema'])}</code></span>
      </div>
      <div class="cap-progress-bar" role="img" aria-label="{ready} ready, {dev} in development, {planned} planned out of {total}">
        <span class="cap-seg-ready" style="width:{pct_ready}%"></span>
        <span class="cap-seg-dev" style="width:{pct_dev}%"></span>
        <span class="cap-seg-planned" style="width:{pct_plan}%"></span>
      </div>
    </div>

    <div class="cap-filter-bar" role="toolbar" aria-label="Filter continuity capabilities">
      <div class="cap-filter-pills">
        <button class="ui-btn" type="button" data-cap-filter="all" aria-pressed="true">{btn_all}</button>
        <button class="ui-btn" type="button" data-cap-filter="ready" aria-pressed="false">{btn_ready}</button>
        <button class="ui-btn" type="button" data-cap-filter="in-development" aria-pressed="false">{btn_dev}</button>
        <button class="ui-btn" type="button" data-cap-filter="planned" aria-pressed="false">{btn_plan}</button>
      </div>
      <span id="cap-visible-count" class="muted" style="font-size:12px;" data-count-template="{cnt_tpl}">{cnt_init}</span>
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>{th_cap}</th>
            <th>{th_state}</th>
            <th>Linux</th>
            <th>Windows 10/11</th>
            <th>macOS 13+</th>
            <th>Mobile</th>
          </tr>
        </thead>
        <tbody>
{rows_html}
        </tbody>
      </table>
    </div>"""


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
            <td><code>{esc(a['sha256'])}</code></td>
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
