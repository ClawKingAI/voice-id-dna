// Exercise the Studio's rendering, local file reader and data boundaries without a browser.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readSample, sampleBatch, profileFile, render } from '../studio/profile.js';

const source = 'Private <script>one()</script> & other words';
const state = {
  route: 'profile', register: 'customer', location: 'Studio / <local>', demo: false,
  contexts: [{ id: 'customer', label: 'Customers', words: 5, count: 1 },
    { id: 'essay', label: 'Essays', words: 0, count: 0 }],
  profile: {
    count: 1, words: 5, samples: [source], sampleWords: [5], strength: 'sparse',
    guide: '# Writing guide\n\n- Keep it brief.\n- <script>ignored()</script>',
    signals: [{ label: 'Length', value: 5, unit: 'words', description: 'Average.' }],
  },
};
const esc = text => String(text).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const stub = () => ({
  fields: {}, value: '', focus() { this.focused = true; }, setAttribute(key, value) { this[key] = value; },
  removeAttribute(key) { delete this[key]; }, addEventListener(key, fn) { this[key] = fn; },
  querySelector(key) { return this.fields[key] ??= stub(); }, querySelectorAll() { return []; },
});
function page(changes = {}, context = {}) {
  const root = stub();
  render(root, { state: { ...state, ...changes }, esc, icon: () => '', can: () => true, ...context });
  return root;
}

test('UTF-8 files including Markdown are decoded without sending them anywhere', async () => {
  assert.equal(await readSample(new File(['\ufeffA café.'], 'note.MD')), 'A café.');
  assert.equal(await readSample(new File(['One.'], 'note.txt')), 'One.');
  await assert.rejects(readSample(new File(['One.'], 'note.txt.pdf')), /\.txt/);
  await assert.rejects(readSample(new File([Uint8Array.of(255)], 'bad.txt')), /UTF-8/);
  await assert.rejects(readSample(new File([' '.repeat(262145)], 'huge.md')), /256/);
});

test('batch validation skips unused paste slots and rejects empty, binary or oversized imports', () => {
  assert.deepEqual(sampleBatch(['  ', ' A.\nB. ', 'C']), ['A.\nB.', 'C']);
  assert.throws(() => sampleBatch(['']), /paste|sample/i);
  assert.throws(() => sampleBatch(['Hi', '\0a']), /plain text/i);
  assert.throws(() => sampleBatch(['Thanks', '!!!']), /word/i);
  assert.throws(() => sampleBatch(['é'.repeat(131073)]), /256/);
  assert.throws(() => sampleBatch(Array(101).fill('One.')), /100/);
  assert.throws(() => sampleBatch(Array(17).fill('a'.repeat(262144))), /4 MiB/);
});

test('profile exports exclude sample text, storage location, edits and other audiences', () => {
  const json = profileFile({ ...state, edits: [{ before: 'SECRET' }] });
  assert.doesNotMatch(json, /Private|Studio|SECRET|essay|ignored/);
  assert.match(json, /Length/);
  const portable = { registers: { customer: { documents: 1 } } };
  assert.deepEqual(JSON.parse(profileFile({ ...state, profile: { ...state.profile, portable } })), portable);
});

test('profile makes real evidence and export risks visible, escaping source material', () => {
  const { innerHTML } = page();
  assert.match(innerHTML, /Length/);
  assert.match(innerHTML, /5 words/);
  assert.match(innerHTML, /&lt;script&gt;one/);
  assert.doesNotMatch(innerHTML, /<script>/);
  assert.match(innerHTML, /shared|synced/i);
  assert.match(innerHTML, /guide/i);
  assert.match(innerHTML, /JSON/);
  const empty = page({ profile: { count: 0, words: 0, samples: [], signals: [] } }).innerHTML;
  assert.match(empty, /Add the first sample/i);
  assert.doesNotMatch(empty, /JSON/);
});

test('import presents storage risks and audience choices before sending writing', () => {
  const { innerHTML } = page({ route: 'import', demo: true });
  assert.match(innerHTML, /Studio \/ &lt;local&gt;/);
  assert.match(innerHTML, /unencrypted/i);
  assert.match(innerHTML, /demo/i);
  assert.match(innerHTML, /Essays/);
  assert.match(innerHTML, /multiple/);
  assert.match(innerHTML, /textarea/);
  assert.doesNotMatch(page({ route: 'import' }, { can: () => false }).innerHTML, /textarea/);
});

