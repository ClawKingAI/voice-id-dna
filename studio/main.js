import {icon,esc,signature,highlight,initialScope,workspaceControls,reviewPrompt} from './visual.js'
import {agentStart,bindStart} from './start.js'
import {render as desk} from './desks.js'
import {render as profile} from './profile.js'
import {render as team} from './team.js'
import {render as compare} from './compare.js'

const app=document.querySelector('#app')
const titles={home:'Voice studio',profile:'Writing profile',import:'Import writing',edit:'Corrections',
  draft:'Draft preview',review:'Weekly review',compare:'Blind comparison',privacy:'Privacy & storage',team:'Team access'}
const labels={home:'Overview',profile:'Writing profile',edit:'Corrections',draft:'Draft preview',
  review:'Weekly review',compare:'Blind comparison',privacy:'Privacy & storage',team:'Team access'}
const routes={home,profile,import:profile,privacy:profile,edit:desk,draft:desk,review:desk,team,compare}
const brand=`<div class="brand"><img src="/media/mark.svg" width="43" height="43" alt="">Voice ID DNA</div>`
const stored=sessionStorage
let session=stored.session || '', last, turn=0, timer
const current=()=>location.pathname.slice(1)||'home'

function toast(message) {
  clearTimeout(timer)
  const status=document.querySelector('#toast')
  status.textContent=message
  timer=setTimeout(()=>status.textContent='',4500)
}

async function call(op,body) {
  const res=await fetch('/api/'+op,{method:'POST',headers:{
    'Content-Type':'application/json','X-Studio':session},body:JSON.stringify(body)})
  const value=await res.json()
  if(!res.ok){
    if(res.status===403 && op!=='login'){
      signIn('Session ended. Request a new code or relaunch the app.')
    }
    throw Error(value.error)
  }
  return value
}
function menu(on) {
  const nav=document.querySelector('#drawer')
  if(!nav) return
  app.classList.toggle('open',on)
  const opener=document.querySelector('#menu')
  opener.setAttribute('aria-expanded',String(on))
  document.querySelector('main').inert=on
  if(on) nav.querySelector('#close').focus()
  else opener.focus()
}

function signIn(error=''){
  ++turn
  last=null
  session=''
  stored.clear()
  app.className=''
  app.innerHTML=`<div class="welcome"><div class="panel">${brand}
    <h1>Open Studio</h1><p>Enter a one-time code from the studio owner on this computer. If you own this studio, reopen the app to start a session.</p>
    <form><label for="code">Access code</label>
    <input id="code" type="password" autocomplete="off" required>
    <button class="btn primary">Enter studio</button></form>
    <p role="alert">${esc(error)}</p></div></div>`
  app.querySelector('form').onsubmit=e=>{
    e.preventDefault()
    start(document.querySelector('#code').value.trim())
  }
}

