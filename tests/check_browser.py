"""Optional offline browser integration check. Requires Playwright and Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.route("https://**/*", lambda route: route.abort())
        page.goto((ROOT / "viewer.html").as_uri() + "?g=layout&q=xdRipple&a=0")
        page.wait_for_selector('#grid canvas[data-k="xdRipple"][data-ready="1"]')
        assert page.locator("#grid .card").count() == 1
        assert page.locator("#styleSel option").count() == 27
        # Invoke the renderer directly since the original page masks rendering errors.
        results = page.evaluate("""() => {
          const cv = document.createElement('canvas');
          cv.width = 224; cv.height = 126;
          const ctx = cv.getContext('2d');
          const failures = [];
          let count = 0;
          for (const g of DATA.groups) {
            for (const item of g.items) {
              try {
                const plan = J.previewPlan(projectFor(), g.id, item.key);
                previewR.frame(ctx, plan, previewTime(plan, g.id, 800),
                  {scale: cv.width / plan.W, fast: true, noHud: true, noGhost: g.id !== 'fx'});
                count++;
              } catch (e) { failures.push([g.id, item.key, e.message]); }
            }
          }
          return {count, failures};
        }""")
        print(results)
        assert not results["failures"] and results["count"] == 1715
        page.locator("#q").fill("")
        assert page.locator("#grid .card").count() == 60
        assert not errors, errors
        browser.close()
        print("Browser search and canvas preview OK")


if __name__ == "__main__":
    check()
