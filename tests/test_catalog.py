import hashlib
import unittest
from scripts.runtime_paths import BROWSER, ROOT
from scripts.build_sources import index_sources
from scripts.techniques import catalog, locales, names, search, sources, notes, description


class CatalogTests(unittest.TestCase):
    def test_catalog_snapshot(self):
        data = BROWSER.with_name("catalog.js").read_bytes().split(b"const DATA = ", 1)[1].splitlines()[0]
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "5dc6ada23df65e1e6464f0573b4e5a15e510fdf480bc20088afbab8c13d3bd7b")

    def test_redistributed_tags(self):
        groups, tags = catalog()
        self.assertEqual(set(tags), {"glitch", "calm", "pop", "graphic", "editorial", "emotional"})
        for group in groups:
            for item in group["items"]:
                self.assertTrue(set(item["tags"]) <= set(tags))
                self.assertNotIn("恐", item["badges"])
                self.assertNotIn("恐怖", item["desc"])
                if item["key"].startswith(("hr", "hz")):
                    self.assertTrue(item["tags"], item["key"])
        board, = search(groups, tags, "hrOuija", group="layout", tag="graphic")
        self.assertEqual(board["title"], "通灵板")
        self.assertFalse(list(search(groups, tags, tag="horror")))

    def test_search_scopes_repeated_keys(self):
        groups, tags = catalog()
        rows = list(search(groups, tags))
        self.assertEqual(len(groups), 10)
        self.assertEqual(len({(r["group"], r["key"]) for r in rows}), 1720)
        items = list(search(groups, tags, "打字机体", group="layout", tag="calm"))
        self.assertEqual([r["key"] for r in items], ["type"])

    def test_all_translations_cover_the_catalog(self):
        groups, tags = catalog()
        self.assertEqual(set(locales()), {"zh", "en", "ja"})
        for lang, ui in locales().items():
            with self.subTest(language=lang):
                self.assertEqual(set(ui["tags"]), set(tags))
                self.assertEqual(set(ui["groups"]), {g["id"] for g in groups})
                for group in groups:
                    self.assertEqual(set(names()[group["id"]]), {i["key"] for i in group["items"]})
                    for item in group["items"]:
                        self.assertTrue(set(item["badges"]).issubset(ui["badges"]))
                        prefix = item["desc"].removesuffix(group["role"] + "。")
                        if prefix:
                            self.assertIn(prefix, ui["details"])
                rows = list(search(groups, tags, lang=lang))
                self.assertEqual(len(rows), 1720)
                self.assertTrue(all(r["title"] and r["desc"] and r["category"] for r in rows))

    def test_implementation_locations(self):
        self.assertEqual(index_sources(), sources())
        files = {}
        for group, items in sources().items():
            for key, ref in items.items():
                path, line = ref.split(":")
                if path not in files:
                    files[path] = (ROOT / path).read_text("utf8").splitlines()
                self.assertIn(key, files[path][int(line)-1], ref)
        self.assertNotEqual(sources()["enter"]["cut"], sources()["exit"]["cut"])
        self.assertIn("video-cut.js", sources()["fx"]["chroma"])

    def test_visual_notes(self):
        groups, tags = catalog()
        for group in groups:
            gid = group["id"]
            if gid in {"cam", "trans", "fx"}:
                self.assertEqual(set(notes()[gid]), set(names()[gid]))
                for lang in locales():
                    descriptions = [description(gid, it, lang) for it in group["items"]]
                    self.assertEqual(len(set(descriptions)), len(descriptions))
        result, = search(groups, tags, "双环边缘", group="trans")
        self.assertEqual(result["key"], "irisOpen")
        self.assertEqual(result["source"], sources()["trans"]["irisOpen"])

    def test_search_video_cut_extensions(self):
        groups, tags = catalog()
        for query, lang, title, expected in [
            ("Ken Burns", "zh", "缓移变焦", "cam/kenBurns"),
            ("移轴虚化", "en", "Tilt-shift blur", "fx/tiltShift"),
            ("交叉叠化", "ja", "クロスディゾルブ", "trans/crossDissolve"),
            ("Dip to black", "zh", "淡至黑场", "trans/dipToBlack"),
            ("白ディップ", "en", "Dip to white", "trans/dipToWhite"),
        ]:
            with self.subTest(technique=expected):
                row, = search(groups, tags, query, lang=lang)
                self.assertEqual(row["title"], title)
                self.assertEqual(row["group"] + "/" + row["key"], expected)
                self.assertTrue(row["source"].startswith("web-ui/extensions.js:"))

    def test_cross_language_search(self):
        groups, tags = catalog()
        for query, lang, title in [("水滴涟漪", "en", "Ripple Drops"), ("Keyhole", "ja", "鍵穴"),
                                   ("鍵穴", "zh", "钥匙孔")]:
            results = list(search(groups, tags, query, group="layout", lang=lang))
            self.assertIn(title, [r["title"] for r in results])
