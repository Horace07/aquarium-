# Aquarium

*[Version française](README.fr.md)*

A live isometric office that shows what your coding agent is doing, **designed by Claude from your own project**.

Other agent visualizers draw the same office for everyone. Aquarium asks Claude Code to read your project
first (its trade, its data sources, its tools, its agents), then design the office to match: a CRM card file
and phone desks for a sales agent, database cabinets and an ETL workbench for a data team, code screens and a
CI bench for a web app. When the catalog lacks a piece, Claude draws it, and a validator checks it before it
is shown.

- **Designed for your project**: `/aquarium-init` writes `.aquarium/scene.json` (theme, stations, furniture,
  rules) and, if needed, a couple of custom furniture pieces. Rerun it when the project changes.
- **Private by design**: the hook never records a command, query, prompt or file content: only a station,
  an action and a fixed bubble text. Anything that looks like a secret is skipped. The validator refuses IPs,
  URLs, e-mails and host names in the scene. Everything stays on your machine.
- **Safe**: Claude generates data, never the page. Custom SVG furniture is cleaned against a whitelist; scripts,
  links and event handlers are refused.
- **Light**: Python standard library and one HTML page. No dependency, no build, no network. No AI at run time:
  Claude only works at design time.
- **A team, not just one agent**: each sub-agent of `.claude/agents/` gets its own character, resting at its
  station until it is called; built-in helpers come in, work and leave.
- **Story**: the plan's steps, the end-of-turn summary, an investigation board for verified facts, a scale for
  before / after checks, a replayable history and a demo.
- **English and French.**

## Install (Claude Code)

```
/plugin marketplace add Horace07/aquarium-
/plugin install aquarium@aquarium
```

Then, in your project:

```
/aquarium-init
```

Claude reads the project, proposes an office, writes `.aquarium/scene.json`, checks it and opens it. Later,
`/aquarium` opens it again (`--demo` for a demo turn, `--replay` for the last turn), and `/aquarium --shortcut`
puts a desktop shortcut to this project's office.

Requirements: Claude Code, Python 3.8+ on the PATH (`python` or `python3`), a Chromium browser for the app
window (any browser works). On Windows, hooks run in Git Bash, as Claude Code does by default.

## How it works

```
                    /aquarium-init: Claude reads the project ──> .aquarium/scene.json (+ furniture/*.svg)
                                                                   │ checked by aquarium/validate.py
tool call ──> hooks/hooks.json ──> aquarium/hook.py ──> .aquarium/data/YYYY-MM-DD.jsonl
browser <── aquarium/serve.py (127.0.0.1) <── aquarium/web/index.html: lays out the office, plays the events
```

The office has fixed stations (inbox, archives, plan table, coffee, desk, go-ahead light, writing, delivery,
check scale, investigation board), which can be renamed or removed, and the project's own stations: **sources**
along the back wall and **workshops** after them. The engine lays them out; the room widens when needed.

## The scene

`.aquarium/scene.json` can also be edited by hand ([format](aquarium/scene.schema.json)):

```json
{
  "version": 2,
  "lang": "en",
  "title": "Shop backend",
  "user": "Sam",
  "theme": "tech",
  "stations": [
    {"id": "pg", "label": "POSTGRES", "role": "source", "furniture": "cabinet", "desc": "Orders database"},
    {"id": "api", "label": "API", "role": "workshop", "furniture": "screen_code"},
    {"id": "ci", "label": "CI", "role": "workshop", "furniture": "workbench_gears"}
  ],
  "rules": [
    {"match": "psql|mcp__postgres__", "station": "pg", "action": "read", "bubble": "I query the orders DB"},
    {"match": "api[/\\\\]", "station": "api", "bubble": "I work on the API"}
  ]
}
```

Check it with `python aquarium/validate.py <project>`. A rule's `match` is a regex searched in the command, the
file path or the MCP tool name; the first match wins, then built-in rules (git, docs), then a default per tool.
A v0.1 `.aquarium/config.json` is still read. Details in [skills/aquarium-init/SKILL.md](skills/aquarium-init/SKILL.md).

Themes: `tech`, `data`, `plateau` (sales), `support`. Catalog: 21 pieces in
[aquarium/web/catalog](aquarium/web/catalog) (cabinet, server rack, card file, mail trays, API cloud, safe, code
screen, gear workbench, chart screen, phone desk, campaign board, lab bench, and the fixed stations).

## Contributing furniture

Pieces are drawn in [tools/build_catalog.mjs](tools/build_catalog.mjs) (`node tools/build_catalog.mjs` rebuilds
the SVGs and `index.json`). A hand-made SVG works too if it follows the contract in
[docs/SPEC.md](docs/SPEC.md#5-le-contrat-dun-meuble-catalogue-ou-généré); the tests check every catalog piece
against it.

## Tests

```
python -m unittest discover tests
```

## Limits (v0.3)

- Claude Code only. Other agents need their own hook adapter.
- Event files are kept one per day and never purged.
- The page code and comments are mostly in French; translations of the code are welcome.

## License

MIT, see [LICENSE](LICENSE).
