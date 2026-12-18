# Chen Wang · Personal Homepage

[中文](README.md)

A personal homepage built with Jekyll. **Cloudflare Pages is the primary site**, with GitHub Pages retained as a backup and rollback entry.

🔗 Primary: **[chenchen913.pages.dev](https://chenchen913.pages.dev)**
🔗 Backup: **[chenchen913.github.io](https://chenchen913.github.io)**

## Tech Stack

- Jekyll static site generator
- Cloudflare Pages (primary) + GitHub Pages (backup)
- GitHub Actions builds and deploys both sites
- Bilingual standalone pages (Chinese / English)
- Responsive design (desktop / tablet / mobile)

## Directory Structure

```
├── _config.yml          # Jekyll global config (url, collections, exclude, etc.)
├── _config.cloudflare.yml # Cloudflare override: url → pages.dev, and includes _headers
├── _headers             # Cloudflare Pages response headers; included only from
│                        # _config.cloudflare.yml (never _config.yml, or github.io/_headers leaks)
├── _data/               # Site data (edit content mostly here)
│   ├── personal.yml     #   name, intro, footer date, etc.
│   ├── education.yml    #   education history
│   ├── experience.yml   #   work experience
│   ├── skills.yml       #   skill list
│   ├── social.yml       #   email, GitHub and other social links
│   └── navigation.yml   #   navbar labels
├── _layouts/
│   ├── default.html     # homepage layout (shared by index.html / en.html)
│   └── detail.html      # detail page layout (projects / publications)
├── _projects/           # project detail pages (Markdown, bilingual via <!-- PAGE_ENGLISH_SPLIT_2026 --> separator)
├── _publications/       # publication detail pages (same as above)
├── docs/                # internal docs (not published), see docs/README.md
│   ├── acceptance-*.md  #   migration acceptance record & decision rationale
│   ├── history/         #   audit conclusions, completed implementation plans
│   ├── reference/       #   general reference material (e.g. Cloudflare migration)
│   └── push-via-api.py  #   Git Data API fallback when local git push is blocked
├── CONTENT-GUIDE.md     # content maintenance guide (not published)
├── DEPLOY.md            # deployment guide (not published)
├── TROUBLESHOOTING.md   # troubleshooting guide (not published)
├── assets/              # avatar, PDFs, PDF viewer, vendored libs (vendor/), og-image.png, favicon
├── index.html           # Chinese homepage entry
├── en.html              # English homepage entry
├── 404.html             # 404 page
├── index_empty.html     # homepage temporarily-closed page (not published)
├── portfolio-single-file.html  # offline single-file fallback (not published; content checked by check_portfolio_sync.py)
├── style.css / script.js # site-wide styles and interaction scripts
├── update-date.py       # syncs homepage and fallback footer/banner dates and the sync marker
├── check_portfolio_sync.py     # verifies single-file page stays content-synced with data
├── generate_assets.py   # generates og share image and PNG favicon (Pillow)
├── backup.ps1           # local backup script (keeps N most recent backups)
├── robots.txt           # search-engine crawler rules
├── LICENSE              # open-source license
├── Gemfile / Gemfile.lock / .ruby-version  # Ruby dependencies
├── requirements-ci.txt  # CI Python deps (pinned + hash-verified)
├── .editorconfig / .gitattributes / .gitignore  # editor / line-ending / ignore rules
└── .github/workflows/   # GitHub Actions deployment config
```

> `DEPLOY.md`, `TROUBLESHOOTING.md`, `CONTENT-GUIDE.md` and other internal docs are
> listed in `exclude` in `_config.yml` and never published. `backups/` holds local
> snapshots and is git-ignored.
>
> `portfolio-single-file.html` is a maintained single-file fallback page for
> offline viewing when the hosted sites are unavailable. It is also excluded
> from the build — please do not delete it.

## Local Preview

Requires Ruby 3.3 (see `.ruby-version`):

```bash
bundle install
bundle exec jekyll serve
# open http://127.0.0.1:4000 in your browser
```

If installing Ruby is inconvenient, just push to GitHub and let Actions build it.

## Editing Workflow

Edit both languages in `_data/`, `_projects/` and `_publications/`. Use a Python 3.13 virtual environment and run the applicable steps below.

```bash
python -m pip install --require-hashes -r requirements-ci.txt
# Content edits refresh dates and regenerate the offline file
python update-date.py
# For layout, style, script, avatar or navigation changes, preserve content dates
python check_portfolio_sync.py --write
python check_portfolio_sync.py
python docs/test_quality.py
```

Commit the generated `portfolio-single-file.html` with the changes. PRs, `codex/**` branches and weekly checks validate both builds without publishing. A push to main or a manual deploy from main releases both validated artifacts independently. Check the two URLs, content and asset hashes. The English landing pages use [Cloudflare /en](https://chenchen913.pages.dev/en) and [GitHub /en.html](https://chenchen913.github.io/en.html). See [deployment notes](DEPLOY.md).

## License

Source code is licensed under the [MIT License](LICENSE); personal information,
written content, images and PDF documents are All Rights Reserved.
