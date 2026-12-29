import unittest
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from scripts.preview import preview
from scripts.techniques import (catalog, choice_token, controls, locales, parameters,
                                parse_param, read_options)


def options(technique, *pairs, **flags):
    return read_options(SimpleNamespace(technique=technique, param=pairs, command="preview", **flags))


class ParameterTests(unittest.TestCase):
    def test_native_whitelist_and_common_translations(self):
        schema = parameters()
        items = {g["id"] + "/" + it["key"] for g in catalog()[0] for it in g["items"]}
        self.assertLessEqual(set(schema["table"]), items)
        self.assertLessEqual(set(schema["staggered"]), items)
        self.assertLessEqual(set(schema["amplitudes"]), items)
        for lang in locales().values():
            self.assertLessEqual(controls().keys(), lang["controls"].keys())
        for technique, row in schema["table"].items():
            for name, spec in row.items():
                self.assertRegex(name, r"^[A-Za-z][A-Za-z0-9_]*(?:\.\d+)*$")
                if isinstance(spec, list):
                    tokens = [choice_token(value, i) for i,value in enumerate(spec)]
                    self.assertEqual(len(set(tokens)), len(tokens))
                    for token in tokens:
                        self.assertRegex(token, r"^[A-Za-z0-9_.-]+$")
                        self.assertEqual(parse_param(spec, token), token)
                elif isinstance(spec, dict):
                    self.assertLess(spec["min"], spec["max"])
                    for end in ("min","max"):
                        self.assertEqual(parse_param(spec, str(spec[end])), spec[end])
                else:
                    self.assertEqual(spec, "bool", technique)

    def test_range_group_and_assignment_checks(self):
        for technique, args, flags in [
            ("trans/wipe", ["dir=LEFT"], {}), ("trans/wipe", ["dir=L","dir=R"], {}),
            ("cam/orbitDrift", ["sp=nan"], {}), ("cam/orbitDrift", ["sp=1e999"], {}),
            ("cam/orbitDrift", ["sp=0.1"], {}), ("cam/orbitDrift", ["dir=0"], {}),
            ("trans/knStripSlam", ["rev=maybe"], {}), ("trans/knStripSlam", ["n=4.5"], {}),
            ("fx/zoom", ["__proto__.key=bad"], {}), ("layout/center", ["font=demo"], {}),
            ("fx/invert", [], {"fx_amp":1}), ("cam/kenBurns", [], {"motion":1}),
            ("layout/center", [], {"stagger":0.1}), ("fx/zoom", [], {"fx_duration":0}),
            ("exit/cut", [], {"out_seconds":0.1}), (None, ["dir=L"], {}),
        ]:
            with self.subTest(technique=technique, args=args, flags=flags):
                with self.assertRaises(ValueError):
                    options(technique, *args, **flags)

    def test_false_zero_and_repeated_params_in_link(self):
        opts = options("trans/knStripSlam", "n=5", "rev=false", "up=true", seed=0)
        self.assertEqual(opts, {"param-n":5, "param-rev":False, "param-up":True, "seed":0})
        args = SimpleNamespace(technique="trans/knStripSlam", options=opts, lang="zh",
                               group=None, tag=None, query=None, no_open=True)
        with patch("builtins.print") as output:
            preview(args)
        params = parse_qs(urlsplit(output.call_args.args[0]).query)
        self.assertEqual(params["param-rev"], ["false"])
        self.assertEqual(params["param-up"], ["true"])
        self.assertEqual(params["seed"], ["0"])
