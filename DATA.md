# Editing the atlas data

The pages in `fife/`, `north-lanarkshire/` and `scotland/` are **generated**. Never edit them directly. Edit the JSON in `data/`, then run:

```
python scripts/build.py
```

That rebuilds every page from `templates/` and `data/`. The "Check pages match data" workflow fails any pull request where the pages and data disagree.

## Where things live

| File | What it holds | Updated by |
|---|---|---|
| `data/fife/proposals.json` | Cato's full scorecard: status, claims, ratings, biodiversity items | Planning scan (reviewed PR) |
| `data/north-lanarkshire/proposals.json` | Scorecards for the North Lanarkshire proposals | Planning scan (reviewed PR) |
| `data/scotland/register.json` | National list of proposals: name, council, developer, MW, stage, note, position, atlas link | Planning scan (reviewed PR) |
| `data/fife/others.json` | ILI Group's three Scottish sites, for the Fife cumulative chart | Planning scan (reviewed PR) |
| `data/*/sources.json` | Source list. Keys are referenced by `src` and `statusSrc` arrays | Planning scan (reviewed PR) |
| `data/*/towns.json` | Settlements used for heat demand estimates | By hand |
| `data/*/tec.json` | Nearby transmission projects from NESO's TEC register | Weekly Action (automatic) |
| `data/*/spd.json`, `data/shared/local.json`, `data/scotland/national.json` | SPEN local network outlook (derived years and percentages only) | Weekly Action, once SPEN is enabled |
| `data/fife/ztv.json` | Cato visibility layer | By hand (re-run the viewshed) |
| `data/meta.json` | "Last checked" dates shown on the pages | Both |
| `data/config/registers.json` | Register URLs, keywords and SPEN derivation rules | By hand |
| `data/config/watchlist.json` | What the weekly planning scan looks for | By hand |

A proposal can appear in more than one file. Cato is in `fife/proposals.json`, `fife/others.json` and `scotland/register.json`. When its status or capacity changes, update every copy.

## Rules for any change

1. **Every new fact needs a source.** Add an entry to the right `sources.json` (`{"t": "Publisher: headline (Month Year)", "u": "https://..."}`), then reference its key.
2. **Tag honestly.**
   - `observed`: a fact on record, such as a council decision, a register entry or a published document.
   - `claimed`: something the developer or a listing says.
   - `estimate`: our own calculation.
   - `unknown`: not found.

   A developer's figure stays `claimed` even when repeated by a newspaper.
3. **Never turn unknown into a pass.** A missing figure stays `null` or `unknown`.
4. **Ratings** (`r`: `good`, `caution`, `concern`, `unknown`) change only when the evidence changes. Say why in the pull request.
5. **Keep history in the text.** For example: "Approved by Fife Council on 3 March 2027 (previously: EIA required, Dec 2026)".
6. **Dates in `meta.json`** use ISO format (`2027-01-12`).

## SPEN data

SPEN headroom refresh is switched off in `data/config/registers.json` (`"enabled": false`) until SPEN's licence terms are confirmed.

To turn it on:
1. Set `"enabled": true` in `data/config/registers.json`.
2. Add a repository secret called `SPEN_API_KEY`, created from your SP Energy Networks open data account.

To run it once by hand with a downloaded export:

```
python scripts/update_registers.py --skip-tec --spd-csv path/to/spd-nshr-data-workbook.csv
```
