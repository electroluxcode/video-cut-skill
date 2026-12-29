// Shared by the library and the single-technique player.
const preference = 'video-cut.language';
function initialLanguage() {
  let saved;
  try { saved = localStorage.getItem(preference); } catch {}
  for (const code of [new URLSearchParams(location.search).get('lang'), saved, navigator.language]) {
    const short = code?.toLowerCase().split('-')[0];
    if (Object.hasOwn(LOCALES, short)) return short;
  }
  return 'zh';
}
let lang = initialLanguage();
let ui = LOCALES[lang];
function groupOf(id) { return DATA.groups.find(g => g.id === id); }

const textGroups = ['layout', 'enter', 'hold', 'exit', 'decor', 'treat', 'bg'];
function nameOf(g, it, code = lang) {
  if (code === 'ja') return it.name;
  return LABELS[g.id][it.key][code === 'zh' ? 0 : 1];
}

function description(g, it, locale = ui) {
  const code = locale === LOCALES.zh ? 'zh' : locale === LOCALES.ja ? 'ja' : 'en';
  const note = NOTES[g.id]?.[it.key]?.[{zh:0, en:1, ja:2}[code]];
  return (note || locale.methods[g.id].replace('{name}', nameOf(g, it, code))) + (code === 'en' ? '.' : '。');
}

function detailURL(g, it, settings = {}) {
  const url = new URL('detail.html', location.href);
  url.search = new URLSearchParams({g:g.id, key:it.key, lang, ...settings});
  return url.href;
}

function promptText(g, it, settings = {}) {
  const flags = Object.entries(settings).filter(([key]) => key !== 'rate')
    .map(([key, value]) => key.startsWith('param-') ? ' --param ' + key.slice(6) + '=' + value :
      ' --' + key + ' ' + value).join('');
  const intro = ui.prompt.replace('{group}', ui.groups[g.id]).replace('{name}', nameOf(g, it));
  const input = textGroups.includes(g.id) ? ui.textInput : g.id === 'trans' ? ui.transInput : ui.shotInput;
  return [
    intro + (NOTES[g.id]?.[it.key] ? (lang === 'en' ? ' ' : '') + description(g, it) : ''),
    input + (lang === 'en' ? ' ' : '') + ui.output,
    '--technique ' + g.id + '/' + it.key + flags,
    ui.source + ' ' + SOURCE_REFS[g.id][it.key],
    ui.preview + ' ' + detailURL(g, it, settings)
  ].join('\n');
}
function copyPrompt(g, it, settings) {
  return copyText(promptText(g, it, settings), ui.copied + ' · ' + nameOf(g, it));
}
async function copyText(text, message) {
  let ok = false;
  try {
    await navigator.clipboard.writeText(text);
    ok = true;
  } catch {
    const ta = document.createElement('textarea');
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    try { ok = document.execCommand('copy'); } catch {} finally { ta.remove(); }
  }
  toast(ok ? message : ui.failed, ok);
}

let toastTimer;
function toast(msg, success) {
  const t = document.getElementById('toast');
  t.classList.toggle('success', success);
  t.textContent = msg; t.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 2200);
}

const HAS_ENGINE = typeof window !== 'undefined' && window.J && window.J.previewPlan && window.J.Renderer && window.VideoCut;
let anim = true;
const previewR = HAS_ENGINE ? new window.J.Renderer() : null;
const sceneR = HAS_ENGINE ? new J.Renderer() : null;
if (sceneR) sceneR.drawCut = VideoCut.drawGridShot;
const planCache = new Map();
function projectFor() { return { aspect: '16:9', previewText: 'video-cut', fx: {} }; }
function planFor(g, k, techniqueSeed) {
  if (!HAS_ENGINE) return null;
  const id = g + '|' + k;
  if (planCache.has(id)) return planCache.get(id);
  let plan = null;
  try {
    J.setLang('en');
    const sample = J.previewPlan({...projectFor(), techniqueSeed}, g, k);
    plan = textGroups.includes(g) ? VideoCut.apply(sample, {group: g}) : VideoCut.prepareFootage(sample, g, k, true);
  } catch (e) { console.warn(g, k, e); }
  if (planCache.size > 900) planCache.delete(planCache.keys().next().value);
  planCache.set(id, plan);
  return plan;
}
const quickCameras = new Set(['barrelRoll','focusIn','knTiltKick','knRushIn','whipIn','kzSkidStop','bounce','jelly','kzKnockback','tzItalicSet']);
function cycleSeconds(plan, group) {
  if (plan.timed) return plan.duration;
  const cut = plan.cuts.at(-1);
  if (group === 'trans') return cut.transDur + 1.55;
  if (group === 'cam') return quickCameras.has(cut.cam) ? 1.65 : cut.dur;
  return {enter:1.5, exit:1.5, layout:1.58, fx:1.55}[group] ?? Math.max(1.6, cut.dur * 0.96);
}
function previewTime(plan, g, now) {
  const c = plan.cuts[plan.cuts.length - 1];
  // Sample before a blink or static completely obscures both shots.
  const freeze = {hrStaticCut: 1.55, hrBlink: 0.60, dipToBlack: 0.44, dipToWhite: 0.44}[c.trans] ?? 0.85;
  const span = cycleSeconds(plan, g);
  const u = anim ? (now / 1000) % span : ({trans: freeze, exit: 0.45}[g] ?? 1.1);
  if (plan.timed) return u;
  if (g === 'enter') return c.start + (u / span) * Math.max(0.3, c.inDur);
  if (g === 'exit') { const od = Math.max(0.3, c.outDur || 0.5); return c.end - od + (u / span) * od; }
  if (g === 'trans') {
    // Show both endpoints long enough to compare the two subjects.
    const progress = anim ? (u - 0.7) / c.transDur : freeze / 1.7;
    return Math.min(c.end - 0.01, c.start + progress * c.transDur);
  }
  if (g === 'cam') {
    // Let fast kicks finish before restarting, without looping a long static tail.
    const quick = quickCameras.has(c.cam);
    if (quick) return anim ? u * 0.55 : 0.125;
    return anim ? u : c.dur * 0.9;
  }
  if (g === 'fx') {
    const event = plan.events[0];
    // Stretch short events over the preview cycle, leaving a clean comparison frame.
    const freezeAt = {hrSignalLoss: 0.25, tzRegTicks: 0.18, shake: 0.06};
    return anim ? VideoCut.effectTime(event, u) : event.t + event.dur * (freezeAt[event.type] ?? 0.36);
  }
  // Compare layouts at full opacity. Dedicated entrance cards still show the full motion.
  if (g === 'layout') return c.start + 0.72 + u;
  return c.start + (u / span) * (c.dur * 0.96);
}
function drawThumb(ctx, plan, g, now) {
  const renderer = plan.footage ? sceneR : previewR;
  renderer.frame(ctx, plan, previewTime(plan, g, now), {
    scale: ctx.canvas.width / plan.W, fast: !plan.footage, noHud: true, noPost: g !== 'fx' && !plan.post, noGhost: !plan.ghost
  });
  VideoCut.mixOriginal(ctx, plan);
}
