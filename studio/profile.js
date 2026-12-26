// Audience-specific writing, evidence and local storage controls.
const size = new TextEncoder();
const sampleLimit = 256 * 1024;
const fmt = n => Number(n).toLocaleString('en-US');
const count = (n, noun) => `${fmt(n)} ${noun}${n === 1 ? '' : 's'}`;
const selected = state => state.contexts.find(item => item.id === state.register);
const submitLabel = item => `${item.count ? 'Update' : 'Build'} profile for ${item.label}`;
const link = (route, label, style = '') =>
  `<button type="button" class="btn ${style}" data-pf-go="${route}">${label}</button>`;
const alertBox = '<p class="pf-error" role="alert" tabindex="-1"></p>';

function validate(text, name) {
  if (size.encode(text).length > sampleLimit) throw Error(`${name} exceeds 256 KiB. Split it into shorter pieces.`);
  if (/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]/u.test(text)) {
    throw Error(`${name} contains unsupported characters. Use plain text.`);
  }
  if (!/[\p{L}\p{N}]/u.test(text.replace(/^[ \t]*>.*$/gm, ''))) {
    throw Error(`${name} needs at least one word outside quoted lines.`);
  }
  return text.trim();
}

export async function readSample(file) {
  if (!/\.(txt|md)$/i.test(file.name)) throw Error(`${file.name} needs to be a .txt or .md file.`);
  if (file.size > sampleLimit) throw Error(`${file.name} exceeds 256 KiB. Split it into shorter pieces.`);
  let text;
  try {
    text = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
  } catch {
    throw Error(`Couldn’t read ${file.name}. Save it as UTF-8 plain text and try again.`);
  }
  return validate(text, file.name);
}

export function sampleBatch(values) {
  const texts = values.filter(text => text.trim());
  if (!texts.length) throw Error('Paste a writing sample or choose a text file first.');
  if (texts.length > 100) throw Error('Import up to 100 samples at a time.');
  const samples = texts.map((text, i) => validate(text, `Sample ${i + 1}`));
  if (samples.reduce((sum, text) => sum + size.encode(text).length, 0) > 4 * 1024 * 1024) {
    throw Error('This batch exceeds the 4 MiB limit for one audience. Choose fewer samples.');
  }
  return samples;
}

function storage({ state, esc }) {
  return `<div class="pf-store">
    <strong>${state.demo ? 'Demo only · Use fictional writing here.' : 'Saved on this computer'}</strong>
    <p>Studio saves unencrypted text locally. The owner and anyone granted workspace access for this audience can read it.
    Studio never uploads it. Backups and synced folders can copy it elsewhere.</p>
    <code>${esc(state.location)}</code>
    ${state.user?.role === 'owner' && state.storagePath ? `<details><summary>Show folder location</summary>
      <code>${esc(state.storagePath)}</code>
      <p>Check folder permissions in Finder before importing. Choose Get Info, then Sharing &amp; Permissions.</p>
    </details>` : ''}
  </div>`;
}

function pasteBox(n) {
  return `<div class="pf-slot">
    <div class="pf-row"><label for="pf-text-${n}">Writing sample ${n}</label>
    ${n > 1 ? `<button class="btn pf-small" type="button" data-remove aria-label="Remove sample ${n}">Remove</button>` : ''}</div>
    <textarea id="pf-text-${n}" rows="5" spellcheck="false" autocomplete="off"
      placeholder="Paste one complete piece of writing here."></textarea>
  </div>`;
}

