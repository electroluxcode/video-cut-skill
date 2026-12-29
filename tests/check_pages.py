"""Serve the Pages artifact below a project path and check its public links."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import sync_playwright


def check(site):
    assert (site / "index.html").is_file(), site
    assert (site / "web-ui/LICENSE").is_file()
    assert (site / "examples/extensions/trans-crossDissolve.webp").is_file()
    handler = partial(SimpleHTTPRequestHandler, directory=str(site.parent))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        root = f"http://127.0.0.1:{server.server_port}/{site.name}/"
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(locale="zh-CN")
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
            page.goto(root)
            page.wait_for_selector('#grid canvas[data-g="trans"][data-ready="1"]')
            assert page.url.startswith(root + "web-ui/index.html?")
            assert page.title() == "video-cut · 剪辑技巧库"

            page.goto(root + "?g=cam&key=push&lang=en")
            page.wait_for_selector('#grid canvas[data-k="push"][data-ready="1"]')
            page.locator("a.card").press("Enter")
            page.wait_for_selector("#id")
            assert page.url == root + "web-ui/detail.html?g=cam&key=push&lang=en"
            assert page.locator("#id").inner_text() == "cam/push"
            source = page.locator("#source").get_attribute("href")
            assert source.startswith(root + "web-ui/") and "#L" in source
            assert page.request.get(source).ok
            page.locator("#library").click()
            page.wait_for_selector('#grid canvas[data-g="cam"][data-ready="1"]')
            assert page.locator("#lang").input_value() == "en"
            assert not errors, errors
        finally:
            browser.close()
            server.shutdown()
    print("Pages redirect, preview, detail and return links OK")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