test('privacy offers owner-only actions for the selected workspace', () => {
  const owner = page({ route: 'privacy' }).innerHTML;
  assert.match(owner, /ERASE/);
  assert.match(owner, /backups/i);
  assert.doesNotMatch(owner, /Reset demo/);
  assert.match(page({ route: 'privacy', demo: true }).innerHTML, /Reset demo/);
  assert.doesNotMatch(page({ route: 'privacy' }, { can: () => false }).innerHTML, /<form|ERASE/);
});

const event = { preventDefault() {} };
function importForm(context) {
  const root = page({ route: 'import' }, context);
  const form = root.querySelector('.pf-import'), slots = form.querySelector('#pf-slots');
  const fields = [stub()];
  const add = () => {
    const slot = stub();
    slot.fields.textarea = fields.at(-1);
    slots.lastElementChild = slot;
  };
  add();
  slots.querySelectorAll = key => key === 'textarea' ? fields : [];
  slots.insertAdjacentHTML = () => { fields.push(stub()); add(); };
  form.querySelector('#pf-register').value = 'customer';
  return { root, form, slots, fields };
}

test('paste, file and dropped text stay editable until an explicit submit for the chosen audience', async () => {
  const calls = [];
  const { form, fields, slots } = importForm({
    api: async (...args) => calls.push(args),
    switchContext: async (...args) => { calls.push(args); return { profile: { count: 3 } }; },
    toast: message => calls.push(message),
  });
  const audience = form.querySelector('#pf-register');
  audience.value = 'essay';
  audience.change();
  assert.equal(form.querySelector('button[type=submit]').textContent, 'Build profile for Essays');
  assert.equal(form.querySelector('#pf-audience').textContent, '0 samples saved');
  fields[0].value = 'One.';
  slots.input();
  const files = form.querySelector('#pf-files');
  files.files = [new File(['Two.'], 'b.md')];
  await files.change();
  const drop = form.querySelector('#pf-drop');
  drop.classList = { remove() {}, add() {} };
  const fileEvent = { ...event, dataTransfer: { types: ['Files'], files: [new File(['Three.'], 'c.txt')] } };
  form.dragover(fileEvent);
  await form.drop(fileEvent);
  assert.equal(form.querySelector('#pf-status').textContent, '3 samples selected');
  assert.deepEqual(fields.map(f => f.value), ['One.', 'Two.', 'Three.']);
  assert.deepEqual(calls, []);
  fields[1].value = 'Two edited.';
  await Promise.all([form.submit(event), form.submit(event)]);
  assert.deepEqual(calls[0], ['import', { samples: ['One.', 'Two edited.', 'Three.'], register: 'essay' }]);
  assert.deepEqual(calls[1], ['essay', 'profile']);
  assert.match(calls[2], /3 samples/);
  assert.equal(calls.length, 3);
});

test('validation and a rejected request preserve drafts, with retry available', async () => {
  let requests = 0;
  const { form, fields } = importForm({ api: async () => { requests++; throw Error('Duplicate sample'); } });
  await form.submit(event);
  assert.equal(requests, 0);
  const files = form.querySelector('#pf-files');
  files.files = [new File(['One.'], 'a.txt'), new File(['broken'], 'b.pdf')];
  await files.change();
  assert.equal(fields[0].value, '');
  assert.match(form.querySelector('.pf-error').textContent, /b.pdf/);
  form.querySelector('#pf-add').click();
  fields[1].value = 'A first draft.';
  await form.submit(event);
  assert.match(form.querySelector('.pf-error').textContent, /Duplicate/);
  assert.equal(fields[1].value, 'A first draft.');
  assert.equal(form.querySelector('fieldset').disabled, false);
  assert.equal(requests, 1);
});

test('only exact confirmation erases, demo reset requires its own check', async () => {
  for (const demo of [false, true]) {
    const calls = [];
    const root = page({ route: 'privacy', demo }, {
      api: async (...args) => calls.push(args), refresh: async () => calls.push('refresh'),
      toast: message => calls.push(message),
    });
    const form = root.querySelector('#pf-destructive'), input = form.querySelector('#pf-confirm');
    input.value = 'erase';
    await form.submit(event);
    assert.deepEqual(calls, []);
    assert.equal(input.focused, true);
    if (demo) input.checked = true;
    else input.value = 'ERASE';
    await Promise.all([form.submit(event), form.submit(event)]);
    assert.deepEqual(calls[0], demo ? ['reset', {}] : ['erase', { confirm: 'ERASE' }]);
    assert.equal(calls[1], 'refresh');
    assert.equal(calls.length, 3);
  }
});

