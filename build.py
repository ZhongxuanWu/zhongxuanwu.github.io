#!/usr/bin/env python3
"""Build the website from content/ and assets/ into _site/.

    python3 build.py            build the site into _site/
    python3 build.py --serve    build, then preview at http://localhost:8000

Needs Python 3.11+ and nothing else. Every page is written in English (/),
Chinese (/zh/), and German (/de/). All internal links are relative, so _site/ can be hosted under
any path or opened straight from disk.
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import hashlib
import html
import http.server
import json
import posixpath
import re
import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT, ASSETS, OUT = ROOT / "content", ROOT / "assets", ROOT / "_site"

LANGS = ("en", "zh", "de")
HTML_LANG = {"en": "en", "zh": "zh-CN", "de": "de"}
OG_LOCALE = {"en": "en_US", "zh": "zh_CN", "de": "de_DE"}
PREFIX = {"en": "", "zh": "zh/", "de": "de/"}

# Page key -> output folder, relative to the language root.
ROUTES = {
    "about": "",
    "publications": "publications/",
    "research": "projects/research/",
    "fun": "projects/fun/",
    "cv": "cv/",
    "news": "news/",
}

# Addresses used by the previous version of the site (English and Chinese only),
# so old links keep working.
LEGACY_LANGS = ("en", "zh")
REDIRECTS = {
    "services/": "cv/",
    "projects/": "projects/research/",
    "projects/{lang}/hippocampal_replay/": "projects/research/#hippocampal_replay",
    "projects/{lang}/fef_dv/": "projects/research/#fef_dv",
    "projects/{lang}/manifold/": "projects/research/#manifold",
}

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONATE = ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sept.", "Okt.", "Nov.", "Dez."]

# Inline icons (24×24). Stroke icons first, filled brand marks after.
_STROKE = {
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m4 7 8 6 8-6"/>',
    "globe": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.3 2.4 3.5 5.2 3.5 8.5s-1.2 6.1-3.5 8.5M12 3.5C9.7 5.9 8.5 8.7 8.5 12s1.2 6.1 3.5 8.5"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
    "moon": '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/>',
    "system": '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17Z" fill="currentColor" stroke="none"/>',
    "up": '<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "chevron": '<path d="m7 10 5 5 5-5"/>',
}
_FILL = {
    "github": '<path d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2.02c-3.2.7-3.88-1.36-3.88-1.36-.52-1.33-1.28-1.69-1.28-1.69-1.05-.71.08-.7.08-.7 1.15.08 1.76 1.19 1.76 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.56-.29-5.25-1.28-5.25-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.84 1.19 3.1 0 4.42-2.7 5.39-5.26 5.68.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5Z"/>',
    "linkedin": '<path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28ZM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13ZM7.12 20.45H3.56V9h3.56v11.45ZM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0Z"/>',
    "scholar": '<path d="M5.24 13.77 0 9.5 12 0l12 9.5-5.24 4.27A7.5 7.5 0 0 0 12 9.5a7.5 7.5 0 0 0-6.76 4.27ZM12 10a7 7 0 1 0 0 14 7 7 0 0 0 0-14Z"/>',
}


def icon(name: str, cls: str = "icon") -> str:
    if name in _FILL:
        return f'<svg class="{cls}" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">{_FILL[name]}</svg>'
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_STROKE[name]}</svg>')


# --------------------------------------------------------------------------- helpers

def esc(s) -> str:
    return html.escape(str(s), quote=True)


def tr(value, lang: str):
    """Pick the language version of a field; plain values are shared."""
    if isinstance(value, dict):
        return value.get(lang) or value.get("en", "")
    return value


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s))


_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def _emphasis(s: str) -> str:
    s = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", s)


def ext_link(url: str, label_html: str, cls: str = "") -> str:
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{esc(url)}" target="_blank" rel="noopener">{label_html}</a>'


def fmt_date(s: str, lang: str) -> str:
    parts = [int(x) for x in s.split("-")]
    y, m, d = (parts + [0, 0])[:3]
    if lang == "zh":
        return f"{y}年{m}月{d}日" if d else f"{y}年{m}月" if m else f"{y}年"
    if lang == "de":
        return f"{d}. {MONATE[m - 1]} {y}" if d else f"{MONATE[m - 1]} {y}" if m else str(y)
    return f"{MONTHS_SHORT[m - 1]} {d}, {y}" if d else f"{MONTHS_SHORT[m - 1]} {y}" if m else str(y)


def fmt_range(start: str, end: str, lang: str, present: str) -> str:
    def part(s):
        if s == "present":
            return present, None
        bits = s.split("-")
        if len(bits) == 1:
            return bits[0], bits[0]
        y, m = bits[0], int(bits[1])
        if lang == "zh":
            return f"{y}.{m:02d}", y
        if lang == "de":
            return f"{m:02d}/{y}", y
        return f"{MONTHS_SHORT[m - 1]} {y}", y

    a, ay = part(start)
    b, by = part(end)
    if lang == "en" and ay and ay == by and "-" in start and "-" in end:
        a = a.split()[0]  # "Jan – May 2025"
    return f"{a} – {b}"


@functools.cache
def asset_version(rel: str) -> str:
    return hashlib.sha1((ASSETS / rel).read_bytes()).hexdigest()[:10]


# --------------------------------------------------------------------------- BibTeX

def parse_bib(text: str) -> list[dict]:
    """A small BibTeX reader: enough for @type{key, field = {value}, ...}."""
    text = re.sub(r"(?m)^\s*%.*$", "", text)
    entries, i = [], 0
    while (at := text.find("@", i)) >= 0:
        head = re.match(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text[at:])
        if not head:
            i = at + 1
            continue
        entry = {"type": head.group(1).lower(), "key": head.group(2)}
        j = at + head.end()
        while j < len(text):
            while j < len(text) and text[j] in " \t\r\n,":
                j += 1
            if j >= len(text) or text[j] == "}":
                j += 1
                break
            name = re.match(r"([\w-]+)\s*=\s*", text[j:])
            if not name:
                raise ValueError(f"papers.bib: cannot read field near {text[j:j + 40]!r}")
            j += name.end()
            if text[j] == "{":
                depth, k = 0, j
                while True:
                    depth += {"{": 1, "}": -1}.get(text[k], 0)
                    if depth == 0:
                        break
                    k += 1
                value, j = text[j + 1:k], k + 1
            elif text[j] == '"':
                k = text.index('"', j + 1)
                value, j = text[j + 1:k], k + 1
            else:
                bare = re.match(r"[^,}\s]+", text[j:])
                value, j = bare.group(0), j + bare.end()
            value = re.sub(r"\s+", " ", value).replace("{", "").replace("}", "").replace("\\&", "&")
            entry[name.group(1).lower()] = value.replace("--", "–").strip()
        entries.append(entry)
        i = j

    for e in entries:
        authors = []
        for raw in re.split(r"\s+and\s+", e.get("author", "")):
            last, _, first = raw.partition(",") if "," in raw else (raw, "", "")
            last, first = last.strip(), first.strip()
            star = last.endswith("*")
            last = last.rstrip("*")
            authors.append({
                "name": f"{first} {last}".strip(),
                "star": star,
                "me": last == "Wu" and first.startswith("Zhongxuan"),
            })
        e["authors"] = authors
        month = e.get("month", "").lower()
        e["month_num"] = next((n + 1 for n, m in enumerate(MONTHS) if month and m.startswith(month[:3])), 0)
        e["selected"] = e.get("selected", "").lower() == "true"
    entries.sort(key=lambda e: (int(e.get("year", 0)), e["month_num"]), reverse=True)
    return entries


# --------------------------------------------------------------------------- page context

class Page:
    """Everything a template needs to render one page in one language."""

    def __init__(self, data: dict, lang: str, key: str, absolute: bool = False):
        self.data, self.lang, self.key = data, lang, key
        self.site = data["site"]
        self.ui = self.site["ui"][lang]
        self.path = PREFIX[lang] + ROUTES.get(key, "")
        self.absolute = absolute  # the 404 page is served from any address

    def t(self, value):
        return tr(value, self.lang)

    def href(self, target: str) -> str:
        """URL of `target` (a path from the site root) as seen from this page."""
        target, _, frag = target.partition("#")
        if self.absolute:
            url = "/" + target
        else:
            start = "/" + self.path.rstrip("/")
            url = posixpath.relpath("/" + target.rstrip("/"), start)
            if target == "" or target.endswith("/"):
                url = url.rstrip("/") + "/"
        return url + (f"#{frag}" if frag else "")

    def page(self, key: str, lang: str | None = None) -> str:
        return self.href(PREFIX[lang or self.lang] + ROUTES[key])

    def asset(self, rel: str) -> str:
        url = self.href("assets/" + rel)
        if rel.endswith((".css", ".js")):
            url += f"?v={asset_version(rel)}"
        return url

    def absolute_url(self, path: str) -> str:
        return self.site["url"].rstrip("/") + "/" + path

    # Markdown subset: paragraphs, [links](url), *em*, **strong**.
    def inline(self, text: str) -> str:
        out, pos = [], 0
        for m in _LINK.finditer(text):
            out.append(_emphasis(html.escape(text[pos:m.start()], quote=False)))
            label, url = _emphasis(html.escape(m.group(1), quote=False)), m.group(2)
            if url.startswith("img:"):
                out.append(f'<a href="{esc(self.asset("img/" + url[4:]))}" data-zoom '
                           f'data-alt="{esc(strip_tags(label))}">{label}</a>')
            elif url.startswith("page:"):
                out.append(f'<a href="{esc(self.page(url[5:]))}">{label}</a>')
            else:
                out.append(ext_link(url, label))
            pos = m.end()
        out.append(_emphasis(html.escape(text[pos:], quote=False)))
        return "".join(out)

    def blocks(self, text: str) -> str:
        paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
        return "\n".join(f"<p>{self.inline(p)}</p>" for p in paras)

    def fmt(self, key: str, **kw) -> str:
        s = self.ui[key]
        for k, v in kw.items():
            s = s.replace("{" + k + "}", str(v))
        return s


# --------------------------------------------------------------------------- layout

THEME_BOOT = (
    "(function(){var d=document.documentElement,s;try{s=localStorage.getItem('theme')}catch(e){}"
    "if(s!=='light'&&s!=='dark')s='system';d.dataset.themeSetting=s;"
    "d.dataset.theme=s==='dark'||(s==='system'&&matchMedia('(prefers-color-scheme: dark)').matches)?'dark':'light';"
    "d.classList.add('js')})();"
)


def analytics(ga_id: str) -> str:
    if not ga_id:
        return ""
    return (
        "<script>if(!/^(localhost|127\\.0\\.0\\.1|\\[::1\\]|)$/.test(location.hostname)){"
        "var g=document.createElement('script');g.async=true;"
        f"g.src='https://www.googletagmanager.com/gtag/js?id={ga_id}';document.head.appendChild(g);"
        "window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};"
        f"gtag('js',new Date());gtag('config','{ga_id}');}}</script>"
    )


def person_jsonld(p: Page) -> str:
    person = p.site["person"]
    data = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": tr(person["name"], "en"),
        "alternateName": tr(person["name"], "zh"),
        "jobTitle": "Ph.D. Student",
        "affiliation": {"@type": "CollegeOrUniversity", "name": "The University of Texas at Austin"},
        "url": p.absolute_url(""),
        "image": p.absolute_url("assets/img/og-profile.jpg"),
        "sameAs": [person["scholar"], person["github"], person["linkedin"]],
    }
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def email_link(p: Page, inner: str, cls: str = "") -> str:
    user, _, domain = p.site["person"]["email"].partition("@")
    c = f' class="{cls}"' if cls else ""
    return (f'<a{c} href="#" data-u="{esc(user[::-1])}" data-d="{esc(domain[::-1])}" '
            f'title="{esc(user)} [at] {esc(domain.replace(".", " [dot] "))}">{inner}</a>')


def nav(p: Page) -> str:
    ui = p.ui

    def item(key, label):
        current = ' aria-current="page"' if p.key == key else ""
        return f'<li><a href="{p.page(key)}"{current}>{esc(label)}</a></li>'

    def sub(key, label, hint):
        current = ' aria-current="page"' if p.key == key else ""
        return (f'<li><a href="{p.page(key)}"{current}><span class="sub-title">{esc(label)}</span>'
                f'<span class="sub-hint">{esc(hint)}</span></a></li>')

    in_projects = " is-active" if p.key in ("research", "fun") else ""
    return f"""<ul class="nav-links">
      {item("about", ui["nav_about"])}
      {item("publications", ui["nav_publications"])}
      <li class="has-sub{in_projects}">
        <a href="{p.page("research")}" class="sub-parent">{esc(ui["nav_projects"])}{icon("chevron", "icon chevron")}</a>
        <ul class="sub">
          {sub("research", ui["nav_research"], ui["nav_research_hint"])}
          {sub("fun", ui["nav_fun"], ui["nav_fun_hint"])}
        </ul>
      </li>
      {item("cv", ui["nav_cv"])}
    </ul>"""


def lang_picker(p: Page) -> str:
    """A <details> menu listing every language by its own name; works without JS."""
    def option(lg):
        ui = p.site["ui"][lg]
        href = p.page(p.key, lg) if p.key in ROUTES else p.href(PREFIX[lg])
        current = ' aria-current="true"' if lg == p.lang else ""
        return (f'<li><a href="{href}" hreflang="{HTML_LANG[lg]}" lang="{HTML_LANG[lg]}"{current}>'
                f'<span>{esc(ui["lang_name"])}</span>{icon("check", "icon check")}</a></li>')

    return f"""<details class="lang-picker">
        <summary title="{esc(p.ui["lang_menu"])}"><span class="sr-only">{esc(p.ui["lang_menu"])}: </span>{icon("globe", "icon globe")}<span class="lang-code">{esc(p.ui["lang_short"])}</span>{icon("chevron", "icon chevron")}</summary>
        <ul class="lang-menu">{"".join(option(lg) for lg in LANGS)}</ul>
      </details>"""


def layout(p: Page, title: str, body: str, description: str | None = None) -> str:
    ui, site, person = p.ui, p.site, p.site["person"]
    name = p.t(person["name"])
    full_title = name if p.key == "about" else f"{title} · {name}"
    description = description or ui["site_description"]
    alternates = "".join(
        f'<link rel="alternate" hreflang="{HTML_LANG[lg]}" href="{p.absolute_url(PREFIX[lg] + ROUTES[p.key])}">'
        for lg in LANGS
    ) + f'<link rel="alternate" hreflang="x-default" href="{p.absolute_url(ROUTES[p.key])}">' if p.key in ROUTES else ""
    year = dt.date.today().year

    return f"""<!doctype html>