function importView(ctx) {
  const { state, can, esc } = ctx;
  if (!can('import')) return `<section class="panel pf-space"><h2>Writing access required</h2>
    <p>Your role can read saved profiles. Ask the owner to import new samples.</p>
    ${link('profile', 'View profile')}</section>`;
  const options = state.contexts.map(c =>
    `<option value="${esc(c.id)}"${c.id === state.register ? ' selected' : ''}>${esc(c.label)}</option>`).join('');
  return `<form class="pf-import panel" autocomplete="off" novalidate>
    <fieldset class="pf-layout">
      <div class="pf-settings pf-space">
        <label for="pf-register">Audience</label>
        <select id="pf-register">${options}</select>
        <p class="pf-help" id="pf-audience">${count(selected(state).count, 'sample')} saved</p>
        ${storage(ctx)}
        <p class="pf-help">The owner can remove one sample from Writing profile. ${state.demo ? 'The owner can reset all demo changes in Privacy &amp; storage. My writing stays separate.'
          : 'In Privacy &amp; storage, the owner can erase all four audiences together. The demo, downloads and backups stay separate.'}</p>
      </div>
      <div class="pf-space pf-composer">
        <h2>Add samples</h2>
        <p>Use one piece per file or text box. Include only writing you have permission to use. Leave out signatures and forwarded messages.</p>
        <input type="file" accept=".txt,.md" multiple hidden id="pf-files">
        <button type="button" class="pf-drop" id="pf-drop"><strong>Choose files or drop them here</strong>
          <span>Text (.txt) or Markdown (.md) · UTF-8 · Up to 256 KiB each</span>
          <span>Studio skips lines starting with &gt; in files and pasted text.</span></button>
        <p class="pf-help">For a host-only transcript,
          remove guest replies and speaker labels. Keep just the host’s words, such as “What changed after your first week?”</p>
        <div id="pf-slots">${pasteBox(1)}</div>
        <button id="pf-add" type="button" class="btn">Add another sample</button>
        <p class="pf-help">Up to 100 samples per import and 4 MiB per audience. Studio skips duplicates.</p>
        ${alertBox}
        <div class="pf-row pf-submit"><span role="status" id="pf-status">0 samples selected</span>
          <button type="submit" class="btn primary">${esc(submitLabel(selected(state)))}</button></div>
      </div>
    </fieldset>
  </form>`;
}

function report(root, error) {
  const box = root.querySelector('.pf-error');
  box.textContent = error.message || 'This action failed. Check your workspace and try again.';
  box.focus();
}

function bindImport(root, ctx) {
  const form = root.querySelector('.pf-import');
  const get = key => form.querySelector(key);
  const picker = get('#pf-files'), drop = get('#pf-drop'), slots = get('#pf-slots');
  const audience = get('#pf-register'), status = get('#pf-status'), group = get('fieldset');
  const values = () => Array.from(slots.querySelectorAll('textarea'), field => field.value);
  const update = () => {
    status.textContent = count(values().filter(text => text.trim()).length, 'sample') + ' selected';
    get('button[type=submit]').textContent = submitLabel(ctx.state.contexts.find(c => c.id === audience.value));
  };
  let next = 2;
  function add(text = '') {
    const fields = slots.querySelectorAll('textarea');
    const unused = text && Array.from(fields).find(field => !field.value.trim());
    if (unused) {
      unused.value = text;
      return;
    }
    if (fields.length >= 100) return report(form, Error('Remove a sample to add another. The limit is 100.'));
    slots.insertAdjacentHTML('beforeend', pasteBox(next++));
    const field = slots.lastElementChild.querySelector('textarea');
    field.value = text;
    if (!text) field.focus();
  }
  audience.addEventListener('change', () => {
    const item = ctx.state.contexts.find(c => c.id === audience.value);
    get('#pf-audience').textContent = count(item.count, 'sample') + ' saved';
    update();
  });
  slots.addEventListener('input', update);
  slots.addEventListener('click', e => {
    if (!e.target.closest('[data-remove]')) return;
    e.target.closest('.pf-slot').remove();
    get('#pf-add').focus();
    update();
  });
  get('#pf-add').addEventListener('click', () => add());
  drop.addEventListener('click', () => picker.click());
  bindFiles(form, picker, drop, group, status, texts => {
    const fields = values();
    sampleBatch([...fields, ...texts]);
    texts.forEach(text => add(text));
    update();
  });
  form.addEventListener('submit', e => submitSamples(e, ctx, form, group, audience.value, values()));
}

function bindFiles(form, picker, drop, group, status, receive) {
  async function read(files) {
    if (group.disabled || !files.length) return;
    const previous = status.textContent;
    group.disabled = true;
    status.textContent = 'Reading files…';
    form.querySelector('.pf-error').textContent = '';
    try {
      if (files.length > 100) throw Error('Choose up to 100 files at a time.');
      if (files.reduce((bytes, file) => bytes + file.size, 0) > 4 * 1024 * 1024) throw Error('Choose up to 4 MiB of writing.');
      const texts = await Promise.all(files.map(readSample));
      receive(texts);
    } catch (error) {
      status.textContent = previous;
      report(form, error);
    } finally {
      group.disabled = false;
      picker.value = '';
    }
  }
  picker.addEventListener('change', () => read([...picker.files]));
  form.addEventListener('dragover', event => {
    if (!event.dataTransfer.types.includes('Files')) return;
    event.preventDefault();
    drop.classList.add('pf-over');
  });
  form.addEventListener('dragleave', event => {
    if (!form.contains(event.relatedTarget)) drop.classList.remove('pf-over');
  });
  form.addEventListener('drop', event => {
    if (!event.dataTransfer.types.includes('Files')) return;
    event.preventDefault();
    drop.classList.remove('pf-over');
    return read([...event.dataTransfer.files]);
  });
}

