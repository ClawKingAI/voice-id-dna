// Run with node --test demo/test.cjs. This exercises the page script in a
// minimal DOM harness. Browser layout and assistive technology need separate QA.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const read = path => readFileSync(join(__dirname,path),'utf8');
const source = () => read('index.html');

function page(){
  const html=source();
  const nodes=Object.fromEntries([...html.matchAll(/ id="([\w-]+)"/g)].map(([,key]) =>
    [key, {addEventListener(type,fn){this[type]=fn}, focus(){this.focused=true}, scrollIntoView(){this.revealed=true},
      setAttribute(k,v){this[k]=String(v)}}]));
  // Populate the authored initial DOM, including native hidden attributes.
  for(const [,id,attrs,text] of html.matchAll(/ id="([\w-]+)"([^>]*)>([^<]*)/g)){
    nodes[id].textContent=text;
    nodes[id].hidden=attrs.includes('hidden');
  }
  const script=html.match(/<script>([\s\S]+?)<\/script>/)[1];
  vm.runInNewContext(script,{document:{getElementById:key=>nodes[key]}},
    {filename:'voice-demo.js',timeout:250});
  return nodes;
}

test('offline assets, accessible feedback and no persistence',()=>{
  const html=source();
  assert.match(html,/src="..\/media\/mark.svg"/);
  assert.match(read('../media/mark.svg'),/Voice ID DNA/);
  assert.match(html,/aria-live="polite"/);
  assert.doesNotMatch(html,/https?:|fetch\(|localStorage|sessionStorage|innerHTML|<form|XMLHttpRequest/);
  assert.match(html,/fictional/i);
  assert.match(html,/:focus-visible/);
  const evidence=read('../examples/edits.jsonl').trim().split('\n').slice(0,3).map(JSON.parse);
  for(const item of evidence) assert.ok(html.includes(item.after.split('.')[0]));
});

test('each audience has distinct copy and preserves the pickup condition',()=>{
  const ui=page(), drafts=new Set();
  for(const key of ['customer','essay','executive','social']){
    ui[key].click();
    drafts.add(ui.draft.textContent);
    assert.equal(ui[key]['aria-pressed'],'true');
    assert.match(ui.draft.textContent,/email/i);
    assert.match(ui.draft.textContent,/kiln/i);
    assert.doesNotMatch(ui.draft.textContent,/July|guarantee/i);
  }
  assert.equal(drafts.size,4);
});

test('approval flags only customer copy, preserves the original and supports undo',()=>{
  const ui=page();
  const first=ui.draft.textContent;
  assert.equal(ui.suggestion.hidden,true);
  ui.approve.click();
  assert.equal(ui.undo.focused,true);
  assert.equal(ui.suggestion.revealed,true);
  assert.equal(ui.suggestion.hidden,false);
  assert.equal(ui.draft.textContent,first);
  assert.doesNotMatch(ui.revised.textContent,/excited/);
  assert.match(ui.revised.textContent,/wait for a pickup email/i);
  ui.social.click();
  assert.equal(ui.suggestion.hidden,true);
  ui.customer.click();
  assert.equal(ui.suggestion.hidden,false);
  ui.undo.click();
  assert.equal(ui.suggestion.hidden,true);
  assert.equal(ui.approve.focused,true);
  assert.equal(ui.draft.textContent,first);
});

test('review from another context returns to customer, rejection and reset stay inert',()=>{
  const ui=page();
  ui.essay.click();
  ui.reject.click();
  assert.equal(ui.customer['aria-pressed'],'true');
  assert.equal(ui.suggestion.hidden,true);
  assert.match(ui.status.textContent,/rejected/i);
  ui.undo.click();
  ui.executive.click();
  ui.approve.click();
  assert.equal(ui.suggestion.hidden,false);
  ui.source.open=true;
  ui.reset.click();
  assert.equal(ui.source.open,false);
  assert.equal(ui.suggestion.hidden,true);
  assert.equal(ui.undo.hidden,true);
  assert.equal(ui.choices.hidden,false);
  assert.equal(ui.customer['aria-pressed'],'true');
});
