import test from 'node:test';
import assert from 'node:assert/strict';
import { esc } from '../studio/visual.js';
import { render } from '../studio/team.js';

// Exercise form submission and the roster without a browser or real credentials.
const owner = { id: 'owner', name: 'Owner', role: 'owner', status: 'active' };
const staff = { id: 'guest', name: 'Kai <Guest>', role: 'staff', demo: false, register: 'essay' };
const contexts = [{ id: 'essay', label: 'Essay' }, { id: 'executive', label: 'Executive memo' }];
function stub() {
  const children = new Map();
  return {
    isConnected: true, focus() {}, reset() {},
    querySelector(key) {
      if (!children.has(key)) children.set(key, stub());
      return children.get(key);
    },
    replaceChildren(...nodes) { this.rows = nodes; },
    setAttribute(key, value) { this[key] = value; },
    append(button) { this.button = button; },
  };
}
async function setup(t, user = owner) {
  const root = stub(), page = root.querySelector('.tm-page'), form = page.querySelector('form');
  const values = { name: ' Kai <Guest> ', role: 'staff', demo: 'false', register: 'essay' };
  const invites = [], members = [owner];
  form.elements = { namedItem: key => ({ value: values[key] }) };
  const list = page.querySelector('.tm-list').querySelector('ul');
  const handoff = page.querySelector('.tm-code');
  const state = { register: 'essay', demo: false, contexts: user === owner ? contexts : contexts.slice(0,1), user };
  const api = async (op, body) => {
    if (op === 'members') return { members };
    if (op !== 'invite') throw Error('Unexpected call');
    invites.push(body);
    members.push({ ...staff, ...body, status: 'pending' });
    return { id: staff.id, token: 'hidden-code' };
  };
  for (const [key, value] of Object.entries({
    location: { origin: 'http://localhost' }, document: { createElement: stub },
    window: { setTimeout() {}, clearTimeout() {} },
  })) {
    const prior = Object.getOwnPropertyDescriptor(globalThis, key);
    Object.defineProperty(globalThis, key, { value, configurable: true });
    t.after(() => prior ? Object.defineProperty(globalThis, key, prior) : delete globalThis[key]);
  }
  await render(root, { state, api, esc, can: () => user === owner });
  const submit = () => form.onsubmit({ preventDefault() {} });
  return { root, page, form, values, invites, list, handoff, submit, members };
}

test('an invitation starts with the current workspace and audience and the least powerful role', async t => {
  const { root } = await setup(t);
  assert.match(root.innerHTML, /<option value="false" selected>My writing/);
  assert.match(root.innerHTML, /<option value="essay" selected>Essay/);
  assert.match(root.innerHTML, /<option value="executive"[^>]*>Executive memo/);
  assert.match(root.innerHTML, /value="staff"[^>]*checked/);
  assert.doesNotMatch(root.innerHTML, /access to all audiences|both workspaces/);
});

test('changing scope updates the preview, request, code handoff and individual revoke control', async t => {
  const { form, values, submit, invites, list, handoff, members, page } = await setup(t);
  Object.assign(values, { role: 'editor', demo: 'true', register: 'executive' });
  form.onchange();
  const summary = /Editor · Demo · Executive memo/;
  assert.match(form.querySelector('#tm-summary').textContent, summary);
  await submit();
  assert.deepEqual(invites, [{ name: staff.name, role: 'editor', demo: true, register: 'executive' }]);
  assert.match(handoff.innerHTML, summary);
  assert.doesNotMatch(handoff.innerHTML, /hidden-code|<Guest>/);
  assert.match(list.rows[1].innerHTML, /Demo · Executive memo/);
  assert.match(list.rows[1].button['aria-label'], /Demo · Executive memo/);
  assert.equal(list.rows[0].button, undefined);
  members[1] = { ...members[1], status: 'active' };
  members.push({ ...members[1], id: 'another', status: 'pending' });
  await page.querySelector('.tm-list').querySelector('[data-reload]').onclick();
  assert.equal(handoff.hidden, true);
});

test('a writing invitation sends false and never falls back to a different audience', async t => {
  const { submit, values, invites, form } = await setup(t);
  values.register = '';
  await submit();
  assert.equal(invites.length, 0);
  assert.match(form.querySelector('.tm-error').textContent, /audience/);
  values.register = 'essay';
  await submit();
  assert.deepEqual(invites, [{ name: staff.name, demo: false, register: 'essay', role: 'staff' }]);
});

test('guests can identify their single assigned audience and cannot create invitations', async t => {
  const { root } = await setup(t, staff);
  assert.match(root.innerHTML, /Staff · My writing · Essay/);
  assert.match(root.innerHTML, /Kai &lt;Guest&gt;/);
  assert.doesNotMatch(root.innerHTML, /<form|<select|both workspaces|Executive memo|<Guest>/);
});
