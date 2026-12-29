"""Optional offline browser integration check. Requires Playwright and Chromium."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
LIBRARY_NAMES = {"zh": "剪辑技巧库", "en": "Editing Techniques", "ja": "編集テクニック集"}


def check_tag_sizes(page):
    sizes = page.locator("#groups button, #moods button").evaluate_all("""buttons =>
        buttons.map(b => {
          const css = getComputedStyle(b);
          return [b.getBoundingClientRect().height, css.fontSize, css.padding];
        })""")
    assert len(sizes) == 13 and all(s == sizes[0] for s in sizes), sizes


def check_filters(page):
    url = (ROOT / "web-ui/index.html").as_uri()
    side = page.locator("#side")
    for query in ("", "?g=unknown"):
        page.goto(url + query)
        assert "g=trans" in page.url
        assert side.locator("[aria-pressed=true]").get_attribute("data-section") == "trans"
        assert page.locator('#grid canvas[data-g="trans"]').count() == 59
        assert not page.locator("#primaryRow").is_visible()
    side.locator('[data-section="text"]').click()
    assert "g=layout" in page.url
    page.goto(url + "?g=enter&lang=zh&a=0&t=horror,glitch,emotional&page=2")
    primary = page.locator("#groups button:visible")
    moods = page.locator("#moods")
    assert side.locator("button span:first-child").all_text_contents() == ["转场", "运镜", "特效", "文字"]
    assert side.locator(".n").all_text_contents() == ["59", "72", "139", "1450"]
    assert "文字" in side.locator("[aria-pressed=true]").inner_text()
    assert primary.all_text_contents() == ["布局", "入场", "保持", "退场", "装饰", "文字处理", "背景"]
    assert page.locator("#groups [aria-pressed=true]").inner_text() == "入场"
    assert "horror" not in page.url
    assert moods.locator("button").all_text_contents() == ["故障", "柔和", "波普", "图形", "杂志", "感性"]
    assert moods.locator("[aria-pressed=true]").all_text_contents() == ["故障", "感性"]
    assert page.evaluate("""() => !J.MOODS.horror && !J.THEMES.horror && !J.SETS.horror &&
        DATA.groups.every(g => g.items.every(it => {
          const def = J.registry(g.id)[it.key];
          return [...(def.tags || [])].sort().join() === [...it.tags].sort().join();
        }))""")
    check_tag_sizes(page)
    switch = page.locator("#animBtn")
    tip = page.get_by_role("tooltip")
    assert switch.bounding_box()["y"] == primary.first.bounding_box()["y"]
    assert not switch.inner_text() and switch.locator("svg .play").is_visible()
    assert page.get_by_role("button", name="动画开关按钮", pressed=False).count() == 1
    assert not tip.is_visible()
    switch.hover()
    assert tip.is_visible() and tip.inner_text() == "动画开关按钮"
    page.mouse.move(0, 0)
    assert not tip.is_visible()
    primary.last.focus()
    page.keyboard.press("Tab")
    assert tip.is_visible()
    page.keyboard.press("Space")
    assert switch.locator("svg .pause").is_visible() and "a=0" not in page.url
    page.keyboard.press("Space")
    assert "a=0" in page.url
    assert page.locator(".pbtn.cur").inner_text() == "2"
    page.locator('[data-group="layout"]').click()
    assert "g=layout" in page.url and "page=" not in page.url
    assert page.evaluate("""() => [...document.querySelectorAll('#grid canvas')].every(cv =>
      cv.dataset.g === 'layout' && groupOf('layout').items.find(it => it.key === cv.dataset.k)
        .tags.some(t => t === 'glitch' || t === 'emotional'))""")
    for key in ("glitch", "emotional"):
        moods.locator(f'[data-t="{key}"]').click()
    assert "t=" not in page.url and "364" in page.locator("#count").inner_text()
    for group in ("cam", "fx", "trans"):
        side.locator(f'[data-section="{group}"]').click()
        assert primary.count() == 0 and f"g={group}" in page.url
        assert moods.locator("button").count() == 6
        assert switch.bounding_box()["y"] == moods.locator("button").first.bounding_box()["y"]
        page.wait_for_selector(f'canvas[data-g="{group}"][data-ready="1"]')
        assert page.evaluate("""() => {
          const cv = document.querySelector('#grid canvas');
          const ctx = cv.getContext('2d');
          const rgba = ctx.getImageData(0,0,cv.width,cv.height).data;
          let dark = 0, gold = 0;
          for (let i = 0; i < rgba.length; i += 4) {
            if (rgba[i] < 55 && rgba[i+1] < 55 && rgba[i+2] < 55) dark++;
            if (rgba[i] - rgba[i+2] > 15 && rgba[i+1] > rgba[i+2]) gold++;
          }
          return dark > cv.width * cv.height * 0.60 && gold > 500;
        }"""), group
    page.locator('[data-t="glitch"]').click()
    assert "g=trans" in page.url and "t=glitch" in page.url
    page.select_option("#lang", "en")
    assert side.locator("button span:first-child").all_text_contents() == ["Transition", "Camera", "Effects", "Text"]
    assert moods.locator("[aria-pressed=true]").inner_text() == "Glitch"
    side.locator('[data-section="text"]').click()
    assert "g=layout" in page.url and "t=glitch" in page.url
    side.locator('[data-section="trans"]').click()
    page.reload()
    assert "Transition" in side.locator(".on").inner_text()
    assert primary.count() == 0
    assert page.get_by_role("button", name="Toggle animation", pressed=False).count() == 1
    switch.click()
    assert switch.get_attribute("aria-pressed") == "true"
    assert "a=0" not in page.url
    switch.click()
    page.set_viewport_size({"width": 390, "height": 760})
    for section in ("trans", "text"):
        side.locator(f'[data-section="{section}"]').click()
        for lang, label in (("en", "Toggle animation"), ("ja", "アニメーション切り替え"), ("zh", "动画开关按钮")):
            page.select_option("#lang", lang)
            assert page.title() == f"video-cut · {LIBRARY_NAMES[lang]}"
            switch.hover()
            assert tip.inner_text() == label
            rect = tip.bounding_box()
            assert 0 <= rect["x"] <= 390 - rect["width"], rect
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            if section == "text":
                assert primary.count() == 7
                assert switch.bounding_box()["y"] == primary.first.bounding_box()["y"]
                check_tag_sizes(page)
    page.set_viewport_size({"width": 1280, "height": 760})


def check_tile(browser, touch):
    page = browser.new_page(offline=True, has_touch=touch, viewport={"width":390 if touch else 1120,"height":760})
    page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
      value: {writeText: async text => {
        sessionStorage.setItem('copied', text);
        sessionStorage.setItem('count', String(Number(sessionStorage.getItem('count')) + 1));
      }}
    })""")
    url = (ROOT / "web-ui/index.html").as_uri() + "?g=cam&lang=zh&key=push"
    page.goto(url)
    tile = page.locator(".tile")
    assert tile.count() == 1 and not page.locator(".detail-link").count()
    assert "查看详情" not in tile.inner_text()
    link = tile.locator("a.card")
    button = tile.locator("button.copy-prompt")
    if not touch:
        tile.hover()
    page.wait_for_function("getComputedStyle(document.querySelector('.copy-layer')).opacity === '1'")
    expected = link.get_attribute("href")
    button.tap() if touch else button.click()
    assert page.url == url
    assert page.evaluate("sessionStorage.getItem('copied')").endswith(expected)
    for selector in [".media", ".nm", ".b.tag"]:
        spot = link.locator(selector).first
        position = {"x":5, "y":42} if selector == ".media" else None
        if touch:
            spot.tap(position=position)
        else:
            spot.click(position=position)
        page.wait_for_url(expected)
        assert page.locator("#id").inner_text() == "cam/push"
        assert page.evaluate("sessionStorage.getItem('count')") == "1"
        page.goto(url)
    if not touch:
        link.focus()
        page.keyboard.press("Tab")
        assert button.evaluate("b => b === document.activeElement")
        page.keyboard.press("Enter")
        assert page.evaluate("sessionStorage.getItem('count')") == "2"
        link.focus()
        page.keyboard.press("Enter")
        page.wait_for_url(expected)
    page.close()


