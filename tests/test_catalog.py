import hashlib
import unittest
from scripts.runtime_paths import BROWSER, ENGINE
from scripts.techniques import catalog, search


class CatalogTests(unittest.TestCase):
    def test_browser_and_engine_are_originals(self):
        files = {
            BROWSER: "adefb8c9123667db8e2a31f10c18d06735e348ac3e5766194c8a745443289a65",
            ENGINE: "4a5f37847d6ae9b5299b97d421be4ad1a15b050443d4b1506586946ff8422e2b",
        }
        for file, expected in files.items():
            self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), expected)

    def test_search_scopes_repeated_keys(self):
        groups, tags = catalog()
        rows = list(search(groups, tags))
        self.assertEqual(len(groups), 10)
        self.assertEqual(len({(r["group"], r["key"]) for r in rows}), 1715)
        items = list(search(groups, tags, "打字机体", group="layout", tag="calm"))
        self.assertEqual([r["key"] for r in items], ["type"])
