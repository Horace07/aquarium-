"""Rebuilds the README pictures (maintainers only: needs Microsoft Edge or Chrome, and Pillow).

  python tools/capture.py <project_dir> <name> [--gif]

Opens the project's office in a headless browser, plays the demo and saves docs/assets/<name>.png
(the office alone); --gif also saves docs/assets/<name>.gif, a short loop of the demo.
"""
import io
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets"
BROWSERS = ["msedge", "chrome", "google-chrome", "chromium", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
SCENE = (22, 72, 1048, 840)   # the office panel inside a 1440 x 860 window


def browser():
    for b in BROWSERS:
        found = shutil.which(b) or (b if pathlib.Path(b).exists() else None)
        if found:
            return found
    sys.exit("Edge or Chrome not found")


def shot(exe, url, ms):
    with tempfile.TemporaryDirectory() as d:
        png = pathlib.Path(d) / "s.png"
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1440,860",
                        f"--virtual-time-budget={ms}", f"--screenshot={png}", url], capture_output=True, timeout=120)
        return Image.open(io.BytesIO(png.read_bytes())).convert("RGB").crop(SCENE)


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    project, name = pathlib.Path(argv[0]).resolve(), argv[1]
    out = subprocess.run([sys.executable, str(ROOT / "aquarium" / "serve.py"), str(project), "--no-open"], capture_output=True, text=True, check=True)
    url = json.loads(out.stdout)["url"] + "?demo=1"
    exe = browser()
    OUT.mkdir(parents=True, exist_ok=True)
    shot(exe, url, 9000).save(OUT / f"{name}.png", optimize=True)
    print(OUT / f"{name}.png")
    if "--gif" in argv:
        frames = [shot(exe, url, ms).resize((760, 568), Image.LANCZOS) for ms in range(2500, 34000, 1500)]
        pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
        pal[0].save(OUT / f"{name}.gif", save_all=True, append_images=pal[1:], duration=700, loop=0, optimize=True)
        print(OUT / f"{name}.gif")


if __name__ == "__main__":
    main(sys.argv[1:])
