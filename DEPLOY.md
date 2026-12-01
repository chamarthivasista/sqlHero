# Hosting SQL Hero free on GitHub Pages

The site is 100% static (SQLite runs in the browser via WebAssembly), so GitHub Pages hosts it for free.
A GitHub Actions workflow (`.github/workflows/deploy.yml`) runs `python3 build_site.py` to generate
`site/seed.sql` + `site/data.json`, then publishes the `site/` folder. Result: `https://<your-username>.github.io/<repo>/`

## Plan
1. Create an empty GitHub repo (public = free Pages on all plans; private Pages needs a paid plan).
2. Push this folder to `main`.
3. Repo → **Settings → Pages → Build and deployment → Source: GitHub Actions**.
4. The workflow runs on every push (or run it manually from the **Actions** tab). Open the URL from the deploy job.
5. Update flow: edit `questions.py` / `topics/*.md` / `setup_db.py` → commit → push → auto-redeploy.

## Commands (using the `gh` CLI, already installed)
```bash
cd /Users/nagarjunakuncham/Documents/int_prep
gh auth login                                   # once, if not logged in
git init -b main
git add .
git commit -m "SQL Hero: SQL interview prep site"
gh repo create sql-hero --public --source=. --remote=origin --push
gh api -X POST repos/:owner/sql-hero/pages -f build_type=workflow   # enable Pages (or use Settings → Pages)
gh workflow run deploy.yml                      # optional manual trigger
gh run watch                                    # follow the deploy
```
Without `gh`: create the repo on github.com, then
`git remote add origin https://github.com/<you>/sql-hero.git && git push -u origin main`.

## Notes
- All asset paths are relative, so the project sub-path (`/sql-hero/`) works with no config.
- Tables are re-created and data re-loaded in the browser on every page load; progress/drafts live in each visitor's browser (localStorage).
- `site/vendor/` (sql.js, marked) is committed so the site works offline and has no CDN dependency.
- Custom domain (optional): Settings → Pages → Custom domain.
- Generated files (`seed.sql`, `data.json`, `practice.db`) are git-ignored; CI regenerates them.
