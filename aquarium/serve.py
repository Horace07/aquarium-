"""Opens the aquarium of a project: starts a small local server if needed, then opens a window.

  python serve.py [project_dir] [--demo] [--replay]

The page and catalog come from the plugin (web/); scene.json, config.json, furniture/ and data/ come from <project>/.aquarium/.
One port per project (derived from its path), so two projects can be open at the same time.
"""
import functools
import hashlib
import http.server
import json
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


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    project = pathlib.Path(args[0] if args else ".").resolve()
    port = port_for(project)
    query = "?demo=1" if "--demo" in argv else "?rejouer=dernier" if "--replay" in argv else ""
    url = f"http://localhost:{port}/{query}"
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
