import {esc, highlight, icon} from './visual.js'

const example = "We're excited to announce your speckled pitcher is ready. Pick it up at your earliest convenience."
const local = s => s.demo ? 'Use fictional writing in the demo.' : 'Edits are saved unencrypted on this device.'
const note = s => `<p class="desk-note">${local(s)} People with access to this audience in this workspace can read saved work.</p>`
const pair = (edit,rule) => `<div class="pair">
  <div><span class="eyebrow">Original draft</span><p>${highlight(edit.before,rule?.old)}</p></div>
  <div><span class="eyebrow">Your correction</span><p>${esc(edit.after)}</p></div></div>`
const ruleName=r=>r.new?`Prefer “${esc(r.new)}” to “${esc(r.old)}”`:`Remove “${esc(r.old)}”`
const demoText=s=>s.demo && s.register==='customer'?example:''
const unique=edits=>edits.filter((e,i)=>i===edits.findIndex(x=>x.before===e.before && x.after===e.after))
const previewResult=(text,data)=>`<div class="pair">
  <div><span class="eyebrow">New original</span><p>${highlight(text,data.changes[0]?.old)}</p></div>
  <div><span class="eyebrow">With approved edits</span><p>${esc(data.text)||'All words removed. Review this preference.'}</p></div></div>`

function corrections(s) {
  const list=unique(s.edits).reverse()
  return `<form class="panel box" id="correction" autocomplete="off" spellcheck="false">
    <h2>Teach one change</h2>
    <p>Save the same edit in two distinct passages to propose a preference. A person reviews it before it takes effect.</p>${note(s)}
    <div class="pair fields">
    <label for="before">Original draft<textarea id="before" rows="5" required placeholder="Paste the passage you changed."></textarea></label>
    <label for="after">Your correction<textarea id="after" rows="5" required placeholder="Write the version you would send."></textarea></label></div>
    <div class="actions"><button class="btn primary" type="submit">Save correction</button>
      ${s.demo?'<button type="button" id="sample" class="btn">Fill example</button>':''}
      <button class="btn" type="button" data-go="review">Weekly review</button></div></form>
    <h2 class="desk-title">Saved corrections <span class="count">${list.length}</span></h2>
    ${list.slice(0,50).map(e=>`<div class="panel box saved">${pair(e)}</div>`).join('')||'<p>No edits for this audience yet.</p>'}
    ${list.length>50?'<p>Showing the latest 50 distinct pairs.</p>':''}`
}

function exampleEdit(s){
  const n=unique(s.edits).length
  const topic=['the cobalt vase','the serving tray','the striped cup','the blue planter'][n%4]
  const time=n>=4?' on order '+(n+10):''
  return [`We’re happy to share ${topic}${time} is in stock.`,`The ${topic.slice(4)}${time} is in stock.`]
}

