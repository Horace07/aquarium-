---
name: aquarium
description: Open the aquarium, the live office that shows what the agent is doing in this project, or put a shortcut to it at the project root. Use when the user types /aquarium or asks to open, show, replay, demo the aquarium or create its shortcut.
---

# Open the aquarium

Run, from the project root (use `python3` if `python` is missing):

```
python "${CLAUDE_PLUGIN_ROOT}/aquarium/serve.py" "<project root>"
```

Options: `--demo` plays a demo turn (nothing is recorded), `--replay` replays the last finished turn,
`--no-open` only starts the server and prints the URL, `--shortcut` puts a shortcut at the project root that opens
this project's office (Windows, macOS, Linux); it keeps working after plugin updates.

It starts a small local server (127.0.0.1 only) and opens an app window. It prints the URL; give it to
the user. If the project has no `.aquarium/scene.json` yet, the page shows a generic office: suggest
`/aquarium-init` to design the office from this project. After a hand edit of `scene.json`, check it with
`python "${CLAUDE_PLUGIN_ROOT}/aquarium/validate.py" "<project root>"`.

## Story events (board and scale)

When the project's CLAUDE.md asks for it, write these events from the project root:

```
python "${CLAUDE_PLUGIN_ROOT}/aquarium/event.py" investigate <project> "<short ticket title>"
python "${CLAUDE_PLUGIN_ROOT}/aquarium/event.py" fact "<verified fact>"
python "${CLAUDE_PLUGIN_ROOT}/aquarium/event.py" check before|after|ok|gap "<label>"
```

`investigate` opens the board, `fact` pins a card, `check` moves the scale (reference before a change,
measure after, then `ok` or `gap`). Texts: 90 characters max, shown on screen, so aggregated facts only:
never data rows, customer or person names, hosts or secrets.
