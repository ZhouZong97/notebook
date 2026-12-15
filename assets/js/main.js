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
  const listEl = document.getElementById("article-list");
  const pillsEl = document.getElementById("category-pills");
  const searchEl = document.getElementById("search-input");
  if (!listEl || !pillsEl || !searchEl) return;

  let articles = [];
  let activeCategory = "all";
  let keyword = "";

  try {
    const res = await fetch("./data/articles.json", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    articles = await res.json();
  } catch (err) {
    listEl.innerHTML = `<div class="empty-state">加载文章列表失败：${escapeHtml(err.message)}</div>`;
    return;
  }

  const renderPills = () => {
    const cats = Array.from(new Set(articles.map((a) => a.category || "未分类")));
    const allCats = ["all", ...cats];
    pillsEl.innerHTML = allCats
      .map(
        (cat) => `
        <button type="button" class="filter-pill ${cat === activeCategory ? "active" : ""}" data-cat="${escapeHtml(cat)}">
          ${cat === "all" ? "全部分类" : escapeHtml(cat)}
        </button>
      `
      )
      .join("");

    pillsEl.querySelectorAll(".filter-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeCategory = btn.dataset.cat || "all";
        renderPills();
        renderCards();
      });
    });
  };

  const renderCards = () => {
    const q = keyword.trim().toLowerCase();
    const filtered = articles.filter((a) => {
      if (activeCategory !== "all" && (a.category || "未分类") !== activeCategory) {
        return false;
      }
      if (!q) return true;
      const hay = [a.title, a.summary, a.category, ...(a.tags || [])].join(" ").toLowerCase();
      return hay.includes(q);
    });

    if (!filtered.length) {
      listEl.innerHTML = `<div class="empty-state">暂无匹配文章</div>`;
      return;
    }

    listEl.innerHTML = filtered
      .map(
        (a) => `
        <a class="article-card" href="${escapeHtml(a.url)}">
          <div class="card-badges">
            <span class="badge">${escapeHtml(a.category || "笔记")}</span>
            <span class="card-date">${escapeHtml(a.date || "")} · ${escapeHtml(a.readTime || "")}</span>
          </div>
          <h2>${escapeHtml(a.title)}</h2>
          <p>${escapeHtml(a.summary)}</p>
          <div class="card-tags">
            ${(a.tags || []).map((t) => `<span class="tag-chip">${escapeHtml(t)}</span>`).join("")}
          </div>
        </a>
      `
      )
      .join("");
  };

  searchEl.addEventListener("input", (e) => {
    keyword = e.target.value || "";
    renderCards();
  });

  renderPills();
  renderCards();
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
