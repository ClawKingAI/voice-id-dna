import {createElement as h} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {writeFileSync} from 'node:fs';
import {Mark} from './Signature.mjs';
import {raster,svg} from './render.mjs';

const draw=h('svg',{xmlns:'http://www.w3.org/2000/svg',width:1024,height:1024,viewBox:'0 0 1024 1024'},
  h('title',{},'Voice ID DNA'),
  h('rect',{width:1024,height:1024,rx:240,fill:'#10121B'}),
  h(Mark,{x:112,y:123,size:810}));
const icon=renderToStaticMarkup(draw);
writeFileSync('../media/mark.svg', icon+'\n');
writeFileSync('../media/mark.png', raster(icon).asPng());
writeFileSync('../media/cover.png',raster(await svg('Signature',333)).asPng());
