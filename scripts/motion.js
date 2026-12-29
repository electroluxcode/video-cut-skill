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
  const cuts = [];
  function record(plan, offset, end) {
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
    segments = cues.map(({start, end, text}, i) => {
      const overrides = {0: {single: true, ...(overlay ? {
        layout: 'lowerThird', enter: 'riseMask', hold: 'still', exit: 'cut',
        decor: [], treat: 'hardShadow', cam: 'push'
      } : {})}};
      const plan = J.plan({...project, seed: project.seed + i, overrides, lyrics: text,
        timing: {...project.timing, lastDur: end - start}}, null);
      if (overlay) {
        for (const cut of plan.cuts) {
          cut.scheme = 0;
          cut.line = i;
          Object.assign(cut.params, {side: 'left', bar: 'line', label: 'no', lift: 0});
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
        scale: width / plan.W, transparent: overlay, noHud: overlay, noPost: overlay
      });
    } else if (!overlay) {
      ctx.fillStyle = segments[0].plan.style.schemes[0].bg;
      ctx.fillRect(0, 0, width, height);
    }
    return canvas.toDataURL('image/png').split(',')[1];
  };
  return {duration, style: project.style, seed: project.seed, cuts};
}
