// Small enhancements for zhongxuanwu.github.io. The pages work without this file.
(() => {
  "use strict";
  const root = document.documentElement;
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];

  // Theme: system -> light -> dark. Stored under the same key as the old site.
  const media = matchMedia("(prefers-color-scheme: dark)");
  const order = ["system", "light", "dark"];
  const stored = () => {
    try {
      const value = localStorage.getItem("theme");
      return order.includes(value) ? value : "system";
    } catch {
      return "system";
    }
  };
  const themeButton = $(".theme-toggle");
  const applyTheme = (setting) => {
    const dark = setting === "dark" || (setting === "system" && media.matches);
    root.dataset.themeSetting = setting;
    root.dataset.theme = dark ? "dark" : "light";
    if (themeButton) {
      const label = themeButton.dataset["label" + setting[0].toUpperCase() + setting.slice(1)];
      themeButton.setAttribute("aria-label", label);
      themeButton.title = label;
    }
  };
  applyTheme(stored());
  media.addEventListener("change", () => applyTheme(stored()));
  themeButton?.addEventListener("click", () => {
    const next = order[(order.indexOf(stored()) + 1) % order.length];
    try {
      localStorage.setItem("theme", next);
    } catch {}
    applyTheme(next);
  });

  // Mobile menu.
  const header = $(".site-header");
  const menuButton = $(".nav-toggle");
  const setMenu = (open) => {
    header.classList.toggle("menu-open", open);
    menuButton.setAttribute("aria-expanded", String(open));
  };
  menuButton?.addEventListener("click", () => setMenu(!header.classList.contains("menu-open")));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && header.classList.contains("menu-open")) setMenu(false);
  });
  matchMedia("(min-width: 761px)").addEventListener("change", (e) => e.matches && setMenu(false));

  // Language picker: a <details> menu; close it on an outside click or Escape.
  const picker = $(".lang-picker");
  if (picker) {
    document.addEventListener("click", (e) => {
      if (picker.open && !picker.contains(e.target)) picker.open = false;
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && picker.open) {
        picker.open = false;
        $("summary", picker).focus();
      }
    });
  }

  // Reading progress and back-to-top button.
  const bar = $(".progress span");
  const toTop = $(".to-top");
  let ticking = false;
  const onScroll = () => {
    const max = root.scrollHeight - root.clientHeight;
    const y = root.scrollTop || document.body.scrollTop;
    if (bar) bar.style.transform = `scaleX(${max > 240 ? Math.min(1, y / max) : 0})`;
    toTop?.classList.toggle("show", y > 640);
    ticking = false;
  };
  addEventListener("scroll", () => {
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(onScroll);
    }
  }, { passive: true });
  addEventListener("resize", onScroll);
  onScroll();
  toTop?.addEventListener("click", () => {
    const smooth = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    scrollTo({ top: 0, behavior: smooth ? "smooth" : "auto" });
    $(".brand")?.focus({ preventScroll: true });
  });

  // Email links are stored reversed to keep address harvesters away.
  $$("a[data-u][data-d]").forEach((a) => {
    const flip = (s) => [...s].reverse().join("");
    a.href = `mailto:${flip(a.dataset.u)}@${flip(a.dataset.d)}`;
    a.removeAttribute("title");
  });

  // "and 2 more" author lists.
  $$(".more-authors").forEach((button) => {
    button.addEventListener("click", () => {
      const tail = button.closest(".authors-tail");
      const rest = tail?.previousElementSibling;
      if (rest) rest.hidden = false;
      tail?.remove();
    });
  });

  // Publication filter.
  const filter = $("#pub-filter");
  if (filter) {
    const rows = $$("[data-search]");
    const groups = $$(".pub-group");
    const status = $(".filter-status");
    const empty = $(".filter-empty");
    const fill = (template, values) => template.replace(/\{(\w)\}/g, (_, k) => values[k]);
    const run = () => {
      const terms = filter.value.toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      rows.forEach((row) => {
        const match = terms.every((t) => row.dataset.search.includes(t));
        row.hidden = !match;
        if (match) shown += 1;
      });
      groups.forEach((g) => (g.hidden = !g.querySelector("[data-search]:not([hidden])")));
      // Read out by screen readers only; nothing is shown on screen.
      status.textContent = terms.length ? fill(status.dataset.some, { k: shown, n: rows.length }) : "";
      empty.hidden = shown > 0;
    };
    const initial = new URLSearchParams(location.search).get("q");
    if (initial) filter.value = initial;
    filter.addEventListener("input", run);
    run();
  }

  // Lightbox for figures and photos.
  const box = $(".lightbox");
  if (box) {
    const img = $("img", box);
    let lastFocus = null;
    const close = () => {
      box.classList.remove("open");
      document.body.style.overflow = "";
      setTimeout(() => {
        box.hidden = true;
        img.removeAttribute("src");
      }, 200);
      lastFocus?.focus();
    };
    document.addEventListener("click", (e) => {
      const trigger = e.target.closest("[data-zoom]");
      if (!trigger || e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      lastFocus = trigger;
      img.src = trigger.getAttribute("href");
      img.alt = trigger.dataset.alt || "";
      box.hidden = false;
      document.body.style.overflow = "hidden";
      requestAnimationFrame(() => box.classList.add("open"));
      $(".lightbox-close", box).focus();
    });
    box.addEventListener("click", close);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !box.hidden) close();
    });
  }
})();
