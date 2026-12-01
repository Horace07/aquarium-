"""python -m unittest discover tests"""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "aquarium"))
import validate  # noqa: E402

GOOD_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" data-w="1" data-d="1">'
            '<g class="a-spin foo" onclick="x()"><rect x="0" y="0" width="5" height="5" fill="#fff" data-x="1"/></g></svg>')


def run(scene, svgs=None):
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        (root / ".aquarium" / "furniture").mkdir(parents=True)
        (root / ".aquarium" / "scene.json").write_text(json.dumps(scene), encoding="utf-8")
        for name, text in (svgs or {}).items():
            (root / ".aquarium" / "furniture" / f"{name}.svg").write_text(text, encoding="utf-8")
        rep = validate.Report()
        validate.check(root, rep)
        cleaned = {n: (root / ".aquarium" / "furniture" / f"{n}.svg").read_text(encoding="utf-8") for n in (svgs or {})}
        return rep, cleaned


def scene(stations, rules=()):
    return {"version": 2, "stations": stations, "rules": list(rules)}


class Scene(unittest.TestCase):
    def test_valid_scene(self):
        rep, _ = run(scene([{"id": "crm", "role": "source", "furniture": "card_file", "label": "CRM"}],
                           [{"match": "mcp__crm__", "station": "crm", "bubble": "I update a record"}]))
        self.assertEqual(rep.errors, [])

    def test_private_data_is_refused(self):
        rep, _ = run(scene([{"id": "db", "role": "source", "label": "10.0.0.12"}], [{"match": "psql", "station": "db", "bubble": "see https://x"}]))
        self.assertEqual(len([e for e in rep.errors if "IP" in e or "URL" in e]), 2)

    def test_references_and_regex(self):
        rep, _ = run(scene([{"id": "desk", "role": "fixed", "enabled": False}], [{"match": "(", "station": "nowhere"}, {"match": ".*", "station": "plan"}]))
        text = " ".join(rep.errors)
        self.assertIn("cannot be removed", text)
        self.assertIn("does not compile", text)
        self.assertIn("'nowhere' does not exist", text)

    def test_catch_all_rule_before_others(self):
        rep, _ = run(scene([], [{"match": ".*", "station": "plan"}, {"match": "git", "station": "ship"}]))
        self.assertTrue(any("matches everything" in e for e in rep.errors))

    def test_back_row_over_capacity(self):
        st = [{"id": f"w{i}", "role": "workshop", "furniture": "phone_desk"} for i in range(9)]
        rep, _ = run(scene(st))
        self.assertTrue(any("back row" in e for e in rep.errors))
        rep, _ = run(scene(st[:4] + [{"id": f"s{i}", "role": "source"} for i in range(8)]))
        self.assertFalse(any("back row" in e for e in rep.errors))


    def test_characters(self):
        rep, _ = run(scene([{"id": "crm", "role": "source"}], [{"match": "x", "station": "crm"}]) | {
            "characters": [{"id": "q", "name": "Qualif", "match": "qualification", "home": "crm"}, {"id": "r", "home": "nowhere", "mood": "x"}]})
        text = " ".join(rep.errors)
        self.assertIn("home 'nowhere' does not exist", text)
        self.assertIn("unknown key 'mood'", text)


class Furniture(unittest.TestCase):
    def test_script_is_refused(self):
        bad = GOOD_SVG.replace("<rect", "<script>alert(1)</script><rect")
        rep, _ = run(scene([{"id": "x", "role": "workshop", "furniture": "custom:x"}]), {"x": bad})
        self.assertTrue(any("refused" in e for e in rep.errors))

    def test_external_link_is_refused(self):
        bad = GOOD_SVG.replace('fill="#fff"', 'fill="url(https://evil/x)"')
        rep, _ = run(scene([{"id": "x", "role": "workshop", "furniture": "custom:x"}]), {"x": bad})
        self.assertTrue(any("refused" in e for e in rep.errors))

    def test_event_handler_refused_and_harmless_attrs_cleaned(self):
        rep, _ = run(scene([{"id": "x", "role": "workshop", "furniture": "custom:x"}]), {"x": GOOD_SVG})
        self.assertTrue(any("onclick" in e for e in rep.errors))
        rep, cleaned = run(scene([{"id": "x", "role": "workshop", "furniture": "custom:x"}]), {"x": GOOD_SVG.replace(' onclick="x()"', "")})
        self.assertEqual(rep.errors, [])
        self.assertNotIn("data-x", cleaned["x"])
        self.assertIn('class="a-spin"', cleaned["x"])

    def test_doctype_and_missing_footprint(self):
        rep, _ = run(scene([{"id": "x", "role": "workshop", "furniture": "custom:x"}]), {"x": "<!DOCTYPE svg>" + GOOD_SVG})
        self.assertTrue(any("DOCTYPE" in e for e in rep.errors))
        rep, _ = run(scene([{"id": "x", "role": "workshop", "furniture": "custom:x"}]), {"x": GOOD_SVG.replace(' data-w="1"', "").replace(' onclick="x()"', "")})
        self.assertTrue(any("data-w" in e for e in rep.errors))

    def test_catalog_follows_its_own_contract(self):
        for f in sorted((pathlib.Path(validate.HERE) / "web" / "catalog").glob("*.svg")):
            with self.subTest(f.name), tempfile.TemporaryDirectory() as d:
                copy = pathlib.Path(d) / f.name
                copy.write_bytes(f.read_bytes())
                rep = validate.Report()
                validate.clean_svg(copy, rep)
                self.assertEqual(rep.errors, [])
                self.assertEqual([w for w in rep.warnings if "id '" not in w and "'poids'" not in w], [])  # built-in ids and classes are expected here


if __name__ == "__main__":
    unittest.main()