function page(state) {
  const {route,demo,user,register,contexts,permissions,queue}=state
  const nav=k=>`<button data-go="${k}" ${k===route?'aria-current="page"':''}>${icon(k)}${labels[k]}${k==='review'&&queue.length?`<b>${queue.length}</b>`:''}</button>`
  const options=contexts.map(c=>`<option value="${c.id}" ${c.id===register?'selected':''}>${esc(c.label)}</option>`).join('')
  app.className='shell'
  app.innerHTML=`<header class="phone">${brand}<button id="menu" class="btn" aria-controls="drawer" aria-expanded="false">${icon('menu')} Menu</button></header>
    <button aria-label="Close menu" id="shade" tabindex="-1"></button>
    <aside id="drawer"><div class="side-title">${brand}<button id="close" aria-label="Close menu">${icon('close')}</button></div>
    <nav aria-label="Studio">
      <h2>Workspace</h2>${nav('home')}${nav('profile')}${nav('draft')}
      <h2>Learning</h2>${nav('edit')}${nav('review')}${nav('compare')}
      <h2>Manage</h2>${nav('team')}${nav('privacy')}
    </nav>
    <div class="identity"><div class="avatar">${esc(user.name.slice(0,1).toUpperCase())}</div>
    <div><strong>${esc(user.name)}</strong><small>${user.role==='owner'?'Local account':esc(user.role)}</small></div>
    <button id="logout" title="Sign out" aria-label="Sign out">${icon('logout')}</button></div></aside>
    <main><div class="utility">${workspaceControls(state)}
      <button class="security" data-go="privacy">${icon('privacy')}<span>Local only</span></button></div>
    <div id="body"><div class="headline"><h1 tabindex="-1">${titles[route]}</h1>
    <div class="actions">
    ${contexts.length===1 || ['privacy','team','import'].includes(route)?'':`<select id="context" aria-label="Audience">${options}</select>`}
    ${permissions.includes('import') && !['import','privacy','team'].includes(route)?`<button class="btn primary" data-go="import">${icon('plus')}Import writing</button>`:''}
    </div></div>
    <div id="surface"></div></div></main>`
  document.querySelector('#menu').onclick=()=>menu(true)
  for(const el of document.querySelectorAll('#shade,#close')) el.onclick=()=>menu(false)
  document.querySelector('#logout').onclick=async()=>{
    if(!confirm('Sign out of this window? An owner must reopen the app to sign in again.')) return
    await call('logout',{})
    signIn()
  }
  const picker=document.querySelector('#context')
  if(picker) picker.onchange=()=>switchContext(picker.value,route)
  return document.querySelector('#surface')
}

async function show(route,register,demo,transition='push'){
  const seq=++turn
  try{
    const api=(op,body={})=>call(op,{register,demo,...body})
    const state={...await api('state'),route}
    if(seq!==turn) return
    const path=route==='home'?'/':'/'+route
    if(transition==='push'){
      document.querySelector('#toast').textContent=''
      if(location.pathname!==path) history.pushState(null,'',path)
    }
    stored.register=register
    stored.demo=String(demo)
    last=state
    document.title=titles[route]+' · Voice ID DNA'
    const root=page(state)
    const ctx={state,api,refresh:()=>show(route,register,demo,'refresh'),toast,go,esc,icon,
      can:op=>state.permissions.includes(op),switchContext}
    await routes[route](root,ctx)
    if(transition!=='refresh'){
      scrollTo(0,0)
      document.querySelector('h1')?.focus({preventScroll:true})
    }
    return state
  }catch(e){
    toast(e.message || 'Unable to open the studio.')
    if(!last && session) app.innerHTML=`<div class="boot" role="alert">${esc(e.message)} <button class="btn" id="retry">Retry</button></div>`
    const retry=document.querySelector('#retry')
    if(retry) retry.onclick=()=>location.reload()
    throw e
  }
}
const go=route=>show(route,last.register,last.demo)
const switchContext=(reg,route)=>show(route,reg,last.demo)
app.onclick=e=>{
  const item=e.target.closest('[data-go],[data-space],[data-context]')
  if(!item) return
  if(item.dataset.go) go(item.dataset.go)
  else if(item.dataset.context) switchContext(item.dataset.context,'home')
  else {
    const demo=item.dataset.space==='example'
    if(demo!==last.demo) show(['import','privacy'].includes(last.route)?last.route:'home',last.register,demo)
  }
}
addEventListener('keydown',e=>{if(e.key==='Escape'&&app.classList.contains('open')) menu(false)})
addEventListener('popstate',()=>{if(session&&last) go(current())})
addEventListener('unhandledrejection',e=>toast(e.reason?.message||'Could not finish that action.'))
addEventListener('pageshow',e=>{if(e.persisted) location.reload()})
async function start(code) {
  if(code) {
    try{
      const login=await call('login',{token:code})
      session=login.session
      const scope=initialScope(login)
      stored.clear()
      stored.register=scope.register
      stored.demo=String(scope.demo)
      stored.session=session
    }catch{signIn('This code is invalid, expired or already used.');return}
  }
  if(!session){signIn();return}
  await show(current(),stored.register||'customer',stored.demo!=='false','initial')
}