def check_detail(page):
    source = (ROOT / "web-ui/detail.html").as_uri()
    for group, key in [("cam","push"), ("fx","chroma"), ("trans","irisOpen"), ("enter","cut"), ("exit","cut"),
                       ("cam","kenBurns"), ("fx","tiltShift"), ("trans","crossDissolve"),
                       ("trans","dipToBlack"), ("trans","dipToWhite")]:
        page.goto(f"{source}?g={group}&key={key}&lang=zh")
        assert page.locator("article").is_visible()
        assert page.locator("main #library").is_visible()
        assert page.locator("nav #library").count() == 0
        assert page.locator("#id").inner_text() == f"{group}/{key}"
        page.wait_for_function("Number(document.querySelector('#seek').value)>50")
        page.locator("#play").click()
        assert page.locator("#play").get_attribute("aria-label") == "播放"
        page.locator("#seek").fill("300")
        first = page.evaluate("canvas.toDataURL()")
        page.locator("#seek").fill("1400" if group != "trans" else "2175")
        if group == "fx":
            page.locator("#seek").fill("490")
        if group in ["cam","fx","trans"]:
            assert first != page.evaluate("canvas.toDataURL()"), group
        page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
            value: {writeText: async text => {window.copied = text;}}
        })""")
        for code in ["en","ja","zh"]:
            page.select_option("#lang", code)
            assert page.url.endswith(f"&lang={code}")
            page.locator("#link").click()
            assert page.evaluate("window.copied") == page.url
            notice = page.locator(".actions #toast.show.success")
            assert notice.is_visible() and notice.inner_text() == page.evaluate("ui.linkCopied")
            page.locator("#copy").click()
            prompt = page.evaluate("window.copied")
            assert prompt.endswith(page.url) and f"--technique {group}/{key}" in prompt
            assert notice.is_visible() and notice.inner_text() == page.evaluate("ui.promptCopied")
            assert page.locator("#library").inner_text() == f"← {LIBRARY_NAMES[code]}"
            assert f"lang={code}" in page.locator("#library").get_attribute("href")
            path, line = page.locator("#source code").inner_text().split(":")
            assert key in (ROOT / path).read_text("utf8").splitlines()[int(line)-1]
            assert page.locator("#source").get_attribute("href").endswith(path+":"+line)
        if group == "cam":
            page.wait_for_selector("#toast.show", state="detached", timeout=3500)
            page.evaluate("""() => {
              navigator.clipboard.writeText = async () => {throw Error('disabled')};
              document.execCommand = () => false;
            }""")
            page.locator("#copy").click()
            assert page.locator("#toast.show:not(.success)").inner_text() == "复制失败"
        page.set_viewport_size({"width":375,"height":750})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":1280,"height":760})
        page.locator("#play").click()
        page.wait_for_function("playing")
    page.goto(source + "?g=cam&key=bogus&lang=zh")
    assert page.locator("#error").is_visible() and not page.locator("article").is_visible()
    page.locator("#library").click()
    page.wait_for_selector("#grid .card", timeout=4000)
    assert page.locator("#grid .card").count() == 60


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(locale="zh-CN")
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.context.set_offline(True)
        check_tile(browser, False)
        check_tile(browser, True)
        check_filters(page)
        check_detail(page)
        page.goto((ROOT / "viewer.html").as_uri() + "?g=layout&s=hrCurse&q=xdRipple&a=0&t=calm")
        page.wait_for_selector('#grid canvas[data-k="xdRipple"][data-ready="1"]')
        assert page.locator("#grid .card").count() == 1
        assert page.locator("#styleSel").count() == 0
        assert page.locator(".logo").get_attribute("aria-label") == "video-cut"
        assert page.locator(".logo b").inner_text() == "video."
        assert page.locator(".logo .suffix").inner_text() == "CUT"
        assert "s=hrCurse" not in page.url
        assert page.evaluate("() => !J.STYLES && !J.STYLE_ORDER && !('style' in J.defaultProject())")
        assert page.locator(".nm").inner_text() == "水滴涟漪"
        # Capture exactly what clicking a card writes, without changing the system clipboard.
        page.evaluate("""() => Object.defineProperty(navigator, "clipboard", {
            value: {writeText: async text => { window.copied = text; }}
        })""")
        for lang, title in [("en", "Ripple Drops"), ("ja", "波紋の字"), ("zh", "水滴涟漪")]:
            page.select_option("#lang", lang)
            assert f"lang={lang}" in page.url and "t=calm" in page.url and "a=0" in page.url
            assert page.locator("#q").input_value() == "xdRipple"
            assert page.locator(".nm").inner_text() == title
            page.locator(".tile").hover()
            page.locator(".copy-prompt").click()
            assert page.locator("#toast.show.success").is_visible()
            prompt = page.evaluate("window.copied")
            assert title in prompt and "--technique layout/xdRipple" in prompt
            preview = browser.new_page(offline=True)
            preview.goto(prompt.split()[-1])
            assert page.locator(".card").get_attribute("href") == preview.url
            assert preview.locator("h1").all_text_contents() == [title]
            assert preview.locator("canvas").count() == 1 and not preview.locator("#grid,aside").count()
            assert preview.locator("#source code").inner_text() in prompt
            assert preview.locator("#id").inner_text() == "layout/xdRipple"
            assert preview.locator("#lang").input_value() == lang
            preview.close()
            assert page.evaluate(r"""() => DATA.groups.every(g => g.items.every(it => {
              const lines = promptText(g, it).split('\n');
              const last = lines.pop();
              const link = new URL(last.split(' ').at(-1));
              const params = link.searchParams;
              const text = lines.join('\n');
              return last === ui.preview + ' ' + link.href
                && link.origin === location.origin && link.pathname === new URL('detail.html',location.href).pathname && !link.hash
                && [...params].length === 3 && params.get('g') === g.id
                && params.get('key') === it.key && params.get('lang') === lang
                && text.includes('$video-cut-skill') && text.includes(nameOf(g, it))
                && lines.at(-1) === ui.source + ' ' + SOURCE_REFS[g.id][it.key]
                && lines.at(-2) === '--technique ' + g.id + '/' + it.key
                && (textGroups.includes(g.id) || !lines.slice(0,2).join(' ').includes('video-cut', text.indexOf('-skill') + 6))
                && (textGroups.includes(g.id) || text.includes(g.id === 'trans' ? ui.transInput : ui.shotInput))
                && (!NOTES[g.id]?.[it.key] || text.includes(description(g,it)))
                && !text.includes('JIZURA') && !text.includes(it.src) && (!it.ae || !text.includes(it.ae))
                && !text.includes('undefined') && !text.includes('{');
            }))"""), lang
        # A short key may also occur in many other cards' names or descriptions.
        preview = browser.new_page(offline=True)
        preview.goto(page.evaluate("""() => {
            const g = groupOf('fx');
            const it = g.items.find(a => g.items.some(b => a !== b && b.key.includes(a.key)));
            return new URL('?g=fx&key=' + it.key, location.href).href;
        }"""))
        key = preview.locator("#q").input_value()
        assert key and preview.locator("#grid .card").count() == 1
        assert preview.locator("#grid canvas").get_attribute("data-k") == key
        preview.select_option("#lang", "ja")
        preview.reload()
        assert preview.locator("#grid .card").count() == 1
        preview.locator('[data-section="cam"]').click()
        assert preview.locator("#q").input_value() == "" and "key=" not in preview.url
        preview.locator('[data-section="fx"]').click()
        preview.locator("#q").fill(key)
        assert preview.locator("#grid .card").count() > 1 and "q=" in preview.url
        preview.close()
        page.locator("#q").fill("barcode")
        page.locator('[data-group="decor"]').click()
        page.locator('[data-t="calm"]').click()
        page.locator('.tile:has(canvas[data-k="barcode"]) .copy-prompt').click()
        prompt = page.evaluate("window.copied")
        selected = re.search(r"--technique ([A-Za-z0-9_/-]+)", prompt).group(1)
        assert selected == "decor/barcode"
        with TemporaryDirectory() as target:
            subprocess.run([sys.executable, str(ROOT / "run.py"), "cut", "--technique", selected,
                            "--size", "180", "-o", target], check=True, capture_output=True)
            report = json.loads((Path(target) / "timeline.json").read_bytes())
            assert report["cuts"][0]["decor"] == ["barcode"]
            assert report["cuts"][0]["text"] == "video-cut"
            assert (Path(target) / "edit.mp4").stat().st_size > 0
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
        page.add_script_tag(path=str(ROOT / "scripts/selected.js"))
        results = page.evaluate("""() => {
          const cv = document.createElement('canvas');
          cv.width = 224; cv.height = 126;
          const ctx = cv.getContext('2d');
          const failures = [];
          const fonts = new Set(Object.keys(J.FONTS).map(k => J.fontCSS(k, 100)));
          fonts.add(J.varFontCSS('mincho_bold', 100, 0.2));
          if (fonts.size !== 1 || ![...fonts][0].startsWith('700 100.00px "Arial"'))
            throw Error('Inconsistent typefaces');
          const originalDraw = VideoCut.drawFootage;
          const frames = new Map();
          let sources = [];
          VideoCut.drawFootage = (env, image) => {
            const index = env.cut.index;
            if (!frames.has(index)) {
              const {W, H} = env;
              const data = image.getContext('2d').getImageData(0, 0, W, H).data;
              const pixel = (x,y) => (Math.round(y*H)*W+Math.round(x*W))*4;
              const sky = pixel(0.04, 0.1);
              if (data[sky] > 50 || data[sky+1] > 50) throw Error('Missing dark sky');
              const sun = index ? pixel(.66,.35) : pixel(.34,.36);
              if (data[sun] < 230 || (data[sun+1] > 160) !== !index)
                throw Error('Wrong comparison shot');
              let dots = 0;
              for (let i = 0; i < W * Math.floor(H*.12)*4; i+=4)
                if (data[i] - data[i+2] > 15) dots++;
              if (dots < 100) throw Error('Missing grid');
              frames.set(index, image);
            }
            sources[index] = frames.get(index) === image ? index : -1;
            originalDraw(env, image);
          };
          let count = 0;
          for (const g of DATA.groups) {
            for (const item of g.items) {
              try {
                const selected = selectedPlan(projectFor(), g.id + '/' + item.key);
                const active = selected.cuts.at(-1);
                const key = g.id === 'decor' ? active.decor[0]?.id :
                  g.id === 'fx' ? selected.events[0]?.type : active[g.id];
                if (key !== item.key) throw Error('Different export technique');
                const plan = planFor(g.id, item.key);
                const footage = ['cam', 'fx', 'trans'].includes(g.id);
                if (!plan.cuts.length || !!plan.footage !== footage) throw Error('Wrong preview type');
                for (const cut of plan.cuts) {
                  if (footage) {
                    if (cut.text || cut.lineText || cut.words.length || cut.bg !== 'none')
                      throw Error('Text on footage');
                    continue;
                  }
                  if (plan.lang !== 'en' || plan.graphics.schemes[0].bg !== '#18181A')
                    throw Error('Wrong sample theme');
                  if (cut.text !== 'video-cut' || cut.lineText !== cut.text)
                    throw Error('Wrong sample text');
                  if (cut.layout === 'center' && cut.params.sx !== 1)
                    throw Error('Random title stretch');
                  if (g.id === 'bg' ? cut.bgP.motif !== item.key : cut.bg !== 'dotGrid')
                    throw Error('Wrong backdrop');
                }
                let glyphs = 0;
                if (footage) ctx.fillText = ctx.strokeText = () => { glyphs++; };
                sources = [];
                drawThumb(ctx, plan, g.id, 800);
                if (footage) {
                  delete ctx.fillText; delete ctx.strokeText;
                  if (glyphs) throw Error('Rendered text on footage');
                  if (sources.join(',') !== (g.id === 'trans' ? '0,1' : '0'))
                    throw Error('Wrong source order: ' + sources);
                }
                count++;
              } catch (e) { failures.push([g.id, item.key, e.message]); }
            }
          }
          VideoCut.drawFootage = originalDraw;
          return {count, failures};
        }""")
        print(results["count"], results["failures"][:10])
        assert not results["failures"] and results["count"] == 1720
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
