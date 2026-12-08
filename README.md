# zhongxuanwu.github.io

Source for my academic homepage, [zhongxuanwu.github.io](https://zhongxuanwu.github.io/), in English, Chinese, and German.

It is a plain static site. One Python script (`build.py`, standard library only) turns the content files into HTML. There is no Ruby, Node, or package to install.

## Preview locally

Needs Python 3.11 or newer.

```bash
python3 build.py --serve
```

Open <http://localhost:8000>. Re-run the command after editing to see changes. `python3 build.py` alone just builds into `_site/`.

The build checks every internal link and image, and fails if one points at a missing file.

## Edit content

Everything you would normally change lives in `content/`:

| File | What it holds |
| --- | --- |
| `content/site.toml` | Name, links, About page text, and all interface labels in both languages |
| `content/news.toml` | News items, newest first (the About page shows the latest five) |
| `content/papers.bib` | Publications in BibTeX; `selected = {true}` also lists one on the About page |
| `content/cv.toml` | CV sections: education, services, experiences, honors |
| `content/projects.toml` | The Research and Fun pages |

Text fields are either one string or `{ en = "...", zh = "...", de = "..." }`; a missing language falls back to English. Longer text takes a little Markdown: blank lines between paragraphs, `[label](https://...)` for links, `*italic*`, `**bold**`, plus two shortcuts:

- `[hikes](img:life/hike.webp)` opens an image from `assets/img/` in a lightbox.
- `[my research](page:research)` links to another page of this site in the same language.

## Layout

| Path | Purpose |
| --- | --- |
| `build.py` | Page templates, BibTeX reader, redirects for old URLs, sitemap, link check |
| `content/` | All text and data |
| `assets/css/style.css` | Styles; colors are tokens at the top, with a dark-mode set |
| `assets/js/site.js` | Theme switch, language menu, mobile menu, publication filter, lightbox, reading progress |
| `assets/img/`, `assets/fonts/` | Images and self-hosted fonts (Inter and Newsreader, SIL Open Font License) |
| `.github/workflows/deploy.yml` | Builds on every push and publishes `_site/` to the `gh-pages` branch |

Pages: About (`/`), Publications, Projects (Research and Fun), CV, and News, each also under `/zh/` (Chinese) and `/de/` (German). Old addresses such as `/services/` and `/projects/` redirect to their new pages.

## Deploy

Push to `main`. GitHub Actions runs `python3 build.py` and publishes `_site/` to the `gh-pages` branch, which GitHub Pages serves.
