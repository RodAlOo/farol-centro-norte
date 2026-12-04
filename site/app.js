/* Farol Centro Norte — frontend */

const CAT_LABELS = {
  mercado_financeiro:     "Mercado Financeiro",
  cooperativismo:         "Cooperativismo",
  comunicacao_marketing:  "Comunicação & Marketing",
  trends_comportamento:   "Trends & Comportamento",
  territorio_centro_norte:"Território Centro Norte",
  geral:                  "Geral",
};

const STATE_LABELS = {
  MT:"Mato Grosso", PA:"Pará", RO:"Rondônia", AC:"Acre",
  AM:"Amazonas", AP:"Amapá", RR:"Roraima", GO:"Goiás",
};

let allItems = [];
let activeCategory = "todos";
let activeState    = "todos";
let activePeriod   = "30";
let searchText     = "";

// ── Utilitários ──────────────────────────────────────────────────────────────

function fmtDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "short", year: "numeric" });
}

function fmtDateTime(iso) {
  const d = new Date(iso);
  return d.toLocaleString("pt-BR", {
    day: "2-digit", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

function daysAgo(iso) {
  return (Date.now() - new Date(iso).getTime()) / 86400000;
}

function escHtml(s) {
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
          .replace(/"/g,"&quot;").replace(/'/g,"&#39;");
}

// ── Renderização de chips ────────────────────────────────────────────────────

function stateChips(states) {
  return (states || []).map(s => {
    const cls = s === "MT" ? "chip chip-state chip-mt" : "chip chip-state";
    return `<span class="${cls}">${s}</span>`;
  }).join("");
}

function catChips(cats) {
  return (cats || []).map(c => {
    const lbl = CAT_LABELS[c] || c;
    return `<span class="chip chip-cat chip-cat-${c}">${escHtml(lbl)}</span>`;
  }).join("");
}

// ── Card de notícia ──────────────────────────────────────────────────────────

function buildCard(item) {
  const aiBlock = (item.ai_summary || item.ai_importa || item.ai_gancho) ? `
    <div class="card-ai">
      ${item.ai_summary  ? `<div class="ai-row"><span class="ai-label">Resumo:</span><span class="ai-text">${escHtml(item.ai_summary)}</span></div>` : ""}
      ${item.ai_importa  ? `<div class="ai-row"><span class="ai-label">Por que importa:</span><span class="ai-text">${escHtml(item.ai_importa)}</span></div>` : ""}
      ${item.ai_gancho   ? `<div class="ai-row"><span class="ai-label">Gancho criativo:</span><span class="ai-text">${escHtml(item.ai_gancho)}</span></div>` : ""}
    </div>` : "";

  const desc = item.description
    ? `<p class="card-desc">${escHtml(item.description)}</p>` : "";

  return `
    <article class="news-card">
      <div class="card-top">
        <div class="card-title">
          <a href="${escHtml(item.link)}" target="_blank" rel="noopener noreferrer">${escHtml(item.title)}</a>
        </div>
        <div class="card-source">
          <span>${escHtml(item.source)}</span>
          <span class="sep">·</span>
          <span>${fmtDate(item.pub_date)}</span>
        </div>
      </div>
      <div class="chip-row">${stateChips(item.states)}${catChips(item.categories)}</div>
      ${desc}
      ${aiBlock}
      <span class="card-score">Score ${item.score}</span>
    </article>`;
}

// ── Highlight card (top 5) ───────────────────────────────────────────────────

function buildHighlight(item, rank) {
  return `
    <div class="highlight-card">
      <span class="rank">#${rank} destaque</span>
      <div class="title">
        <a href="${escHtml(item.link)}" target="_blank" rel="noopener noreferrer">${escHtml(item.title)}</a>
      </div>
      <div class="chip-row">${stateChips(item.states)}${catChips(item.categories)}</div>
      <span class="source-date">${escHtml(item.source)} · ${fmtDate(item.pub_date)}</span>
    </div>`;
}

// ── Filtro ───────────────────────────────────────────────────────────────────

function applyFilters() {
  const q = searchText.toLowerCase();
  const days = parseInt(activePeriod, 10);

  return allItems.filter(item => {
    if (activeCategory !== "todos" && !item.categories.includes(activeCategory)) return false;
    if (activeState    !== "todos" && !item.states.includes(activeState))        return false;
    if (daysAgo(item.pub_date) > days) return false;
    if (q && !item.title.toLowerCase().includes(q) &&
             !item.description?.toLowerCase().includes(q)) return false;
    return true;
  });
}

// ── Renderização principal ───────────────────────────────────────────────────

function render() {
  const filtered = applyFilters();

  document.getElementById("news-count").textContent =
    `${filtered.length} notícia${filtered.length !== 1 ? "s" : ""}`;

  const grid = document.getElementById("news-grid");
  if (!filtered.length) {
    grid.innerHTML = `<div class="empty-state">
      <p>Nenhuma notícia encontrada para os filtros selecionados.</p>
    </div>`;
    return;
  }
  grid.innerHTML = filtered.map(buildCard).join("");
}

// ── Construir filtros ────────────────────────────────────────────────────────

function buildCategoryTabs() {
  const bar = document.getElementById("cat-tabs");
  const counts = {};
  allItems.forEach(i => i.categories.forEach(c => counts[c] = (counts[c] || 0) + 1));

  const tabs = [["todos", "Todas"]];
  Object.entries(CAT_LABELS).forEach(([k, v]) => {
    if (counts[k]) tabs.push([k, v]);
  });

  bar.innerHTML = tabs.map(([k, v]) => {
    const cls = k === activeCategory ? "cat-tab active" : "cat-tab";
    return `<button class="${cls}" data-cat="${k}">${v}</button>`;
  }).join("");

  bar.querySelectorAll(".cat-tab").forEach(btn => {
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.cat;
      bar.querySelectorAll(".cat-tab").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      render();
    });
  });
}

function buildStateSelect() {
  const sel = document.getElementById("filter-state");
  const usedStates = [...new Set(allItems.flatMap(i => i.states))].sort();
  sel.innerHTML = `<option value="todos">Todos os estados</option>` +
    usedStates.map(s =>
      `<option value="${s}">${STATE_LABELS[s] || s}</option>`
    ).join("");
  sel.addEventListener("change", () => { activeState = sel.value; render(); });
}

// ── Copiar resumo do dia ─────────────────────────────────────────────────────

function buildDaySummary(top5) {
  const today = new Date().toLocaleDateString("pt-BR", {
    weekday: "long", day: "2-digit", month: "long", year: "numeric",
  });
  const header = `🔦 FAROL CENTRO NORTE — ${today.toUpperCase()}\n`;
  const sep    = "─".repeat(44);

  const lines = top5.map((item, i) => {
    let block = `\n${i + 1}. ${item.title}\n   📰 ${item.source}`;
    if (item.states?.length) block += `  |  ${item.states.join(", ")}`;
    if (item.ai_importa)     block += `\n   Por que importa: ${item.ai_importa}`;
    if (item.ai_gancho)      block += `\n   Gancho: ${item.ai_gancho}`;
    block += `\n   ${item.link}`;
    return block;
  }).join("\n");

  return `${header}${sep}${lines}\n${sep}`;
}

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2800);
}

