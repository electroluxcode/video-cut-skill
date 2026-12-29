"""Optional offline browser integration check. Requires Playwright and Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(locale="zh-CN")
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.context.set_offline(True)
        page.goto((ROOT / "viewer.html").as_uri() + "?g=layout&s=hrCurse&q=xdRipple&a=0&t=calm")
        page.wait_for_selector('#grid canvas[data-k="xdRipple"][data-ready="1"]')
        assert page.locator("#grid .card").count() == 1
        assert page.locator("#styleSel").count() == 0
        assert page.locator(".logo").inner_text() == "video-cut"
        assert "s=hrCurse" not in page.url
        assert page.evaluate("() => !J.STYLES && !J.STYLE_ORDER && !('style' in J.defaultProject())")
        assert page.locator(".nm").inner_text() == "水滴涟漪"
        for lang, title, copy in [("en", "Ripple Drops", "Description"),
                                  ("ja", "波紋の字", "説明"), ("zh", "水滴涟漪", "说明")]:
            page.select_option("#lang", lang)
            assert f"lang={lang}" in page.url and "t=calm" in page.url and "a=0" in page.url
            assert page.locator("#q").input_value() == "xdRipple"
            assert page.locator(".nm").inner_text() == title
            prompt = page.evaluate("""() => {
              const g = groupOf('layout');
              return promptText(g, g.items.find(it => it.key === 'xdRipple'));
            }""")
            assert title in prompt and copy in prompt and "[xdRipple]" in prompt
        page.select_option("#lang", "en")
        page.goto((ROOT / "web-ui/index.html").as_uri() + "?g=layout&page=2&a=0")
        assert page.locator("#lang").input_value() == "en"
        page.select_option("#lang", "ja")
        assert page.locator(".pbtn.cur").inner_text() == "2"
        page.locator("#q").fill("水滴涟漪")
        assert page.locator(".nm").inner_text() == "波紋の字"
        page.locator("#q").fill("xyz_no_such_key")
        assert "該当" in page.locator(".empty").inner_text()
        page.set_viewport_size({"width": 390, "height": 760})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        page.set_viewport_size({"width": 1280, "height": 760})
        # Use the page's actual sample plans and let drawing exceptions propagate.
        results = page.evaluate("""() => {
          const cv = document.createElement('canvas');
          cv.width = 224; cv.height = 126;
          const ctx = cv.getContext('2d');
          const failures = [];
          const fonts = new Set(Object.keys(J.FONTS).map(k => J.fontCSS(k, 100)));
          fonts.add(J.varFontCSS('mincho_bold', 100, 0.2));
          if (fonts.size !== 1 || ![...fonts][0].startsWith('700 100.00px "Arial"'))
            throw Error('Inconsistent typefaces');
          let count = 0;
          for (const g of DATA.groups) {
            for (const item of g.items) {
              try {
                const plan = planFor(g.id, item.key);
                if (plan.lang !== 'en' || !plan.cuts.length ||
                    plan.graphics.schemes[0].bg !== '#18181A') throw Error('Wrong sample theme');
                for (const cut of plan.cuts) {
                  if (cut.text !== 'video-cut' || cut.lineText !== cut.text)
                    throw Error('Wrong sample text');
                  if (cut.layout === 'center' && cut.params.sx !== 1)
                    throw Error('Random title stretch');
                  if (g.id === 'bg' ? cut.bgP.motif !== item.key : cut.bg !== 'dotGrid')
                    throw Error('Wrong backdrop');
                }
                previewR.frame(ctx, plan, previewTime(plan, g.id, 800),
                  {scale: cv.width / plan.W, fast: true, noHud: true, noPost: g.id !== 'fx', noGhost: g.id !== 'fx'});
                count++;
              } catch (e) { failures.push([g.id, item.key, e.message]); }
            }
          }
          return {count, failures};
        }""")
        print(results["count"], results["failures"][:10])
        assert not results["failures"] and results["count"] == 1715
        page.locator("#q").fill("center")
        assert page.evaluate("""() => {
          const cv = document.querySelector('canvas[data-k="center"]');
          const pixels = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
          let dark = 0, yellow = 0;
          for (let i = 0; i < pixels.length; i += 4) {
            if (pixels[i] < 48 && pixels[i+1] < 48 && pixels[i+2] < 48) dark++;
            if (pixels[i] > 210 && pixels[i+1] > 180 && pixels[i+2] < 75) yellow++;
          }
          return dark > cv.width * cv.height * 0.85 && yellow > 500;
        }""")
        page.locator("#q").fill("")
        assert page.locator("#grid .card").count() == 60
        assert not errors, errors
        browser.close()
        print("Browser search and canvas preview OK")


if __name__ == "__main__":
    check()
