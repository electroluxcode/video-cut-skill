// Build each selected cut with the same parameters as its browser card.
// Use the input text and timing, including silent gaps, instead of the sample's clock.
window.selectedPlan = (project, technique, spans, footage = false) => {
  const [group, key] = technique.split('/');
  const sample = text => J.previewPlan({...project, previewText: text}, group, key);
  const plan = sample('video-cut');
  if (!spans) return plan;
  if (!spans.length) throw Error('没有可应用手法的片段');
  if (group === 'trans' && spans.length === 1) {
    if (footage) throw Error('转场至少需要两个镜头');
    const a = spans[0], mid = (a.start + a.end) / 2;
    spans = [{...a, end: mid}, {...a, start: mid}];
  }
  plan.cuts = [];
  plan.events = [];
  plan.fps = project.fps;
  plan.fx.koma = 0;
  plan.fx.onTwos = false;
  for (const [index, span] of spans.entries()) {
    const {start, end, text} = span;
    const source = sample(text);
    const cut = source.cuts[index && group === 'trans' ? 1 : 0];
    const dur = end - start;
    Object.assign(cut, {start, end, dur, index, line: index,
      inDur: Math.min(cut.inDur, dur * 0.7), outDur: Math.min(cut.outDur, dur * 0.7)});
    if (cut.trans) cut.transDur = Math.min(cut.transDur, dur * 0.8);
    plan.cuts.push(cut);
    for (const event of source.events) {
      plan.events.push({...event, t: start + Math.min(event.t, dur / 4), dur: Math.min(event.dur, dur * 0.75)});
    }
  }
  plan.duration = spans.at(-1).end;
  return plan;
};

// For camera, effects and transitions, the edited frames replace the sample glyphs.
// The renderer composites the last frame of the preceding shot with the incoming shot.
window.footageRenderer = ({technique, shots, aspect, fps, width, height, seed, demo, options}) => {
  const [group, key] = technique.split('/');
  Math.random = J.rng(seed ?? 1);
  const plan = selectedPlan({aspect, fps, techniqueSeed:options?.seed}, technique, shots, true);
  const canvas = document.createElement('canvas');
  canvas.width = width; canvas.height = height;
  const ctx = canvas.getContext('2d');
  const renderer = new J.Renderer();
  VideoCut.prepareFootage(plan, group, key, demo);
  VideoCut.tune(plan, options, technique);
  let updateFrame;
  if (demo) {
    renderer.drawCut = VideoCut.drawGridShot;
  } else {
    const image = document.createElement('canvas');
    image.width = width; image.height = height;
    const pixels = image.getContext('2d');
    const previous = document.createElement('canvas');
    previous.width = width; previous.height = height;
    let current = -1;
    renderer.drawCut = env => VideoCut.drawFootage(env, env.cut.index === current ? image : previous);
    updateFrame = (t, rgba) => {
      const index = J.cutAt(plan, t).index;
      if (current !== index && index) previous.getContext('2d').drawImage(image, 0, 0);
      current = index;
      const bytes = Uint8Array.fromBase64 ? Uint8Array.fromBase64(rgba)
        : Uint8Array.from(atob(rgba), c => c.charCodeAt(0));
      pixels.putImageData(new ImageData(new Uint8ClampedArray(bytes.buffer), width, height), 0, 0);
    };
  }
  window.renderFrame = (i, rgba) => {
    const elapsed = i / fps;
    const t = demo && group === 'fx' && !plan.timed ? VideoCut.effectTime(plan.events[0], elapsed) : elapsed;
    updateFrame?.(t, rgba);
    renderer.frame(ctx, plan, t, {scale: width / plan.W, noGhost: true, noHud: true, noPost: group !== 'fx'});
    VideoCut.mixOriginal(ctx, plan);
    return canvas.toDataURL('image/png').split(',')[1];
  };
  return plan.cuts.map(c => ({
    start: c.start, end: c.end, ...(c.trans ? {transitionSeconds:c.transDur} : {}), [group]: group === 'trans' ? (c.trans ?? null) : key
  }));
};
