---
name: aquarium-init
description: Design or redesign this project's aquarium, the live office that shows what the agent does. Claude reads the project and its agents, then writes .aquarium/scene.json (theme, stations, furniture, rules) and draws any furniture the catalog lacks. Use when the user types /aquarium-init or asks to set up, personalise or refresh the aquarium.
---

# Design the office of this project

You are the designer. The plugin gives you an engine, a furniture catalog and a validator; you decide what the
office of THIS project looks like, so that someone who knows the project recognises it at a glance. A sales agent
gets phones and a CRM card file, a data project gets database cabinets and an ETL workbench, a web app gets code
screens and a CI bench.

Plugin files (absolute paths, use them exactly as written here, quoted):
- catalog: `${CLAUDE_PLUGIN_ROOT}/aquarium/web/catalog/index.json` (one `.svg` per piece next to it)
- format: `${CLAUDE_PLUGIN_ROOT}/aquarium/scene.schema.json`
- validator: `${CLAUDE_PLUGIN_ROOT}/aquarium/validate.py`
- viewer: `${CLAUDE_PLUGIN_ROOT}/aquarium/serve.py`

Run them with `python` (`python3` if `python` is missing). Give the project root as an absolute path in the
operating system's own form (on Windows `C:\...`, not Git Bash's `/c/...`, which Python cannot open).

## 1. Understand the project (read only, a few minutes at most)

Read briefly: `CLAUDE.md` / `AGENTS.md`, `README`, `.claude/agents/*.md`, `.claude/settings.json`, `.mcp.json`,
the build files (`package.json`, `pyproject.toml`, `pom.xml`, `Makefile`...), `scripts/` or `tools/`, the folder
layout. Work out:
- the **trade**: what this agent does all day (code a web app, run data pipelines, prospect by phone, answer support tickets...);
- the **sources** it reads or updates: databases, CRM, mailboxes, APIs, files, MCP servers. Keep the 3 to 6 that
  matter. Leave out what no tool call reaches (a chat channel with no MCP server cannot be shown);
- the **workshops** where it produces work: code, ETL, reports, calls, campaigns, experiments. Keep 1 to 4;
- **how each shows up in a tool call**: a CLI (`psql`, `kubectl`), a script name, a folder, a file extension, an
  MCP tool prefix (`mcp__<server>__`). These become the rules;
- which **fixed stations** make no sense here (a sales agent without git has no use for `ship`).

- the **sub-agents** declared in `.claude/agents/*.md` (their frontmatter `name`): each gets a character.
If `.aquarium/config.json` (v0.1) exists, keep its sources, workshops and rules as a starting point.

## 2. Propose, once

Show the user a summary in 5 to 10 lines: theme, sources and workshops with their furniture, fixed stations
renamed or removed, furniture you will draw. Ask for a go-ahead in one question. Apply their remarks, do not
ask again.

## 3. Write `.aquarium/scene.json`

