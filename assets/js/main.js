function resolveTheme(mode) {
  if (mode === "light" || mode === "dark") return mode;
  const hour = new Date().getHours();
  return hour >= 6 && hour < 19 ? "light" : "dark";
}

function initTheme() {
  let mode = "auto";
  try {
    mode = localStorage.getItem("notebook_theme_mode") || "auto";
  } catch {
    mode = "auto";
  }

  const apply = (nextMode) => {
    const resolved = resolveTheme(nextMode);
    document.documentElement.dataset.theme = resolved;
    document.documentElement.dataset.themeMode = nextMode;
    try {
      localStorage.setItem("notebook_theme_mode", nextMode);
    } catch {
      // Ignore storage failures
    }
    document.querySelectorAll(".theme-opt").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mode === nextMode);
    });
  };

  apply(mode);

  document.querySelectorAll(".theme-opt").forEach((btn) => {
    btn.addEventListener("click", () => apply(btn.dataset.mode || "auto"));
  });
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

async function initHomePage() {
  const treeEl = document.getElementById("category-tree");
  const totalEl = document.getElementById("sidebar-total");
  const searchEl = document.getElementById("sidebar-search");
  const latestEl = document.getElementById("latest-docs");
  if (!treeEl || !searchEl || !latestEl) return;

  let articles = [];
  const collapsedCategories = new Set();

  try {
    const res = await fetch("./data/articles.json", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    articles = await res.json();
  } catch (err) {
    treeEl.innerHTML = `<div class="empty-state">加载目录失败：${escapeHtml(err.message)}</div>`;
    latestEl.innerHTML = `<div class="empty-state">加载文档失败：${escapeHtml(err.message)}</div>`;
    return;
  }

  if (totalEl) {
    totalEl.textContent = `${articles.length} 篇`;
  }

  // Collapse all categories by default
  articles.forEach((a) => {
    collapsedCategories.add(a.category || "技术文档");
  });

  const renderCategoryTree = (keyword = "") => {
    const q = keyword.trim().toLowerCase();
    const filtered = q
      ? articles.filter((a) =>
          [a.title, a.summary, a.category, ...(a.tags || [])].join(" ").toLowerCase().includes(q)
        )
      : articles;

    if (!filtered.length) {
      treeEl.innerHTML = `<div class="empty-state">未找到匹配文档</div>`;
      return;
    }

    const groups = new Map();
    filtered.forEach((item) => {
      const cat = item.category || "技术文档";
      if (!groups.has(cat)) groups.set(cat, []);
      groups.get(cat).push(item);
    });

    treeEl.innerHTML = Array.from(groups.entries())
      .map(([cat, items]) => {
        // When searching, temporarily expand matching groups; otherwise obey collapsedCategories
        const isCollapsed = q ? false : collapsedCategories.has(cat);
        return `
          <div class="docs-cat-group ${isCollapsed ? "collapsed" : ""}" data-cat="${escapeHtml(cat)}">
            <button
              type="button"
              class="docs-cat-toggle"
              data-toggle-cat="${escapeHtml(cat)}"
              aria-expanded="${isCollapsed ? "false" : "true"}"
            >
              <span class="docs-cat-title">${escapeHtml(cat)}</span>
              <span class="docs-cat-meta">
                <span class="docs-cat-count">${items.length}</span>
                <svg class="docs-cat-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
                  <path d="m6 9 6 6 6-6" stroke-linecap="round" stroke-linejoin="round"></path>
                </svg>
              </span>
            </button>
            <div class="docs-cat-items">
              ${items
                .map(
                  (item) => `
                <a class="docs-nav-link" href="${escapeHtml(item.url)}">
                  <span>${escapeHtml(item.title)}</span>
                  <span class="docs-nav-meta">${escapeHtml(item.date || "")}${item.readTime ? ` · ${escapeHtml(item.readTime)}` : ""}</span>
                </a>
              `
                )
                .join("")}
            </div>
          </div>
        `;
      })
      .join("");

    treeEl.querySelectorAll("[data-toggle-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cat = btn.dataset.toggleCat || "";
        const groupEl = btn.closest(".docs-cat-group");
        if (!cat || !groupEl) return;

        if (collapsedCategories.has(cat)) {
          collapsedCategories.delete(cat);
          groupEl.classList.remove("collapsed");
          btn.setAttribute("aria-expanded", "true");
        } else {
          collapsedCategories.add(cat);
          groupEl.classList.add("collapsed");
          btn.setAttribute("aria-expanded", "false");
        }
      });
    });
  };

  const renderLatestDocs = () => {
    if (!articles.length) {
      latestEl.innerHTML = `<div class="empty-state">暂无归档文档</div>`;
      return;
    }

    latestEl.innerHTML = articles
      .slice(0, 6)
      .map(
        (a) => `
        <a class="latest-item" href="${escapeHtml(a.url)}">
          <div class="latest-meta">
            <span class="badge">${escapeHtml(a.category || "技术文档")}</span>
            <span class="card-date">${escapeHtml(a.date || "")} · ${escapeHtml(a.readTime || "")}</span>
          </div>
          <h3>${escapeHtml(a.title)}</h3>
          <p>${escapeHtml(a.summary)}</p>
        </a>
      `
      )
      .join("");
  };

  searchEl.addEventListener("input", (e) => {
    renderCategoryTree(e.target.value || "");
  });

  renderCategoryTree("");
  renderLatestDocs();
}

