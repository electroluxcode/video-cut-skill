// Shared by the local browser and the headless exporter, before either measures text.
(() => {
  if (!window.J) return;
  const face = {family: '"Arial"', weight: 700, fb: '"Microsoft YaHei","Noto Sans",sans-serif',
    kind: 'gothic', label: 'Arial Bold', name: 'Arial'};
  J.faceOf = () => face;
  J.varFontCSS = J.fontCSS;

  const palette = J.PALETTE;
  const grid = {seed: 784117227, sp: 0.0462267, k: 0.2662854, plus: true};

  // Keep each background technique visible as a motif over the same dark grid.
  const previewGrid = {
    draw(env, {motif, params}) {
      J.BG.dotGrid.draw(env, motif === 'dotGrid' && env.plan.customGrid ? params : grid);
      if (motif === 'none' || motif === 'dotGrid') return;
      env.ctx.save();
      try {
        env.ctx.globalAlpha *= 0.45;
        J.BG[motif].draw(env, params);
      } finally {
        env.ctx.restore();
      }
    }
  };

  function apply(plan, {overlay = false, group} = {}) {
    if (group) plan.lang = 'en';
    if (!overlay) {
      plan.graphics.schemes = [{...palette}];
      plan.keyBg = null;
      plan.fx.texture = 0;
    }
    for (const cut of plan.cuts) {
      if (cut.layout === 'center') {
        Object.assign(cut.params, {sx: 1, accent: false});
        if (cut.text === 'video-cut') {
          // Match tyFullTrack's 6% margins and 80% slot height at the same aspect ratio.
          const maxSize = Math.min(plan.H * 0.2, plan.W * 0.88 / cut.text.length * 0.8);
          Object.assign(cut.params, {maxSize, ox: 0, oy: 0, under: false,
            track: group === 'trans' && cut.index === 1 ? 0.56 : 0.18});
        }
      }
      if (overlay && group !== 'bg') continue;
      cut.scheme = 0;
      if (group === 'bg') {
        J.BG.videoCutGrid = previewGrid;
        cut.bgP = {motif: cut.bg, params: cut.bgP};
        cut.bg = 'videoCutGrid';
      } else {
        cut.bg = 'dotGrid';
        cut.bgP = grid;
      }
    }
    return plan;
  }

  // The browser and exporter use the same camera, transition and post-effect passes.
  // Amplify the original path, not the time axis or the direction of movement.
  // Gains reflect each move's native travel at card size. A flip already spans 100%.
  const gain = {
    kenBurns: 1.6, push: 12, orbitDrift: 5, barrelRoll: 1, focusIn: 4, rackFocus: 5,
    earthquake: 6, floatNoise: 5, hrNervous: 6, knCardFlip: 1, knRushIn: 1.25,
    handheld: 8, beatPunch: 5, whipIn: 1.6, roll: 5, xqFocusHunt: 4,
    xqBeatBreath: 5, xqWalkCam: 6, xqTripodNudge: 11, xqLongLens: 6,
    xqHeartbeat: 5, xqLoudZoom: 6, hzHeldBreath: 10, hzColdShiver: 10,
    kzWordNod: 5, tzMeasureZoom: 5, wzOjigi: 4
  };
  function demoGain(key) { return gain[key] ?? 2.8; }
  function scaledCamera(key, k) {
    return {get(env, params) {
      const pose = {...J.CAMERA[key].get(env, params)};
      for (const prop of ['x', 'y', 'rot', 'skx']) {
        if (pose[prop]) pose[prop] *= k;
      }
      for (const prop of ['s', 'sx', 'sy']) {
        if (pose[prop] != null) pose[prop] = Math.max(0.03, 1 + (pose[prop] - 1) * k);
      }
      if (pose.blur) pose.blur *= Math.min(3, k);
      return pose;
    }};
  }

  function prepareFootage(plan, group, key, demo = false) {
    plan.footage = {group, key};
    if (group === 'fx') {
      if (demo) {
        for (const event of plan.events) event.demo = true;
      } else if (J.FXE[key].wholeShot) {
        plan.events = plan.cuts.map(cut => ({type: key, t: cut.start, dur: cut.dur}));
      }
    }
    plan.fx.koma = 0;
    plan.fx.onTwos = false;
    plan.fx.texture = 0;
    J.CAMERA.fixedFrame ??= {get: () => ({})};
    for (const cut of plan.cuts) {
      cut.text = cut.lineText = '';
      cut.words = [];
      cut.bg = 'none';
      cut.decor = [];
      if (group !== 'cam') cut.cam = 'fixedFrame';
      if (demo && group === 'cam') cut.cameraOverride = scaledCamera(key, demoGain(key));
      if (demo && cut.trans) cut.transDur = Math.min(0.95, cut.dur * 0.8);
    }
    return plan;
  }

  // The same two stationary subjects are used for all comparisons. Their silhouettes
  // make scale, direction, blur and colour changes legible at thumbnail size.
  function drawSubject(ctx, W, H, second) {
    ctx.save();
    const unit = Math.min(W / 800, H / 450);
    ctx.translate(W / 2, H / 2);
    ctx.scale(unit, unit);
    ctx.translate(-400, -225);
    function shape(fill, ...points) {
      ctx.beginPath();
      for (let i = 0; i < points.length; i += 2) ctx.lineTo(points[i], points[i+1]);
      ctx.closePath();
      ctx.fillStyle = fill;
      ctx.fill();
    }
    function disc(x, y, r, fill) {
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();
    }
    function bar(x, y, w, h, fill) {
      ctx.fillStyle = fill;
      ctx.fillRect(x, y, w, h);
    }
    const gold = '#f4d21f', white = '#ffefb2', red = '#fa4835', ink = '#12131b';
    if (!second) {
      // Alpine ridges at dusk.
      disc(273, 180, 97, gold);
      for (const [x,y,w] of [[115,153,90],[144,161,47],[310,199,120],[358,190,42]]) bar(x,y,w,4,ink);
      shape('#454555', 42,336, 185,206, 216,233, 256,203, 420,340);
      shape('#b5ae92', 126,260,185,206,216,233,182,221,174,240,170,228);
      shape('#333645', 140,335, 330,227, 370,241, 487,119, 508,148, 531,157, 622,263, 655,239, 764,341);
      shape('#666678', 487,119, 433,250, 459,242, 392,326, 302,326, 369,242);
      shape(white, 370,241, 487,119, 508,148, 531,157, 568,201, 516,170, 520,188, 494,156, 475,191, 478,163, 436,217, 443,190);
      shape('#a09672', 488,204, 493,174, 540,244, 502,213, 532,272);
      shape(ink, 45,328, 162,265, 244,308, 320,276, 411,314, 622,238, 750,333, 467,361, 254,359);
      for (const [x,y,h] of [[124,329,99],[166,334,66],[604,329,68],[652,336,120],[697,335,77]]) {
        for (let i=0; i<3; i++) {
          const top=y-h+i*h*.23, r=h*(.14+i*.035);
          shape(ink,x,top,x-r,top+h*.46,x+r,top+h*.46);
        }
        bar(x-2,y-h,4,h,ink);
      }
      for (const [x,y,w] of [[100,344,540],[194,354,229],[297,371,240],[365,383,78]]) bar(x,y,w,3,'#797e91');
      for (const [x,y,w] of [[203,344,125],[250,355,99],[212,365,77],[279,377,44],[257,388,33]]) bar(x,y,w,4,gold);
      for (const [x,y] of [[388,105],[417,87],[440,99]]) shape(white,x-12,y-6,x,y,x+12,y-5,x,y+5);
    } else {
      // A striped red sun, sea and lighthouse occupy the opposite side of the frame.
      disc(526, 217, 142, red);
      for (let i=0; i<8; i++) bar(358,208+i*15,330,2+i*1.3,ink);
      bar(351,311,350,51,palette.bg);
      shape('#ffdc5440', 218,158, 640,91, 680,184);
      shape(white, 192,317, 207,171, 237,171, 257,317);
      shape('#ae3329', 227,171, 237,171, 257,317, 233,317);
      for (const y of [193,248]) shape(red,205-(y-193)*.1,y,239+(y-193)*.14,y,243+(y-193)*.14,y+25,202-(y-193)*.1,y+25);
      bar(198,139,48,34,ink);
      bar(205,144,34,22,gold);
      bar(190,169,64,7,white);
      bar(220,102,4,26,white);
      shape(red,183,139,222,112,261,139);
      shape('#46414a',58,337, 151,299, 220,284, 288,308, 345,340);
      shape(ink,78,351, 162,306, 204,328, 277,314, 373,358);
      bar(312,310,415,4,white);
      for (let i=0; i<11; i++) {
        const w=236-i*19, x=526-w/2+Math.sin(2.4*i)*24;
        bar(x,322+i*8,w,5,i%3?red:'#ffa243');
      }
    }
    ctx.restore();
  }

  const gridShots = new Map();
  function drawGridShot(env) {
    const {W, H, cut} = env;
    const key = [W, H, cut.index].join('/');
    if (!gridShots.has(key)) {
      const frame = document.createElement('canvas');
      frame.width = W;
      frame.height = H;
      const ctx = frame.getContext('2d');
      ctx.fillStyle = palette.bg;
      ctx.fillRect(0, 0, W, H);
      J.BG.dotGrid.draw({ctx, W, H, sc: palette, t: 1.1}, grid);
      drawSubject(ctx, W, H, cut.index === 1);
      gridShots.set(key, frame);
    }
    VideoCut.drawFootage(env, gridShots.get(key));
  }

  function drawFootage(env, image) {
    if (env.pass !== 'main') return;
    const {ctx, W, H, plan} = env;
    if (plan.mix != null) plan.cleanFrame = image;
    ctx.drawImage(image, 0, 0, W, H);
    if (plan.footage.group === 'fx' && plan.footage.key === 'chroma') {
      const event = plan.events[env.cut.index];
      const dt = env.lt - (event.t - env.cut.start);
      const duration = plan.timed ? event.dur : 0.24;
      if (dt >= 0 && dt < duration) {
        ctx.globalCompositeOperation = 'screen';
        ctx.globalAlpha = Math.min(1, 0.5 * event.amp / 1.38) * (1 - dt / duration);
        ctx.filter = 'sepia(1) saturate(5) hue-rotate(145deg)';
        ctx.drawImage(image, W * 0.015, 0, W, H);
      }
    }
  }

  // Hold the clean source before the event, then slow short bursts for comparison.
  function effectTime(event, elapsed) {
    const phase = (elapsed % 1.55 - 0.22) / 0.94;
    return Math.max(0, event.t + event.dur * phase);
  }

  // Expose only the selected technique's own record, never the whole render plan.
  function recordFor(cut, group) {
    switch (group) {
      case 'cam': return cut.camP;
      case 'trans': return cut.transP;
      case 'layout': return cut.params;
      case 'decor': return cut.decor[0];
      case 'treat': return cut.treatP;
      case 'bg': return cut.bgP?.params;
    }
  }
  function slot(record, name) {
    const path = name.split('.');
    const key = path.pop();
    for (const part of path) {
      if (!record || !Object.hasOwn(record, part)) return null;
      record = record[part];
    }
    return record && Object.hasOwn(record, key) ? {record, key} : null;
  }
  function choiceToken(value, index) {
    return /^[a-zA-Z0-9_.-]+$/.test(String(value)) ? String(value) : 'opt' + index;
  }
  function applyParams(cut, technique, options) {
    const record = recordFor(cut, technique.split('/')[0]);
    if (!record) return;
    for (const [name, spec] of Object.entries(PARAMETERS.table[technique] || {})) {
      let value = options['param-' + name];
      if (value == null) continue;
      const target = slot(record, name);
      if (!target) continue; // A shorter caption may have fewer items than the sample.
      if (Array.isArray(spec)) value = spec.find((v, i) => choiceToken(v, i) === value);
      if (name === 'zip') value = String(value).padStart(7, '0');
      target.record[target.key] = value;
    }
  }

  function tuneEvent(plan, options) {
    const timed = options['fx-start'] != null || options['fx-duration'] != null;
    plan.timed = timed;
    plan.events.forEach((event, i) => {
      const cut = plan.cuts[i];
      if (options['fx-amp'] != null) event.amp = options['fx-amp'];
      if (!timed) return;
      const offset = Math.min(options['fx-start'] ?? event.t - cut.start, Math.max(0, cut.dur - 1 / plan.fps));
      event.t = cut.start + offset;
      event.dur = Math.min(options['fx-duration'] ?? event.dur, cut.end - event.t);
      if (event.type === 'shake') event.clockRate = 15 / event.dur;
      if (event.type === 'tiltShift') event.demo = false;
    });
  }

  // The automatic planner owns the decoration and glitch distributions. Borrow only
  // those layers when requested and leave the selected typography and timing intact.
  function extras(plan, cut, options) {
    if (options.decoration == null && options.glitch == null) return;
    const base = J.defaultProject();
    const sample = J.plan({...base, lyrics:'video-cut', seed:options.seed ?? cut.seed,
      aspect:plan.W < plan.H ? '9:16' : '16:9',
      timing:{...base.timing, offset:0, lastDur:cut.dur, tail:0},
      fx:{...base.fx, ...plan.fx, decor:options.decoration ?? 0, glitch:options.glitch ?? 0},
      overrides:{0:{single:true,layout:'center'}}}, null);
    if (options.decoration != null) cut.decor.push(...sample.cuts[0].decor);
    if (options.glitch > 0) {
      for (const e of sample.events) {
        if (!['slice','block','mosaic','invert'].includes(e.type) && !J.FXE[e.type]?.glitchy) continue;
        if (e.t >= 0 && e.t < cut.dur)
          plan.events.push({...e,t:cut.start + e.t,dur:Math.min(e.dur,cut.dur - e.t)});
      }
    }
  }

  // Apply only explicit overrides. The card's teaching gain never leaks into user footage.
  function tune(plan, options = {}, technique = '') {
    for (const name of ['motion','glitch','chroma']) {
      if (options[name] != null) plan.fx[name] = options[name];
    }
    if (technique?.startsWith('fx/')) tuneEvent(plan, options);
    if (technique && !plan.footage) {
      plan.ghost = options.chroma > 0;
      plan.post = options.glitch > 0;
      plan.timed = ['in-seconds','out-seconds','stagger'].some(k => options[k] != null);
    }
    plan.customGrid = technique === 'bg/dotGrid' && Object.keys(options).some(k => k.startsWith('param-') || k === 'seed');
    const color = options['text-color'];
    if (color) {
      for (const sc of plan.graphics.schemes) sc.ink = sc.fg = '#' + color;
    }
    if (options.mix != null) plan.mix = options.mix / 100;
    for (const cut of plan.cuts) {
      if (technique) applyParams(cut, technique, options);
      if (technique && !plan.footage) extras(plan, cut, options);
      if (options['in-seconds'] != null) cut.inDur = Math.min(cut.dur, options['in-seconds']);
      if (options['out-seconds'] != null) cut.outDur = Math.min(cut.dur, options['out-seconds']);
      if (options.stagger != null) {
        cut.stagger = options.stagger;
        const duration = technique.startsWith('exit/') ? cut.outDur : cut.inDur;
        cut.glyphSpread = Math.min(0.95, options.stagger * Math.max(0,[...cut.text].length - 1) /
          Math.max(0.01, duration));
      }
      if (options.tracking != null) cut.params.track = options.tracking;
      if (options['text-scale'] != null) cut.contentScale = options['text-scale'] / 100;
      if (options['motion-gain'] != null) cut.cameraOverride = scaledCamera(cut.cam, options['motion-gain']);
      if (!cut.trans) continue;
      if (options['transition-seconds'] != null)
        cut.transDur = Math.min(options['transition-seconds'], cut.dur * 0.8);
      for (const axis of ['x','y']) {
        const value = options['center-' + axis];
        if (value != null) cut.transP[axis] = value / 100;
      }
    }
  }

  function mixOriginal(ctx, plan) {
    if (!plan.cleanFrame || plan.mix >= 1) return;
    ctx.save();
    ctx.globalAlpha = 1 - plan.mix;
    ctx.drawImage(plan.cleanFrame, 0, 0, ctx.canvas.width, ctx.canvas.height);
    ctx.restore();
  }

  window.VideoCut = {recordFor, slot, choiceToken, tune, mixOriginal, demoGain, effectTime, apply, palette, grid, prepareFootage, drawFootage, drawGridShot};
})();
