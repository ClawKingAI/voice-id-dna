import test from 'node:test'
import assert from 'node:assert/strict'
import {savedDrafts, checkedDraft, render} from '../studio/desks.js'

const item={original:'<script>old</script>',checked:'Honest copy.',edited:'Revised & ready.',
  id:'abc',saved:'2026-12-24T12:33:12+00:00',revision:2,byOwner:false}
const state={demo:false,register:'essay',contexts:[{id:'essay',label:'Essay'}],drafts:[item],revision:3}
const all=()=>true

test('handoff shows original, checked and manual versions distinctly with safe text',()=>{
  const html=savedDrafts(state,all)
  assert.doesNotMatch(html,/<script>/)
  assert.match(html,/&lt;script&gt;/)
  assert.match(html,/Honest copy\./)
  assert.match(html,/Revised &amp; ready\./)
  assert.match(html,/Revision 2/)
  assert.match(html,/Use original/)
  assert.match(html,/Remove draft/)
})

test('guest has no removal option, unchanged draft has no extra version',()=>{
  const html=savedDrafts({...state,drafts:[{...item,edited:null}]},op=>op==='saveDraft')
  assert.match(html,/Use original/)
  assert.doesNotMatch(html,/Remove draft|Reviewer edits/)
  assert.match(savedDrafts({...state,drafts:[]},all),/No drafts saved/)
})

test('saving is explicit and identifies the local audience',()=>{
  const result={text:'<img>',changes:[]}
  const html=checkedDraft('New',result,{...state,active:[]},all)
  assert.match(html,/Save for review/)
  assert.match(html,/Essay/)
  assert.match(html,/My writing/)
  assert.doesNotMatch(html,/<img>/)
  assert.doesNotMatch(checkedDraft('New',result,{...state,active:[]},()=>false),/Save for review/)
})

function draftScreen(api,can=all){
  const nodes={}
  const find=sel=>nodes[sel]??={querySelector:find,focus(){},scrollIntoView(){},value:'',dataset:{}}
  const root={querySelector:find}
  render(root,{state:{...state,route:'draft',active:[],drafts:[]},can,api,toast(){}})
  return {find,root,submit:()=>find('form').onsubmit({preventDefault(){}})}
}

test('explicit save preserves manual edits, owner deletion clears its confirmation',async t=>{
  const calls=[]
  const {find,submit}=draftScreen(async(op,body)=>{
    calls.push([op,body])
    if(op==='preview') return {text:'Original',changes:[],revision:3,approvedCount:0}
    if(op==='saveDraft') return {draft:{...item,original:'Original',edited:body.edited}}
    if(op==='removeDraft') return {}
    assert.fail(op)
  })
  find('#new-text').value='Original'
  await submit()
  assert.equal(calls.length,1)
  assert.equal(find('#output').value,'Original')
  find('#output').value='Edited in person.'
  const save=find('#save-draft')
  await save.onclick()
  assert.deepEqual(calls[1],['saveDraft',{text:'Original',checked:'Original',edited:'Edited in person.',revision:3}])
  const list=find('#saved-drafts')
  assert.match(list.innerHTML,/Edited in person\./)
  assert.equal(save.disabled,true)
  const remove={target:{closest:()=>({dataset:{remove:item.id}})}}
  const original=globalThis.confirm
  t.after(()=>{if(original===undefined)delete globalThis.confirm;else globalThis.confirm=original})
  globalThis.confirm=()=>false
  await list.onclick(remove)
  assert.equal(calls.length,2)
  globalThis.confirm=()=>true
  await list.onclick(remove)
  assert.deepEqual(calls[2],['removeDraft',{id:item.id}])
  assert.match(list.innerHTML,/No drafts saved/)
  assert.equal(save.disabled,false)
  assert.equal(find('#saved-status').textContent,'')
  assert.equal(find('#output').value,'Edited in person.')
})

test('failed save keeps text and enables retry',async()=>{
  const {find,submit}=draftScreen(async op=>{
    if(op==='preview') return {text:'Revised',changes:[],revision:3,approvedCount:0}
    throw Error('Saved drafts are full.')
  })
  find('#new-text').value='Original'
  await submit()
  await find('#save-draft').onclick()
  assert.equal(find('#output').value,'Revised')
  assert.equal(find('#output').readOnly,false)
  assert.equal(find('#save-draft').disabled,false)
  assert.match(find('#saved-status').textContent,/full/)
})

test('a staff recheck uses the new approval and revision without a page reload',async()=>{
  let revision=3
  const api=async(op,body)=>{
    if(op==='preview')return {text:body.text,changes:[],revision,approvedCount:revision-3}
    if(body.revision!==revision)throw Error('Check this draft again.')
    return {draft:item}
  }
  const {find,submit,root}=draftScreen(api,op=>op==='saveDraft')
  assert.match(root.innerHTML,/An approver decides/)
  find('#new-text').value='Original'
  await submit()
  revision++
  await find('#save-draft').onclick()
  assert.match(find('#saved-status').textContent,/again/)
  await submit()
  assert.match(find('#result').innerHTML,/No matching edits/)
  assert.match(find('#draft-version').textContent,/1 approved · Revision 4/)
  assert.doesNotMatch(find('#draft-help').textContent,/No preferences/)
  await find('#save-draft').onclick()
  assert.match(find('#saved-status').textContent,/Saved for review/)
})
