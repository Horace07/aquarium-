"""Opens the aquarium of a project: starts a small local server if needed, then opens a window.

  python serve.py [project_dir] [--demo] [--replay]
  python serve.py [project_dir] --shortcut     desktop shortcut that opens this project's office

The page and catalog come from the plugin (web/); scene.json, config.json, furniture/ and data/ come from <project>/.aquarium/.
One port per project (derived from its path), so two projects can be open at the same time.
"""
import functools
import hashlib
import http.server
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import time
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
WEB = HERE / "web"


def port_for(project):
    return 8700 + int(hashlib.sha1(str(project).lower().encode()).hexdigest(), 16) % 200


def listening(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serves web/ but maps /data/ and /config.json to the project's .aquarium folder."""

    def __init__(self, *args, project, **kw):
        self.project = project
        super().__init__(*args, directory=str(WEB), **kw)

    def translate_path(self, path):
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean in ("/config.json", "/scene.json"):
            return str(self.project / ".aquarium" / clean[1:])
        if clean.split("/")[1] in ("data", "furniture"):
            # the parent translate_path strips "..", so the result stays inside .aquarium
            return super().translate_path(path).replace(str(WEB), str(self.project / ".aquarium"), 1)
        return super().translate_path(path)

    def do_GET(self):
        clean = self.path.split("?", 1)[0]
        aq = self.project / ".aquarium"
        if clean == "/scene.json" and not (aq / "scene.json").exists():
            if (aq / "config.json").exists():
                return self.reply(b"", "application/json", 204)  # v0.1 project: the page reads config.json
            return self.reply((HERE / "default-scene.json").read_bytes(), "application/json")  # no /aquarium-init yet: generic office
        if clean.startswith("/data") and not pathlib.Path(self.translate_path(self.path)).exists():
            return self.reply(b"", "text/plain")  # no event yet today: empty, not a 404 every second in the console
        super().do_GET()

    def reply(self, body, ctype, code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def serve(project, port):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, project=project))
    srv.serve_forever()


def open_window(url):
    # an app window without address bar when Edge or Chrome is found, else the default browser
    for exe in ("msedge", "microsoft-edge", "google-chrome", "chrome", "chromium"):
        path = shutil.which(exe)
        if path:
            subprocess.Popen([path, f"--app={url}", "--window-size=1500,1000", "--autoplay-policy=no-user-gesture-required"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    for path in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if pathlib.Path(path).exists():
            subprocess.Popen([path, f"--app={url}", "--window-size=1500,1000", "--autoplay-policy=no-user-gesture-required"])
            return
    webbrowser.open(url)


# The plugin's folder changes with each update, so the shortcut points to a small launcher kept in the project,
# which looks for the installed plugin each time (newest install first).
LAUNCHER = '''"""Opens this project's aquarium. Written by the aquarium plugin (serve.py --shortcut)."""
import pathlib, runpy, sys
PROJECT = pathlib.Path(__file__).resolve().parents[1]
found = sorted(pathlib.Path.home().glob(".claude/plugins/cache/*/aquarium/*/aquarium/serve.py"), key=lambda p: p.stat().st_mtime)
serve = found[-1] if found else pathlib.Path({known!r})
sys.argv = [str(serve), str(PROJECT)]
runpy.run_path(str(serve), run_name="__main__")
'''


def make_shortcut(project, desktop=None):
    """Writes .aquarium/open.py(w) and a desktop shortcut to it. Returns the shortcut path."""
    try:
        title = json.loads((project / ".aquarium" / "scene.json").read_text(encoding="utf-8")).get("title")
    except (OSError, ValueError):
        title = None
    name = "".join(c for c in f"Aquarium - {title or project.name}" if c.isprintable() and c not in '<>:"/\\|?*').strip()[:60]   # characters a file name cannot hold
    windows = os.name == "nt"
    launcher = project / ".aquarium" / ("open.pyw" if windows else "open.py")  # .pyw: no console window
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text(LAUNCHER.format(known=str(HERE / "serve.py")), encoding="utf-8")
    exe = pathlib.Path(sys.executable)
    if windows:
        pythonw = exe.with_name("pythonw.exe")
        env = {**os.environ, "AQ_NAME": f"{name}.lnk", "AQ_EXE": str(pythonw if pythonw.exists() else exe),
               "AQ_ARGS": f'"{launcher}"', "AQ_DIR": str(project), "AQ_DESKTOP": str(desktop or "")}
        # values go through the environment, never into the PowerShell text: a title cannot inject a command
        ps = ("$d = if ($env:AQ_DESKTOP) { $env:AQ_DESKTOP } else { [Environment]::GetFolderPath('Desktop') };"
              "$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d $env:AQ_NAME));"
              "$s.TargetPath = $env:AQ_EXE; $s.Arguments = $env:AQ_ARGS; $s.WorkingDirectory = $env:AQ_DIR;"
              "$s.Description = 'Aquarium'; $s.Save(); Write-Output $s.FullName")
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                             capture_output=True, text=True, check=True)
        return pathlib.Path(out.stdout.strip())
    desktop = pathlib.Path(desktop) if desktop else next((d for d in (pathlib.Path.home() / "Desktop", pathlib.Path.home()) if d.is_dir()))
    if sys.platform == "darwin":
        target = desktop / f"{name}.command"
        target.write_text(f'#!/bin/sh\nexec "{exe}" "{launcher}"\n', encoding="utf-8")
    else:
        target = desktop / f"{name.replace(' ', '_')}.desktop"
        target.write_text(f'[Desktop Entry]\nType=Application\nName={name}\nExec="{exe}" "{launcher}"\nTerminal=false\n', encoding="utf-8")
    target.chmod(0o755)
    return target


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    project = pathlib.Path(args[0] if args else ".").resolve()
    port = port_for(project)
    query = "?demo=1" if "--demo" in argv else "?rejouer=dernier" if "--replay" in argv else ""
    url = f"http://localhost:{port}/{query}"
    if "--shortcut" in argv:
        print(json.dumps({"shortcut": str(make_shortcut(project)), "project": str(project)}))
        return
    if "--serve" in argv:  # child process: the server itself
        serve(project, port)
        return
    if not listening(port):
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
        subprocess.Popen([sys.executable, __file__, str(project), "--serve"], creationflags=flags,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=flags == 0)
        for _ in range(30):  # up to 3 s
            if listening(port):
                break
            time.sleep(0.1)
    if "--no-open" not in argv:
        open_window(url)
    print(json.dumps({"url": url, "project": str(project)}))


if __name__ == "__main__":
    main(sys.argv[1:])