<html lang="{HTML_LANG[p.lang]}" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{p.absolute_url(p.path)}">
{alternates}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(name)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{p.absolute_url(p.path)}">
<meta property="og:image" content="{p.absolute_url('assets/img/og-profile.jpg')}">
<meta property="og:locale" content="{OG_LOCALE[p.lang]}">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#faf9f5" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#131614" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{p.asset('img/favicon.ico')}" sizes="32x32">
<link rel="icon" href="{p.asset('img/favicon-48.png')}" type="image/png">
<link rel="apple-touch-icon" href="{p.asset('img/apple-touch-icon.png')}">
<link rel="preload" href="{p.asset('fonts/newsreader-latin.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{p.asset('fonts/inter-latin.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{p.asset('css/style.css')}">
<script>{THEME_BOOT}</script>
<noscript><style>.authors-rest[hidden]{{display:inline!important}}.authors-tail{{display:none}}</style></noscript>
<script defer src="{p.asset('js/site.js')}"></script>
{analytics(site.get("google_analytics", ""))}
{person_jsonld(p) if p.key == "about" else ""}
</head>
<body>
<a class="skip-link" href="#main">{esc(ui["skip"])}</a>
<header class="site-header">
  <div class="container header-inner">
    <a class="brand" href="{p.page("about")}">{esc(name)}</a>
    <nav class="site-nav" id="site-nav" aria-label="{esc(ui["menu"])}">
    {nav(p)}
    </nav>
    <div class="nav-tools">
      {lang_picker(p)}
      <button class="icon-button theme-toggle" type="button" data-label-system="{esc(ui["theme_system"])}" data-label-light="{esc(ui["theme_light"])}" data-label-dark="{esc(ui["theme_dark"])}" aria-label="{esc(ui["theme_system"])}" title="{esc(ui["theme_system"])}">
        {icon("system", "icon i-system")}{icon("sun", "icon i-light")}{icon("moon", "icon i-dark")}
      </button>
      <button class="icon-button nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="{esc(ui["menu"])}">
        {icon("menu", "icon i-open")}{icon("close", "icon i-close")}
      </button>
    </div>
  </div>
  <div class="progress" aria-hidden="true"><span></span></div>
