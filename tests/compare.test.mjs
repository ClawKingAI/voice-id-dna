import test from 'node:test';
import assert from 'node:assert/strict';
import {render, workspace} from '../studio/compare.js';

const item = {id:'one', kind:'sample', brief:'Tea.', drafts:{A:'Tea at noon.', B:'Tea at two.'}};
const context = pair => ({esc:String, can:()=>true, state:{trials:{items:[pair]}}});

// A native RadioNodeList ignores attempts to assign a value that no radio has.
function radios() {
  const choices = ['as_is', 'edited', 'no'].map(value => Object.assign(new EventTarget(), {value}));
  return Object.defineProperty(choices, 'value', {
    get: () => choices.find(c => c.checked)?.value ?? '',
    set: value => { if (choices.some(c => c.value === value)) choices.forEach(c => c.checked = c.value === value); }
  });
}

function ballot() {
  const field = () => Object.assign(new EventTarget(), {focus() {}});
  const controls = {textA:field(), textB:field(), publishA:radios(), publishB:radios(),
    pick:{}, reason:{value:'Clear timing.'}};
  const restore = field(), form = field();
  form.elements = controls;
  form.classList = {contains: name => name === 'ab-vote'};
  form.querySelector = selector => selector.includes('"A"') ? restore : field();
  const root = {querySelector: () => ({querySelector: key => key === 'form' ? form : null}), querySelectorAll: () => []};
  let saved;
  render(root, {...context(item), api: (_, body) => { saved = body; return {id:item.id}; }});
  return {...controls, restore, edit(value) {
    controls.textA.value = value;
    controls.textA.dispatchEvent(new Event('input'));
  }, submit() { form.dispatchEvent(new Event('submit')); return saved; }};
}

test('editing never answers a publication question and keeps only compatible choices', () => {
  const {publishA, edit} = ballot();
  edit('Tea at ten.');
  assert.equal(publishA.value, '');
  publishA.value = 'edited';
  edit('Tea at nine.');
  assert.equal(publishA.value, 'edited');
  edit(item.drafts.A);
  assert.equal(publishA.value, '');
  publishA.value = 'as_is';
  edit('Tea at six.');
  assert.equal(publishA.value, '');
  publishA.value = 'no';
  edit('Tea at seven.');
  assert.equal(publishA.value, 'no');
});

test('Restore text clears that draft’s answer and leaves the other answer alone', () => {
  const {publishA, publishB, edit, restore, textA} = ballot();
  edit('Tea at ten.');
  publishA.value = 'edited';
  publishB.value = 'no';
  restore.dispatchEvent(new Event('click'));
  assert.equal(textA.value, item.drafts.A);
  assert.equal(publishA.value, '');
  assert.equal(publishB.value, 'no');
});

test('all four choices submit the reviewer’s two explicit answers', () => {
  for (const [pick, a, b] of [['A','edited','no'], ['B','no','as_is'], ['tie','edited','as_is'], ['neither','no','no']]) {
    const review = ballot();
    if (a === 'edited') review.edit('Tea at ten.');
    review.publishA.value = a;
    review.publishB.value = b;
    review.pick.value = pick;
    const result = review.submit();
    assert.deepEqual([result.pick, result.reviews.A.publish, result.reviews.B.publish], [pick,a,b]);
  }
});

test('each time caption explains what it measures', () => {
  const review = {ms:320, publish:'as_is', changed:0};
  const result = {pick:'tie', reason:'Both.', reviews:{A:review,B:review}, names:{A:'One',B:'Two'}};
  const html = workspace(context({...item, result}), item.id);
  assert.equal(html.split('Time in text box, including reading').length - 1, 2);
});