function rulePanel(s,r,i,can){
  const evidence=[...r.evidence].reverse().map(n=>s.edits.find(e=>e.line===n)).filter(Boolean)
  const conflicts=r.conflicts.map(n=>s.edits.find(e=>e.line===n)).filter(Boolean)
  const direct=can('review')
  const decisions=direct?['Approve','Defer','Reject']:can('advise')?['Approve','Reject']:[]
  const advice=s.advice.filter(a=>a.id===r.id)
  const labels={approve:'approval',reject:'rejection',defer:'deferral'}
  return `<article class="box panel suggestion" id="rule-${r.id}">
    <div class="row"><span class="eyebrow">${r.deferred?'Deferred':'Proposed preference'} · ${String(i+1).padStart(2,'0')}</span>
    <span class="count">${r.support} distinct edits</span></div><h2>${ruleName(r)}</h2>
    ${evidence.length?pair(evidence[0],r):''}
    ${evidence.length>1?`<details><summary>See ${evidence.length-1} more example${evidence.length>2?'s':''}</summary>
      ${evidence.slice(1).map(e=>pair(e,r)).join('')}</details>`:''}
    ${conflicts.length?`<h3>Approval blocked by a saved exception</h3>${conflicts.map(e=>pair(e,r)).join('')}`:''}
    ${advice.map(a=>`<p>${esc(a.name)} recommends ${labels[a.decision]}.</p>`).join('')}
    <div class="actions">${decisions.map((d,j)=>`<button id="${d.toLowerCase()}-${r.id}" data-choice="${d.toLowerCase()}" data-id="${r.id}"
       ${!j&&r.conflicts.length?'disabled':''} class="btn ${j?'':'primary'}">${direct?d:'Recommend '+labels[d.toLowerCase()]}</button>`).join('')}
       ${!decisions.length?'Only editors and approvers can review these suggestions.':''}</div></article>`
}
export function reviewOrder(rules) {
  return rules.map((r,i)=>({...r,number:i+1})).sort((a,b)=>Number(a.deferred)-Number(b.deferred))
}
function review(s,can) {
  const pending=reviewOrder(s.queue)
  return `<div class="row review-top"><p>${s.demo?'Demo edits stay separate from your writing.':'Studio checks every Monday at 9 am local time while open, or when you return.'}
      Only approved wording changes the next preview.</p>
    ${can('refresh')?'<button class="btn" id="scan">Run review now</button>':''}</div>
    <div id="try-new"></div>
    ${pending.map(r=>rulePanel(s,r,r.number-1,can)).join('')||`<section class="panel box"><h2>${s.dirty?'New edits to check':'No pending suggestions'}</h2>
    <p>${s.dirty?(can('refresh')?'Run a review to look for repeated changes.':'An editor or approver can check the saved corrections.'):'A suggestion needs the same change in at least two different corrections.'}</p>
    <button class="btn" data-go="edit">Record a correction</button></section>`}
    <section class="panel box active"><div class="row"><h2>Approved preferences</h2><span class="eyebrow">Revision ${s.revision}</span></div>
    ${s.active.map(r=>`<p class="accepted">${icon('check')}${ruleName(r)} ${r.conflicts.length?' · Conflict with a saved final. Check before use.':''}</p>`).join('')||
      '<p>None active for this audience.</p>'}
    <div class="actions"><button class="btn primary" data-go="draft">Try a new draft</button>
    ${s.canUndo&&can('undo')?'<button class="btn" id="undo">Undo last approval</button>':''}</div></section>`
}

const audience=s=>esc(s.contexts.find(c=>c.id===s.register)?.label)
const scope=s=>`${s.demo?'Demo':'My writing'} · ${audience(s)}`

function draftHelp(count,can) {
  if(count)return 'Preview the effect of approved edits on a different piece. Check names, facts and quotations before using the result.'
  return can('review')?'No preferences are active here. Approve a suggestion in Weekly review to change the preview.'
    :'No preferences are active here. An approver decides which suggestions affect this audience.'
}
const draftVersion=(count,revision)=>`${count} approved · Revision ${revision}. Each audience has a separate set of preferences.`

function draft(s,can){
  return `<section class="panel box"><h2>Try a new draft</h2>
    <p id="draft-help">${draftHelp(s.active.length,can)}</p>
    <form id="preview" autocomplete="off" spellcheck="false">
      <label for="new-text">Draft to check</label>
      <textarea required id="new-text" rows="5" placeholder="Paste a fresh draft here.">${esc(demoText(s))}</textarea>
      <p class="desk-note">Previews stay unsaved unless you choose Save for review. ${local(s)}</p>
      <div class="actions"><button class="btn primary" type="submit">Apply approved edits</button>
      <button type="button" class="btn" data-go="review">Weekly review</button></div>
    </form></section>
    <section id="result" class="panel box" aria-live="polite" hidden></section>
    <div class="tip">${icon('profile')}<span id="draft-version">${draftVersion(s.active.length,s.revision)}</span></div>
    <section id="saved-drafts" aria-labelledby="saved-title">${savedDrafts(s,can)}</section>`
}

