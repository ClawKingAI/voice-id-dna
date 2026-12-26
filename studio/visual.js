// All artwork is drawn locally. The profile stays on this computer.
export const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[c])
export function highlight(value, phrase) {
  const pos = phrase ? value.toLowerCase().indexOf(phrase.toLowerCase()) : -1
  if(pos < 0) return esc(value)
  return esc(value.slice(0,pos)) + '<del>' + esc(value.slice(pos,pos+phrase.length)) +
    '</del>' + esc(value.slice(pos+phrase.length))
}

const paths = {
  home:'M3 3H11V11H3Z M15 3H21V11H15Z M3 15H11V21H3Z M15 15H21V21H15Z',
  profile:'M3 10V14 M7 6V18 M11 2V22 M15 8V16 M19 5V19 M23 11V13',
  import:'M12 16V3 M7 8L12 3L17 8 M4 13V19Q4 21 6 21H18Q20 21 20 19V13',
  edit:'M16 4L20 8 M5 15L17 3Q18 2 19 3L21 5Q22 6 21 7L9 19L4 20Z M13 20H21',
  review:'M8 5H5Q3 5 3 7V19Q3 21 5 21H19Q21 21 21 19V7Q21 5 19 5H16 M8 3H16V7H8Z M8 14L11 17L17 11',
  draft:'M5 3H15L20 8V21H5Z M14 3V9H20 M9 13H16 M9 17H14',
  compare:'M3 5H10V19H3Z M14 5H21V19H14Z M6 9H7 M17 9H18 M6 12H7 M17 12H18',
  team:'M9 12A4 4 0 1 1 9 4A4 4 0 1 1 9 12 M2 21C2 12 16 12 16 21 M16 5C21 5 21 12 16 12 M18 15Q22 16 22 21',
  privacy:'M4 5L12 2L20 5V11Q20 18 12 22Q4 18 4 11Z M8 12L11 15L16 9',
  menu:'M3 5H21M3 12H21M3 19H21',close:'M5 5L19 19M5 19L19 5',
  logout:'M11 3H4V21H11M10 12H22M17 7L22 12L17 17',
  plus:'M12 5V19 M5 12H19',
  sample:'M5 4H19Q21 4 21 6V16H10L4 21V6Q4 4 5 4Z M8 8H16 M8 12H13',
  check:'M4 12L10 18L20 6', clock:'M12 3A9 9 0 1 0 12 21A9 9 0 1 0 12 3 M12 7V12L16 14'
}
export function icon(name) {
  return `<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name] || paths.profile}"/></svg>`
}

// Two woven ribbons. Their envelope follows the sample word counts.
// Amplitude is relative within an audience, not a test of writing quality.
export function signature(words,register) {
  const list = words.length ? words.slice(-48) : [1]
  const max = Math.max(1,...list)
  const phase = ['customer','social','essay','executive'].indexOf(register)*.73
  const lines = []
  for(let side of [1,-1]){
    for(let j=0;j<29;j++) {
      const f=j/28, a=f-.5
      const path = []
      for(let x=0;x<=660;x+=3){
        const t=x/660, k=t*(list.length-1), i=Math.floor(k)
        const force=(list[i]*(1-k+i)+(list[i+1]||0)*(k-i))/max
        const env=Math.sin(t*Math.PI)**.62
        const theta=13*t - 1.1 + phase + side*a*1.1 + Math.sin(t*6+phase)*.5
        const center=128 + env*14*Math.cos(8*t)
        const height=env*(58+40*force)
        const y=center+side*(Math.sin(theta)*height*(.82+.31*a)+a*(13+env*32))
        path.push(Math.round(y*10)/10)
      }
      lines.push(`<polyline points="${path.map((y,i)=>i*3+','+y).join(' ')}" stroke="${side>0?'#AB9AFF':'#C5FF52'}" stroke-opacity="${.3+.65*f}" stroke-width="1.15"/>`)
    }
  }
  return `<svg class="wave" viewBox="0 0 660 256" fill="none" preserveAspectRatio="none" role="img" aria-label="Illustration shaped by sample lengths">
    <defs><pattern width="22" height="22" patternUnits="userSpaceOnUse" id="grid"><circle cx="2" cy="2" r="1" fill="#fff" opacity=".18"/></pattern></defs>
    <rect width="660" height="256" fill="url(#grid)"/>
    <path d="M0 128H660" stroke="#fff" opacity=".22" stroke-dasharray="3 5"/>
    <g>${lines.join('')}</g></svg>`
}

// A guest code selects its destination. Only the owner can switch workspaces.
export function initialScope(login) {
  return {demo:login.demo ?? true,register:login.register ?? 'customer'}
}
export function workspaceControls({user,demo,contexts,register}) {
  if(user.role!=='owner') {
    const audience=contexts.find(c=>c.id===register)
    return `<div class="shared-scope"><span>${demo?'Demo':'My writing'}</span>
      <strong>${esc(audience.label)}</strong></div>`
  }
  return `<div class="mode" role="group" aria-label="Workspace">
    <button data-space="example" aria-pressed="${demo}">Demo</button>
    <button data-space="writing" aria-pressed="${!demo}">My writing</button></div>`
}

export function reviewPrompt(dirty,can) {
  if(dirty && !can('refresh'))return {
    label:'View review',hint:'Edits saved. An editor or approver can check them for repeated changes.'
  }
  if(dirty)return {label:'Run review',hint:'You have fresh edits. Run a review to find repeated changes.'}
  const decision=can('review')?'You decide which changes to keep.':'An approver decides which changes to keep.'
  return {label:'Record a correction',hint:'Save two different corrections with the same change to get a suggestion. '+decision}
}
