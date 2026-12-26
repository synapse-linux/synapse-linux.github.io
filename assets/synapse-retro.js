/* SPDX-License-Identifier: MIT
 * synapse-retro-ui/v1 -- Minimal vanilla JS behaviors:
 *  - Dark/Light theme persistence (`t` shortcut or toggle button)
 *  - Pre-release vs GA preview mode (`p` shortcut or toggle button)
 *  - Copy-to-clipboard for command blocks
 *  - Keyboard navigation (`/` focus search, `g` + key jump)
 *  - Data-driven ecosystem table filter on ecosystem.html
 */
(function () {
  "use strict";

  const root = document.documentElement;
  const THEME_KEY = "synapse.retro.theme";
  const MATURITY_KEY = "synapse.retro.maturity";

  function applyTheme(theme) {
    const chosen = theme === "light" ? "light" : "dark";
    root.setAttribute("data-theme", chosen);
    document.querySelectorAll("[data-action='toggle-theme']").forEach((btn) => {
      btn.textContent = chosen === "dark" ? "[T] THEME: DARK" : "[T] THEME: LIGHT";
      btn.setAttribute("aria-pressed", String(chosen === "light"));
    });
  }

  function applyMaturity(mode) {
    const chosen = mode === "ga" ? "ga" : "pre-release";
    root.setAttribute("data-maturity-view", chosen);
    document.querySelectorAll("[data-action='toggle-maturity']").forEach((btn) => {
      btn.textContent = chosen === "ga" ? "[P] VIEW: GA PREVIEW" : "[P] VIEW: PRE-RELEASE";
      btn.setAttribute("aria-pressed", String(chosen === "ga"));
    });
  }

  const savedTheme = localStorage.getItem(THEME_KEY);
  applyTheme(savedTheme || "dark");

  const savedMaturity = localStorage.getItem(MATURITY_KEY) || "pre-release";
  applyMaturity(savedMaturity);

  document.addEventListener("click", (event) => {
    const target = event.target.closest("button");
    if (!target) return;

    if (target.dataset.action === "toggle-theme") {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      localStorage.setItem(THEME_KEY, next);
      applyTheme(next);
      return;
    }

    if (target.dataset.action === "toggle-maturity") {
      const next = root.getAttribute("data-maturity-view") === "ga" ? "pre-release" : "ga";
      localStorage.setItem(MATURITY_KEY, next);
      applyMaturity(next);
      return;
    }

    if (target.dataset.action === "copy-code") {
      const block = target.closest(".cmd-block");
      const code = block ? block.querySelector("pre code") : null;
      if (!code) return;
      const text = code.textContent.replace(/^\$\s?/gm, "");
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(() => {
          const prev = target.textContent;
          target.textContent = "[COPIED]";
          setTimeout(() => { target.textContent = prev; }, 1400);
        });
      }
    }
  });

  /* Keyboard chords: `/` focuses search, `t` toggles theme, `p` toggles GA preview, `g <key>` navigates. */
  let pendingG = false;
  let gTimer = null;
  const routes = {
    h: "index.html",
    l: "layers.html",
    i: "install-manual.html",
    e: "ecosystem.html",
    w: "hardware.html",
    s: "template-spec.html"
  };

  document.addEventListener("keydown", (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    const tag = (event.target && event.target.tagName) ? event.target.tagName.toLowerCase() : "";
    if (tag === "input" || tag === "textarea" || tag === "select") return;

    if (pendingG) {
      pendingG = false;
      clearTimeout(gTimer);
      const dest = routes[event.key.toLowerCase()];
      if (dest) {
        event.preventDefault();
        window.location.href = dest;
      }
      return;
    }

    if (event.key === "/") {
      const search = document.querySelector("input[type='search']");
      if (search) {
        event.preventDefault();
        search.focus();
      }
    } else if (event.key === "t" || event.key === "T") {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      localStorage.setItem(THEME_KEY, next);
      applyTheme(next);
    } else if (event.key === "p" || event.key === "P") {
      const next = root.getAttribute("data-maturity-view") === "ga" ? "pre-release" : "ga";
      localStorage.setItem(MATURITY_KEY, next);
      applyMaturity(next);
    } else if (event.key === "g") {
      pendingG = true;
      gTimer = setTimeout(() => { pendingG = false; }, 900);
    }
  });

  /* Data-driven ecosystem catalog rendering (ecosystem.html) */
  const ecoBody = document.getElementById("ecosystem-tbody");
  if (ecoBody) {
    const searchInput = document.getElementById("eco-search");
    const groupSelect = document.getElementById("eco-group");
    const statusEl = document.getElementById("eco-status");
    let items = [];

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
      filtered.forEach((item) => {
        const tr = document.createElement("tr");
        const badgeCls = item.license === "MIT" ? "badge badge-ok" : "badge badge-amber";
        tr.innerHTML =
          "<td><strong>" + escapeHtml(item.name) + "</strong></td>" +
          "<td>" + escapeHtml(item.group) + "</td>" +
          "<td>" + escapeHtml(item.stack) + "</td>" +
          "<td><span class=\"" + badgeCls + "\">" + escapeHtml(item.license) + "</span></td>" +
          "<td><code>" + escapeHtml(item.contract) + "</code></td>" +
          "<td>" + escapeHtml(item.role) + "</td>";
        ecoBody.appendChild(tr);
      });
      if (statusEl) {
        statusEl.textContent = "Showing " + filtered.length + " of " + items.length + " components.";
      }
    }

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    fetch("data/ecosystem.json")
      .then((res) => {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then((doc) => {
        items = doc.components || [];
        render();
      })
      .catch((err) => {
        if (statusEl) statusEl.textContent = "Unable to load data/ecosystem.json (" + err.message + ").";
      });

    if (searchInput) searchInput.addEventListener("input", render);
    if (groupSelect) groupSelect.addEventListener("change", render);
  }
})();