export function checkedDraft(text,data,s,can) {
  const n=data.changes.reduce((a,c)=>a+c.count,0)
  const title=n?`${n} edit${n===1?'':'s'} applied`:data.approvedCount?'No matching edits':`No approved preferences for ${audience(s)} yet`
  return `<h2>${title}</h2>${previewResult(text,data)}
    <label for="output">Your editable version</label>
    <textarea id="output" rows="4" spellcheck="false" autocomplete="off"></textarea>
    ${can('saveDraft')?`<p class="desk-note" id="draft-notice">Save the original, checked version and your edits on this device.
      Anyone with access to <strong>${scope(s)}</strong> can read them here. Files are unencrypted.</p>`:''}
    <div class="actions">
    ${can('saveDraft')?'<button class="btn primary" id="save-draft" aria-describedby="draft-notice">Save for review</button>':''}
    <button class="btn" id="copy">Copy draft</button>
    <button data-go="compare" class="btn">Blind comparison</button></div>
    <p role="status" id="saved-status"></p>`
}

function savedItem(d,can){
  const title=d.original.trim().replace(/\s+/g,' ')
  const short=title.length>72?title.slice(0,72)+'…':title
  const date=new Date(d.saved).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})
  return `<details class="handoff panel">
    <summary><span class="handoff-meta">${d.byOwner?'Owner':'Guest'} · ${esc(date)} · Revision ${d.revision}</span>
      <strong>${esc(short)}</strong></summary>
    <div class="handoff-body">
      <div class="pair">
        <div><span class="eyebrow">Original draft</span><p>${esc(d.original)}</p></div>
        <div><span class="eyebrow">Checked version</span><p>${esc(d.checked)||'All words removed.'}</p></div>
      </div>
      ${d.edited===null?'':`<div class="manual"><span class="eyebrow">Reviewer edits</span><p>${esc(d.edited)||'All words removed.'}</p></div>`}
      <div class="actions"><button class="btn" data-reuse="${esc(d.id)}">Use original</button>
        ${can('removeDraft')?`<button class="btn" data-remove="${esc(d.id)}">Remove draft</button>`:''}</div>
    </div></details>`
}

export function savedDrafts(s,can) {
  const drafts=s.drafts||[]
  return `<h2 id="saved-title" class="desk-title" tabindex="-1">Saved for review <span class="count">${drafts.length}</span></h2>
    <p class="desk-note">${drafts.length?`These copies keep the edits from the day you saved them. Use the original to check against today’s preferences.`:`No drafts saved in ${scope(s)} yet.`}</p>
    ${drafts.map(d=>savedItem(d,can)).join('')}`
}

function bindSaved(root,{api,toast,state,can},field,result){
  const list=root.querySelector('#saved-drafts')
  let drafts=state.drafts||[]
  const update=next=>{
    drafts=next
    list.innerHTML=savedDrafts({...state,drafts},can)
  }
  list.onclick=async e=>{
    const button=e.target.closest('button')
    if(!button || button.disabled)return
    const {reuse,remove}=button.dataset
    const item=drafts.find(d=>d.id===(reuse||remove))
    if(!item)return
    if(reuse){
      if((!result.hidden || (field.value && field.value!==demoText(state))) &&
         !confirm('Replace the current draft and preview with this saved original?'))return
      field.value=item.original
      result.hidden=true
      field.focus()
      return
    }
    if(!can('removeDraft') || !confirm('Remove this saved draft and its versions for everyone in this audience? This cannot be undone.'))return
    button.disabled=true
    try{
      await api('removeDraft',{id:remove})
      update(drafts.filter(d=>d.id!==remove))
      const save=result.querySelector('#save-draft')
      if(save?.dataset.saved===remove){
        delete save.dataset.saved
        save.disabled=false
        result.querySelector('#saved-status').textContent=''
      }
      list.querySelector('#saved-title').focus()
      toast('Saved draft removed.')
    }catch(error){toast(error.message)}
    finally{button.disabled=false}
  }
  return item=>update([item,...drafts])
}

function bindResult(result,{api,toast},text,data,add){
  const output=result.querySelector('#output')
  output.value=data.text
  result.querySelector('#copy').onclick=async()=>{
    try{await navigator.clipboard.writeText(output.value);toast('Draft copied.')}
    catch{output.select();toast('Text selected. Copy it using your keyboard.')}
  }
  const save=result.querySelector('#save-draft')
  if(!save)return
  const status=result.querySelector('#saved-status')
  output.oninput=()=>{delete save.dataset.saved;save.disabled=false;status.textContent=''}
  save.onclick=async()=>{
    save.disabled=true
    output.readOnly=true
    try{
      const {draft}=await api('saveDraft',{text,checked:data.text,edited:output.value,revision:data.revision})
      save.dataset.saved=draft.id
      add(draft)
      status.textContent='Saved for review. Reopen it below in this audience’s Draft preview.'
    }catch(error){save.disabled=false;status.textContent=error.message}
    finally{output.readOnly=false}
  }
}