test('source selector uses the chosen sample as literal text', () => {
  const root = page({ profile: { ...state.profile, samples: ['First.', source], count: 2, sampleWords: [1, 5] } });
  assert.match(root.innerHTML, /Words per sample/);
  root.querySelector('#pf-source').change({ target: { value: '1' } });
  assert.equal(root.querySelector('#pf-excerpt').textContent, source);
});

test('the last empty slot accepts a file at the 100 sample boundary', async () => {
  const { form, fields } = importForm({});
  for (let i = 1; i < 100; i++) form.querySelector('#pf-add').click();
  for (let i = 0; i < 99; i++) fields[i].value = 'Sample ' + i;
  const picker = form.querySelector('#pf-files');
  picker.files = [new File(['In the last slot.'], 'last.txt')];
  await picker.change();
  assert.equal(fields.length, 100);
  assert.equal(fields.at(-1).value, 'In the last slot.');
});

test('a successful import with a failed refresh cannot be submitted twice', async () => {
  let attempts = 0;
  const { form, fields } = importForm({
    api: async () => { attempts++; },
    switchContext: async () => { throw Error('refresh failed'); },
    toast: message => assert.match(message, /saved/i),
  });
  fields[0].value = 'In the hall.';
  await form.submit(event);
  await form.submit(event);
  assert.equal(attempts, 1);
});

test('before import, the writer sees who can read it and what erasure removes', () => {
  const { innerHTML } = page({ route: 'import' });
  const beforeEntry = innerHTML.split('<textarea')[0];
  assert.match(beforeEntry, /workspace access/);
  assert.match(beforeEntry, /unencrypted/);
  assert.match(beforeEntry, /owner can erase/i);
  assert.match(beforeEntry, /all four audiences/i);
  assert.match(beforeEntry, /backups/i);
});

test('both export buttons prepare readable, separate downloads without source writing', async t => {
  const { resolveObjectURL } = await import('node:buffer');
  const files = [];
  const root = page({ demo: true });
  const previous = globalThis.document;
  const timers = [];
  t.mock.method(globalThis, 'setTimeout', fn => timers.push(fn));
  globalThis.document = {
    body: { append() {} },
    createElement: () => ({
      click() { files.push({ name: this.download, blob: resolveObjectURL(this.href) }); },
      remove() {},
    }),
  };
  try {
    root.querySelector('#pf-guide').click();
    root.querySelector('#pf-json').click();
    assert.deepEqual(files.map(f => f.name), ['demo-customer-writing-guide.md', 'demo-customer-profile.json']);
    assert.equal(await files[0].blob.text(), state.profile.guide);
    assert.equal(await files[1].blob.text(), profileFile(state));
    for (const { blob } of files) assert.equal((await blob.text()).includes(source), false);
  } finally {
    timers.forEach(fn => fn());
    if (previous) globalThis.document = previous;
    else delete globalThis.document;
  }
});

test('submit names the selected audience on load and after changes', () => {
  const { root, form } = importForm({});
  assert.match(root.innerHTML, />Update profile for Customers<\/button>/);
  const audience = form.querySelector('#pf-register');
  for (const [key, label] of [['essay', 'Build profile for Essays'], ['customer', 'Update profile for Customers']]) {
    audience.value = key;
    audience.change();
    assert.equal(form.querySelector('button[type=submit]').textContent, label);
  }
});

test('Markdown notice and host transcript example sit before sample entry', () => {
  const { innerHTML } = page({ route: 'import' });
  const intro = innerHTML.split('id="pf-drop"')[1].split('id="pf-slots"')[0];
  assert.match(intro, /Markdown/);
  assert.match(intro, /skips.*&gt;/i);
  assert.match(intro, /transcript/i);
  assert.match(intro, /host/i);
  assert.match(intro, /guest/i);
});