async function submitSamples(event, ctx, form, group, register, values) {
  event.preventDefault();
  if (group.disabled) return;
  const status = form.querySelector('#pf-status');
  const previous = status.textContent;
  form.querySelector('.pf-error').textContent = '';
  group.disabled = true;
  try {
    const samples = sampleBatch(values);
    status.textContent = 'Building profile…';
    await ctx.api('import', { samples, register });
  } catch (error) {
    group.disabled = false;
    status.textContent = previous;
    return report(form, error);
  }
  status.textContent = 'Saved. Opening profile…';
  if (form.isConnected === false) return;
  try {
    const result = await ctx.switchContext(register, 'profile');
    if (result?.profile) ctx.toast(`Profile updated · ${count(result.profile.count, 'sample')} saved`);
  } catch {
    ctx.toast('Writing saved. Reopen the profile to see the update.');
  }
}

export function profileFile({ profile, register }) {
  // Never serialize the whole view. It also holds private text and team activity.
  const { portable, count, words, signals } = profile;
  return JSON.stringify(portable ?? { register, count, words, signals }, null, 2) + '\n';
}

function download(state, type) {
  const json = type === 'json';
  const file = new Blob([json ? profileFile(state) : state.profile.guide],
    { type: json ? 'application/json' : 'text/markdown;charset=utf-8' });
  const anchor = document.createElement('a');
  const prefix = state.demo ? 'demo-' : '';
  anchor.download = `${prefix}${state.register}-${json ? 'profile.json' : 'writing-guide.md'}`;
  anchor.href = URL.createObjectURL(file);
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 30000);
}

function signalTable(profile, esc) {
  return `<section class="pf-space panel">
    <h2>Writing signals</h2>
    <p>Each value is the median across the samples for this audience.</p>
    <dl class="pf-signals">${profile.signals.map(signal => {
      const unit = signal.unit === '%' ? '%' : ' ' + signal.unit;
      return `<div><dt>${esc(signal.label)}</dt><dd>${esc(fmt(signal.value) + unit)}</dd>
        <dd>${esc(signal.description)}</dd></div>`;
    }).join('')}</dl>
  </section>`;
}

const preview = text => text.match(/^[\s\S]{0,220}/u)[0].split('\n').slice(0, 5).join('\n');

function evidence(profile, esc, removable) {
  const lengths = profile.sampleWords ?? [];
  const options = profile.samples.map((_, i) =>
    `<option value="${i}">Sample ${i + 1}${lengths[i] ? ' · ' + count(lengths[i], 'word') : ''}</option>`);
  return `<section class="pf-space panel pf-evidence"><h2>Source writing</h2>
    <label for="pf-source">Read a saved sample</label>
    <select id="pf-source">${options.join('')}</select>
    <button id="pf-full" type="button" class="btn pf-small" aria-controls="pf-excerpt" aria-expanded="false" hidden>Show full text</button>
    <blockquote id="pf-excerpt" aria-label="Saved writing" dir="auto">${esc(preview(profile.samples[0]))}</blockquote>
    ${removable ? `<button id="pf-remove" class="btn pf-small" type="button"
      aria-expanded="false" aria-controls="pf-confirm-sample">Remove this sample</button>
      <div class="pf-removal" id="pf-confirm-sample" hidden>
        <strong id="pf-target"></strong>
        <p id="pf-effect">This permanently removes the selected text and recalculates the profile.
          Your other samples, corrections, saved drafts, exports and backups stay intact.</p>
        <div class="pf-actions">
          <button type="button" id="pf-cancel" class="btn">Cancel</button>
          <button type="button" id="pf-delete" class="btn primary" aria-describedby="pf-target pf-effect">Remove permanently</button>
        </div>
        ${alertBox}
      </div>` : ''}
  </section>`;
}

function summaryChart(lengths) {
  if (!lengths || lengths.length < 2) return '';
  const values = lengths.slice(-40);
  const maximum = Math.max(...values);
  const markers = values.map((value, i) => {
    const height = 64 * value / maximum;
    return `<rect x="${i * 12}" y="${64 - height}" width="8" height="${height}" rx="2"/> `;
  });
  return `<figure class="pf-chart">
    <svg aria-hidden="true" focusable="false" viewBox="0 0 ${values.length * 12 - 4} 64" preserveAspectRatio="none">
      ${markers.join('')}</svg>
    <figcaption>Words per sample${lengths.length > 40 ? ' · latest 40' : ''} · max ${fmt(maximum)}</figcaption>
  </figure>`;
}