**Write it with your file-writing tool (or Python's `json.dump`), never through a shell heredoc or `echo`:**
the shell eats the backslashes of the regexes and the JSON becomes invalid.

```json
{
  "version": 2,
  "lang": "fr",
  "title": "Prospection B2B",
  "user": "vous",
  "theme": "plateau",
  "stations": [
    {"id": "crm", "label": "CRM", "role": "source", "furniture": "card_file", "desc": "Fiches clients"},
    {"id": "mails", "label": "E-MAILS", "role": "source", "furniture": "mail_tray"},
    {"id": "calls", "label": "APPELS", "role": "workshop", "furniture": "phone_desk"},
    {"id": "deals", "label": "AFFAIRES", "role": "workshop", "furniture": "custom:deal_bell", "sound": "inbox"},
    {"id": "inbox", "role": "fixed", "label": "Listes d'appel", "desc": "Listes du jour"},
    {"id": "ship", "role": "fixed", "enabled": false}
  ],
  "rules": [
    {"match": "mcp__hubspot__.*deal", "station": "deals", "action": "write", "bubble": "Je mets à jour une affaire"},
    {"match": "mcp__hubspot__", "station": "crm", "action": "write", "bubble": "Je mets à jour une fiche"},
    {"match": "mcp__aircall__", "station": "calls", "bubble": "Je passe un appel"},
    {"match": "listes.\\w+\\.csv", "station": "inbox", "bubble": "Je prends la liste du jour"}
  ]
}
```

Fields:
- `lang`: `en` or `fr`. Take the language of the user's own messages; if they only typed the command, the
  language of their global instructions; failing that, the project's docs; failing that, `en`.
  Labels, descriptions and bubbles are written in that language.
- `title`: the project's short name, 24 characters max. `user`: the user's first name if the project states it,
  otherwise `you` (`vous` in French).
- `theme`: `tech` (software), `data` (data / BI), `plateau` (sales, open space), `support` (customer service).
  `palette` (`floor`, `wall` as `#rrggbb`) can adjust the colors.
- `stations` with role `source` (cabinets along the back wall) and `workshop` (benches after them):
  `furniture` is a catalog id, **chosen from the catalog's `family` and `tags` first**. Several databases can
  all be `cabinet`: give each its own `color` so they read apart. Labels: 14 characters max, short words read
  best (`CRM`, `ORDERS`, `ETL`). `desc`: 90 characters max, shown on hover. `sound` (optional): one of
  `drawer inbox archive code gears chart check docs ship light coffee plan desk board`.
- Fixed stations and their default furniture: `inbox` mailbox, `archive` archive_boxes, `check` scale,
  `docs` writing_desk, `ship` delivery_cabinet, `plan` plan_table, `coffee` coffee_machine, `desk` agent_desk,
  plus `light` (go-ahead light) and `board` (investigation board) painted on the walls. They are all present
  unless removed. Add `{"id": ..., "role": "fixed"}` only to rename them (`label`, `desc`), swap their
  `furniture`, or remove them with `"enabled": false` (not `desk` nor `plan`). Renaming is fine even when the
  activity differs a little (`docs` can be "Sales pitches").
- `project_pattern` (optional): regex with one group that extracts a ticket or project name from a path.
- `characters` (optional, 6 max): one per sub-agent of `.claude/agents/`. They stay in the office, resting at
  their `home` station, wake up when that sub-agent starts, walk to the stations it works at, and go back to
  rest when it is done:
  `{"id": "qualif", "name": "Qualif", "match": "qualification", "home": "crm", "color": "#5dcaa5"}`.
  `match` is the sub-agent's `name` (case-insensitive; for a plugin agent `plugin:name`, `name` is enough),
  `name` is what is painted under it (14 characters max), `home` is a station id where its work starts.
  Other sub-agents (built-in ones like `Explore`, or agents with no character) still appear: a grey helper
  comes in by the inbox, works and leaves. No need to declare them.

### Rules

- A rule sends the agent to a station when it runs a matching tool call. `match` is a Python regex searched,
  case-insensitive, in: the Bash command, or the file path (Read, Write, Edit...), or the tool name for MCP tools.
  `station` can be any station id, fixed ones included (`inbox`, `check`, `docs`...).
- First match wins: put specific rules before general ones (`mcp__hubspot__.*deal` before `mcp__hubspot__`).
  Never a rule that matches everything.
- **Paths**: Windows uses `\`, other systems `/`. Write the separator as `.` (any character) so you need no
  backslash: `"api.routes"`, `"listes.\\w+\\.csv"`. Inside JSON a regex backslash is doubled: `\b` is written
  `"\\b"`, `\.` is written `"\\."`.
- `action`: `read` (magnifier, default), `write` (pencil, counted as a write), `check` (question mark),
  `tidy` (box). Write and Edit tool calls always count as `write`, whatever the rule says.
- `bubble`: what the agent says, generic and short (60 characters max); never a command or a query.
- Built-in, after your rules: `git add|commit|push|tag` -> `ship` (write), other `git` -> `ship`,
  `.md .docx .rst .txt` files -> `docs`, then by tool: Write / Edit -> `docs`, WebSearch / WebFetch -> `archive`,
  everything else -> `plan`. Events: a new user message -> `inbox`, waiting for the user -> `light`, end of turn
  -> `desk`. **Nothing reaches `check` by default**: give it a rule (tests, row counts...) if you keep it.

**Privacy, mandatory.** Everything in the scene is shown on screen. No secret, host name, IP, URL, e-mail,
customer name or person name other than `user`. Product and vendor names (Snowflake, HubSpot) are fine: they
are tools, not people. The validator refuses what it can detect; you are responsible for the rest.

## 4. Draw what the catalog lacks (only if it adds something)

When no catalog piece says what a station is (a bell for closed deals, a checkout counter for orders), draw
`.aquarium/furniture/<name>.svg` and use `"furniture": "custom:<name>"`. Two pieces at most.

1. Open a catalog SVG close in size as your model (`phone_desk.svg` for a 1.8 x 1.0 bench, `cabinet.svg` for a
   0.85 x 0.9 cabinet) and keep its style: flat colors, three shades per box (top lighter, right side darker).
2. Geometry: isometric 2:1. A floor point (gx, gy) at height z (px) is drawn at
   `x = (gx - gy) * 32`, `y = (gx + gy) * 16 - z`. The origin (0, 0) is the back-left corner of the footprint.
   The front face is at gy = d, the right face at gx = w. Keep z at 150 px or less.
   Generating the shapes with a small script that applies this formula is the easiest way.
3. Root: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="..." data-w="1.8" data-d="1.0">`. `data-w` and
   `data-d` are the footprint in cells, each between 0.3 and 2.5. The viewBox is only for previewing the file
   alone (the office ignores it): make it contain the whole drawing, e.g. from x = -d*32 - 20 to x = w*32 + 20
   and from y = -(max z) - 20 to y = (w + d)*16 + 20. 20 KB max.
4. Allowed elements: `g path rect circle ellipse line polyline polygon text tspan title`, with presentation
   attributes (fill, stroke, opacity, transform...). No gradient, no clip, no `id`. Sources can mark faces with
   `data-tint="-0.15"` (shade factor) so they take the station's `color`.
   Animation: put one of these classes on the parts that move when the agent works there:
   `a-blink` (fill blinks), `a-spin`, `a-bounce`, `a-tap`, `a-type`, `a-grow`, `a-slide`, `a-spark` (hidden at
   rest), `a-steam` (hidden at rest), `a-glow` (hidden at rest), `a-march`. `style` only for `animation-delay`
   or `transform-origin`.
5. Forbidden, the piece is refused: `script`, `foreignObject`, `image`, any `on...` attribute, any link or
   external `url(...)`, DOCTYPE.
6. The office paints the station's label on the middle of the front face and its number at the front-left
   corner. The sound comes from the station's `sound` field.

If a piece is refused twice, use the closest catalog piece instead and tell the user.

## 5. Check, fix, check again

```
python "${CLAUDE_PLUGIN_ROOT}/aquarium/validate.py" "<project root>" --stamp
```

Fix every `ERROR` and rerun until it prints `ok`. Read the `WARN` lines: a source or workshop that no rule
reaches stays empty. Two side effects are expected: the validator cleans custom SVGs in place (it drops what
the contract does not allow), and `--stamp` rewrites `scene.json` (reformatted, with a `fingerprint` of the
files you read: CLAUDE.md, AGENTS.md, .mcp.json, .claude/settings.json, build files, .claude/agents/*.md),
which later tells that the project has changed.

## 6. Tidy up and show it

- Add `.aquarium/data/` to `.gitignore` (create it if needed). `scene.json` and `furniture/` can be committed:
  they make the office reproducible.
- Ask the user once whether the agent should also pin verified facts on the board and weigh before / after
  checks. If yes, add to the project's `CLAUDE.md` (no path in it, the plugin path changes on each update):

  ```
  ## Aquarium
  During a diagnosis, pin each verified fact on the aquarium board, and around a change weigh the
  reference before / after: load the `aquarium` skill for the exact commands. Short aggregated facts only,
  never data rows, names or secrets.
  ```
- Open it: `python "${CLAUDE_PLUGIN_ROOT}/aquarium/serve.py" "<project root>"` (add `--demo` for a demo turn).
- Tell the user in two lines what the office contains and that `/aquarium-init` redesigns it after a change.

## Examples of offices

| Trade | Theme | Sources | Workshops | Fixed stations |
|---|---|---|---|---|
| Web app (React + API + Postgres) | `tech` | `cabinet` POSTGRES, `safe` PAYMENTS, `server_rack` INFRA | `screen_code` FRONT, `screen_code` API, `workbench_gears` CI | `check` = Tests |
| Data engineering (warehouse, ETL, BI) | `data` | `cabinet` per database (each its color), `cloud_api` for APIs | `screen_code` SQL, `workbench_gears` ETL, `screen_chart` REPORTS | `check` = Row counts |
| Phone prospecting with a CRM | `plateau` | `card_file` CRM, `mail_tray` E-MAILS, `cloud_api` ENRICHMENT | `phone_desk` CALLS, `campaign_board` CAMPAIGNS | `inbox` = Leads, `ship` removed |
| Customer support | `support` | `card_file` CUSTOMERS, `mail_tray` TICKETS, `cabinet` KB | `phone_desk` CALLS, `lab_bench` REPRO | `check` = Quality |
