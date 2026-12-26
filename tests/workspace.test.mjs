import test from 'node:test'
import assert from 'node:assert/strict'
import {initialScope, workspaceControls} from '../studio/visual.js'

test('an issued guest session opens exactly its assigned audience, including My writing', () => {
  assert.deepEqual(initialScope({session:'a'}),{demo:true,register:'customer'})
  assert.deepEqual(initialScope({session:'b',demo:false,register:'executive'}),{demo:false,register:'executive'})
})

test('only the owner can switch workspaces and guest scope names are escaped',()=>{
  const state={demo:true,register:'essay',contexts:[{id:'essay',label:'Essay <x>'}]}
  const owner=workspaceControls({...state,user:{role:'owner'}})
  assert.match(owner,/data-space="example" aria-pressed="true"/)
  assert.match(owner,/data-space="writing" aria-pressed="false"/)
  const guest=workspaceControls({...state,user:{role:'editor'}})
  assert.doesNotMatch(guest,/data-space|My writing|<x>/)
  assert.match(guest,/Essay &lt;x&gt;/)
  assert.match(guest,/Demo/)
})

import {reviewPrompt} from '../studio/visual.js'
test('review prompts respect staff, editor and owner authority',()=>{
  const staff=()=>false, editor=op=>['refresh','advise'].includes(op), owner=()=>true
  assert.equal(reviewPrompt(true,staff).label,'View review')
  assert.match(reviewPrompt(true,staff).hint,/editor/)
  assert.match(reviewPrompt(false,staff).hint,/approver/)
  assert.equal(reviewPrompt(true,editor).label,'Run review')
  assert.match(reviewPrompt(false,owner).hint,/You decide/)
})
