# Data Centre Evidence Atlas

A Popskunk Industries proof of concept: open, Scotland-specific evidence on where data centres could go and what proposals claim compared with what public data shows.

## Pages

| Path | What it is |
|---|---|
| `/` | Landing page |
| `/fife/` | Cato proposal at Auchtertool, including the extended visibility (ZTV) layer and `cato_ztv_extended.png` |
| `/north-lanarkshire/` | North Lanarkshire pilot |
| `/scotland/` | National hexagon siting screen |

Each published page is a single self-contained HTML file built from `templates/` and `data/` by `scripts/build.py`. D3 v7 loads from cdnjs; there is no server. To change any content, edit `data/` and rebuild — see [DATA.md](DATA.md).

## Keeping it up to date

- **Weekly register update (automatic).** The *Update registers* GitHub Action runs every Monday. It fetches NESO's TEC register (and SPEN headroom once enabled), rebuilds the pages and commits only if something changed. Run it any time from the Actions tab → *Update registers* → *Run workflow*.
- **Weekly planning scan (reviewed).** A scheduled Claude task checks the planning applications and topics in `data/config/watchlist.json`, edits the data with sources and evidence tags, and opens a pull request. Nothing goes live until the pull request is merged.
- **Build check.** Every pull request is checked to make sure the pages match the data.

## Publishing on GitHub Pages

1. Upload the contents of this folder to the root of a public repository.
2. Settings → Pages → Deploy from a branch → `main`, `/ (root)`.
3. The site appears at `https://<account>.github.io/<repository>/`.
4. Optional: add a `CNAME` file containing your domain and point a DNS CNAME record at `<account>.github.io`.

## Evidence tags

- **observed**: public data or a fact on record
- **claimed**: stated by the developer or a listing
- **estimate**: our calculation, with assumptions shown on the page
- **unknown**: not found; never counted as a pass

There is no composite score.

## Data and licences

- Council boundaries: ONS, via UK-GeoJSON (Open Government Licence v3.0)
- Terrain for the visibility map: OS Terrain 50 (Open Government Licence v3.0). Contains OS data © Crown copyright and database right 2026.
- Distribution network headroom: SP Energy Networks NDP Network Scenario Headroom Report (SPD). **Licence terms to be confirmed before wide publication.** Pages show only derived years and percentages, not raw MW.
- Transmission projects: NESO Transmission Entry Capacity register (NESO Open Data Licence).
- Proposal facts: public reporting and planning documents, cited on each page.

See `LICENSE.md` for the terms covering the code and analysis.

## Caveats

This is a screening tool, not professional planning, engineering or landscape advice. The visibility map is a bare-ground model on 50 m terrain: trees and buildings are ignored, building positions are traced from the developer's figure, and heights are assumed (20 m and 35 m cases).
