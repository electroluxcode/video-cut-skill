"""Check all native control records against both the browser and export renderer."""
from pathlib import Path
import sys
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.techniques import parameters, read_options


def check():
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True, reduced_motion="reduce")
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda m: errors.append(m.text) if m.type in ("warning","error") else None)
        page.goto((ROOT / "web-ui/detail.html").as_uri() + "?g=cam&key=push")
        page.add_script_tag(path=str(ROOT / "scripts/selected.js"))
        rows = page.evaluate("""() => {
          const cv = document.createElement('canvas');
          cv.width = 240; cv.height = 135;
          const ctx = cv.getContext('2d', {willReadFrequently:true});
          const rows = [];
          for (const [gid,entries] of Object.entries(LABELS)) for (const key of Object.keys(entries)) {
            const group = {id:gid}, item = {key,name:J.registry(gid)[key].name};
            const g = group.id, k = item.key, id = g + '/' + k;
            let p = planFor(g,k);
            let specs = panelSpecs(g,k,p);
            const opts = {}, missing = [], invalid = [], mismatch = [];
            const schema = PARAMETERS.table[id] || {};
            // A bookshelf has 8–12 entries. Test a seed that instantiates all of them.
            if (id === 'layout/bookSpine') {
              for (let seed=0;seed<100;seed++) {
                planCache.clear();
                p = planFor(g,k,seed);
                if (p.cuts[0].params.books.length===12) {
                  specs = panelSpecs(g,k,p);
                  opts.seed = seed;
                  break;
                }
              }
            }
            for (const name of Object.keys(schema)) {
              const flag = 'param-' + name, spec = specs[flag];
              if (!spec) { missing.push(name); continue; }
              for (const locale of ['zh','en','ja']) {
                const label = parameterLabel(id,name,locale);
                if (!label || /^(参数|Parameter|パラメータ) /.test(label)) invalid.push([name,locale,label]);
              }
              const raw = spec.type === 'checkbox' ? !spec.value :
                spec.type === 'select' ? spec.choices.map(VideoCut.choiceToken).find(v=>v!==spec.value) :
                spec.value !== spec.max ? spec.max : spec.min;
              const value = controlValue(spec, raw);
              if (value == null || controlValue(spec, spec.value) == null)
                invalid.push([name,spec.value,raw]);
              if (value != null) opts[flag] = value;
            }
            if (g === 'fx') {
              opts['fx-start'] = 0.1; opts['fx-duration'] = 0.9;
              if (specs['fx-amp']) opts['fx-amp'] = 0.7;
            }
            const exportPlan = selectedPlan({...projectFor(),techniqueSeed:opts.seed},id);
            if (p.footage) VideoCut.prepareFootage(exportPlan,g,k,true);
            else VideoCut.apply(exportPlan,{group:g});
            for (const q of [p,exportPlan]) {
              VideoCut.tune(q,opts,id);
              const record = VideoCut.recordFor(q.cuts.at(-1),g);
              for (const [flag,token] of Object.entries(opts)) {
                if (!flag.startsWith('param-')) continue;
                const name = flag.slice(6), s = VideoCut.slot(record,name), enumSpec = schema[name];
                const actual = s.record[s.key];
                if (Array.isArray(enumSpec) ? VideoCut.choiceToken(actual,enumSpec.indexOf(actual)) !== token :
                    (name === 'zip' ? Number(actual) : actual) !== token) mismatch.push(name);
              }
              if (g==='fx') {
                const e = q.events[0];
                if (e.t !== 0.1 || e.dur !== 0.9 || (specs['fx-amp'] && e.amp !== 0.7)) mismatch.push('fx');
              }
            }
            const time = {trans:1150,fx:420,enter:240,exit:190}[g] || 680;
            drawThumb(ctx,p,g,time);
            const text = promptText(group,item,opts);
            rows.push({id,missing,invalid,mismatch,opts,command:text.split('\\n')[2],link:detailURL(group,item,opts)});
          }
          return rows;
        }""")
        browser.close()
    schema = parameters()["table"]
    assert len(rows) == 1720
    assert set(schema) <= {row["id"] for row in rows}
    failures = []
    total = 0
    for row in rows:
        if row["missing"] or row["invalid"] or row["mismatch"]:
            failures.append([row[k] for k in ("id","missing","invalid","mismatch")])
        args = SimpleNamespace(technique=row["id"], param=[])
        parts = row["command"].split()
        assert parts[:2] == ["--technique",row["id"]]
        for key,value in zip(parts[2::2],parts[3::2],strict=True):
            if key == "--param":
                args.param.append(value)
            else:
                setattr(args, key[2:].replace("-","_"),float(value))
        query = parse_qs(urlsplit(row["link"]).query)
        for key, value in row["opts"].items():
            assert query[key] == [str(value).lower() if isinstance(value,bool) else str(value)]
        assert read_options(args) == row["opts"], row["id"]
        total += len(args.param)
    print(len(rows), "techniques,", total, "native parameters,", len(failures), "inconsistencies")
    print(failures[:12],errors[:4])
    assert not failures and not errors
    assert total == sum(map(len,schema.values()))


if __name__ == "__main__":
    check()
