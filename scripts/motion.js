// Runs inside an offline Chromium page. The same engine powers the technique browser.
({text, suffix, cues, aspect, width, height, fps, style, seed, overlay, duration}) => {
  const config = suffix === '.json' ? JSON.parse(text) : {lyrics: text};
  const base = J.defaultProject();
  const project = {...base, ...config, aspect, fps, seed: seed ?? config.seed ?? base.seed,
    style: style || config.style || 'noir',
    timing: {...base.timing, offset: 0, tail: 0, ...config.timing},
    fx: {...base.fx, flash: false, hud: 'off', ...config.fx}};
  if (!J.STYLE_ORDER.includes(project.style)) throw Error('未知风格 ' + project.style);
  if (!cues && (!config.lyrics || !J.parseLyrics(config.lyrics).lines.length))
    throw Error('需要非空文本或包含 lyrics 的工程');
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  Math.random = J.rng(project.seed);
  const renderer = new J.Renderer();
  // Keep the original dark caution palette and dot spacing through cuts and subtitle gaps.
  const palette = J.STYLES.caution.schemes[2];
  const grid = {seed: 784117227, sp: 0.0462267, k: 0.2662854, plus: true};
  const cuts = [];
  function record(plan, offset, end) {
    if (!overlay) {
      plan.style.schemes = [palette];
      plan.keyBg = null;
      plan.fx.texture = 0;
      for (const cut of plan.cuts) {
        cut.scheme = 0;
        cut.bg = 'dotGrid';
        cut.bgP = grid;
        if (cut.layout === 'center') cut.params.accent = false;
      }
    }
    for (const cut of plan.cuts) {
      if (cut.start + offset >= end) continue;
      const {text, layout, enter, hold, exit, trans, cam, bg, treat} = cut;
      cuts.push({start: offset + cut.start, end: Math.min(end, offset + cut.end),
        text, layout, enter, hold, exit, trans, cam, bg, treat});
    }
  }
  let segments;
  if (cues) {
    // Independent cue plans preserve real gaps, including sub-second ones.
    if (duration) cues = cues.filter(c => c.start < duration)
      .map(c => ({...c, end: Math.min(c.end, duration)}));
    if (!cues.length) throw Error('字幕均在成片时长之外');
    segments = cues.map(({start, end, text}, i) => {
      const overrides = {0: {single: true, ...(overlay ? {
        layout: 'lowerThird', enter: 'riseMask', hold: 'still', exit: 'cut',
        decor: [], treat: 'hardShadow', cam: 'push'
      } : {})}};
      // Full-width stand-ins stop the planner from interpreting subtitle punctuation.
      const lyrics = text.replace(/^#/, '＃').replace(/^\[/, '［').replaceAll('/', '／')
        .replaceAll('|', '｜').replaceAll('*', '＊').replace(/!$/, '！');
      const plan = J.plan({...project, seed: project.seed + i, overrides, lyrics,
        timing: {...project.timing, lastDur: end - start}}, null);
      for (const cut of plan.cuts) {
        cut.text = cut.lineText = text;
        if (overlay) {
          cut.scheme = 0;
          cut.line = i;
          cut.note = J.fmtTime(start);
          cut.bg = 'none';
          Object.assign(cut.params, {side: 'left', bar: 'line', label: 'copy', lift: 0,
            font: plan.style.fonts.display[0]});
        }
      }
      record(plan, start, end);
      return {start, end, plan};
    });
    duration ||= segments.at(-1).end;
  } else {
    const plan = J.plan(project, null);
    duration ||= plan.duration;
    record(plan, 0, duration);
    segments = [{start: 0, end: plan.duration, plan}];
  }
  if (!cuts.length || !(duration > 0)) throw Error('没有可渲染的文字镜头');
  let cursor = 0;
  window.renderFrame = frame => {
    const time = frame / fps;
    ctx.clearRect(0, 0, width, height);
    while (cursor < segments.length && time >= segments[cursor].end) cursor++;
    const segment = segments[cursor];
    if (segment && time >= segment.start) {
      const plan = segment.plan;
      renderer.frame(ctx, plan, time - segment.start, {
        scale: width / plan.W, transparent: overlay, noHud: overlay, noPost: true, noGhost: true
      });
    } else if (!overlay) {
      // Retain the same backdrop between timed captions.
      const {W, H} = segments[0].plan;
      ctx.save();
      ctx.scale(width / W, height / H);
      ctx.fillStyle = palette.bg;
      ctx.fillRect(0, 0, W, H);
      J.BG.dotGrid.draw({ctx, W, H, sc: palette, t: time + 0.5}, grid);
      ctx.restore();
    }
    return canvas.toDataURL('image/png').split(',')[1];
  };
  return {duration, style: project.style, seed: project.seed, cuts};
}
