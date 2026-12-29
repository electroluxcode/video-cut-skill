// One form for common flags and plan-specific --param values. Only explicit edits
// are serialized. Untouched demo multipliers must not change real footage.
function panelSpecs(group, key, plan) {
  const id = group + '/' + key, kind = textGroups.includes(group) ? 'text' : group;
  const cut = plan.cuts.at(-1), event = plan.events[0];
  const initial = {
    'motion-gain': VideoCut.demoGain(key),
    'center-x': Math.round(cut.transP?.x * 100), 'center-y': Math.round(cut.transP?.y * 100),
    'in-seconds':cut.inDur, 'out-seconds':cut.outDur, stagger:cut.stagger, tracking:cut.params.track,
    'fx-start':event?.t, 'fx-duration':event?.dur, 'fx-amp':event?.amp,
    motion:plan.fx.motion, chroma:0, decoration:0, glitch:group === 'hold' ? plan.fx.glitch : 0,
    seed:J.h(J.sid(group + ':' + key),11,22) >>> 0
  };
  const shared = {};
  for (const [name,spec] of Object.entries(CONTROLS)) {
    if (!spec.for.some(v => v === group || v === kind || v === id) || spec.except?.includes(id)) continue;
    if (spec.capability && !PARAMETERS[spec.capability].includes(id)) continue;
    shared[name] = {...spec, value:spec.value ?? initial[name]};
  }
  const record = VideoCut.recordFor(cut, group);
  const own = {};
  for (const [name,spec] of Object.entries(PARAMETERS.table[id] || {})) {
    const target = VideoCut.slot(record, name);
    if (!target) continue;
    const value = target.record[target.key];
    const field = spec === 'bool' ? {type:'checkbox', value} :
      Array.isArray(spec) ? {type:'select', choices:spec, value:VideoCut.choiceToken(value,spec.indexOf(value))} :
      {...spec, value:Number(value)};
    own['param-' + name] = field;
  }
  const advanced = {};
  for (const name of ['motion','glitch','decoration','chroma','seed']) {
    if (shared[name]) advanced[name] = shared[name];
    delete shared[name];
  }
  const specs = {...shared,...own,...advanced};
  specs.rate = {type:'select',choices:[0.25,0.5,0.75,1,1.5,2],value:1};
  return specs;
}

function controlValue(spec, raw) {
  if (raw == null) return;
  const text = String(raw);
  if (spec.type === 'color') return /^[a-f\d]{6}$/i.test(text) ? text.toLowerCase() : undefined;
  if (spec.type === 'select') return spec.choices.map(VideoCut.choiceToken).includes(text) ? text : undefined;
  if (spec.type === 'checkbox') return text === 'true' ? true : text === 'false' ? false : undefined;
  const v = Number(text);
  if (text.trim() && Number.isFinite(v) && v >= spec.min && v <= spec.max &&
      (spec.step !== 1 || Number.isInteger(v))) return v;
}