</header>
<main id="main" class="container">
{body}
</main>
<footer class="site-footer">
  <div class="container footer-inner">
    <p>© {year} {esc(name)}</p>
  </div>
</footer>
<button class="to-top" type="button" aria-label="{esc(ui["back_to_top"])}" title="{esc(ui["back_to_top"])}">{icon("up")}</button>
<div class="lightbox" hidden><button class="icon-button lightbox-close" type="button" aria-label="{esc(ui["close"])}">{icon("close")}</button><img alt=""></div>
</body>
</html>
"""


# --------------------------------------------------------------------------- components

def section_head(title: str, hid: str, more_href: str | None = None, more_label: str | None = None) -> str:
    more = f'<a class="more-link" href="{more_href}">{esc(more_label)} <span aria-hidden="true">→</span></a>' if more_href else ""
    return f'<div class="section-head"><h2 id="{hid}">{esc(title)}</h2>{more}</div>'


def page_head(p: Page, title: str, lead_html: str = "", above: str = "") -> str:
    lead = f'<div class="lead">{lead_html}</div>' if lead_html else ""
    return f'<header class="page-head">{above}<h1>{esc(title)}</h1>{lead}</header>'


def news_list(p: Page, items: list[dict]) -> str:
    rows = "\n".join(
        f'<li><time datetime="{esc(it["date"])}">{esc(fmt_date(it["date"], p.lang))}</time>'
        f'<div>{p.inline(p.t(it))}</div></li>'
        for it in items
    )
    return f'<ol class="news-list">\n{rows}\n</ol>'


def authors_html(p: Page, pub: dict, truncate: bool = False) -> str:
    def one(a):
        n = esc(a["name"])
        if a["star"]:
            n += f'<sup title="{esc(p.ui["equal_contribution"])}">*</sup>'
        return f'<span class="me">{n}</span>' if a["me"] else n

    names = [one(a) for a in pub["authors"]]
    # The word before the last name: "A, B, and C" / "A, B und C" / "A, B, C".
    last = {"en": " and " if len(names) == 2 else ", and ", "de": " und "}.get(p.lang, ", ")
    full = names[0] if len(names) == 1 else ", ".join(names[:-1]) + last + names[-1]
    if not truncate or len(names) <= 4:
        return full
    shown, rest = names[:3], names[3:]
    rest_html = ", " + ", ".join(rest[:-1]) + last + rest[-1]
    lead = ", " if p.lang == "en" else " "
    tail = f'{lead}<button type="button" class="more-authors">{esc(p.fmt("more_authors", n=len(rest)))}</button>'
    return (", ".join(shown) + f'<span class="authors-rest" hidden>{rest_html}</span>'
            f'<span class="authors-tail">{tail}</span>')


def venue_html(pub: dict, detail: bool) -> str:
    venue = pub.get("journal") or pub.get("booktitle") or ""
    s = f"<em>{esc(venue)}</em>"
    if detail and pub["type"] == "article":
        vol, num, pages = pub.get("volume"), pub.get("number"), pub.get("pages")
        if vol:
            s += f" {esc(vol)}" + (f"({esc(num)})" if num else "")
        if pages:
            s += (": " if vol else ", ") + esc(pages)
    if not detail:
        s += f", {esc(pub.get('year', ''))}"
    return s


def pub_links(p: Page, pub: dict) -> str:
    items = []
    if pub.get("cover"):
        items.append(ext_link(pub["cover"], esc(p.ui["cover"]) + ' <span aria-hidden="true">↗</span>', "badge"))
    if pub.get("doi"):
        items.append(ext_link("https://doi.org/" + pub["doi"], 'DOI <span aria-hidden="true">↗</span>'))
    if pub.get("pdf"):
        items.append(ext_link(pub["pdf"], 'PDF <span aria-hidden="true">↗</span>'))
    if pub.get("code"):
        items.append(ext_link(pub["code"], esc(p.ui["code"]) + ' <span aria-hidden="true">↗</span>'))
    return f'<p class="pub-links">{"".join(items)}</p>' if items else ""


def pub_selected(p: Page, pub: dict) -> str:
    thumb = ""
    if pub.get("preview"):
        full = "pubs/" + pub["preview"]
        small = full.rsplit(".", 1)[0] + "-thumb." + full.rsplit(".", 1)[1]
        src = small if (ASSETS / "img" / small).exists() else full
        thumb = (f'<a class="pub-thumb" href="{esc(p.asset("img/" + full))}" data-zoom data-alt="{esc(pub["title"])}">'
                 f'<img src="{esc(p.asset("img/" + src))}" alt="" loading="lazy"></a>')
    return f"""<li class="pub{'' if thumb else ' no-thumb'}">
  {thumb}
  <div class="pub-body">
    <h3 class="pub-title">{esc(pub["title"])}</h3>
    <p class="pub-authors">{authors_html(p, pub, truncate=True)}</p>
    <p class="pub-venue">{venue_html(pub, detail=False)}</p>
    {pub_links(p, pub)}
  </div>