// ── Init ──────────────────────────────────────────────────────────────────────

async function init() {
  const grid = document.getElementById("news-grid");
  grid.innerHTML = `<div class="empty-state"><span class="loading-spinner"></span><p>Carregando notícias…</p></div>`;

  try {
    const res = await fetch("data/news.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    allItems = data.items || [];

    // Meta
    document.getElementById("update-time").textContent =
      `Atualizado em ${fmtDateTime(data.updated_at)}`;
    document.getElementById("total-count").textContent =
      `${data.total} notícia${data.total !== 1 ? "s" : ""}`;

    // Destaques
    const top5 = allItems.slice(0, 5);
    document.getElementById("highlights-grid").innerHTML =
      top5.map((item, i) => buildHighlight(item, i + 1)).join("");

    // Filtros
    buildCategoryTabs();
    buildStateSelect();

    document.getElementById("filter-period").addEventListener("change", e => {
      activePeriod = e.target.value; render();
    });

    document.getElementById("search-input").addEventListener("input", e => {
      searchText = e.target.value.trim(); render();
    });

    // Copiar
    document.getElementById("btn-copy").addEventListener("click", () => {
      const summary = buildDaySummary(top5);
      navigator.clipboard.writeText(summary)
        .then(() => showToast("✓ Resumo copiado para a área de transferência!"))
        .catch(() => {
          const ta = document.createElement("textarea");
          ta.value = summary;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          ta.remove();
          showToast("✓ Resumo copiado!");
        });
    });

    render();
  } catch (err) {
    grid.innerHTML = `<div class="empty-state">
      <p>Erro ao carregar as notícias: ${escHtml(String(err))}</p>
      <p>Execute <code>python scripts/collect.py</code> para gerar o arquivo de dados.</p>
    </div>`;
  }
}

document.addEventListener("DOMContentLoaded", init);