function home(root,{state:s,can}) {
  const {profile:p,register,contexts,queue,active,edits}=s
  const context=contexts.find(c=>c.id===register)
  const sample=p.samples[0]
  const head=queue[0]
  const prompt=reviewPrompt(s.dirty,can)
  const edit=head && edits.find(e=>e.line===head.evidence[0])
  const audience={customer:'Customer messages',essay:'Essays',executive:'Executive memos',social:'Social posts'}
  const hero=`<section id="fingerprint">
    <div class="waveplace">${signature(p.sampleWords,register)}</div>
    <div class="print-copy">
    <div class="eyebrow">${icon('profile')} Writing signature</div>
    <h2>${audience[context.id]}</h2>
    ${sample ? `<p>${p.count} sample${p.count===1?'':'s'} <i>·</i> ${p.words.toLocaleString()} words <i>·</i> ${p.signals[0].value} words per sentence</p>`
      : '<p>Start with an original piece for this audience.</p>'}
    <button class="btn accent" data-go="${sample||!can('import')?'profile':'import'}">${sample?'Explore profile':can('import')?'Add a sample':'View profile'}</button>
    </div><div class="print-caption">${s.demo?'Fictional studio':'My writing'} &nbsp; / &nbsp; ${String(contexts.indexOf(context)+1).padStart(2,'0')}</div></section>`
  const desk=`<section id="inbox" class="panel"><div class="row"><h2>Weekly review</h2><span class="count">${queue.length} pending</span></div>
    ${edit?`<p class="explain">You ${head.new?'changed this phrase':'cut this phrase'} in ${head.support} separate edits.</p>
      <div class="excerpt"><div class="eyebrow">Original</div><p>${highlight(edit.before,head.old)}</p>
      <div class="eyebrow">Your correction</div><p>${esc(edit.after)}</p></div>`:
    `<p class="explain">${!s.dirty&&active.length?'Your approved preferences are ready to try on a different draft.':prompt.hint}</p>`}
    <div class="actions">
      <button class="btn primary" data-go="${head||s.dirty?'review':active.length?'draft':'edit'}">${head?'View suggestions':!s.dirty&&active.length?'Try a new draft':prompt.label}</button>
      <button class="btn" data-go="${head||s.dirty?'edit':'review'}">${head||s.dirty?'Corrections':'Weekly review'}</button>
    </div></section>`
  root.innerHTML=agentStart(s)+hero+`<div class="overview">${desk}<div class="audiences panel">
    <div class="row"><h2>${contexts.length===1?'Shared audience':'Audiences'}</h2><span class="eyebrow">Samples</span></div>
    ${contexts.map(c=>`<button data-context="${c.id}" aria-pressed="${register===c.id}">
      <span>${audience[c.id]}</span><span class="bars" aria-hidden="true">${histogram(c)}</span><strong>${c.count}</strong></button>`).join('')}
    <p>${contexts.length===1?'Your invitation covers this audience only.':'Each audience has its own profile and editing preferences.'}</p></div></div>
    <div class="tip">${icon('privacy')}<span>${s.user.role!=='owner'?'This is a shared audience. The owner and others invited to it can read saved work.':s.demo?'The demo uses fictional writing. Choose My writing for your own samples.':'Files stay on this device. Local copies are unencrypted.'}</span></div>`
  bindStart(root)
  root.querySelector('[aria-pressed=true][data-context]').onclick=e=>{e.stopPropagation();go('profile')}
}
function histogram(c) {
  const values=c.sampleWords.slice(-18)
  const max=Math.max(1,...values)
  const bars=values.map((n,i)=>{
    const y=2+Math.round(20*n/max)
    return `<rect x="${(i+.5)*72/values.length-1.8}" y="${12-y/2}" width="3.6" height="${y}" rx="1.8"/>`
  })
  return `<svg viewBox="0 0 72 24"><title>Relative sample lengths in words</title>${bars.join('')}</svg>`
}
const code=location.hash.slice(1)
if(code) history.replaceState(null,'',location.pathname)
start(code)
