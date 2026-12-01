"""python -m unittest discover tests"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "aquarium"))
import serve  # noqa: E402


class Shortcut(unittest.TestCase):
    def test_shortcut_and_launcher(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            project, desktop, home = root / "proj", root / "desk", root / "home"
            (project / ".aquarium").mkdir(parents=True)
            desktop.mkdir()
            (project / ".aquarium" / "scene.json").write_text(json.dumps({"version": 2, "title": 'Shop: "v2"'}), encoding="utf-8")
            link = serve.make_shortcut(project, desktop)
            self.assertTrue(link.exists())
            self.assertEqual(link.parent, desktop)
            self.assertNotIn('"', link.name)  # the title is cleaned for a file name
            self.assertEqual(serve.make_shortcut(project).parent, project)  # default: the project root
            launcher = next((project / ".aquarium").glob("open.py*"))
            # the launcher finds the newest installed plugin under ~/.claude/plugins/cache and opens this project
            fake = home / ".claude" / "plugins" / "cache" / "m" / "aquarium" / "9.9.9" / "aquarium" / "serve.py"
            fake.parent.mkdir(parents=True)
            out = root / "argv.json"
            fake.write_text(f"import json, sys\njson.dump(sys.argv, open({str(out)!r}, 'w'))\n", encoding="utf-8")
            env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
            subprocess.run([sys.executable, str(launcher)], env=env, check=True)
            self.assertEqual(json.loads(out.read_text()), [str(fake), str(project.resolve())])


if __name__ == "__main__":
    unittest.main()
