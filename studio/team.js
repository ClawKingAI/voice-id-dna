// The server enforces these permissions. This screen explains them before sharing.
const roles = {
  staff: ['Staff', 'Read samples and history, preview and save drafts, submit corrections and vote in blind comparisons.'],
  editor: ['Editor', 'Staff access, plus import samples, start comparisons, refresh proposals and recommend changes.'],
  creator: ['Creator', 'Editor access, plus approve, reject, defer and undo changes to the writing guide.'],
  executive: ['Executive', 'The same approval and undo rights as a creator, under an executive title.'],
  owner: ['Owner', 'Only the owner can manage access, reset the demo or erase personal writing.'],
};
const inviteRoles = ['staff', 'editor', 'creator', 'executive'];
const roleName = role => roles[role]?.[0] || 'Member';
const actions = {correct: 'Submitted a correction', advise: 'Recommended', review: 'Reviewed', undo: 'Undid a change'};
const decisions = {approve: 'approval', reject: 'rejection', defer: 'deferral'};

function roleRows(selectable, currentRole) {
  const tag = selectable ? 'label' : 'div';
  return inviteRoles.map(role => `
    <${tag} class="tm-option">
      ${selectable ? `<input type="radio" name="role" value="${role}" aria-labelledby="tm-${role}"
        aria-describedby="tm-${role}-scope" ${role === 'staff' ? 'checked' : ''}>` : ''}
      <span><strong id="tm-${role}">${roleName(role)}${['creator','executive'].includes(role) ? ' · Can approve changes' : ''}${role === currentRole ? ' · You' : ''}</strong>
      <span id="tm-${role}-scope">${roles[role][1]}</span></span>
    </${tag}>`).join('');
}

function scopeLabel({ demo, register }, contexts) {
  const label = contexts.find(c => c.id === register)?.label;
  if (typeof demo !== 'boolean' || !label) return 'Unconfirmed access';
  return (demo ? 'Demo' : 'My writing') + ' · ' + label;
}

function invitationLabel(grant, contexts) {
  return roleName(grant.role) + ' · ' + scopeLabel(grant, contexts);
}

function invitation({ state, esc }) {
  const { demo, register, contexts } = state;
  const option = (value, label, current) =>
    `<option value="${esc(value)}"${current === value ? ' selected' : ''}>${esc(label)}</option>`;
  return `<form autocomplete="off">
    <fieldset class="tm-fields">
      <legend>Invite someone</legend>
      <label for="tm-name">Display name</label>
      <input id="tm-name" type="text" name="name" required maxlength="80" autocomplete="off" aria-describedby="tm-name-hint">
      <p id="tm-name-hint">Use a distinct name. It appears beside their editorial activity.</p>
      <div class="tm-selects">
        <label for="tm-space">Workspace
          <select id="tm-space" name="demo" required>
            ${option('true', 'Demo', String(demo))}${option('false', 'My writing', String(demo))}
          </select>
        </label>
        <label for="tm-register">Audience
          <select id="tm-register" name="register" required>
            ${contexts.map(c => option(c.id, c.label, register)).join('')}
          </select>
        </label>
      </div>
      <fieldset class="tm-choices"><legend>Choose a role</legend>${roleRows(true)}</fieldset>
      <p class="tm-error" role="alert" tabindex="-1"></p>
      <div class="tm-summary" aria-live="polite" aria-atomic="true">
        <strong id="tm-summary"></strong><span id="tm-visible"></span>
      </div>
      <button class="btn primary" type="submit" aria-describedby="tm-summary tm-visible">Create invitation</button>
      <p>A one-time code expires in 15 minutes. Nothing is emailed.</p>
    </fieldset>
  </form>`;
}

function accessList() {
  return `<section class="tm-list">
    <div class="tm-bar"><h2>Who has access</h2><button type="button" class="btn" data-reload>Refresh list</button></div>
    <p class="tm-error" role="alert" tabindex="-1"></p>
    <ul aria-live="polite"><li>Checking access…</li></ul>
    <p>Sessions last up to 8 hours. Choose Revoke beside a name to end just that session or cancel its code. Restarting Studio ends all access.</p>
    <p>Each invitation gets one vote per comparison. A new invitation counts as a new participant.</p>
  </section>`;
}

