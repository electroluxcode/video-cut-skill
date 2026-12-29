import hashlib
import unittest
from scripts.runtime_paths import BROWSER
from scripts.techniques import catalog, search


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
