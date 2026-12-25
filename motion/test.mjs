import {test} from 'node:test';
import assert from 'node:assert/strict';
import {svg, pixels} from './render.mjs';
for(const name of ['Signature','Edits']){
  test(name+' renders SVG at the head, middle and tail',async()=>{
    const frames=await Promise.all([0,180,359].map(f=>svg(name,f)));
    for(const source of frames){
      assert.match(source,/^<svg/); assert.doesNotMatch(source,/NaN|undefined|Infinity|<script|foreignObject/);
      assert.equal(pixels(source).length,1440*810*4);
    }
    assert.equal(new Set(frames).size,3);
  })
}