function activity({ state, esc }) {
  const events = (state.history || []).slice(0, 8);
  const audience = state.contexts?.find(c => c.id === state.register)?.label || state.register;
  return `<section class="tm-activity">
    <div class="tm-bar"><h2>Recent editorial activity</h2>
      <span>${state.demo ? 'Demo' : 'My writing'} · ${esc(audience)}</span></div>
    ${events.length ? `<ol>${events.map(entry => {
      const decision = decisions[entry.decision];
      const action = entry.op === 'review' && decision
        ? {approve: 'Approved a change', reject: 'Rejected a change', defer: 'Deferred a change'}[entry.decision]
        : entry.op === 'advise' && decision ? 'Recommended ' + decision : actions[entry.op];
      return `<li><span><strong>${esc(entry.name)}</strong> · ${esc(roleName(entry.role))}</span>
        <span>${esc(action || 'Edited the guide')}</span><time>${esc(entry.time.replace('T', ' '))}</time></li>`;
    }).join('')}</ol>` : '<p>No corrections, recommendations or review decisions recorded here yet.</p>'}
  </section>`;
}

function report(node, message) {
  node.textContent = message;
  node.focus();
}

async function copy(container, value, label) {
  const feedback = container.querySelector('[role=status]');
  try {
    await navigator.clipboard.writeText(value);
    if (container.isConnected) feedback.textContent = label + ' copied.';
  } catch {
    if (container.isConnected) feedback.textContent = 'Clipboard unavailable. Select the ' + label.toLowerCase() + ' and copy it manually.';
  }
}

function handoff(box, grant, ctx, finish) {
  const { name, token } = grant;
  box.innerHTML = `<h2 tabindex="-1">Invitation for ${ctx.esc(name)}</h2>
    <div class="tm-summary"><strong>${ctx.esc(invitationLabel(grant, ctx.state.contexts))}</strong>
      <span>Access is limited to this audience in this workspace.</span></div>
    <p>Use a separate browser profile on this computer while Studio is running.</p>
    <h3>1. Open this local address</h3>
    <code>${ctx.esc(location.origin)}</code>
    <button type="button" class="btn" data-address>Copy address</button>
    <h3>2. Enter the private code</h3>
    <p>Anyone here with this code can sign in once within 15 minutes. Share it privately.
      You can only reveal it on this screen.</p>
    <div data-secret><button type="button" class="btn primary" data-reveal>Reveal code</button></div>
    <p role="status"></p>
    <button type="button" class="btn" data-finish>Finish handoff</button>
    <p>Finishing or leaving removes the code from this screen. If you lose a code, revoke it before inviting again.</p>`;
  box.querySelector('h2').focus();
  box.querySelector('[data-address]').onclick = () => copy(box, location.origin, 'Address');
  box.querySelector('[data-reveal]').onclick = () => {
    const secret = box.querySelector('[data-secret]');
    secret.innerHTML = '<code></code><button type="button" class="btn primary">Copy code</button>';
    secret.querySelector('code').textContent = token;
    const button = secret.querySelector('button');
    button.onclick = () => copy(box, token, 'Code');
    button.focus();
    box.querySelector('[role=status]').textContent = '';
  };
  box.querySelector('[data-finish]').onclick = finish;
}

function manageRoster(page, ctx, checkCode) {
  const section = page.querySelector('.tm-list');
  const list = section.querySelector('ul');
  const error = section.querySelector('.tm-error');
  const reload = section.querySelector('[data-reload]');
  let request = 0;

  async function update() {
    const ticket = ++request;
    reload.disabled = true;
    error.textContent = '';
    try {
      const { members } = await ctx.api('members');
      if (!page.isConnected || ticket !== request) return;
      list.replaceChildren(...members.map(row));
      checkCode(members);
    } catch (err) {
      if (page.isConnected && ticket === request) {
        list.replaceChildren();
        report(error, err.message + ' Refresh the list to check access.');
      }
    } finally {
      if (page.isConnected && ticket === request) reload.disabled = false;
    }
  }

  function row(member) {
    const item = document.createElement('li');
    const self = member.id === ctx.state.user.id;
    const name = ctx.esc(member.name);
    const scope = self ? 'All workspaces and audiences' : scopeLabel(member, ctx.state.contexts);
    item.innerHTML = `<span><strong>${name}${self ? ' · You' : ''}</strong>
      <span>${roleName(member.role)} · ${member.status === 'pending' ? 'Pending' : 'Active'}</span>
      <span>${ctx.esc(scope)}</span></span>`;
    if (self || !ctx.can('revoke')) return item;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'btn';
    button.textContent = 'Revoke';
    button.setAttribute('aria-label', 'Revoke access for ' + member.name + ' · ' + roleName(member.role) + ' · ' + scope);
    button.onclick = () => {
      item.innerHTML = `<div><strong>Revoke access for ${name}?</strong>
        <p>${roleName(member.role)} · ${ctx.esc(scope)}</p>
        <p>This cancels their code or session. Their edits and past votes stay on file.</p>
        <div class="tm-buttons"><button class="btn" type="button">Cancel</button>
        <button class="btn primary" type="button">Confirm revoke</button></div></div>`;
      const [cancel, confirm] = item.querySelectorAll('button');
      cancel.focus();
      cancel.onclick = () => {
        const restored = row(member);
        item.replaceWith(restored);
        restored.querySelector('button').focus();
      };
      confirm.onclick = async () => {
        cancel.disabled = confirm.disabled = true;
        try {
          await ctx.api('revoke', { id: member.id });
          if (!page.isConnected) return;
          ctx.toast('Access revoked.');
          await update();
          if (page.isConnected) reload.focus();
        } catch (err) {
          if (!page.isConnected) return;
          cancel.disabled = confirm.disabled = false;
          report(error, err.message + ' Refresh the list to check access.');
        }
      };
    };
    item.append(button);
    return item;
  }

  reload.onclick = update;
  return update;
}