</li>"""


def pub_row(p: Page, pub: dict) -> str:
    search = " ".join([pub["title"], *(a["name"] for a in pub["authors"]),
                       pub.get("journal", ""), pub.get("booktitle", ""), pub.get("year", "")]).lower()
    return f"""<li class="pub-row" data-search="{esc(search)}">
  <div class="pub-year">{esc(pub.get("year", ""))}</div>
  <div class="pub-body">
    <h3 class="pub-title">{esc(pub["title"])}</h3>
    <p class="pub-authors">{authors_html(p, pub)}</p>
    <p class="pub-venue">{venue_html(pub, detail=True)}</p>
    {pub_links(p, pub)}
  </div>
</li>"""


def inline_svg(p: Page, rel: str, title: str, labels: dict) -> str:
    svg = (ASSETS / "img" / rel).read_text("utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
    for source, local in labels.items():
        svg = svg.replace(f">{source}<", f">{esc(local)}<")
    return re.sub(r"(<title[^>]*>).*?(</title>)", lambda m: m.group(1) + esc(title) + m.group(2), svg, count=1)


def project(p: Page, proj: dict, labels: dict, heading: str = "h2") -> str:
    t = p.t
    if proj.get("svg"):
        media = f'<div class="plate-frame plate-svg">{inline_svg(p, proj["svg"], t(proj.get("alt", "")) or t(proj["title"]), labels)}</div>'
    elif proj.get("image"):
        src, alt = esc(p.asset("img/" + proj["image"])), esc(t(proj.get("alt", "")))
        if proj.get("link_image"):
            media = (f'<a class="plate-frame plate-shot" href="{esc(proj["link_image"])}" target="_blank" rel="noopener">'
                     f'<img src="{src}" alt="{alt}" loading="lazy"></a>')
        else:
            media = (f'<a class="plate-frame" href="{src}" data-zoom data-alt="{alt}">'
                     f'<img src="{src}" alt="{alt}" loading="lazy"></a>')
    else:
        media = ""
    figure = f'<figure class="plate">{media}</figure>' if media else ""
    meta = " · ".join(x for x in (p.inline(t(proj.get("status", ""))), esc(t(proj.get("people", "")))) if x)
    links = "".join(
        ext_link(link["url"], esc(t(link["label"])) + ' <span aria-hidden="true">↗</span>') for link in proj.get("links", [])
    )
    return f"""<article class="project{'' if figure else ' no-media'}" id="{esc(proj["id"])}">
  {figure}
  <div class="project-body">
    <p class="eyebrow">{esc(t(proj.get("tags", "")))}</p>
    <{heading} class="project-title">{esc(t(proj["title"]))}</{heading}>
    {f'<p class="project-meta">{meta}</p>' if meta else ""}
    <div class="prose">{p.blocks(t(proj["summary"]))}</div>
    {f'<p class="project-links">{links}</p>' if links else ""}
  </div>
