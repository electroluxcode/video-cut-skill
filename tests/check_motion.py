"""Render actual playback cycles at card size and measure visible differences offline."""
from playwright.sync_api import sync_playwright
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type in ("warning", "error") else None)
        page.goto((ROOT / "web-ui/index.html").as_uri() + "?g=cam&a=0")
        result = page.evaluate("""() => {
          anim = true;
          const cv = document.createElement('canvas');
          const w = cv.width = 256, h = cv.height = 144;
          const ctx = cv.getContext('2d', {willReadFrequently:true});
          const report = {};
          for (const g of ['cam','trans','fx']) {
            report[g] = {};
            for (const it of groupOf(g).items) {
              const plan = planFor(g, it.key);
              function frame(t) {
                drawThumb(ctx, plan, g, t);
                return ctx.getImageData(0,0,w,h).data;
              }
              function changed(a,b) {
                let n = 0;
                for (let i=0; i<a.length; i+=4) {
                  if (Math.max(Math.abs(a[i]-b[i]),Math.abs(a[i+1]-b[i+1]),Math.abs(a[i+2]-b[i+2])) > 24) n++;
                }
                return +(100*n/(w*h)).toFixed(2);
              }
              const base = frame(0);
              if (g === 'trans') {
                const end = frame(2240);
                const middle = [780,1060,1150,1220,1380,1610].map(t => frame(t));
                report[g][it.key] = [changed(base,end),
                  Math.max(...middle.map(m => Math.min(changed(m,base),changed(m,end))))];
              } else {
                const frames = Array.from({length:g==='cam'?31:18}, (_,i) => frame(73*(i+1)));
                const peak = Math.max(...frames.map(f=>changed(base,f)));
                // Count distinct camera steps. A sustained flash or slow fade is
                // visible for several frames even without sharp successive changes.
                const moving = frames.filter((f,i)=>changed(g==='cam' && i ? frames[i-1] : base, f) > 0.5).length;
                report[g][it.key] = [peak,moving];
              }
            }
          }
          return report;
        }""")
        browser.close()
        assert not errors, errors
        for g, (peak, motion) in {"cam": (8, 4), "trans": (25, 4), "fx": (0.5, 2)}.items():
            rows = result[g]
            bad = {k:v for k,v in rows.items() if v[0] < peak or v[1] < (2 if k == "knJumpCut" else motion)}
            print(g, len(rows), "min change (%)", min(x[0] for x in rows.values()), "weak", bad)
            assert len(rows) == {"cam":71, "trans":56, "fx":138}[g]
            errors.extend(bad)
        assert not errors, errors


if __name__ == "__main__":
    check()