function manageInvites(page, ctx) {
  const form = page.querySelector('form');
  const box = page.querySelector('.tm-code');
  const error = form.querySelector('.tm-error');
  const field = key => form.elements.namedItem(key);
  const nameField = field('name');
  const fields = form.querySelector('.tm-fields');
  let pending = null;
  const reload = manageRoster(page, ctx, members => {
    if (!pending) return;
    const waiting = members.some(m => m.status === 'pending' && m.id === pending.id);
    if (!waiting) finish(false);
  });

  function selection() {
    const role = field('role').value;
    const space = field('demo').value;
    const register = field('register').value;
    if (!inviteRoles.includes(role) || !['true', 'false'].includes(space)
        || !ctx.state.contexts.some(c => c.id === register)) return null;
    return { role, demo: space === 'true', register };
  }

  function preview() {
    const scope = selection();
    form.querySelector('#tm-summary').textContent = scope
      ? invitationLabel(scope, ctx.state.contexts) : 'Choose a workspace, audience and role.';
    form.querySelector('#tm-visible').textContent = !scope ? '' : scope.demo
      ? 'This code only opens the selected Demo audience. It gives no access to My writing.'
      : 'This person can read the samples, drafts and history you keep in this audience.';
  }
  form.onchange = preview;
  preview();

  function finish(focus = true) {
    window.clearTimeout(pending?.timer);
    pending = null;
    box.replaceChildren();
    box.hidden = true;
    form.reset();
    preview();
    form.hidden = false;
    if (focus) nameField.focus();
  }

  form.onsubmit = async event => {
    event.preventDefault();
    if (fields.disabled || pending) return;
    const name = nameField.value.trim();
    const scope = selection();
    if (!scope) return report(error, 'Choose a workspace, audience and role.');
    if (!name) return report(error, 'Enter a display name.');
    error.textContent = '';
    fields.disabled = true;
    const started = Date.now();
    try {
      const { token, id } = await ctx.api('invite', { name, ...scope });
      if (!page.isConnected) return;
      form.hidden = true;
      box.hidden = false;
      handoff(box, { name, ...scope, token }, ctx, finish);
      const timer = window.setTimeout(() => {
        if (!page.isConnected) return;
        finish(false);
        ctx.toast('The code window has closed.');
        reload();
      }, Math.max(0, 900000 - (Date.now() - started)));
      pending = { id, timer };
      reload();
    } catch (err) {
      if (page.isConnected) {
        report(error, err.message + ' Check the list before creating another invitation.');
        reload();
      }
    } finally {
      if (page.isConnected) fields.disabled = false;
    }
  };
  return reload();
}

export function render(root, ctx) {
  const { state, can } = ctx;
  const manage = can('members') && can('invite');
  root.innerHTML = `<div class="tm-page">
    <div class="tm-scope"><strong>This computer only.</strong>
    ${manage ? 'Share one audience in one workspace. Each person can read the samples, saved drafts and history there.'
      : 'Your access is limited to one audience in one workspace.'}</div>
    <div class="tm-layout">
      <section class="tm-invite panel">
        ${manage ? invitation(ctx) + '<div class="tm-code" hidden></div>'
          : `<h2>Roles and permissions</h2>${roleRows(false, state.user.role)}`}
      </section>
      <div class="tm-aside">
        ${manage ? accessList() : `<section><h2>Signed in as ${ctx.esc(state.user.name)}</h2>
          <div class="tm-summary"><strong>${ctx.esc(invitationLabel(state.user, state.contexts))}</strong>
            <span>You can read samples, saved drafts and activity here.</span></div>
          <p>Your session lasts up to 8 hours or until the owner revokes access or Studio restarts.</p></section>`}
        <p class="tm-owner">${roles.owner[1]} Roles control Studio actions. Anyone using the same computer account may still open the underlying files.</p>
      </div>
    </div>
    ${activity(ctx)}
  </div>`;
  if (manage) return manageInvites(root.querySelector('.tm-page'), ctx);
}
