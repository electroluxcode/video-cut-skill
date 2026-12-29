import hashlib
import unittest
from scripts.runtime_paths import BROWSER
from scripts.techniques import catalog, locales, names, search


class CatalogTests(unittest.TestCase):
    def test_upstream_catalog_preserved(self):
        data = BROWSER.read_bytes().split(b"const DATA = ", 1)[1].splitlines()[0]
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "6bb692da33b4ff70721b89d501ae8d0e9b5b70d81a4f099175dadf31d835c935")

    def test_search_scopes_repeated_keys(self):
        groups, tags = catalog()
        rows = list(search(groups, tags))
        self.assertEqual(len(groups), 10)
        self.assertEqual(len({(r["group"], r["key"]) for r in rows}), 1715)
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
                self.assertEqual(len(rows), 1715)
                self.assertTrue(all(r["title"] and r["desc"] and r["category"] for r in rows))

    def test_cross_language_search(self):
        groups, tags = catalog()
        for query, lang, title in [("水滴涟漪", "en", "Ripple Drops"), ("Keyhole", "ja", "鍵穴"),
                                   ("鍵穴", "zh", "钥匙孔")]:
            results = list(search(groups, tags, query, group="layout", lang=lang))
            self.assertIn(title, [r["title"] for r in results])