function guidePanel(profile, esc) {
  const lines = profile.guide.split('\n').filter(line => line.trim() && !line.startsWith('#'));
  return `<section class="pf-space panel pf-guide"><h2>Writing guide</h2>
    <details><summary>Read your guide</summary>
      ${lines.map(line => line.startsWith('- ') ? `<p class="pf-point">${esc(line.slice(2))}</p>`
        : `<p>${esc(line)}</p>`).join('')}
    </details>
    <p>The guide is a Markdown document. The JSON file contains this audience’s profile.
      Both exclude source samples. Shared or synced folders can expose exports to others.</p>
    <div class="pf-actions">
      <button class="btn primary" type="button" id="pf-guide">Download guide</button>
      <button class="btn" type="button" id="pf-json">Download profile JSON</button>
    </div>
    ${alertBox}
  </section>`;
}

function profileView({ state, esc, can }) {
  const profile = state.profile, audience = esc(selected(state).label);
  if (!profile.count) return `<section class="panel pf-space pf-blank">
    <span class="eyebrow">${audience}</span><h2>No writing samples yet</h2>
    <p>${can('import') ? 'Add a piece you wrote for this audience to see how you structure sentences, paragraphs and questions.'
      : 'Ask the owner to add writing for this audience.'}</p>
    ${can('import') ? link('import', 'Add the first sample', 'primary') : link('home', 'Back to overview')}
  </section>`;
  const guidance = profile.strength === 'sparse'
    ? 'An early reading. Aim for at least four different pieces and 160 words before relying on these patterns.'
    : profile.strength === 'developing' ? 'This profile is developing. Add more independent pieces to broaden the sample.'
      : 'This profile describes the writing you saved for this audience.';
  return `<section class="panel pf-space pf-summary">
      <div><span class="eyebrow">${audience}${state.demo ? ' · Demo' : ''}</span>
        <h2>${count(profile.count, 'sample')} · ${count(profile.words, 'word')}</h2>
        <p>${guidance}</p>
      </div>${summaryChart(profile.sampleWords)}
    </section>
    <div class="pf-columns">
      ${signalTable(profile, esc)}
      <div class="pf-rail">${evidence(profile, esc, can('removeSample'))}${guidePanel(profile, esc)}</div>
    </div>
    <div class="pf-actions pf-end">
      ${can('preview') ? link('draft', 'Check a draft', 'primary') : ''}
    </div>`;
}

function bindRemoval(root, ctx) {
  const get = key => root.querySelector(key);
  const picker = get('#pf-source'), trigger = get('#pf-remove'), panel = get('#pf-confirm-sample');
  const submit = get('#pf-delete'), cancel = get('#pf-cancel');
  const profile = ctx.state.profile;
  let index = 0;
  function toggle(open) {
    panel.hidden = !open;
    trigger.setAttribute('aria-expanded', String(open));
    panel.querySelector('.pf-error').textContent = '';
    get('#pf-target').textContent = `Remove sample ${index + 1} from ${selected(ctx.state).label}?`;
  }
  toggle(false);
  trigger.addEventListener('click', () => {
    toggle(panel.hidden);
    if (!panel.hidden) cancel.focus();
  });
  cancel.addEventListener('click', () => { toggle(false); trigger.focus(); });
  submit.addEventListener('click', async () => {
    if (panel.hidden || submit.disabled) return;
    const controls = [picker, trigger, submit, cancel];
    for (const control of controls) control.disabled = true;
    try {
      await ctx.api('removeSample', { id: profile.sampleIds[index] });
    } catch (error) {
      for (const control of controls) control.disabled = false;
      return report(panel, error);
    }
    if (panel.isConnected === false) return;
    try {
      await ctx.refresh();
      ctx.toast('Sample removed. Profile updated.');
    } catch {
      ctx.toast('Sample removed. Reopen the profile to refresh it.');
    }
  });
  return next => { index = next; toggle(false); };
}

function bindProfile(root, ctx) {
  const { state } = ctx;
  const get = key => root.querySelector(key);
  const full = get('#pf-full'), excerpt = get('#pf-excerpt');
  let current = state.profile.samples[0], expanded = false;
  function showSample(open) {
    const start = preview(current);
    expanded = open;
    full.hidden = start === current;
    full.textContent = open ? 'Collapse' : 'Show full text';
    full.setAttribute('aria-expanded', String(open));
    excerpt.textContent = open || full.hidden ? current : start.trimEnd() + '…';
  }
  showSample(false);
  full.addEventListener('click', () => showSample(!expanded));
  const resetRemoval = ctx.can('removeSample') ? bindRemoval(root, ctx) : null;
  get('#pf-source').addEventListener('change', event => {
    const index = Number(event.target.value);
    current = state.profile.samples[index];
    resetRemoval?.(index);
    showSample(false);
  });
  for (const type of ['guide', 'json']) {
    get('#pf-' + type).addEventListener('click', () => {
      try {
        get('.pf-guide .pf-error').textContent = '';
        download(state, type);
      } catch {
        report(get('.pf-guide'), Error('Couldn’t start the download. Check your browser’s download settings.'));
      }
    });
  }
}

