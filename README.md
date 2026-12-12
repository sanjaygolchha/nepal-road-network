# Nepal Road Network

A free, schematic map and route planner for Nepal's national highway network. A hobby and demonstration project by Sanjay Golchha, made using AI.

- `site/` is the website (plain HTML, CSS and JavaScript; no build step). Hosted on Cloudflare Pages.
- `site/network.json` is the single source of truth for places and road segments.
- `print/` makes the poster PDF; `osm-pipeline/` measures distances on OpenStreetMap; `tools/` checks metro-style line geometry.
- See `CLAUDE.md` for full technical notes.

Map data © OpenStreetMap contributors (ODbL). Distances, times and road status are approximate; do not use for navigation or dispatch.
