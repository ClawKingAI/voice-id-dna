import test from 'node:test'
import assert from 'node:assert/strict'
import {esc,signature,highlight} from '../studio/visual.js'

test('paste and highlights cannot inject markup',()=>{
  assert.equal(esc('<img onerror="x">'), '&lt;img onerror=&quot;x&quot;&gt;')
  assert.equal(highlight('A <i>draft</i>', 'draft'), 'A &lt;i&gt;<del>draft</del>&lt;/i&gt;')
  assert.equal(highlight('A <x>', ''), 'A &lt;x&gt;')
})
test('word counts and register affect the signature',()=>{
  const a = signature([1,9,20],'social')
  assert.equal(a,signature([1,9,20],'social'))
  assert.notEqual(a,signature([1,4,20],'social'))
  assert.notEqual(a,signature([1,9,20],'essay'))
  for (const v of [a, signature([], 'customer'), signature([99],'social')]){
    assert.match(v, /<svg/)
    assert.doesNotMatch(v, /NaN|Infinity/)
  }
})

import {reviewOrder} from '../studio/desks.js'
test('a deferred proposal keeps its reference number while pending items come first',()=>{
  const pair=[{id:'cut',deferred:false},{id:'replace',deferred:false}]
  const normal=reviewOrder(pair)
  const held=reviewOrder([{...pair[0],deferred:true},pair[1]])
  assert.deepEqual(held,[normal[1],{...normal[0],deferred:true}])
  assert.deepEqual(held.map(r=>r.number),[2,1])
  assert.equal(pair[0].number,undefined)
})