function privacyView(ctx) {
  const { state, can, esc } = ctx;
  const action = state.demo ? 'Reset demo' : 'Erase writing workspace';
  const warning = state.demo
    ? 'This restores the original fictional samples and edits. You lose all demo changes, saved drafts and votes. Your writing workspace stays intact.'
    : 'This permanently removes samples, profiles, edits, saved drafts, review history and votes for all four audiences in your writing workspace. The demo stays intact.';
  const owner = can(state.demo ? 'reset' : 'erase');
  return `<div class="pf-columns">
    <section class="pf-space panel">
      <h2>${state.demo ? 'Demo workspace' : 'Writing workspace'}</h2>
      ${storage(ctx)}
      <dl class="pf-inventory">${state.contexts.map(c => `<div><dt>${esc(c.label)}</dt><dd>${count(c.count, 'sample')}</dd></div>`).join('')}</dl>
      <p class="pf-help">Samples, profiles, edits, reviews and comparison votes stay separate between the demo and your writing workspace.</p>
    </section>
    <div class="pf-rail">
      <section class="panel pf-space"><h2>Access and copies</h2>
        <p>Each invitation grants access to one audience in one workspace. Anyone with access to the storage folder can read its files.</p>
        <p>The owner can remove one sample in Writing profile. Saved drafts and corrections are separate.</p>
        <p>Store downloads outside shared or synced folders. Existing exports and backups survive a reset or erasure.</p>
        <div class="pf-actions">${link('profile', 'Writing profile')}${can('members') ? link('team', 'Manage team access') : ''}</div>
      </section>
      <section class="panel pf-space pf-danger"><h2>${action}</h2>
        <p>${warning} Guest sessions and unused invitations for this workspace will end.</p>
        ${owner ? `<form id="pf-destructive" autocomplete="off" novalidate>
          ${!state.demo ? `<label for="pf-confirm">Type ERASE to confirm</label>
            <input type="text" id="pf-confirm" spellcheck="false" autocomplete="off" aria-describedby="pf-confirm-error">`
            : '<label class="pf-check"><input type="checkbox" id="pf-confirm">Discard all demo changes</label>'}
          <p class="pf-error" id="pf-confirm-error" role="alert" tabindex="-1"></p>
          <button type="submit" class="btn">${action}</button>
        </form>` : '<p class="pf-help">Only the workspace owner can do this.</p>'}
      </section>
    </div>
  </div>`;
}

function bindPrivacy(root, ctx) {
  const form = root.querySelector('#pf-destructive');
  const input = form.querySelector('#pf-confirm'), submit = form.querySelector('button');
  const demo = ctx.state.demo;
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (submit.disabled) return;
    if (demo ? !input.checked : input.value !== 'ERASE') {
      report(form, Error(demo ? 'Check the box to discard demo changes.' : 'Type ERASE in capital letters.'));
      input.focus();
      return;
    }
    form.querySelector('.pf-error').textContent = '';
    submit.disabled = true;
    try {
      await ctx.api(demo ? 'reset' : 'erase', demo ? {} : { confirm: 'ERASE' });
    } catch (error) {
      submit.disabled = false;
      return report(form, error);
    }
    try {
      await ctx.refresh();
      ctx.toast(demo ? 'Demo restored' : 'Writing workspace erased');
    } catch {
      ctx.toast('The action was saved. Reopen the workspace to refresh the view.');
    }
  });
}

export function render(root, ctx) {
  const { state, can } = ctx;
  const { route } = state;
  const view = route === 'import' ? importView : route === 'privacy' ? privacyView : profileView;
  root.innerHTML = `<div class="pf">${view(ctx)}</div>`;
  for (const button of root.querySelectorAll('[data-pf-go]')) {
    button.addEventListener('click', () => ctx.go(button.dataset.pfGo));
  }
  if (route === 'profile' && state.profile.count) bindProfile(root, ctx);
  if (route === 'import' && can('import')) bindImport(root, ctx);
  if (route === 'privacy' && can(state.demo ? 'reset' : 'erase')) bindPrivacy(root, ctx);
}