function bindDraft(root,ctx) {
  const field=root.querySelector('#new-text'), result=root.querySelector('#result')
  const add=bindSaved(root,ctx,field,result)
  field.oninput=()=>{result.hidden=true}
  root.querySelector('form').onsubmit=async e=>{
    e.preventDefault()
    const text=field.value
    const data=await ctx.api('preview',{text})
    if(field.value!==text)return
    root.querySelector('#draft-help').textContent=draftHelp(data.approvedCount,ctx.can)
    root.querySelector('#draft-version').textContent=draftVersion(data.approvedCount,data.revision)
    result.innerHTML=checkedDraft(text,data,ctx.state,ctx.can)
    bindResult(result,ctx,text,data,add)
    result.hidden=false
    result.scrollIntoView({block:'nearest'})
  }
}

async function decide(root,ctx,button){
  const {api,state:s,refresh,toast,can}=ctx
  const {id,choice:decision}=button.dataset
  const op=can('review')?'review':'advise'
  await api(op,{decision,id,revision:s.revision,candidate:s.candidate})
  const next=await refresh()
  if(!next) return
  if(op==='advise'){toast('Recommendation saved. An approver decides.');return}
  const test=demoText(next)
  const newDraft=test && decision==='approve'?await api('preview',{text:test}):null
  const target=document.querySelector('#try-new')
  if(!target)return
  const msg={approve:'Preference approved',defer:'Saved for later',reject:'Suggestion rejected'}
  target.innerHTML=`<section class="box panel proof"><div class="row"><h2>${msg[decision]}</h2>
    <span class="eyebrow">Revision ${next.revision}</span></div>
    ${newDraft?`<p>Here’s the result on a different customer message.</p>${previewResult(test,newDraft)}`:''}
    <div class="actions"><button class="btn primary" data-go="draft">Try a new draft</button>
    ${next.canUndo&&decision==='approve'?'<button class="btn" id="undo-here">Undo last approval</button>':''}</div></section>`
  const undo=target.querySelector('#undo-here')
  if(undo)undo.onclick=()=>document.querySelector('#undo').click()
  target.scrollIntoView({block:'nearest'})
}
export function render(root,ctx){
  const {api,state:s,refresh,toast,can,go}=ctx
  root.innerHTML=`<div class="desk">${s.route==='edit'?corrections(s):s.route==='review'?review(s,can):draft(s,can)}</div>`
  if(s.route==='draft'){bindDraft(root,ctx);return}
  const form=root.querySelector('#correction')
  if(form)form.onsubmit=async e=>{
    e.preventDefault()
    const button=form.querySelector('[type=submit]')
    button.disabled=true
    try{
      await api('correct',{before:form.querySelector('#before').value,after:form.querySelector('#after').value})
      if(can('refresh')){
        await api('refresh')
        await go('review')
      }else await refresh()
      toast('Correction saved for this audience.')
    }finally{button.disabled=false}
  }
  root.addEventListener('click',async e=>{
    const button=e.target.closest('button')
    if(!button || button.disabled || (!button.dataset.choice && !['sample','scan','undo'].includes(button.id)))return
    button.disabled=true
    try{
      if(button.id==='sample'){
        const [before,after]=exampleEdit(s)
        form.querySelector('#before').value=before
        form.querySelector('#after').value=after
      }else if(button.id==='undo'){
        await api('undo',{revision:s.revision})
        await refresh()
        scrollTo(0,0)
        toast('Previous preferences restored. Check a fresh draft.')
      }else if(button.id==='scan'){
        await api('refresh')
        await refresh()
        toast('Review updated from saved corrections.')
      }else await decide(root,ctx,button)
    }catch(err){toast(err.message)}
    finally{button.disabled=false}
  })
}