</article>"""


def subnav(p: Page) -> str:
    def tab(key):
        current = ' aria-current="page"' if p.key == key else ""
        return f'<a href="{p.page(key)}"{current}>{esc(p.ui["nav_" + key])}</a>'
    return f'<nav class="subnav" aria-label="{esc(p.ui["projects"])}">{tab("research")}{tab("fun")}</nav>'


# --------------------------------------------------------------------------- pages

def render_about(p: Page) -> str:
    person, home, ui = p.site["person"], p.site["home"], p.ui
    contact = "".join([
        f'<li>{email_link(p, icon("mail") + esc(ui["email"]))}</li>',
        f'<li>{ext_link(person["scholar"], icon("scholar") + esc(ui["scholar"]))}</li>',
        f'<li>{ext_link(person["github"], icon("github") + esc(ui["github"]))}</li>',
        f'<li>{ext_link(person["linkedin"], icon("linkedin") + esc(ui["linkedin"]))}</li>',
    ])
    selected = "\n".join(pub_selected(p, pub) for pub in p.data["pubs"] if pub["selected"])
    news = p.data["news"][: home.get("news_limit", 5)]
    body = f"""<section class="intro">
  <div class="intro-text">
    <h1 class="intro-name">{esc(p.t(person["name"]))}</h1>
    <p class="intro-lead">{p.inline(p.t(home["lead"]))}</p>
    <ul class="contact">{contact}</ul>
  </div>
  <img class="portrait" src="{esc(p.asset("img/" + person["photo"]))}" alt="{esc(p.t(person["name"]))}" width="320" height="320" fetchpriority="high">
