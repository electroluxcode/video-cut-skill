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
        for g,key,time,values in [
            ("cam", "push", 1850, {"motion-gain": 4.5}),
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
                if name == "text-color":
                    page.locator("#"+name).evaluate("""(input, color) => {
                        input.value = '#' + color; input.dispatchEvent(new Event('input')); input.dispatchEvent(new Event('change'));
                    }""", value)
                else:
                    page.locator("#"+name).fill(str(value))
                after = screenshot()
                assert before != after, name
                before = after
                assert f"{name}={value}" in page.url, page.url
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
            target = Path(tmp) / g
            subprocess.run([sys.executable, str(ROOT / "run.py"), "cut", *command, "--size", "180",
                            "-o", target], check=True, capture_output=True)
            report = json.loads((target / "timeline.json").read_text("utf8"))
            assert report["options"] == values and report["technique"] == f"{g}/{key}"
            if g == "trans":
                assert report["effects"][1]["transitionSeconds"] == 1.4
            if g == "layout":
                data = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "1", "-i", str(target/"edit.mp4"),
                    "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
                assert sum(green > 180 and red < 90 and blue > 90 for red,green,blue
                           in zip(data[::3],data[1::3],data[2::3])) > 50
            print(g, key, values, "OK")
        page.goto(URL + "?g=cam&key=push&mix=0&motion-gain=Infinity&rate=-2&text-color=xx")
        assert not page.evaluate("Object.keys(settings).length")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check()
