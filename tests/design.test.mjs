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
