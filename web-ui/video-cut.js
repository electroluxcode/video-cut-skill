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
      J.BG.dotGrid.draw(env, grid);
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
  // Only the source of the image differs (preview sheet vs. decoded video frame).
  function prepareFootage(plan, group, key) {
    plan.footage = {group, key};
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
    }
    return plan;
  }

  function drawFootage(env, image, sx = 0, sy = 0, sw = image.width, sh = image.height) {
    if (env.pass !== 'main') return;
    const {ctx, W, H, plan} = env;
    ctx.drawImage(image, sx, sy, sw, sh, 0, 0, W, H);
    if (plan.footage.group === 'fx' && plan.footage.key === 'chroma') {
      const dt = env.lt - 0.04;
      if (dt >= 0 && dt < 0.24) {
        ctx.globalCompositeOperation = 'screen';
        ctx.globalAlpha = 0.5 * (1 - dt / 0.24);
        ctx.filter = 'sepia(1) saturate(5) hue-rotate(145deg)';
        ctx.drawImage(image, sx, sy, sw, sh, W * 0.015, 0, W, H);
      }
    }
  }

  window.VideoCut = {apply, palette, grid, prepareFootage, drawFootage};
})();
