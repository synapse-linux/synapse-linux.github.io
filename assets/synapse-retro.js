/* SPDX-License-Identifier: MIT
 * synapse-retro-ui/v1 -- Clear, predictable client-side behaviors:
 *  - Dark / Light theme toggle (button or Command Palette)
 *  - Pre-release testing steps switch (inline switch or Command Palette)
 *  - Global Command Palette (Ctrl+K / Cmd+K / Search button; arrows + Enter + Esc)
 *  - Reliable Copy-to-Clipboard with non-HTTPS fallback
 *  - Click-to-zoom lightbox on verified screenshots
 *  - Data-driven searchable ecosystem catalog (ecosystem.html)
 */
(function () {
  "use strict";

  const root = document.documentElement;
  const THEME_KEY = "synapse.retro.theme";
  const MATURITY_KEY = "synapse.retro.maturity";

  const ICON_SUN =
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">' +
    '<circle cx="8" cy="8" r="3"/><path d="M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2M3.4 3.4l1.4 1.4M11.2 11.2l1.4 1.4M12.6 3.4l-1.4 1.4M4.8 11.2l-1.4 1.4"/>' +
    "</svg>";
  const ICON_MOON =
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">' +
    '<path d="M13 9.7A5.5 5.5 0 0 1 6.3 3a5.5 5.5 0 1 0 6.7 6.7Z"/>' +
    "</svg>";
  const ICON_COPY =
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">' +
    '<rect x="5.5" y="5.5" width="8" height="8" rx="1.5"/><path d="M3.5 10.5h-1a1 1 0 0 1-1-1v-7a1 1 0 0 1 1-1h7a1 1 0 0 1 1 1v1"/>' +
    "</svg>";
  const ICON_CHECK =
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">' +
    '<path d="M3 8.5 6.5 12 13 4.5"/>' +
    "</svg>";

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* 1. Theme state (Amber Phosphor Dark default) */
  function applyTheme(theme) {
    const chosen = theme === "light" ? "light" : "dark";
    root.setAttribute("data-theme", chosen);
    document.querySelectorAll("[data-action='toggle-theme']").forEach((btn) => {
      btn.innerHTML = (chosen === "dark" ? ICON_MOON : ICON_SUN) +
        "<span>" + (chosen === "dark" ? "Dark" : "Light") + "</span>";
      btn.setAttribute("aria-pressed", String(chosen === "light"));
      btn.setAttribute("title", chosen === "dark" ? "Switch to light theme" : "Switch to dark theme");
    });
  }

  function toggleTheme() {
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
  }

  /* 2. Pre-release vs GA preview switch */
  function applyMaturity(mode) {
    const showPre = mode !== "ga";
    root.setAttribute("data-maturity-view", showPre ? "pre-release" : "ga");
    document.querySelectorAll("[data-action='toggle-maturity']").forEach((btn) => {
      btn.setAttribute("aria-checked", String(showPre));
      const label = btn.querySelector("[data-switch-label]");
      if (label) {
        label.textContent = showPre ? "Pre-release steps: Shown" : "GA preview: Hidden";
      }
    });
  }

  function toggleMaturity() {
    const next = root.getAttribute("data-maturity-view") === "ga" ? "pre-release" : "ga";
    localStorage.setItem(MATURITY_KEY, next);
    applyMaturity(next);
  }

  applyTheme(localStorage.getItem(THEME_KEY) || "dark");
  applyMaturity(localStorage.getItem(MATURITY_KEY) || "pre-release");

  /* Adapt shortcut badge on macOS vs Linux/Windows */
  const isMac = /Mac|iPhone|iPad/i.test(navigator.platform || navigator.userAgent || "");
  document.querySelectorAll("[data-mod-key]").forEach((el) => {
    el.textContent = isMac ? "⌘K" : "Ctrl K";
  });

  /* 3. Reliable clipboard copy */
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).catch(() => fallbackCopy(text));
    }
    return Promise.resolve(fallbackCopy(text));
  }

  function fallbackCopy(text) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } finally { ta.remove(); }
  }

  /* 4. Global Command Palette (Ctrl+K / Cmd+K / Search button) */
  const siteRoot = root.getAttribute("data-site-root") || "";

  const PAGE_SUBS = {
    "index.html": "Architecture summary, captures, and directory",
    "layers.html": "ADR B0 (OCI + bootc + composefs) and Layer <-> Docker conversion",
    "install-manual.html": "Step-by-step installation, OOBE screenshots, pre-release tests",
    "ecosystem.html": "Searchable catalog of first-party components and contracts",
    "hardware.html": "MacBook9,1, Strix Halo (Bosgame M5, Flow Z13-KJP), DGX Spark & ARM (AArch64) roadmap",
    "template-spec.html": "Shared synapse-retro-ui/v1 contract for sub-sites",
    "continuity/index.html": "Synapse Continuity: 24-capability interactive matrix, two-device selector & downloads",
    "continuity/downloads.html": "Verified Windows 10/11 & Linux packages with SHA-256 checksums",
    "continuity/security.html": "SYC4 Ed25519 + X25519 + ChaCha20-Poly1305 trust & consent model",
    "continuity/manual.html": "2-minute pairing walkthrough, LAN firewall rules, and JSON CLI"
  };

  function collectNavPages() {
    const out = [];
    document.querySelectorAll(".nav-links a[href]").forEach((a) => {
      const href = a.getAttribute("href") || "";
      const title = a.textContent.trim().replace(/\s*↗$/, "");
      const isExt = /^https?:\/\//i.test(href);
      out.push({
        title: title,
        sub: PAGE_SUBS[href] || (isExt ? "Open external link" : href),
        kind: isExt ? "External" : "Page",
        url: href
      });
    });
    return out;
  }

  let paletteItems = [];
  let ecosystemCache = null;
  let paletteBackdrop = null;
  let paletteInput = null;
  let paletteList = null;
  let activeIndex = 0;
  let filteredItems = [];

  function collectPageSections() {
    const sections = [];
    document.querySelectorAll("main h2[id], main article[id], main section[id]").forEach((el) => {
      const heading = el.matches("h2") ? el : el.querySelector("h2, .step-title, .prerelease-banner");
      const title = heading ? heading.textContent.trim().replace(/\s+/g, " ") : el.id;
      if (title) {
        sections.push({
          title: title,
          sub: "Jump to section on this page",
          kind: "Section",
          action: () => {
            el.scrollIntoView({ behavior: "smooth", block: "start" });
            history.replaceState(null, "", "#" + el.id);
          }
        });
      }
    });
    return sections;
  }

  function buildPaletteItems() {
    const actions = [
      {
        title: "Switch color theme (Dark / Light)",
        sub: "Current: " + (root.getAttribute("data-theme") === "dark" ? "Amber Phosphor Dark" : "Technical Paper Light"),
        kind: "Action",
        action: toggleTheme
      },
      {
        title: "Toggle pre-release testing steps",
        sub: "Current: " + (root.getAttribute("data-maturity-view") === "ga" ? "Hidden (GA Preview)" : "Visible (Pre-release)"),
        kind: "Action",
        action: toggleMaturity
      }
    ];
    const comps = (ecosystemCache || []).map((c) => ({
      title: c.name,
      sub: c.group + " · " + c.contract + " — " + c.role,
      kind: "Component",
      url: siteRoot + "ecosystem.html?q=" + encodeURIComponent(c.name)
    }));
    paletteItems = [...collectNavPages(), ...collectPageSections(), ...actions, ...comps];
  }

  function ensurePaletteDom() {
    if (paletteBackdrop) return;
    paletteBackdrop = document.createElement("div");
    paletteBackdrop.className = "palette-backdrop";
    paletteBackdrop.hidden = true;
    paletteBackdrop.innerHTML =
      '<div class="palette-dialog" role="dialog" aria-modal="true" aria-label="Quick navigation and commands">' +
        '<div class="palette-input-row">' +
          '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">' +
            '<circle cx="7" cy="7" r="4.8"/><path d="m11 11 3.2 3.2"/>' +
          "</svg>" +
          '<input type="search" placeholder="Search pages, sections, components, or actions..." autocomplete="off" spellcheck="false">' +
          "<kbd>Esc</kbd>" +
        "</div>" +
        '<ul class="palette-list" role="listbox"></ul>' +
        '<div class="palette-foot">' +
          '<span><kbd>↑</kbd><kbd>↓</kbd> navigate</span>' +
          '<span><kbd>Enter</kbd> open</span>' +
          '<span><kbd>Esc</kbd> close</span>' +
        "</div>" +
      "</div>";
    document.body.appendChild(paletteBackdrop);
    paletteInput = paletteBackdrop.querySelector("input");
    paletteList = paletteBackdrop.querySelector(".palette-list");

    paletteBackdrop.addEventListener("click", (e) => {
      if (e.target === paletteBackdrop) closePalette();
    });
    paletteInput.addEventListener("input", () => {
      activeIndex = 0;
      renderPalette();
    });
    paletteInput.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (filteredItems.length) {
          activeIndex = (activeIndex + 1) % filteredItems.length;
          renderPalette();
        }
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (filteredItems.length) {
          activeIndex = (activeIndex - 1 + filteredItems.length) % filteredItems.length;
          renderPalette();
        }
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (filteredItems[activeIndex]) executePaletteItem(filteredItems[activeIndex]);
      } else if (e.key === "Escape") {
        e.preventDefault();
        closePalette();
      }
    });
  }

  function renderPalette() {
    const q = (paletteInput.value || "").trim().toLowerCase();
    filteredItems = paletteItems.filter((item) => {
      if (!q) return item.kind !== "Component";
      return (item.title + " " + item.sub + " " + item.kind).toLowerCase().includes(q);
    }).slice(0, 14);

    if (activeIndex >= filteredItems.length) activeIndex = 0;
    paletteList.textContent = "";

    if (!filteredItems.length) {
      const empty = document.createElement("li");
      empty.className = "palette-empty";
      empty.textContent = "No matching pages, components, or actions.";
      paletteList.appendChild(empty);
      return;
    }

    filteredItems.forEach((item, idx) => {
      const li = document.createElement("li");
      li.className = "palette-item";
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", String(idx === activeIndex));
      li.innerHTML =
        '<div class="palette-item-main">' +
          '<span class="palette-item-title">' + escapeHtml(item.title) + "</span>" +
          '<span class="palette-item-sub">' + escapeHtml(item.sub) + "</span>" +
        "</div>" +
        '<span class="palette-item-kind">' + escapeHtml(item.kind) + "</span>";
      li.addEventListener("mouseenter", () => {
        activeIndex = idx;
        paletteList.querySelectorAll(".palette-item").forEach((el, i) => {
          el.setAttribute("aria-selected", String(i === activeIndex));
        });
      });
      li.addEventListener("click", () => executePaletteItem(item));
      paletteList.appendChild(li);
      if (idx === activeIndex) {
        li.scrollIntoView({ block: "nearest" });
      }
    });
  }

  function executePaletteItem(item) {
    closePalette();
    if (typeof item.action === "function") {
      item.action();
    } else if (item.url) {
      window.location.href = item.url;
    }
  }

  function openPalette() {
    ensurePaletteDom();
    buildPaletteItems();
    paletteBackdrop.hidden = false;
    paletteInput.value = "";
    activeIndex = 0;
    renderPalette();
    paletteInput.focus();

    if (ecosystemCache === null) {
      fetch(siteRoot + "data/ecosystem.json")
        .then((r) => (r.ok ? r.json() : null))
        .then((doc) => {
          ecosystemCache = (doc && doc.components) ? doc.components : [];
          if (!paletteBackdrop.hidden) {
            buildPaletteItems();
            renderPalette();
          }
        })
        .catch(() => { ecosystemCache = []; });
    }
  }

  function closePalette() {
    if (paletteBackdrop) paletteBackdrop.hidden = true;
  }

  /* 5. Screenshot click-to-zoom lightbox */
  let lightbox = null;
  function openLightbox(img) {
    if (!lightbox) {
      lightbox = document.createElement("div");
      lightbox.className = "lightbox-backdrop";
      lightbox.hidden = true;
      lightbox.innerHTML =
        '<img alt="">' +
        '<div class="lightbox-bar"><span data-lb-caption></span><button class="ui-btn ui-btn-subtle" type="button" data-action="close-lightbox">Close <kbd>Esc</kbd></button></div>';
      document.body.appendChild(lightbox);
      lightbox.addEventListener("click", (e) => {
        if (e.target === lightbox || e.target.closest("[data-action='close-lightbox']")) {
          lightbox.hidden = true;
        }
      });
    }
    const lbImg = lightbox.querySelector("img");
    const lbCap = lightbox.querySelector("[data-lb-caption]");
    lbImg.src = img.currentSrc || img.src;
    lbImg.alt = img.alt || "";
    const fig = img.closest("figure");
    const cap = fig ? fig.querySelector("figcaption") : null;
    lbCap.textContent = cap ? cap.textContent.trim() : img.alt;
    lightbox.hidden = false;
  }

  /* Global click handler */
  document.addEventListener("click", (event) => {
    const img = event.target.closest(".capture-frame img");
    if (img) {
      openLightbox(img);
      return;
    }

    const btn = event.target.closest("button");
    if (!btn) return;

    if (btn.dataset.action === "toggle-theme") {
      toggleTheme();
    } else if (btn.dataset.action === "toggle-maturity") {
      toggleMaturity();
    } else if (btn.dataset.action === "open-palette") {
      openPalette();
    } else if (btn.dataset.action === "copy-code") {
      const block = btn.closest(".cmd-block");
      const code = block ? block.querySelector("pre code") : null;
      if (!code) return;
      const text = code.textContent.replace(/^\$\s?/gm, "");
      copyText(text).then(() => {
        btn.classList.add("ui-btn-copied");
        btn.innerHTML = ICON_CHECK + "<span>Copied</span>";
        setTimeout(() => {
          btn.classList.remove("ui-btn-copied");
          btn.innerHTML = ICON_COPY + "<span>Copy</span>";
        }, 1500);
      });
    }
  });

  /* Standard, predictable keyboard shortcuts: Ctrl/Cmd+K, `/` (search), and Esc */
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (paletteBackdrop && !paletteBackdrop.hidden) {
        closePalette();
      } else {
        openPalette();
      }
      return;
    }
    if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey) {
      const tag = (event.target && event.target.tagName) ? event.target.tagName.toLowerCase() : "";
      if (tag !== "input" && tag !== "textarea" && tag !== "select") {
        event.preventDefault();
        const pageSearch = document.getElementById("eco-search");
        if (pageSearch) {
          pageSearch.focus();
        } else {
          openPalette();
        }
      }
      return;
    }
    if (event.key === "Escape") {
      if (lightbox && !lightbox.hidden) {
        lightbox.hidden = true;
      } else if (paletteBackdrop && !paletteBackdrop.hidden) {
        closePalette();
      }
    }
  });

  /* Populate copy button icons cleanly */
  document.querySelectorAll("button[data-action='copy-code']").forEach((btn) => {
    btn.innerHTML = ICON_COPY + "<span>Copy</span>";
  });

  /* 6. Data-driven ecosystem table (ecosystem.html) */
  const ecoBody = document.getElementById("ecosystem-tbody");
  if (ecoBody) {
    const searchInput = document.getElementById("eco-search");
    const groupSelect = document.getElementById("eco-group");
    const statusEl = document.getElementById("eco-status");
    let items = [];

    const params = new URLSearchParams(window.location.search);
    if (params.get("q") && searchInput) {
      searchInput.value = params.get("q");
    }

    function render() {
      const q = (searchInput ? searchInput.value : "").trim().toLowerCase();
      const grp = groupSelect ? groupSelect.value : "all";
      const filtered = items.filter((item) => {
        if (grp !== "all" && item.group !== grp) return false;
        if (!q) return true;
        const hay = [item.name, item.group, item.stack, item.license, item.role, item.contract].join(" ").toLowerCase();
        return hay.includes(q);
      });
      ecoBody.textContent = "";
      if (!filtered.length) {
        const tr = document.createElement("tr");
        tr.innerHTML = '<td colspan="6" class="muted">No components match the current filter.</td>';
        ecoBody.appendChild(tr);
      } else {
        filtered.forEach((item) => {
          const tr = document.createElement("tr");
          const cls = item.license === "MIT" ? "tag tag-ok" : "tag tag-amber";
          tr.innerHTML =
            "<td><strong>" + escapeHtml(item.name) + "</strong></td>" +
            "<td>" + escapeHtml(item.group) + "</td>" +
            "<td>" + escapeHtml(item.stack) + "</td>" +
            '<td><span class="' + cls + '">' + escapeHtml(item.license) + "</span></td>" +
            "<td><code>" + escapeHtml(item.contract) + "</code></td>" +
            "<td>" + escapeHtml(item.role) + "</td>";
          ecoBody.appendChild(tr);
        });
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + filtered.length + " of " + items.length + " components.";
      }
    }

    fetch("data/ecosystem.json")
      .then((res) => {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then((doc) => {
        items = doc.components || [];
        ecosystemCache = items;
        render();
      })
      .catch((err) => {
        if (statusEl) statusEl.textContent = "Unable to load data/ecosystem.json (" + err.message + ").";
      });

    if (searchInput) {
      searchInput.addEventListener("input", render);
      searchInput.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          searchInput.value = "";
          render();
          searchInput.blur();
        }
      });
    }
    if (groupSelect) groupSelect.addEventListener("change", render);
  }

  /* 7. Progressive 24-Capability Checklist filter + Two-Device Selector + Pagination on /continuity/ */
  const capButtons = document.querySelectorAll("[data-cap-filter]");
  const capRows = Array.from(document.querySelectorAll(".cap-check-row[data-cap-status]"));
  if (capButtons.length && capRows.length) {
    const capCountEl = document.getElementById("cap-visible-count");
    const srcSelect = document.getElementById("cap-source-os");
    const dstSelect = document.getElementById("cap-target-os");
    const swapBtn = document.getElementById("cap-swap-os");
    const pairSummaryEl = document.getElementById("cap-pair-summary");
    const pageBarEl = document.getElementById("cap-pagination");
    const pageSize = 8;
    let activeFilter = "all";
    let currentPage = 1;
    let showAll = false;

    function listAttr(row, attr) {
      const val = (row.getAttribute(attr) || "").trim();
      return val ? val.split(",") : [];
    }

    function renderPagination(totalMatched, totalPages) {
      if (!pageBarEl) return;
      const prevLbl = pageBarEl.dataset.prevLabel || "Previous";
      const nextLbl = pageBarEl.dataset.nextLabel || "Next";
      const pageTpl = pageBarEl.dataset.pageTemplate || "Page {page} of {pages}";
      const allTpl = pageBarEl.dataset.showAllTemplate || "Show all ({total})";
      const pagedLbl = pageBarEl.dataset.pagedLabel || "8 per page";

      if (totalMatched <= pageSize && !showAll) {
        pageBarEl.hidden = true;
        return;
      }
      pageBarEl.hidden = false;
      pageBarEl.textContent = "";

      const info = document.createElement("span");
      info.className = "muted";
      info.textContent = showAll
        ? totalMatched + " / " + totalMatched
        : pageTpl.replace("{page}", String(currentPage)).replace("{pages}", String(totalPages));
      pageBarEl.appendChild(info);

      const btns = document.createElement("div");
      btns.className = "cap-page-btns";

      if (!showAll && totalPages > 1) {
        const prevBtn = document.createElement("button");
        prevBtn.type = "button";
        prevBtn.className = "ui-btn ui-btn-subtle";
        prevBtn.textContent = prevLbl;
        prevBtn.disabled = currentPage <= 1;
        prevBtn.addEventListener("click", () => {
          if (currentPage > 1) {
            currentPage -= 1;
            applyCapFilter(activeFilter, false);
          }
        });
        btns.appendChild(prevBtn);

        for (let p = 1; p <= totalPages; p += 1) {
          const pb = document.createElement("button");
          pb.type = "button";
          pb.className = "ui-btn ui-btn-subtle";
          pb.textContent = String(p);
          if (p === currentPage) pb.setAttribute("aria-current", "page");
          pb.addEventListener("click", () => {
            currentPage = p;
            applyCapFilter(activeFilter, false);
          });
          btns.appendChild(pb);
        }

        const nextBtn = document.createElement("button");
        nextBtn.type = "button";
        nextBtn.className = "ui-btn ui-btn-subtle";
        nextBtn.textContent = nextLbl;
        nextBtn.disabled = currentPage >= totalPages;
        nextBtn.addEventListener("click", () => {
          if (currentPage < totalPages) {
            currentPage += 1;
            applyCapFilter(activeFilter, false);
          }
        });
        btns.appendChild(nextBtn);
      }

      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = "ui-btn ui-btn-subtle";
      toggleBtn.textContent = showAll ? pagedLbl : allTpl.replace("{total}", String(totalMatched));
      toggleBtn.addEventListener("click", () => {
        showAll = !showAll;
        currentPage = 1;
        applyCapFilter(activeFilter, false);
      });
      btns.appendChild(toggleBtn);
      pageBarEl.appendChild(btns);
    }

    function applyCapFilter(nextFilter, resetPage) {
      activeFilter = nextFilter;
      if (resetPage !== false) currentPage = 1;
      capButtons.forEach((b) => {
        b.setAttribute("aria-pressed", String(b.dataset.capFilter === activeFilter));
      });
      const srcVal = srcSelect ? srcSelect.value : "all";
      const dstVal = dstSelect ? dstSelect.value : "all";
      const matched = [];
      let avail = 0;
      let partial = 0;
      let planned = 0;
      capRows.forEach((row) => {
        const st = row.dataset.capStatus || "";
        const matchStatus = activeFilter === "all" || st === activeFilter;
        const matchSrc = srcVal === "all" || listAttr(row, "data-cap-sources").includes(srcVal);
        const matchDst = dstVal === "all" || listAttr(row, "data-cap-targets").includes(dstVal);
        if (matchStatus && matchSrc && matchDst) {
          matched.push(row);
          if (st === "available") avail += 1;
          else if (st === "partial") partial += 1;
          else if (st === "planned") planned += 1;
        }
        row.hidden = true;
      });
      const totalPages = Math.max(1, Math.ceil(matched.length / pageSize));
      if (currentPage > totalPages) currentPage = totalPages;
      const start = showAll ? 0 : (currentPage - 1) * pageSize;
      const end = showAll ? matched.length : start + pageSize;
      matched.slice(start, end).forEach((row) => { row.hidden = false; });

      if (capCountEl) {
        const tpl = capCountEl.dataset.countTemplate || "Showing {shown} / {total}";
        capCountEl.textContent = tpl
          .replace("{shown}", String(matched.length))
          .replace("{total}", String(capRows.length));
      }
      if (pairSummaryEl) {
        const allLbl = pairSummaryEl.dataset.allLabel || "All platforms";
        const srcText = srcSelect && srcVal !== "all" ? srcSelect.options[srcSelect.selectedIndex].text : allLbl;
        const dstText = dstSelect && dstVal !== "all" ? dstSelect.options[dstSelect.selectedIndex].text : allLbl;
        const tpl = pairSummaryEl.dataset.summaryTemplate || "{src} -> {dst}: {shown}";
        pairSummaryEl.textContent = tpl
          .replace("{src}", srcText)
          .replace("{dst}", dstText)
          .replace("{shown}", String(matched.length))
          .replace("{avail}", String(avail))
          .replace("{partial}", String(partial))
          .replace("{planned}", String(planned));
      }
      renderPagination(matched.length, totalPages);
    }

    capButtons.forEach((btn) => {
      btn.addEventListener("click", () => applyCapFilter(btn.dataset.capFilter || "all", true));
    });
    if (srcSelect) srcSelect.addEventListener("change", () => applyCapFilter(activeFilter, true));
    if (dstSelect) dstSelect.addEventListener("change", () => applyCapFilter(activeFilter, true));
    if (swapBtn && srcSelect && dstSelect) {
      swapBtn.addEventListener("click", () => {
        const tmp = srcSelect.value;
        srcSelect.value = dstSelect.value;
        dstSelect.value = tmp;
        applyCapFilter(activeFilter, true);
      });
    }
    applyCapFilter("all", true);
  }
})();
