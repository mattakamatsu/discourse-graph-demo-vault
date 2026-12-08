"""Tests for dg.py. Run: python3 scripts/test_dg.py

Each test works in a throwaway copy of the vault's settings and templates, never the vault itself.
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dg  # noqa: E402

REAL_VAULT = HERE.parent


class VaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dg-test-"))
        (self.tmp / ".obsidian/plugins/discourse-graphs").mkdir(parents=True)
        shutil.copy(REAL_VAULT / ".obsidian/plugins/discourse-graphs/data.json",
                    self.tmp / ".obsidian/plugins/discourse-graphs/data.json")
        shutil.copytree(REAL_VAULT / "templates", self.tmp / "templates")
        dg.set_vault(self.tmp)
        self.s = dg.load_settings()

    def tearDown(self):
        dg.set_vault(REAL_VAULT)
        shutil.rmtree(self.tmp)

    def relations(self):
        return dg.load_relations()["relations"]


class TestIds(unittest.TestCase):
    def test_uuid7_is_version_7(self):
        u = dg.uuid7()
        self.assertRegex(u, r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")

    def test_uuid7_sorts_by_time(self):
        a = dg.uuid7()
        b = dg.uuid7()
        self.assertLessEqual(a[:13], b[:13])


class TestTitles(VaultTest):
    def test_question_mark_colon_slash_make_valid_files_and_still_resolve(self):
        title = "Does status/quality matter: a test?"
        path = dg.new_node(self.s, "QUE", title)
        self.assertTrue(path.exists())
        self.assertNotRegex(path.name, r'[?:/\\#^\[\]|*"<>]')
        fields, _, _ = dg.split_frontmatter(path.read_text())
        self.assertEqual(fields["aliases"], [f"QUE - {title}"])
        # Every way a person or agent might refer to it finds the same file.
        for ref in (f"QUE - {title}", f"[[{path.stem}]]", path.stem, f"{path.stem}.md"):
            self.assertEqual(dg.find_node(self.s, ref)["path"], path, ref)

    def test_node_gets_type_and_uuid7_instance_id(self):
        path = dg.new_node(self.s, "Evidence", "Citations rose 20% after the prize")
        fields, _, body = dg.split_frontmatter(path.read_text())
        self.assertEqual(fields["nodeTypeId"], dg.find_type(self.s, "EVD")["id"])
        self.assertRegex(fields["nodeInstanceId"], r"-7[0-9a-f]{3}-")
        self.assertIn("## Grounding", body)
        self.assertEqual(path.parent.name, "Nodes")

    def test_new_refuses_to_overwrite(self):
        dg.new_node(self.s, "CLM", "Same title")
        with self.assertRaises(dg.DGError):
            dg.new_node(self.s, "CLM", "Same title")

    def test_source_format_has_no_dash(self):
        path = dg.new_node(self.s, "SRC", "merton1968Matthew")
        self.assertEqual(path.name, "@merton1968Matthew.md")


class TestRelate(VaultTest):
    def setUp(self):
        super().setUp()
        dg.new_node(self.s, "EVD", "An observation")
        dg.new_node(self.s, "CLM", "A claim")
        dg.new_node(self.s, "QUE", "A question?")

    def test_relation_is_tentative_until_accepted(self):
        rid, status = dg.relate(self.s, "EVD - An observation", "supports", "CLM - A claim")
        self.assertEqual(status, "added")
        rel = self.relations()[rid]
        self.assertIs(rel["tentative"], False)  # the plugin's "not accepted yet"
        src = dg.find_node(self.s, "EVD - An observation")["fields"]["nodeInstanceId"]
        self.assertEqual(rel["source"], src)

    def test_duplicate_relate_adds_no_second_edge(self):
        a, _ = dg.relate(self.s, "EVD - An observation", "supports", "CLM - A claim")
        b, status = dg.relate(self.s, "EVD - An observation", "supports", "CLM - A claim")
        self.assertEqual((a, status), (b, "exists"))
        self.assertEqual(len(self.relations()), 1)

    def test_accept_flips_an_existing_tentative_relation(self):
        a, _ = dg.relate(self.s, "EVD - An observation", "supports", "CLM - A claim")
        b, status = dg.relate(self.s, "EVD - An observation", "supports", "CLM - A claim", accept=True)
        self.assertEqual((a, status), (b, "accepted"))
        self.assertNotIn("tentative", self.relations()[a])
        self.assertEqual(len(self.relations()), 1)

    def test_rejects_a_triple_the_schema_does_not_allow(self):
        with self.assertRaises(dg.DGError) as e:
            dg.relate(self.s, "QUE - A question?", "supports", "EVD - An observation")
        self.assertIn("doesn't allow QUE supports EVD", str(e.exception))
        self.assertEqual(self.relations(), {})

    def test_complement_label_reverses_direction(self):
        rid, _ = dg.relate(self.s, "CLM - A claim", "is supported by", "EVD - An observation")
        rel = self.relations()[rid]
        evd = dg.find_node(self.s, "EVD - An observation")["fields"]["nodeInstanceId"]
        self.assertEqual(rel["source"], evd)

    def test_unknown_node_is_an_error_not_a_new_file(self):
        with self.assertRaises(dg.DGError):
            dg.relate(self.s, "EVD - Nope", "supports", "CLM - A claim")
        self.assertEqual(self.relations(), {})


class TestPromote(VaultTest):
    def test_candidate_bullet_becomes_node_and_link(self):
        (self.tmp / "Inbox").mkdir()
        note = self.tmp / "Inbox/reading.md"
        note.write_text("# Notes\n- Prize winners were cited more afterwards #evd-candidate\n- other\n")
        path = dg.promote(self.s, "Inbox/reading.md", 2)
        self.assertEqual(path.name, "EVD - Prize winners were cited more afterwards.md")
        self.assertEqual(note.read_text().splitlines()[1], "- [[EVD - Prize winners were cited more afterwards]]")
        fields, _, _ = dg.split_frontmatter(path.read_text())
        self.assertEqual(fields["promoted_from"], "[[reading]]")

    def test_line_without_candidate_tag_is_refused(self):
        (self.tmp / "Inbox").mkdir()
        (self.tmp / "Inbox/reading.md").write_text("- plain line\n")
        with self.assertRaises(dg.DGError):
            dg.promote(self.s, "Inbox/reading.md", 1)


class TestCanvasAndCheck(VaultTest):
    def setUp(self):
        super().setUp()
        for t, c in (("QUE", "Q?"), ("CLM", "C"), ("EVD", "E1"), ("EVD", "E2")):
            dg.new_node(self.s, t, c)
        self.accepted, _ = dg.relate(self.s, "EVD - E1", "supports", "CLM - C", accept=True)
        dg.relate(self.s, "CLM - C", "addresses", "QUE - Q?", accept=True)
        self.tentative, _ = dg.relate(self.s, "EVD - E2", "opposes", "CLM - C")

    def test_canvas_cards_and_arrows_resolve(self):
        path = dg.make_canvas(self.s, "Test canvas")
        self.assertTrue(path.read_text().startswith("---\ntldr-dg: true\n---\n"))
        data, blocks = dg.read_canvas(path)
        recs = data["raw"]["records"]
        cards = [r for r in recs if r.get("type") == "discourse-node"]
        arrows = [r for r in recs if r.get("type") == "discourse-relation" and r["typeName"] == "shape"]
        bindings = [r for r in recs if r["typeName"] == "binding"]
        self.assertEqual(len(cards), 4)
        self.assertEqual(len(arrows), 2)  # the tentative relation isn't drawn
        self.assertEqual(len(bindings), 4)
        rel_ids = {a["meta"]["relationInstanceId"] for a in arrows}
        self.assertIn(self.accepted, rel_ids)
        self.assertNotIn(self.tentative, rel_ids)
        for c in cards:
            bid = c["props"]["src"].removeprefix("asset:obsidian.blockref.")
            self.assertEqual(blocks[bid], c["props"]["title"])
        shape_ids = {r["id"] for r in recs if r["typeName"] == "shape"}
        for b in bindings:
            self.assertIn(b["fromId"], shape_ids)
            self.assertIn(b["toId"], shape_ids)
        self.assertEqual(data["raw"]["schema"]["sequences"]["com.discourse-graph.obsidian.discourse-node"], 1)
        self.assertEqual([x for x in dg.check(self.s) if x.startswith("ERROR")], [])

    def test_include_tentative_draws_it(self):
        path = dg.make_canvas(self.s, "With tentative", include_tentative=True)
        data, _ = dg.read_canvas(path)
        arrows = [r for r in data["raw"]["records"] if r.get("type") == "discourse-relation" and r["typeName"] == "shape"]
        self.assertEqual(len(arrows), 3)

    def test_canvas_again_adds_only_what_is_missing_and_moves_nothing(self):
        path = dg.make_canvas(self.s, "Grow", ["QUE - Q?", "CLM - C"])
        data, _ = dg.read_canvas(path)
        card = next(r for r in data["raw"]["records"] if r.get("type") == "discourse-node")
        card["x"], card["y"] = 999.0, -555.0  # a person dragged it
        text = path.read_text()
        start = text.index("{")
        end = text.index("\n" + dg.TLDATA_END)
        path.write_text(text[:start] + json.dumps(data, indent="\t") + text[end:])

        _, cards, arrows = dg.update_canvas(self.s, "Grow")
        self.assertEqual((cards, arrows), (2, 1))  # E1, E2; E1 supports C (the tentative one stays off)
        data, blocks = dg.read_canvas(path)
        moved = next(r for r in data["raw"]["records"] if r["id"] == card["id"])
        self.assertEqual((moved["x"], moved["y"]), (999.0, -555.0))
        titles = [r["props"]["title"] for r in data["raw"]["records"] if r.get("type") == "discourse-node"]
        self.assertEqual(len(titles), len(set(titles)))
        self.assertEqual(set(blocks.values()), set(titles))
        indexes = [r["index"] for r in data["raw"]["records"] if r["typeName"] == "shape"]
        self.assertEqual(len(indexes), len(set(indexes)))
        self.assertEqual(dg.update_canvas(self.s, "Grow")[1:], (0, 0))
        self.assertEqual([x for x in dg.check(self.s) if x.startswith("ERROR")], [])

    def test_accepting_a_relation_then_updating_draws_it(self):
        path = dg.make_canvas(self.s, "Accept")
        dg.relate(self.s, "EVD - E2", "opposes", "CLM - C", accept=True)
        self.assertEqual(dg.update_canvas(self.s, "Accept")[1:], (0, 1))
        data, _ = dg.read_canvas(path)
        drawn = {r["meta"].get("relationInstanceId") for r in data["raw"]["records"] if r.get("type") == "discourse-relation" and r["typeName"] == "shape"}
        self.assertIn(self.tentative, drawn)

    def test_cli_canvas_on_existing_name_updates_instead_of_replacing(self):
        path = dg.make_canvas(self.s, "Cli", ["QUE - Q?"])
        before = dg.read_canvas(path)[0]["meta"]["uuid"]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            dg.main(["canvas", "Cli", "--all"])
        self.assertIn("added 3 cards", out.getvalue())
        self.assertEqual(dg.read_canvas(path)[0]["meta"]["uuid"], before)

    def test_index_keys_increase(self):
        keys = [dg._index_key(i) for i in range(200)]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(set(keys)), 200)
        after = [dg._index_after("b4U", i) for i in range(200)]
        self.assertEqual(after, sorted(after))
        self.assertTrue(all(k > "b4U" and not k.endswith("0") for k in after))

    def test_check_catches_an_arrow_whose_relation_was_deleted(self):
        dg.make_canvas(self.s, "Test canvas")
        data = dg.load_relations()
        data["relations"].pop(self.accepted)
        dg.save_relations(data)
        self.assertTrue(any("isn't in relations.json" in x for x in dg.check(self.s)))

    def test_check_catches_a_card_whose_node_was_renamed(self):
        dg.make_canvas(self.s, "Test canvas")
        p = dg.find_node(self.s, "QUE - Q?")["path"]
        p.rename(p.with_name("QUE - Renamed.md"))
        self.assertTrue(any("isn't a node file" in x for x in dg.check(self.s)))

    def test_check_fails_on_credentials_and_strip_fixes_it(self):
        s = json.loads(dg.SETTINGS_PATH.read_text())
        s["spacePassword"] = "hunter2"
        s["accountLocalId"] = "someone-123"
        dg.SETTINGS_PATH.write_text(json.dumps(s))
        errors = [x for x in dg.check(dg.load_settings()) if x.startswith("ERROR")]
        self.assertTrue(any("spacePassword" in e for e in errors))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(dg.main(["check"]), 1)
            dg.main(["strip-credentials"])
            self.assertNotIn("spacePassword", dg.SETTINGS_PATH.read_text())
            self.assertEqual(dg.main(["check"]), 0)

    def test_strip_removes_local_image_paths_the_plugin_caches(self):
        path = dg.make_canvas(self.s, "Paths")
        text = path.read_text()
        text = text.replace('"fontFamily": "sans"', '"fontFamily": "sans",\n\t\t\t\t\t"imageSrc": "app://abc/Users/someone/vault/x.png"', 1)
        path.write_text(text)
        self.assertTrue(any("file paths" in x for x in dg.check(self.s)))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            dg.main(["strip-credentials"])
        self.assertIn("local image paths from 1 canvas cards", out.getvalue())
        self.assertNotIn("/Users/", path.read_text())
        self.assertEqual(len(dg.read_canvas(path)[0]["raw"]["records"]), len(json.loads(json.dumps(dg.read_canvas(path)[0]))["raw"]["records"]))
        self.assertFalse(any("file paths" in x for x in dg.check(self.s)))

    def test_check_flags_a_relation_outside_the_schema(self):
        data = dg.load_relations()
        q = dg.find_node(self.s, "QUE - Q?")["fields"]["nodeInstanceId"]
        e = dg.find_node(self.s, "EVD - E1")["fields"]["nodeInstanceId"]
        supports = dg.find_relation_type(self.s, "supports")[0]["id"]
        data["relations"]["x"] = {"id": "x", "type": supports, "source": q, "destination": e, "created": 0}
        dg.save_relations(data)
        self.assertTrue(any("isn't in the schema" in x for x in dg.check(self.s)))


class TestRealVault(unittest.TestCase):
    """The shipped vault itself must pass check and carry no credentials."""

    def test_shipped_vault_checks_clean(self):
        dg.set_vault(REAL_VAULT)
        s = dg.load_settings()
        for k in dg.CREDENTIAL_KEYS:
            self.assertNotIn(k, s)
        self.assertEqual([x for x in dg.check(s) if x.startswith("ERROR")], [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