test('the owner can reveal a supplied folder path only on import or storage screens', () => {
  for (const route of ['import', 'privacy']) {
    const changes = { route, storagePath: '~/Documents/<fictional>', user: { role: 'owner' } };
    const { innerHTML } = page(changes);
    assert.match(innerHTML, /<details><summary>Show folder location<\/summary>/);
    assert.match(innerHTML, /Documents\/&lt;fictional&gt;/);
    assert.match(innerHTML, /permissions in Finder/i);
    assert.doesNotMatch(page({ ...changes, user: { role: 'editor' } }).innerHTML, /Show folder location|fictional&gt;/);
    assert.doesNotMatch(page({ ...changes, storagePath: '' }).innerHTML, /Show folder location/);
  }
});

test('long evidence can be expanded and collapsed and resets for the next sample', () => {
  const long = 'A fictional note. '.repeat(30) + '<script>tail</script>';
  const root = page({ profile: { ...state.profile, samples: [long, source], count: 2, sampleWords: [90, 5] } });
  const full = root.querySelector('#pf-full'), excerpt = root.querySelector('#pf-excerpt');
  assert.equal(full.textContent, 'Show full text');
  assert.equal(full.hidden, false);
  assert.doesNotMatch(excerpt.textContent, /tail/);
  full.click();
  assert.equal(full.textContent, 'Collapse');
  assert.equal(full['aria-expanded'], 'true');
  assert.equal(excerpt.textContent, long);
  full.click();
  assert.equal(full['aria-expanded'], 'false');
  assert.doesNotMatch(excerpt.textContent, /tail/);
  root.querySelector('#pf-source').change({ target: { value: '1' } });
  assert.equal(full.hidden, true);
  assert.equal(excerpt.textContent, source);
});

test('a sample removal needs explicit confirmation for the current selection', async () => {
  const calls = [];
  const profile = { ...state.profile, count: 2, samples: ['First.', 'Second.'], sampleIds: ['a', 'b'] };
  const root = page({ profile }, {
    api: async (...args) => calls.push(args), refresh: async () => calls.push('refresh'),
    toast: message => calls.push(message),
  });
  assert.match(root.innerHTML, /Remove this sample/);
  assert.match(root.innerHTML, /corrections.*exports/i);
  const open = root.querySelector('#pf-remove'), confirm = root.querySelector('#pf-delete');
  const detail = root.querySelector('#pf-confirm-sample'), picker = root.querySelector('#pf-source');
  open.click();
  assert.equal(detail.hidden, false);
  root.querySelector('#pf-cancel').click();
  assert.equal(detail.hidden, true);
  open.click();
  picker.change({ target: { value: '1' } });
  assert.equal(detail.hidden, true);
  await confirm.click();
  assert.deepEqual(calls, []);
  open.click();
  await Promise.all([confirm.click(), confirm.click()]);
  assert.deepEqual(calls.slice(0, 2), [['removeSample', { id: 'b' }], 'refresh']);
  assert.match(calls[2], /sample removed/i);
  assert.equal(calls.length, 3);
  assert.doesNotMatch(page({ profile }, { can: () => false }).innerHTML, /pf-remove|pf-delete/);
});

test('scoped invitations are explained before entering writing and in storage', () => {
  for (const route of ['privacy', 'import']) {
    const { innerHTML } = page({ route });
    assert.match(innerHTML, /this audience/i);
    assert.doesNotMatch(innerHTML, /see writing in both workspaces/i);
    assert.match(innerHTML, /one sample/i);
  }
  const upload = page({ route: 'import' }).innerHTML.split('id="pf-drop"')[1].split('</button>')[0];
  assert.match(upload, /skips.*&gt;/i);
});

test('when the selected sample changed, the warning is shown and the owner can cancel', async () => {
  const profile = { ...state.profile, sampleIds: ['stale'] };
  const root = page({ profile }, {
    api: async () => { throw Error('Reopen the profile and select it again.'); },
    refresh: () => assert.fail('a rejected removal must not refresh'),
  });
  root.querySelector('#pf-remove').click();
  await root.querySelector('#pf-delete').click();
  assert.equal(root.querySelector('#pf-source').disabled, false);
  const panel = root.querySelector('#pf-confirm-sample');
  assert.match(panel.querySelector('.pf-error').textContent, /select it again/);
  root.querySelector('#pf-cancel').click();
  assert.equal(panel.hidden, true);
  assert.equal(root.querySelector('#pf-remove').focused, true);
});
