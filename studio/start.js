// Keep this invitation independent of the active workspace and its private data.
export const agentPrompt = `Use https://github.com/ClawKingAI/voice-id-dna and follow START-HERE.md.
Ask what I write and which local samples or profile to use.
Build my reusable writing skill privately on this computer.
Use it to draft one piece, show me where you saved it,
and tell me how to use it again. Keep my samples out of chat and Git.`

export function agentStart(state) {
  if (state.user.role !== 'owner') return ''
  return `<section class="start" aria-labelledby="start-title">
    <div class="start-row">
      <div><h2 id="start-title">Write in your voice with AI</h2>
        <p>Paste this prompt into Codex or Claude Code to create your writing skill.
        Use Studio to compare drafts and approve edits.</p></div>
      <div class="actions"><button class="btn primary" id="agent-copy">Copy agent prompt</button>
        <button class="btn" id="agent-view" aria-controls="agent-details" aria-expanded="false">View prompt</button></div>
    </div>
    <div id="agent-status" role="status"></div>
    <div id="agent-details" hidden>
      <textarea id="agent-prompt" aria-label="Prompt for your AI agent" readonly rows="5" spellcheck="false"></textarea>
      <p>Only these instructions are copied. Your samples stay out of the prompt.
      Already built a profile? In Writing profile, choose Download profile JSON and give your agent the file’s local path.</p>
    </div>
  </section>`
}

export function bindStart(root,write=text=>navigator.clipboard.writeText(text)) {
  const copy=root.querySelector('#agent-copy')
  if(!copy)return
  const view=root.querySelector('#agent-view')
  const info=root.querySelector('#agent-status')
  const details=root.querySelector('#agent-details')
  const prompt=root.querySelector('#agent-prompt')
  prompt.value=agentPrompt
  function show(open){
    details.hidden=!open
    view.textContent=open?'Hide prompt':'View prompt'
    view.setAttribute('aria-expanded',String(open))
  }
  view.onclick=()=>{info.textContent='';show(details.hidden)}
  copy.onclick=async()=>{
    try{
      await write(agentPrompt)
      info.textContent='Copied. Paste into your AI agent. No writing samples were copied.'
    }catch{
      show(true)
      prompt.focus()
      prompt.select()
      info.textContent='Copy the selected prompt, then paste it into your AI agent.'
    }
  }
}
