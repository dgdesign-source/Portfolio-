# Dan Guo — portfolio

A plain static website: no platform and no monthly portfolio fee. You own every file.

```
content/      one text file per case study (edit these)
src/          style.css and favicon.svg
build.py      turns content/ into the finished site/
site/         the finished website (this is what gets published)
.github/      automatic publishing to GitHub Pages
```

## Put it online (GitHub Pages, free)

1. Create a free account at github.com if you don't have one.
2. Create a new **public** repository, e.g. `portfolio`.
3. On the repo page choose **Add file → Upload files**, drag in everything from this folder (including the hidden `.github` folder), then **Commit changes**.
   - On a Mac, press Cmd+Shift+. in Finder to see `.github`.
4. **Settings → Pages →** under "Build and deployment" set **Source: GitHub Actions**.
5. **Settings → Secrets and variables → Actions → Variables → New repository variable**
   Name: `PORTFOLIO_EMAIL` Value: the email you want visitors to use.
6. **Actions** tab → "Build and deploy" → **Run workflow**.
   After ~1 minute the site is live at `https://<your-username>.github.io/portfolio/`.

The first run copies every image and your resume off uxfolio into your repo, so the site keeps working after you cancel uxfolio. **Let that first run finish before cancelling.**

## Use your own domain (optional, ~$12/year)

1. Buy a domain (Cloudflare Registrar, Porkbun, Namecheap…).
2. In the repo: **Settings → Pages → Custom domain**, enter e.g. `danguo.design`, save.
3. At your domain registrar, add DNS records:
   - `A` records for `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - `CNAME` record for `www` → `<your-username>.github.io`
4. Back in Settings → Pages, tick **Enforce HTTPS** once it becomes available.
5. In `build.py`, set `"url": "https://yourdomain"` so link previews work.

## Editing

Change text in `content/*.txt`, then commit — the site rebuilds automatically.
Each line starts with a tag:

| Tag | Meaning |
|---|---|
| `H3` / `H4` / `H5` | section heading, sub-heading, small heading |
| `P` | paragraph (`**bold**` works) |
| `UL` | bullet list, items separated by `;` |
| `I` | image file name (images in a row are grouped) |
| `GRID` | phone screenshots in a grid, `;`-separated |
| `CAP` | caption under an image |
| `Q` | large "How might we…" statement |
| `STATS` | big numbers: `6x=faster estimates;70%=error reduction` |
| `STEPS` | process steps |
| `QUOTE` | client quote |
| `NOTE` | small disclaimer |

To add a new case study: copy an existing `.txt`, change the `META` lines, add its name to `ORDER` in `build.py`, and put new images in `site/assets/files/<id>/`.

To preview on your computer: `python3 build.py` then open `site/index.html`.
