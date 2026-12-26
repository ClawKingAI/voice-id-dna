import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {agentPrompt,agentStart,bindStart} from '../studio/start.js'

const read = name=>readFileSync(new URL('../'+name, import.meta.url),'utf8')
test('the first README example and the app give the same portable prompt',()=>{
  const md=read('README.md')
  const first=md.match(/\x60{3}text\n([^\x60]+)\n\x60{3}/)
  assert.ok(first && first.index<md.indexOf('![',0))
  assert.equal(first[1],agentPrompt)
  assert.match(agentPrompt,/https:\/\/github\.com\/ClawKingAI\/voice-id-dna/)
  assert.ok(agentPrompt.includes('START-HERE.md') && read('START-HERE.md').includes('python3 -m voiceid skill'))
  assert.ok(read('AGENTS.md').includes('START-HERE.md'))
})
test('only owners see setup and it contains no writing or file locations',()=>{
  const state={demo:true,profile:{samples:['private sample']},storagePath:'/personal/path'}
  assert.equal(agentStart({...state,user:{role:'staff'}}),'')
  for(const demo of [true,false]){
    const html=agentStart({...state,demo,user:{role:'owner'}})
    assert.match(html,/Copy agent prompt/)
    assert.doesNotMatch(html,/private sample|personal\/path/)
  }
})
function panel() {
  const elements=new Map()
  const node=key=>{
    if(!elements.has(key))elements.set(key,{hidden:true,select(){this.selected=true},focus(){},setAttribute(k,v){this[k]=v}})
    return elements.get(key)
  }
  return {node,root:{querySelector:node}}
}
test('one click copies the instructions without including a sample',async()=>{
  const {root,node}=panel()
  const copies=[]
  bindStart(root,async text=>copies.push(text))
  await node('#agent-copy').onclick()
  assert.deepEqual(copies,[agentPrompt])
  assert.match(node('#agent-status').textContent,/Copied/)
  node('#agent-view').onclick()
  assert.equal(node('#agent-prompt').value,agentPrompt)
  assert.equal(node('#agent-details').hidden,false)
  node('#agent-view').onclick()
  assert.equal(node('#agent-details').hidden,true)
})
test('clipboard refusal leaves selected instructions ready for manual copying',async()=>{
  const {root,node}=panel()
  bindStart(root,async()=>{throw Error('unavailable')})
  await node('#agent-copy').onclick()
  assert.equal(node('#agent-prompt').selected,true)
  assert.equal(node('#agent-prompt').value,agentPrompt)
  assert.equal(node('#agent-details').hidden,false)
  assert.doesNotMatch(node('#agent-status').textContent,/Copied/)
  assert.doesNotThrow(()=>bindStart({querySelector:()=>null}))
})