</section>

<section class="section" aria-labelledby="about-h">
  {section_head(ui["about"], "about-h")}
  <div class="prose prose-lg">{p.blocks(p.t(home["bio"]))}</div>
</section>

<section class="section" aria-labelledby="pubs-h">
  {section_head(ui["selected_publications"], "pubs-h", p.page("publications"), ui["all_publications"])}
  <ol class="pubs">
{selected}
  </ol>
</section>

<section class="section" aria-labelledby="news-h">
  {section_head(ui["news"], "news-h", p.page("news"), ui["all_news"])}
  {news_list(p, news)}
</section>"""
    return layout(p, ui["nav_about"], body)


def render_publications(p: Page) -> str:
    ui = p.ui
    pubs = p.data["pubs"]
    conf = [x for x in pubs if x["type"] != "article"]
    groups = [("journals", [x for x in pubs if x["type"] == "article"]),
              ("conference_papers", [x for x in conf if x.get("kind", "").lower() != "abstract"]),
              ("conference_abstracts", [x for x in conf if x.get("kind", "").lower() == "abstract"])]
    groups_html = "\n".join(
        f"""<section class="pub-group" aria-labelledby="{gid}-h">
  {section_head(ui[gid], gid + "-h")}
  <ol class="pub-list">
{chr(10).join(pub_row(p, x) for x in items)}
  </ol>