function initLightbox() {
  const imgs = document.querySelectorAll(".doc-figure img");
  if (!imgs.length) return;

  const overlay = document.createElement("div");
  overlay.className = "doc-lightbox hidden";
  overlay.setAttribute("role", "dialog");
  overlay.setAttribute("aria-modal", "true");
  overlay.innerHTML = `
    <div class="doc-lightbox-inner">
      <button type="button" class="doc-lightbox-close" aria-label="关闭预览">×</button>
      <img src="" alt="" />
      <p class="doc-lightbox-caption"></p>
    </div>
  `;
  document.body.appendChild(overlay);

  const modalImg = overlay.querySelector("img");
  const modalCap = overlay.querySelector(".doc-lightbox-caption");

  const close = () => {
    overlay.classList.add("hidden");
    if (modalImg) modalImg.src = "";
  };

  imgs.forEach((img) => {
    img.addEventListener("click", () => {
      if (modalImg) {
        modalImg.src = img.src;
        modalImg.alt = img.alt || "";
      }
      if (modalCap) modalCap.textContent = img.alt || "";
      overlay.classList.remove("hidden");
    });
  });

  overlay.addEventListener("click", (e) => {
    if (e.target === overlay || e.target.closest(".doc-lightbox-close")) {
      close();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !overlay.classList.contains("hidden")) {
      close();
    }
  });
}

function initTocSpy() {
  const headings = Array.from(document.querySelectorAll(".article-content h3[id], .article-content h4[id]"));
  const links = Array.from(document.querySelectorAll(".toc-sidebar .toc-link"));
  if (!headings.length || !links.length) return;

  const setActive = (id) => {
    links.forEach((l) => {
      l.classList.toggle("active", l.getAttribute("href") === `#${id}`);
    });
  };

  const observer = new IntersectionObserver(
    (entries) => {
      const visible = entries.filter((e) => e.isIntersecting);
      if (visible.length) {
        setActive(visible[0].target.id);
      }
    },
    { rootMargin: "-76px 0px -70% 0px", threshold: 0.05 }
  );

  headings.forEach((h) => observer.observe(h));
  setActive(headings[0].id);
}

function initApp() {
  initTheme();
  const page = document.body.dataset.page;
  if (page === "home") {
    initHomePage();
  } else if (page === "article") {
    initLightbox();
    initTocSpy();
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initApp);
} else {
  initApp();
}
