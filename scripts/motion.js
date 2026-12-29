// Runs inside an offline Chromium page. The same engine powers the technique browser.
({text, suffix, cues, aspect, width, height, fps, seed, overlay, duration, technique, options}) => {
  const config = suffix === '.json' ? JSON.parse(text) : {lyrics: text};
  const base = J.defaultProject();
  const group = technique?.split('/')[0];
  const project = {...base, ...config, aspect, fps, techniqueSeed: options?.seed, seed: seed ?? config.seed ?? base.seed,
    timing: {...base.timing, offset: 0, tail: 0, ...config.timing},
    fx: {...base.fx, flash: false, hud: 'off', ...config.fx}};
  if (!cues && (!config.lyrics || !J.parseLyrics(config.lyrics).lines.length))
    throw Error('需要非空文本或包含 lyrics 的工程');
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  Math.random = J.rng(project.seed);
  const renderer = new J.Renderer();
  const {palette, grid} = VideoCut;
  const cuts = [];
  function record(plan, offset, end) {
    VideoCut.apply(plan, {overlay, group});
    VideoCut.tune(plan, options, technique);
    if (technique && !plan.events.length && group === 'fx') throw Error('特效不可用');
    for (const cut of plan.cuts) {
      if (cut.start + offset >= end) continue;
      const {text, layout, enter, hold, exit, trans, cam, bg, treat} = cut;
      cuts.push({start: offset + cut.start, end: Math.min(end, offset + cut.end),
        text, layout, enter, hold, exit, trans, cam, bg: cut.bgP?.motif ?? bg, treat,
        ...(technique ? {decor: cut.decor.map(d => d.id), fx: plan.events.filter(e => e.t >= cut.start && e.t < cut.end).map(e => e.type)} : {})});
    }
  }
  let segments;
  if (cues) {
    // Independent cue plans preserve real gaps, including sub-second ones.
    if (duration) cues = cues.filter(c => c.start < duration)
      .map(c => ({...c, end: Math.min(c.end, duration)}));
    if (!cues.length) throw Error('字幕均在成片时长之外');
    segments = cues.map(({start, end, text}, i) => {
      if (technique) {
        const plan = selectedPlan(project, technique, [{text, start: 0, end: end - start}]);
        record(plan, start, end);
        return {start, end, plan};
      }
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
            font: plan.graphics.fonts.display[0]});
        }
      }
      record(plan, start, end);
      return {start, end, plan};
    });
    duration ||= segments.at(-1).end;
  } else {
    let plan;
    if (technique && !suffix) {
      plan = selectedPlan(project, technique);
      if (duration && duration < plan.duration) {
        plan = selectedPlan(project, technique, [{text: 'video-cut', start: 0, end: duration}]);
      }
    } else {
      if (technique) {
        project.overrides = {...project.overrides};
        J.parseLyrics(config.lyrics).lines.forEach((_, i) => {
          project.overrides[i] = {...project.overrides[i], single: true};
        });
      }
      plan = J.plan(project, null);
      if (technique) plan = selectedPlan(project, technique, plan.cuts);
    }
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
        scale: width / plan.W, transparent: overlay, noHud: overlay, backdrop: group === 'bg',
        noPost: group !== 'fx' && !plan.post, noGhost: group !== 'fx' && !plan.ghost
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
  return {duration, seed: project.seed, cuts};
}
