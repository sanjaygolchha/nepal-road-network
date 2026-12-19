# Nepal Road Network (formerly Nepal Highway Router) — project handover

Owner: Sanjay Golchha (personal hobby project). Credit line on every output: **"Made by Sanjay Golchha using AI"**.
Style: green brand theme, sans-serif fonts only (no serif).

## Goal
A free, public, fully automated Nepal highway / logistics route planner in metro-map style:
- interactive map of the national highway network (150 places, 200 road segments)
- quickest / shortest route by vehicle type (4x4, car, bus, small truck, big truck)
- live road status (open / caution / closed) updated automatically by AI from news and official sources
- **no human moderation and zero running cost** (owner's explicit requirement)

## Folder layout
| Path | What it is |
|---|---|
| `site/index.html` | The interactive Router page (single file: markup, CSS, JS). Loads `network.json` with `fetch`. |
| `site/network.json` | **Single source of truth** for the network. Every view reads it. |
| `print/poster.html` | Large-format print poster (1800x1273 px, A-series ratio). Has a copy of the network **embedded** as `const NET=...` — re-embed after editing `network.json`. |
| `print/render.py` | Renders the poster to PNG/PDF with Playwright. `python render.py 6 poster.png poster.pdf` gives ~10800 px wide (300 dpi at A0-ish). |
| `osm-pipeline/` | Python scripts that measured segment km from the HOT OSM Nepal roads GeoPackage (see below). |
| `tools/octi.py`, `tools/octi2.py` | Metro-style line checker / octilinearizer (all drawn lines H, V or 45°). |

## network.json format
Top-level keys: `version` (date string), `source`, `LINES`, `N`, `E`, `INFO`, `HQ`, `AIR`.

**Nodes** `N[id] = [name, x, y, tier, [lx, ly, anchor], sub, {cap, nat, b, icd, tg}]`
- `x,y` are schematic canvas coordinates (not lat/lon). tier: 1 major, 2, 3, `'j'` junction.
- `[lx,ly,anchor]` label offset and SVG text-anchor. `sub` = small subtitle or null.
- flags: `cap` provincial capital, `nat` national capital, `b` border crossing, `icd` dry port, `tg` tag position.
**INFO[id]** = `{dist, alt, lat, lon}` (district, altitude m, approx coordinates).
**HQ** = list of node ids that are district headquarters (all 77 are on the map).
**AIR** = `[id, name, kind, offset?]` airports.
**LINES** = `{code: [display name, colour key]}`, e.g. `EW: ["Mahendra Hwy (East–West)", "ew"]`; colours are defined in the page CSS/JS.

**Edges** `E[] = {a, b, km, line, cls, fl, via, d, off, mk, src}`
- `cls`: `T` trunk (thick), `P` primary, `R` regional (thin).
- `fl` flags (string of letters):
  `h` hill road · `s` seasonal · `u` under construction · `g` gap (unbuilt bridge) ·
  `x` not routed (Fast Track, shared sections) · `o` shared parallel drawn line ·
  `n` no heavy trucks · `l` light vehicles only
- `via`: list of `[x,y]` bend points so the drawn line is octilinear (metro style). `o` edges copy their base edge's via.
- `d`: km-label placement `b a l r ur ll aa`, or `-` for none.
- `off`: parallel offset for shared lines.
- `mk`: marker `[type, name, detail]`, type `x` broken bridge, `l` landslide-prone, `q` other.
- `src`: where km came from — `osm` (measured on OSM, 124 edges), `checked` (verified against references, 28), `est` (estimate, 28).

Sanity distances the network reproduces (km): Kathmandu–Pokhara 207, –Birgunj 135, –Biratnagar 384, –Kakarbhitta 468,
–Nepalgunj 520, –Mahendranagar 699, –Janakpur 227, –Dhangadhi 672; Butwal–Pokhara 160; Narayanghat–Butwal 118; Surkhet–Jumla 244.
Only Bhanudangi, Kimathanka and Olangchungola are unreachable (genuinely unbuilt).

## Router page notes (site/index.html)
- `start(NET)` builds everything; vehicle rules in `VEH`; Dijkstra in `route()`; drawing in `svg()`; pan/zoom via viewBox.
- URL hash `#r-<from>-<to>-<veh>` restores a route.
- **Live status** is read from `site/status.json` (`{updated, segments: {"<a>-<b>": {state, note, updated, by, source, confidence, expires}}}`),
  re-fetched every 5 minutes; expired entries are ignored; `closed` segments are excluded from routing. Written by the Phase 3 updater.

## Public site (Phase 1, Dec 2026)
- Pages: `site/index.html` (map + router), `site/about.html` (disclaimer, sources, privacy), `site/poster.html` (name/email form, then PDF download).
- `site/config.js` holds the public Web3Forms access key (`web3formsKey`); empty = poster downloads paused. Form posts to api.web3forms.com, which emails the owner.
- Poster PDF is `site/downloads/nepal-road-network-poster.pdf` (render of `print/poster.html`, still titled "Nepal Highway Metro Map").
- Audience: planners (logistics, marketing, projects). Demonstration project: keep disclaimers prominent. AI for status: Google Gemini free tier only.
- Local test: `python -m http.server 8765` inside `site/`.

## Planned public deployment (decided: free + fully automatic)
| Part | Choice |
|---|---|
| Hosting | GitHub Pages (or Cloudflare Pages) from this repo's `site/` folder |
| Address | `*.github.io` / `*.pages.dev` free; optional free personal `.com.np` domain |
| Scheduler | GitHub Actions cron every 3–6 h (free for public repos) |
| Database | none — the Action commits `site/status.json` |
| AI | Google Gemini API free tier (Flash model). Key stored as GitHub secret `GEMINI_API_KEY`. Keep the AI call behind one small function so the provider can be swapped. |

Update job (to build, e.g. `updater/update.py` + `.github/workflows/status.yml`):
1. **Collect** RSS feeds of major Nepali news sites + Department of Roads, BIPAD (disaster portal), DHM weather warnings. Plain fetch, no paid search.
2. **Filter** with English + Nepali road keywords (landslide, बाटो अवरुद्ध, highway names, place names from `network.json`) so only a few items reach the AI.
3. **Extract** with Gemini into JSON: segment `a-b` (must exist in `E`), state, reason, expected reopening, source URL, confidence.
4. **Rules (replace human review):**
   - a single news report → `caution` ("reported blocked") only
   - `closed` needs an official source (DoR / police / BIPAD) or two independent outlets
   - every status expires to "unverified" after 24–48 h unless re-confirmed
   - every status shows its source link and "AI-detected, N hours ago"
   - no public/driver reports at first (spam risk without moderation)
5. **Publish**: commit `status.json` only if it changed.
Site must show: "© OpenStreetMap contributors" (ODbL) and a disclaimer that statuses are automated and best-effort.

## Geographic map (Phase 2)
- `site/geo/segments.geojson`: real road shape per segment id `a-b` (+ a Point per place), built by `osm-pipeline/export_shapes.py`
  (stdlib only) in the GitHub Action **Build road shapes from OpenStreetMap** (`.github/workflows/osm-shapes.yml`, run by hand after
  editing network.json). It downloads the HOT OSM GeoPackage, commits the file and re-runs the Pages publish. Report: `osm-pipeline/shapes_report.txt`.
- Page: "Metro | Map" switch on the map; Map view lazy-loads MapLibre GL 5 (unpkg) with OpenFreeMap `liberty` style. Code in the `GEO` module of index.html.

## OSM pipeline (osm-pipeline/)
Input: HOT OSM export `roads.gpkg` (Nepal roads, ~617k features, ~440 MB — **not included**; owner has the zip
`hotosm_npl_roads_osm_gpkg.zip`, or download from data.humdata.org dataset `hotosm_npl_roads`). Place it in this folder.
Order: `build_graph.py` (GPKG → road graph, classes trunk..tertiary + unclassified/track/road with weights) →
`comp.py` (largest connected component) → `coords.py` (approx lat/lon per node id) → `snap.py` →
`measure.py` (Dijkstra km per segment) → `rebuild.py` (topology fixes) → `finalize.py` (applies OSM km + manual keep/override lists).
`report.txt` is the last run's comparison. Intermediate `.pkl` files are regenerated.

## Live artifacts (claude.ai, owner's account)
- Router: https://claude.ai/artifact/DhZzkKxVjiEDwh54LjauFX
- Metro Map (static view, loads the same network.json): https://claude.ai/artifact/TMRNm9REPvyLLkfujPpNaK

## Ideas not yet done
Pashupatinagar and other border points; Jiri; Tamakoshi–Manthali; Katari–Okhaldhunga; verify Narayani crossing,
Kamala bridge opening, and the 28 `est` distances; mobile layout check; "Report a problem" later with multi-report agreement.

## Dec 2026 additions
- Added (Sanjay approved): Rangeli + Gauriganj on Postal Hwy east (Kankai bridge gap now Gauriganj–Bhadrapur), Damak–Gauriganj,
  Fikkal junction + Pashupatinagar border, Jatahi border, Jaleshwar flagged as border (Bhittamod), Charikot–Jiri, Manthali–Charikot,
  Dumkibas junction + Triveni border, Lamahi–Koilabas border, Lumbini–Kakrahawa border. Dhangadhi already covers Gauriphanta.
- `osm-pipeline/approx_alignments.json`: hand-drawn approximate lines (Fast Track, Madan Bhandari) shown dotted on Map.
- `shapes_report.txt` MEASURED section lists OSM km for every non-osm distance. Fixed 12 Dec 2026: Hile–Khandbari 67, Sanfebagar–Dailekh 143,
  Phidim–Chiyobhanjyang 57 (OSM); Tamghas–Sandhikharka 42 (published); Manma–Nagma 38 (published Manma–Jumla 85; OSM 67 was a detour).
  Krishnanagar–Rajpur kept at 70 (OSM 100 detours round the unbuilt Postal section).
- print/poster.html still embeds the older network (not re-embedded).

## Road status updater (Phase 3, Dec 2026)
- `updater/update.py` (stdlib only) runs in `.github/workflows/status.yml` every 3 h; writes `site/status.json` and `updater/state.json` (reports and links already read), then re-runs the Pages publish. Rules are constants at the top; tests: `python -m unittest discover updater`; local check: `python updater/update.py --dry-run`.
- Official source: Department of Roads NAVIGATE portal (`navigate.dor.gov.np/api/Map_data_api/getRoadClosureMapData` and `getBridgeClosureMapData`, undocumented public JSON), matched to `segments.geojson` by position. Entries are often never ended, so overdue ones drop to caution after 24 h and are ignored after 14 days. Never republish the contact names/phones in it.
- News: 15 RSS feeds -> keyword filter -> one Gemini call per run (`ask_ai`, free-tier models in `MODELS`, tried in order). Secret `GEMINI_API_KEY` in GitHub; without it only official closures update.
- One outlet -> caution, two outlets -> closed, 36 h expiry; a later "reopened" clears. Dated restrictions (e.g. nightly closures for a month) show as caution between their dates, at most 35 days.
- `status.json` is committed every run even with no road changes, so the page's "checked N hours ago" stays true and GitHub does not pause the schedule.
- Not used: BIPAD incidents (no road information) and DHM weather (a warning is not a road status).

## Route panel layout (Dec 2026)
- Wide screens: tab `#paneT` on the map edge hides/shows the right pane (`.main.nopane`, remembered in localStorage `nrn-pane`); hidden, it shows the route total.
- Phones (max-width 600, or portrait up to 900): the same pane is a bottom sheet, `#main[data-sheet=peek|half|full]`, dragged or tapped by `#grab`. Typing a town opens it full; a finished route returns it to half and fits the map.

## Road popup and gradients (Dec 2026)
- `roadFacts(e)` in index.html builds both the map popup and the "Road status" panel entry: description (`cond` + `ABOUT` per highway), avg/max gradient, climb/descent, vehicle icons (crossed = `why()`), latest update.
- `site/geo/grades.json` comes from `osm-pipeline/grades.py`, which reads `profiles.json` (elevation every ~100 m, sampled by `elevation.py` from AWS Terrain Tiles in the road-shapes Action). Rules and exclusions are explained in grades.py; re-run it alone to change them.
- 19 Dec 2026: Khadichaur, Barhabise and Ramdi moved to their real positions and junction Dolalghat (`dol`) added; Kathmandu–Kodari is now 112 km (was 135). `MISPLACED` in grades.py is empty.
- `STRICT` in export_shapes.py keeps listed segments off tertiary short cuts; the AUDIT section of shapes_report.txt lists segments that still use many minor roads. Tansen–Ramdi has no gradient because its mapped length (27.6 km, part of it in Tansen town) does not match the 23 km used.
