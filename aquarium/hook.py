"""Claude Code hook -> aquarium events (<project>/.aquarium/data/YYYY-MM-DD.jsonl).

Reads the hook JSON on stdin and appends ONE line: station, action, bubble, project.
Never logs a command, query, result, prompt or file content: only the fixed bubble text of the matching rule.
Never blocks the agent: every error is swallowed, exit code 0.
"""
import datetime
import hashlib
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent

# Anything that looks like a secret is ignored (no line written).
SECRET = re.compile(r"\.env\b|keyring|passw|mot[ _]de[ _]passe|secret|token|api[_-]?key|credential", re.I)

# Generic rules, applied after the project's own rules (config "rules"). (pattern, station, action, bubble key)
BUILTIN = [
    (r"\bgit\s+(add|commit|push|tag)\b", "ship", "write", "ship_write"),
    (r"\bgit\b", "ship", "read", "ship_read"),
    (r"\.(md|docx|rst|txt)\b", "docs", "read", "docs"),
]
FALLBACK = {
    "Bash": ("plan", "read", "bash"), "PowerShell": ("plan", "read", "bash"),
    "Read": ("plan", "read", "read"), "Grep": ("plan", "read", "search"), "Glob": ("plan", "read", "search"),
    "Write": ("docs", "write", "write"), "Edit": ("docs", "write", "edit"), "NotebookEdit": ("docs", "write", "edit"),
    "Agent": ("plan", "read", "agent"), "Task": ("plan", "read", "agent"),
    "WebSearch": ("archive", "read", "web"), "WebFetch": ("archive", "read", "web"),
}
WRITE_TOOLS = {"Write", "Edit", "NotebookEdit"}
BUBBLES = {
    "en": {"ship_write": "I prepare the delivery", "ship_read": "I check the repository", "docs": "I read the docs",
           "bash": "I run a command", "read": "I read a file", "search": "I search the files", "write": "I write a file",
           "edit": "I edit a file", "agent": "I send a helper on a mission", "web": "I look it up on the web",
           "think": "I think", "prompt": "A new request arrives", "wait": "I'm waiting for your go-ahead",
           "stop": "Back to my desk", "compact": "I tidy up my desk (compaction)"},
    "fr": {"ship_write": "Je prépare la livraison", "ship_read": "Je vérifie le dépôt", "docs": "Je lis la documentation",
           "bash": "Je lance une commande", "read": "Je lis un fichier", "search": "Je cherche dans les fichiers",
           "write": "J'écris un fichier", "edit": "Je corrige un fichier", "agent": "J'envoie un assistant en mission",
           "web": "Je cherche sur le web", "think": "Je réfléchis", "prompt": "Une nouvelle demande arrive",
           "wait": "J'attends votre feu vert", "stop": "Je retourne à mon bureau", "compact": "Je range mon bureau (compactage)"},
}
PLAN_TOOLS = {"mcp__ccd_turn__update_plan", "TodoWrite"}
# What /aquarium-init read: when it changes, the office may no longer reflect the project (see stale()).
FINGERPRINT_FILES = ["CLAUDE.md", "AGENTS.md", ".mcp.json", ".claude/settings.json", "package.json", "pyproject.toml", "pom.xml", "Makefile"]
AGENT = re.compile(r"[^\w:.-]")
RECAP_TOOLS = {"mcp__ccd_turn__wrap_up"}


def project_dir(h=None):
    return pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or (h or {}).get("cwd") or os.getcwd())


def load_config(root):
    """Project scene (.aquarium/scene.json, else the v0.1 config.json) over the plugin default.
    A missing or broken file falls back to the next one."""
    cfg = json.loads((HERE / "default-scene.json").read_text(encoding="utf-8"))
    for name in ("scene.json", "config.json"):
        try:
            cfg.update(json.loads((root / ".aquarium" / name).read_text(encoding="utf-8")))
            break
        except (OSError, ValueError):
            continue
    return cfg


def tool_text(tool, inp):
    if tool in ("Bash", "PowerShell"):
        return inp.get("command", "")
    return str(inp.get("file_path") or inp.get("path") or inp.get("pattern") or inp.get("url") or tool)


def classify(tool, inp, cfg):
    """Returns (station, action, bubble, project) or None when the action touches a secret."""
    text = tool_text(tool, inp or {})
    if SECRET.search(text) or re.search(r"aquarium[/\\]event\.py", text):
        return None  # secret, or an event already written by event.py itself
    words = BUBBLES.get(cfg.get("lang"), BUBBLES["en"])
    m = re.search(cfg["project_pattern"], text) if cfg.get("project_pattern") else None
    project = m.group(1) if m and m.groups() else None
    write = tool in WRITE_TOOLS
    for r in cfg.get("rules", []):
        try:
            if re.search(r["match"], text, re.I):
                return r["station"], "write" if write else r.get("action", "read"), r.get("bubble", words["think"]), project
        except (re.error, KeyError):
            continue  # a bad rule in a hand-edited config must not stop the others
    for rx, station, action, key in BUILTIN:
        if re.search(rx, text, re.I):
            return station, "write" if write else action, words["write" if write else key], project
    station, action, key = FALLBACK.get(tool, ("plan", "read", "think"))
    return station, action, words[key], project