</section>""" for gid, items in groups if items)
    body = f"""{page_head(p, ui["nav_publications"], p.inline(ui["publications_lead"]))}
<div class="filter">
  <label class="filter-box">{icon("search")}<span class="sr-only">{esc(ui["filter_label"])}</span>
    <input id="pub-filter" type="search" autocomplete="off" spellcheck="false" placeholder="{esc(ui["filter_placeholder"])}">
  </label>
  <p class="filter-status sr-only" aria-live="polite" data-some="{esc(ui["filter_some"])}"></p>
</div>
{groups_html}
<p class="filter-empty" hidden>{esc(ui["filter_none"])}</p>"""
    return layout(p, ui["nav_publications"], body)


def render_projects(p: Page, which: str) -> str:
    data = p.data["projects"][which]
    labels = p.data["projects"]["research"].get("svg_labels", {}).get(p.lang, {})
    title = p.t(data["title"])
    parts = [page_head(p, title, p.blocks(p.t(data["lead"])), above=subnav(p))]
    parts.append('<div class="projects">\n' + "\n".join(project(p, x, labels) for x in data["project"]) + "\n</div>")
    return layout(p, title, "\n".join(parts))


def render_cv(p: Page) -> str:
    ui = p.ui

    def row(e):
        if "label" in e:
            items = "".join(f"<li>{p.inline(p.t(x))}</li>" for x in e["items"])
            return (f'<li class="cv-row"><div class="cv-when">{esc(p.t(e["label"]))}</div>'
                    f'<div class="cv-what"><ul class="cv-items">{items}</ul></div></li>')
        when = fmt_range(e["start"], e["end"], p.lang, ui["present"])
        bits = [f'<p class="cv-title">{p.inline(p.t(e["title"]))}</p>']
        if e.get("org"):
            bits.append(f'<p class="cv-org">{p.inline(p.t(e["org"]))}</p>')
        if e.get("detail"):
            bits.append(f'<p class="cv-detail">{p.inline(p.t(e["detail"]))}</p>')
        return f'<li class="cv-row"><div class="cv-when">{esc(when)}</div><div class="cv-what">{"".join(bits)}</div></li>'

    sections = []
    for s in p.data["cv"]:
        inner = []
        if s.get("entry"):
            inner.append('<ol class="cv-list">' + "".join(row(e) for e in s["entry"]) + "</ol>")
        for g in s.get("group", []):
            inner.append(f'<h3 class="cv-group">{esc(p.t(g["title"]))}</h3>')
            inner.append('<ol class="cv-list">' + "".join(row(e) for e in g["entry"]) + "</ol>")
        sections.append(f'<section class="cv-section" id="{esc(s["id"])}" aria-labelledby="{esc(s["id"])}-h">'
                        f'{section_head(p.t(s["title"]), s["id"] + "-h")}{"".join(inner)}</section>')
    body = page_head(p, ui["nav_cv"]) + "\n" + "\n".join(sections)
    return layout(p, ui["nav_cv"], body)


def render_news(p: Page) -> str:
    ui = p.ui
    body = page_head(p, ui["nav_news"], f"<p>{esc(ui['news_lead'])}</p>") + news_list(p, p.data["news"])
    return layout(p, ui["nav_news"], body)


def render_404(data: dict) -> str:
    p = Page(data, "en", "not_found", absolute=True)
    texts = "\n".join(
        f'  <p class="lead" lang="{HTML_LANG[lg]}">{esc(data["site"]["ui"][lg]["not_found_text"])}</p>' for lg in LANGS)
    homes = json.dumps(["/" + PREFIX[lg] for lg in LANGS if PREFIX[lg]])
    body = f"""<section class="not-found">
  <p class="eyebrow">404</p>
  <h1>{esc(p.ui["not_found_title"])}</h1>
{texts}
  <p><a class="more-link" href="/">{esc(p.ui["not_found_link"])} <span aria-hidden="true">→</span></a></p>
