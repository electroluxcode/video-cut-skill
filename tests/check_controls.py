"""Check live updates, cross-language deep links and parameterized command round trips."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "web-ui/detail.html").as_uri()


def check():
    errors = []
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 375, "height": 760})
        page.set_default_timeout(6000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
        page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
            value:{writeText:async text=>window.copied=text}
        })""")
        page.goto(URL + "?g=layout&key=bookSpine&lang=zh")
        assert page.locator("nav .logo b").inner_text() == "video."
        assert page.locator("nav .suffix").inner_text() == "CUT"
        assert page.evaluate("typeof DATA === 'undefined'")
        assert page.locator("#fields label:visible").count() <= 9
        assert page.locator("#speed #rate").is_visible()
        assert not page.locator("#advanced").evaluate("d=>d.open")
        assert not page.locator("#more").evaluate("d=>d.open")
        assert page.locator("#settings").bounding_box()["y"] > page.locator("canvas").bounding_box()["y"]
        page.set_viewport_size({"width":1280,"height":820})
        assert page.locator("#settings").bounding_box()["x"] > page.locator("canvas").bounding_box()["x"]
        page.locator("#more > summary").click()
        page.locator("#more details summary").first.click()
        book = page.locator('[id="param-books.0.0"]')
        book.fill("0.75")
        page.select_option("#lang", "ja")
        assert page.locator("#more > summary").inner_text() == "その他の項目"
        page.locator("#copy").click()
        assert "--param books.0.0=0.75" in page.evaluate("window.copied")
        page.reload()
        assert book.is_visible() and book.input_value() == "0.75"
        page.set_viewport_size({"width":375,"height":760})
        for g,key,time,values in [
            ("cam", "push", 1850, {"motion-gain": 4.5}),
            ("cam", "orbitDrift", 1470, {"param-dir": "-1", "param-sp": 1.53, "param-a0": 2.3, "motion": 0.41}),
            ("trans", "knStripSlam", 1150, {"param-n": 5, "param-rev": True, "param-up": True}),
            ("trans", "wipe", 1120, {"param-dir": "R"}),
            ("layout", "center", 870, {"param-track": 0.06, "param-under": True, "param-sx": "0.78"}),
            ("decor", "barcode", 900, {"param-right": True, "param-seed": 612}),
            ("bg", "dotGrid", 930, {"param-sp": 0.06, "param-plus": False}),
            ("fx", "zoom", 520, {"fx-duration": 1.1, "fx-amp": 0.38, "fx-start": 0.42}),
            ("enter", "riseMask", 255, {"in-seconds": 1.5, "stagger": 0.015, "tracking": 0.1}),
            ("fx", "invert", 620, {"mix": 30}),
            ("trans", "irisOpen", 1170, {"center-x": 23, "center-y": 74, "transition-seconds": 1.4}),
            ("layout", "center", 520, {"text-scale": 64,"text-color": "00ff99"})
        ]:
            url = f"{URL}?g={g}&key={key}&lang=zh"
            page.goto(url)
            page.locator("#seek").fill(str(time))
            assert not page.evaluate("playing")
            screenshot = lambda: page.evaluate("canvas.toDataURL()")
            original = before = screenshot()
            for name, value in values.items():
                control = page.locator('[id="' + name + '"]')
                if not control.is_visible():
                    control.locator('xpath=ancestor::details').locator('summary').click()
                if type(value) is bool:
                    control.set_checked(value)
                elif isinstance(value,str) and name != "text-color":
                    control.select_option(value)
                elif name == "text-color":
                    page.locator("#"+name).evaluate("""(input, color) => {
                        input.value = '#' + color; input.dispatchEvent(new Event('input')); input.dispatchEvent(new Event('change'));
                    }""", value)
                else:
                    control.fill(str(value))
                    control.blur()
                after = screenshot()
                assert before != after, (g,key,name, page.url)
                before = after
                token = str(value).lower() if type(value) is bool else str(value)
                assert f"{name}={token}" in page.url, page.url
            page.select_option("#rate", "0.5")
            page.select_option("#lang", "en")
            page.locator("#link").click()
            link = page.evaluate("window.copied")
            assert link == page.url and "rate=0.5" in link
            page.locator("#copy").click()
            prompt = page.evaluate("window.copied")
            assert prompt.endswith(link)
            command = next(line.split() for line in prompt.splitlines() if line.startswith("--technique"))
            assert "--rate" not in command
            page.goto(link)
            page.reload()
            page.locator("#seek").fill(str(time))
            assert page.locator("#rate").input_value() == "0.5"
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            assert screenshot() == before, (g,key)
            page.locator("#reset").click()
            assert "rate=" not in page.url and screenshot() == original
            assert not page.evaluate("Object.keys(settings).length")
            target = Path(tmp) / (g + key + next(iter(values)))
            subprocess.run([sys.executable, str(ROOT / "run.py"), "cut", *command, "--size", "180",
                            "-o", target], check=True, capture_output=True)
            report = json.loads((target / "timeline.json").read_text("utf8"))
            assert report["options"] == values and report["technique"] == f"{g}/{key}"
            if "transition-seconds" in values:
                assert report["effects"][1]["transitionSeconds"] == 1.4
            if "text-color" in values:
                data = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "1", "-i", str(target/"edit.mp4"),
                    "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
                assert sum(green > 180 and red < 90 and blue > 90 for red,green,blue
                           in zip(data[::3],data[1::3],data[2::3])) > 50
            print(g, key, values, "OK")
        page.goto(URL + "?g=layout&key=center&seed=42&decoration=0.9&glitch=1&chroma=0.7")
        assert page.evaluate("plan.ghost && plan.post && plan.events.length && plan.cuts[0].decor.length")
        page.locator("#copy").click()
        prompt = page.evaluate("window.copied")
        for token in ["--seed 42", "--decoration 0.9", "--glitch 1", "--chroma 0.7"]:
            assert token in prompt
        page.goto(URL + "?g=cam&key=orbitDrift&param-dir=oops&param-sp=foo&param-a0=99&param-evil=1")
        assert page.evaluate("Object.keys(settings).length") == 0
        page.locator("#advanced summary").click()
        page.locator("#seed").fill("0")
        page.locator("#seed").blur()
        page.select_option("#param-dir", "-1")
        page.locator("#copy").click()
        prompt = page.evaluate("window.copied")
        assert "--seed 0" in prompt and "--param dir=-1" in prompt and "evil" not in prompt
        page.reload()
        assert page.evaluate("settings.seed === 0 && plan.cuts[0].camP.dir === -1")
        page.goto(URL + "?g=cam&key=push&mix=0&motion-gain=Infinity&rate=-2&text-color=xx")
        assert not page.evaluate("Object.keys(settings).length")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check()
