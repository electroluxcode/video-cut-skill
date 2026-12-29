// Probe native plan factories with deterministic seeds and with both RNG endpoints.
// No eval or source parsing. This runs offline only when rebuilding the manifest.
() => {
  const project = projectFor(), graphics = J.renderSettings(project);
  const table = {}, amplitudes = [], staggered = [];
  let glyphDelay, usesSpread;
  Object.defineProperty(J, 'glyphSpread', {
    configurable: true,
    get() { usesSpread = true; return glyphDelay; },
    set(value) { glyphDelay = value; }
  });
  // Some decorators normalize a private copy before reading their options.
  // Trace the copy instead of counting the spread itself as a read.
  const assign = Object.assign;
  let watched, copying = false, observeCopy;
  Object.assign = (target, ...sources) => {
    if (!watched || !sources.includes(watched)) return assign(target, ...sources);
    copying = true;
    const copy = assign(target, ...sources);
    copying = false;
    return observeCopy(copy);
  };
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 144;
  const ctx = canvas.getContext('2d', {willReadFrequently:true});
  const scalar = v => ['boolean','number','string'].includes(typeof v);
  for (const {id:g,items} of DATA.groups) for (const {key:k} of items) {
    const id = g + '/' + k;
    const p = planFor(g,k), c = p.cuts.at(-1);
    const obj = {cam:c.camP, trans:c.transP, decor:c.decor[0], layout:c.params,
      bg:c.bgP?.params, treat:c.treatP, fx:p.events[0]}[g];
    const seen = new Set();
    watched = null;
    const observe = (owner, field) => {
      const original = owner[field];
      observeCopy = obj => new Proxy(obj, {get(target, prop) {
        if (!copying && Object.hasOwn(original, prop)) seen.add(prop);
        return target[prop];
      }});
      watched = owner[field] = observeCopy(original);
    };
    if (g === 'decor') observe(c.decor,0);
    if (g === 'fx') observe(p.events,0);
    if (g === 'enter' || g === 'exit') {
      usesSpread = false;
      for (const t of [160,340,720,1140]) drawThumb(ctx,p,g,t);
      if (usesSpread) staggered.push(id);
    } else if (g === 'layout') {
      // A layout can delay separate text blocks using cut.stagger without the glyph helper.
      p.timed = true;
      for (const t of [120,300,520,850]) {
        c.stagger = 0;
        drawThumb(ctx,p,g,t);
        const before = ctx.getImageData(0,0,256,144).data;
        c.stagger = 0.16;
        drawThumb(ctx,p,g,t);
        const after = ctx.getImageData(0,0,256,144).data;
        if (before.some((v,i) => Math.abs(v-after[i]) > 20)) { staggered.push(id); break; }
      }
    }
    if (watched) {
      for (const t of [180,480,840,1120,1410]) drawThumb(ctx, p, g, t);
      watched = null;
    }
    if (g === 'fx' && seen.has('amp')) amplitudes.push(id);
    if (!obj || g === 'fx') continue;
    const def = J.registry(g)[k];
    const fields = {};
    function collect(params) {
      for (const [name,v] of Object.entries(params || {})) {
        // Captions and font assignments come from the input and shared typeface.
        if (/font/i.test(name) || ['chunks','msgs','units','lines'].includes(name) && Array.isArray(v)) continue;
        if (g === 'decor' && (name === 'id' || !seen.has(name))) continue;
        if (g === 'trans' && ['irisOpen','inkBlob'].includes(k) && ['x','y'].includes(name)) continue;
        const visit = (path,value) => {
          if (Array.isArray(value)) return value.forEach((x,i)=>visit(path+'.'+i,x));
          if (!scalar(value)) return;
          (fields[path] ??= new Set()).add(value);
        };
        visit(name,v);
      }
    }
    collect(obj);
    if (g !== 'decor' && def.plan) {
      for (let i=0;i<128;i++) {
        const rng = J.rng(i+127);
        for (const method of ['range','int']) {
          const generate = rng[method];
          rng[method] = (lo,hi) => {
            const v = i % 8 === 0 ? lo : i % 8 === 1 ? hi : generate(lo,hi);
            return v;
          };
        }
        const sample = {n:9,text:i % 3 ? 'video-cut' : '日月山川花鳥風景画',dur:2.4,W:p.W,H:p.H};
        collect(g === 'layout' ? def.plan(rng,sample,graphics) : def.plan(rng,graphics));
      }
    }
    if (g === 'decor') {
      const delta = k === 'shapes' ? 3 : k === 'sparks' ? 4 : 0;
      collect({seed:1,n:1+delta,mode:'count',from:0,to:30,v:0,r:0});
      collect({seed:1e9,n:3+delta,mode:'index',from:20,to:999,v:5,r:1});
    }
    const row = {};
    for (const [name,f] of Object.entries(fields)) {
      const values = [...f];
      if (values.includes('gothic_bold')) continue; // hand, pen and nf are also font IDs
      if (name === 'zip') row[name] = {min:0, max:9999999, step:1};
      else if (typeof values[0] === 'boolean') row[name] = 'bool';
      else if (values.length < 2) continue;
      else if (values.every(v=>typeof v === 'number')) {
        values.sort((a,b)=>a-b);
        const int = values.every(Number.isInteger);
        const lo = values[0], hi = values.at(-1);
        if (values.length <= 12 && (hi-lo+1 !== values.length || values.length===2)
            && !['seed','r','n','from','to','v'].some(n=>g==='decor' && n===name)) {
          row[name] = values;
        } else {
          const step = int ? 1 : Math.min(0.1,Math.pow(10,Math.max(-6,Math.floor(Math.log10(hi-lo))-2)));
          row[name] = {min:+lo.toFixed(6),max:+hi.toFixed(6),step};
        }
      } else row[name] = values.sort();
    }
    if (Object.keys(row).length) table[id] = row;
  }
  Object.assign = assign;
  delete J.glyphSpread;
  return {table,amplitudes,staggered};
}