function controls() {
  const root = el('#fields');
  const id = g.id + '/' + it.key;
  const initial = panelSpecs(g.id,it.key,plan);
  const seed = controlValue(initial.seed,params.get('seed'));
  if (seed != null) {
    settings.seed = seed;
    planCache.clear();
    plan = planFor(g.id,it.key,seed);
  }

  function build(query) {
    const opened = new Set([...root.querySelectorAll('details[open]')].map(d => d.id));
    root.replaceChildren();
    el('#speed').replaceChildren();
    const sections = {};
    function section(name) {
      if (sections[name]) return sections[name];
      let parent = root;
      if (name === 'more' || name === 'advanced') {
        parent = document.createElement('details');
        parent.id = name;
        parent.open = opened.has(name);
        const summary = document.createElement('summary');
        summary.dataset.label = name;
        summary.textContent = ui.controls[name];
        parent.append(summary);
        root.append(parent);
      }
      const group = document.createElement('div');
      group.className = 'section';
      parent.append(group);
      return sections[name] = group;
    }
    for (const key of Object.keys(fields)) delete fields[key];
    const specs = panelSpecs(g.id,it.key,plan);
    const native = Object.keys(specs).filter(k => k.startsWith('param-') && !k.includes('.'));
    const visible = new Set(native.slice(0, native.length > 5 ? 4 : 5));
    const parts = new Map();
    function destination(key) {
      if (key === 'rate') return el('#speed');
      if (['seed','glitch','chroma','decoration','motion'].includes(key)) return section('advanced');
      if (!key.startsWith('param-')) return section('basic');
      if (visible.has(key)) return section('native');
      const more = section('more');
      // Repeated items (individual books, glyphs, etc.) keep their own controls together.
      const match = key.match(/^param-(\w+\.\d+)\.\d+$/);
      if (!match) return more;
      const part = match[1];
      if (!parts.has(part)) {
        const details = document.createElement('details'), summary = document.createElement('summary');
        details.id = 'item-' + part;
        details.open = opened.has(details.id);
        summary.dataset.part = part;
        summary.textContent = parameterLabel(id,part,lang);
        const body = document.createElement('div');
        details.append(summary,body);
        more.append(details);
        parts.set(part,body);
      }
      return parts.get(part);
    }
    for (const key of Object.keys(settings)) if (!specs[key]) delete settings[key];
    // The first native field can itself be a repeated item.
    if (visible.size) {
      section('basic');
      section('native');
    }
    for (const [key,spec] of Object.entries(specs)) {
      const label = document.createElement('label'), title = document.createElement('span');
      const select = spec.type === 'select', check = spec.type === 'checkbox', color = spec.type === 'color';
      const input = document.createElement(select ? 'select' : 'input');
      const output = document.createElement('output');
      input.id = key;
      if (select) {
        spec.choices.forEach((v,i) => input.add(new Option(String(v), VideoCut.choiceToken(v,i))));
      } else {
        input.type = spec.type || (spec.max >= 10000 ? 'number' : 'range');
        if (!check && !color) Object.assign(input, {min:spec.min, max:spec.max, step:spec.step});
      }
      label.append(title, input);
      if (input.type === 'range' || color) label.append(output);
      const container = destination(key);
      container.append(label);
      const display = () => {
        output.textContent = input.value + (spec.unit || '');
        if (input.type === 'range') {
          const percent = 100 * (Number(input.value) - spec.min) / (spec.max - spec.min);
          input.style.setProperty('--pct', percent + '%');
        }
        label.classList.toggle('edited', Object.hasOwn(settings,key));
      };
      const read = () => check ? input.checked : controlValue(spec,color ? input.value.slice(1) : input.value);
      const set = v => {
        if (check) input.checked = v;
        else input.value = color ? '#' + v : v;
        display();
      };
      const localizeField = () => {
        title.textContent = ui.controls[key] || parameterLabel(id,key.slice(6),lang);
        label.title = key.startsWith('param-') ? '--param ' + key.slice(6) : '--' + key;
        if (select) spec.choices.forEach((v,i) => {
          input.options[i].text = key === 'rate' ? v + '×' : choiceLabel(key, v, lang);
        });
      };
      fields[key] = {title, localize:localizeField};
      localizeField();
      const supplied = controlValue(spec,query ? query.get(key) : settings[key]);
      if (supplied != null && !(key === 'rate' && Number(supplied) === 1)) {
        settings[key] = supplied;
        if (query) {
          for (let panel = container.closest('details'); panel; panel = panel.parentElement.closest('details'))
            panel.open = true;
        }
      }
      set(supplied ?? spec.value);
      input.oninput = () => {
        const value = read();
        if (value == null) return;
        if (key === 'rate' && Number(value) === 1) delete settings[key];
        else settings[key] = value;
        display();
        refresh(false);
      };
      input.onchange = () => {
        if (read() == null) set(settings[key] ?? spec.value);
        if (key === 'seed') {
          // Recompute unedited defaults without letting edits overwrite the base plan.
          planCache.clear();
          plan = planFor(g.id,it.key,settings.seed);
          build();
          refresh(false);
        }
        syncLink();
      };
    }
  }
  build(params);
  el('#reset').onclick = () => {
    for (const key of Object.keys(settings)) delete settings[key];
    planCache.clear();
    plan = planFor(g.id,it.key);
    build();
    refresh();
  };
}