</section>
<script>setTimeout(function(){{var h={homes}.filter(function(x){{return location.pathname.indexOf(x)===0}})[0];location.replace(h||'/')}},3000)</script>"""
    return layout(p, p.ui["not_found_title"], body)


def redirect_page(target: str, canonical: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Redirecting…</title>
<link rel="canonical" href="{esc(canonical)}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={esc(target)}">
<script>location.replace({json.dumps(target)})</script>
<p><a href="{esc(target)}">Continue to the new page</a></p>
</html>
"""


# --------------------------------------------------------------------------- build

def load() -> dict:
    read = lambda name: tomllib.loads((CONTENT / name).read_text("utf-8"))  # noqa: E731
    return {
        "site": read("site.toml"),
        "news": read("news.toml")["item"],
        "cv": read("cv.toml")["section"],
        "projects": read("projects.toml"),
        "pubs": parse_bib((CONTENT / "papers.bib").read_text("utf-8")),
    }


def write(rel: str, text: str) -> None:
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


def build() -> list[str]:
    data = load()
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ASSETS, OUT / "assets")

    renderers = {
        "about": render_about,
        "publications": render_publications,
        "research": lambda p: render_projects(p, "research"),
        "fun": lambda p: render_projects(p, "fun"),
        "cv": render_cv,
        "news": render_news,
    }
    pages = []
    for lang in LANGS:
        for key, render in renderers.items():
            p = Page(data, lang, key)
            write(p.path + "index.html", render(p))
            pages.append(p.path)
        if lang not in LEGACY_LANGS:
            continue
        for old, new in REDIRECTS.items():
            src = PREFIX[lang] + old.format(lang=lang)
            dummy = Page(data, lang, "about")
            dummy.path = src
            write(src + "index.html", redirect_page(dummy.href(PREFIX[lang] + new), dummy.absolute_url(PREFIX[lang] + new.split("#")[0])))

    write("404.html", render_404(data))
    url = data["site"]["url"].rstrip("/")
    today = dt.date.today().isoformat()
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{url}/{path}</loc><lastmod>{today}</lastmod></url>\n" for path in pages)
          + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {url}/sitemap.xml\n")
    write(".nojekyll", "")
    return check_links()


def check_links() -> list[str]:
    """Return internal links and image sources that point at missing files."""
    broken = []
    for page in OUT.rglob("*.html"):
        if page.name == "404.html":
            continue
        for ref in re.findall(r'(?:href|src)="([^"]+)"', page.read_text("utf-8")):
            ref = html.unescape(ref)
            if re.match(r"^(?:[a-z]+:|#|//)", ref):
                continue
            target = ref.split("#")[0].split("?")[0]
            path = (page.parent / target).resolve()
            if target.endswith("/") or path.is_dir():
                path = path / "index.html"
            if not path.exists():
                broken.append(f"{page.relative_to(OUT)} -> {ref}")
    return broken


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--serve", action="store_true", help="preview the built site locally")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    broken = build()
    n = sum(1 for _ in OUT.rglob("*.html"))
    print(f"Built {n} pages into {OUT.relative_to(ROOT)}/")
    if broken:
        print("Broken internal links:", *broken, sep="\n  ")
        sys.exit(1)
    if args.serve:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"Previewing at http://localhost:{args.port}/  (Ctrl+C to stop)")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