def step(inp, state):
    """Story: the current step of the plan the agent wrote (kept in data/plan.json)."""
    try:
        plan = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        plan = {"items": [], "idx": 0}
    items = inp.get("items") or inp.get("todos")
    if items:
        plan["items"] = [str(i.get("content", ""))[:90] for i in items]
        statuses = [i.get("status") for i in items]
        plan["idx"] = statuses.index("in_progress") if "in_progress" in statuses else len(statuses)
    elif inp.get("advance"):
        plan["idx"] += 1
    elif inp.get("start"):
        plan["idx"] = int(inp["start"]) - 1
    else:
        return None
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    items, i = plan["items"], plan["idx"]
    if not 0 <= i < len(items) or SECRET.search(items[i]):
        return None
    return {"evt": "Etape", "texte": items[i], "n": i + 1, "total": len(items)}


def build_event(h, cfg, data):
    """Turns the hook input into an aquarium event (dict) or None."""
    name, tool, inp = h.get("hook_event_name", ""), h.get("tool_name", ""), h.get("tool_input") or {}
    words = BUBBLES.get(cfg.get("lang"), BUBBLES["en"])
    if tool in PLAN_TOOLS or tool in RECAP_TOOLS:  # story written by the agent itself: plan steps, end-of-turn recap
        if name != "PreToolUse":
            return None
        if tool in PLAN_TOOLS:
            return step(inp, data / "plan.json")
        recap = " ".join(str(inp.get("recap", "")).split())[:320]
        return {"evt": "Bilan", "texte": recap} if recap and not SECRET.search(recap) else None
    ev = {"evt": name, "id": h.get("tool_use_id")}
    if name == "PreToolUse":
        c = classify(tool, inp, cfg)
        if c is None:
            return None
        ev.update(zip(("pole", "action", "bulle", "projet"), c))
    elif name in ("PostToolUse", "PostToolUseFailure", "PermissionDenied"):
        if classify(tool, inp, cfg) is None:
            return None
        ev["ok"] = name == "PostToolUse"
    elif name == "UserPromptSubmit":
        ev.update(pole="inbox", bulle=words["prompt"])
    elif name == "Notification":
        ev.update(pole="light", bulle=words["wait"])
    elif name == "Stop":
        ev.update(pole="desk", bulle=words["stop"])
    elif name == "PreCompact":
        ev.update(pole="desk", bulle=words["compact"])
    elif name in ("SubagentStart", "SubagentStop"):  # a helper arrives / leaves; its type picks its character
        ev = {"evt": name, "type": AGENT.sub("", str(h.get("agent_type") or "agent"))[:40]}
    else:
        return None
    if h.get("agent_id"):  # fired inside a sub-agent: the page moves that helper, not the main agent
        ev["agent"] = AGENT.sub("", str(h["agent_id"]))[:64]
    return ev


def fingerprint(root):
    h = hashlib.sha256()
    files = [root / f for f in FINGERPRINT_FILES] + sorted((root / ".claude" / "agents").glob("*.md"))
    for f in files:
        if f.is_file():
            h.update(f.relative_to(root).as_posix().encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]


def stale(root, lang):
    """SessionStart: one line for Claude when the files /aquarium-init read have changed since (never a redesign)."""
    try:
        stamp = json.loads((root / ".aquarium" / "scene.json").read_text(encoding="utf-8")).get("fingerprint")
    except (OSError, ValueError):
        return None
    if not stamp or stamp == fingerprint(root):
        return None
    if lang == "fr":
        return "Aquarium : le projet a changé depuis la conception du bureau (/aquarium-init). Si l'utilisateur parle du bureau, proposez-lui de le relancer ; ne le relancez pas de vous-même."
    return "Aquarium: the project changed since its office was designed (/aquarium-init). If the user mentions the office, offer to rerun it; do not rerun it on your own."


def write(ev, data):
    """Appends the timestamped event to the day's file (shared with event.py)."""
    now = datetime.datetime.now()
    data.mkdir(parents=True, exist_ok=True)
    # shortcut: one file per day, never purged; add a purge if the folder grows too much
    with open(data / f"{now:%Y-%m-%d}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": now.strftime("%H:%M:%S.%f")[:12], **ev}, ensure_ascii=False) + "\n")


def main():
    h = json.loads(sys.stdin.buffer.read().decode("utf-8"))  # Windows would read stdin as cp1252
    root = project_dir(h)
    cfg = load_config(root)
    if h.get("hook_event_name") == "SessionStart":
        msg = stale(root, cfg.get("lang"))
        if msg:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg}}))
        return
    data = root / ".aquarium" / "data"
    ev = build_event(h, cfg, data)
    if ev is not None:
        write(ev, data)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
