<p align="center">
  <img src="docs/assets/banner.svg" alt="Aquarium, a live office for your AI agent" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5dcaa5" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-ef9f27" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/python-3.8%2B-f0c48a" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/dependencies-0-7fd9b8" alt="No dependency">
  <img src="https://img.shields.io/badge/lang-EN%20%C2%B7%20FR-c4bef5" alt="English and French">
</p>

<p align="center"><b>Watch your agent work.</b> Every command, file and sub-agent becomes a little robot walking<br>
through an isometric office that Claude designed <i>from your own project</i>.</p>

<p align="center"><a href="README.fr.md">Version française</a></p>

<p align="center">
  <img src="docs/assets/office-social.gif" alt="An agent at work in its office" width="760">
  <br><sub>A social-media agent's office, designed by <code>/aquarium-init</code> in one go: editorial calendar, drafts,
  visuals, stats, and two sub-agents (writer, analyst) resting at their stations until they are called.</sub>
</p>

## Every project gets its own office

Other agent visualizers draw the same room for everyone. Aquarium asks Claude to **read your project first**
(its trade, its data sources, its tools, its sub-agents) and to design the office around it. When the
catalog lacks a piece, Claude draws it, and a validator checks it before it is shown.

<table>
  <tr>
    <td width="33%"><img src="docs/assets/office-web.png" alt="Web app office"></td>
    <td width="33%"><img src="docs/assets/office-data.png" alt="Data platform office"></td>
    <td width="33%"><img src="docs/assets/office-social.png" alt="Social media office"></td>
  </tr>
  <tr>
    <td align="center"><b>Web app</b><br><sub>Postgres cabinet, payments safe, front and API screens, CI bench, and a checkout counter Claude drew itself</sub></td>
    <td align="center"><b>Data platform</b><br><sub>Warehouse and ERP cabinets, Salesforce cloud, dbt, Airflow and dashboards, a "row counts" scale</sub></td>
    <td align="center"><b>Social media</b><br><sub>Charter, stats, editorial calendar, drafts, visuals and analysis, with its two sub-agents</sub></td>
  </tr>
</table>

## Install

In Claude Code:

```
/plugin marketplace add Horace07/aquarium-
/plugin install aquarium@aquarium
```

Then, in your project:

```
/aquarium-init
```

Claude reads the project, proposes an office in a few lines, writes it, checks it and opens it. After that:

| Command | What it does |
|---|---|
| `/aquarium` | opens the office of the current project |
| `/aquarium --demo` | plays a demo turn (nothing is recorded) |
| `/aquarium --replay` | replays the last finished turn |
| `/aquarium --shortcut` | puts a shortcut to this project's office at the project root |
| `/aquarium-init` | redesigns the office after the project changed (you are told when it did) |

Requirements: Claude Code, Python 3.8+ (`python` or `python3`), any browser (Edge or Chrome give a clean app
window). On Windows, hooks run in Git Bash, as Claude Code does by default.

## What you see

- **The pipeline as a room**: requests arrive in the mailbox, data sources line the back wall, workshops follow,
  writing, checks and delivery come back along the conveyor belt.
- **A team, not just one agent**: each sub-agent of `.claude/agents/` has its own character, resting at its
  station until it is called; built-in helpers come in, work and leave.
- **The story of the turn**: the plan's steps, the end-of-turn summary, an investigation board for verified
  facts, a scale for before / after checks, a replayable history.
- **Little things**: day and night follow the clock, the robot falls asleep after ten idle minutes, it takes a
  coffee during long commands, and every station has its own sound (off by default).

## Private and safe by design

- The hook **never records** a command, a query, a prompt or a file content: only a station, an action and a
  fixed bubble text. Anything that looks like a secret is skipped.
- The validator refuses IPs, URLs, e-mails and host names in the scene.
- Claude generates **data, never the page**. Drawn furniture is cleaned against a whitelist; scripts, links and
  event handlers are refused.
- Everything stays on your machine: a local server on 127.0.0.1, no network, no telemetry. No AI at run time:
  Claude only works when it designs the office.

## How it works

```
/aquarium-init : Claude reads the project ──> .aquarium/scene.json (+ furniture/*.svg)
                                               │ checked by aquarium/validate.py
tool call ──> hooks/hooks.json ──> aquarium/hook.py ──> .aquarium/data/YYYY-MM-DD.jsonl
browser <── aquarium/serve.py (127.0.0.1) <── aquarium/web/index.html lays out the office and plays the events
```

The office has fixed stations (inbox, archives, plan table, coffee, desk, go-ahead light, writing, delivery,
check scale, investigation board), which can be renamed or removed, and the project's own stations: **sources**
along the back wall and **workshops** after them. The engine lays them out and widens the room when needed.

### The scene

`.aquarium/scene.json` can be edited by hand ([format](aquarium/scene.schema.json)):

```json
{
  "version": 2,
  "lang": "en",
  "title": "Shop backend",
  "theme": "tech",
  "stations": [
    {"id": "pg", "label": "POSTGRES", "role": "source", "furniture": "cabinet", "desc": "Orders database"},
    {"id": "api", "label": "API", "role": "workshop", "furniture": "screen_code"},
    {"id": "ci", "label": "CI", "role": "workshop", "furniture": "workbench_gears"}
  ],
  "characters": [{"id": "rev", "name": "Reviewer", "match": "reviewer", "home": "api"}],
  "rules": [
    {"match": "psql|mcp__postgres__", "station": "pg", "bubble": "I query the orders DB"},
    {"match": "api.routes", "station": "api", "bubble": "I work on the API"}
  ]
}
```

Check it with `python aquarium/validate.py <project>`. A rule's `match` is a regex searched in the command, the
file path or the MCP tool name; the first match wins, then built-in rules (git, docs), then a default per tool.
Details in [skills/aquarium-init/SKILL.md](skills/aquarium-init/SKILL.md).

Themes: `tech`, `data`, `plateau` (sales), `support`. Catalog: 21 pieces in [aquarium/web/catalog](aquarium/web/catalog)
(cabinet, server rack, card file, mail trays, API cloud, safe, code screen, gear workbench, chart screen, phone
desk, campaign board, lab bench, and the fixed stations).

## Contributing

- **Furniture**: pieces are drawn in [tools/build_catalog.mjs](tools/build_catalog.mjs) (`node tools/build_catalog.mjs`
  rebuilds the SVGs and `index.json`). A hand-made SVG works too if it follows the contract in
  [docs/SPEC.md](docs/SPEC.md); the tests check every catalog piece against it.
- **Pictures of this README**: `python tools/banner.py` and `python tools/capture.py <project> <name> [--gif]`
  (needs Edge or Chrome and Pillow).
- **Tests**: `python -m unittest discover tests`.

## Limits (v0.3)

- Claude Code only. Other agents need their own hook adapter.
- Event files are kept one per day and never purged.
- The page code and comments are mostly in French; translations of the code are welcome.

## License

MIT, see [LICENSE](LICENSE).
