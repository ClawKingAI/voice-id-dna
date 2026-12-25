// The compositions share the same pure frame functions with Remotion Studio.
// SVG export avoids launching a desktop browser or uploading samples.
import {createElement as h} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {Resvg} from '@resvg/resvg-js';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {fileURLToPath} from 'node:url';
import {writeFileSync} from 'node:fs';
import {resolve} from 'node:path';

const nameOf = {Signature: 'writing-signature', Edits: 'learning-from-edits'};
export async function svg(name,frame){
  if (!Object.hasOwn(nameOf,name) || !Number.isInteger(frame)||frame<0||frame>359)
    throw Error('Choose Signature or Edits and a frame from 0 through 359.');
  const scene = name === 'Edits' ? (await import('./EditFilm.mjs')).EditFilm
                                : (await import('./Signature.mjs')).Signature;
  return renderToStaticMarkup(h(scene,{frame}));
}
export const raster = source => new Resvg(source,{font:{defaultFontFamily:'Arial'}}).render();
export const pixels = source => raster(source).pixels;
async function movie(name){
  const out=fileURLToPath(new URL('../media/'+nameOf[name]+'.mp4',import.meta.url));
  const encoder=spawn('ffmpeg',['-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
    '-s','1440x810','-r','30','-i','-','-an','-vcodec','libx264','-threads','4','-crf','15',
    '-pix_fmt','yuv420p','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
  const exit=once(encoder,'close');
  try {
    for(let frame=0;frame<360;frame++){
      if(!encoder.stdin.write(pixels(await svg(name,frame)))) await once(encoder.stdin,'drain');
    }
  } finally {encoder.stdin.end()}
  if((await exit)[0]!==0) throw Error('Video encoding failed.');
  console.log(out);
}
if (process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const [, ,name,frame,out]=process.argv;
  if (out) writeFileSync(out,raster(await svg(name,Number(frame))).asPng());
  else for (const id of name?[name]:Object.keys(nameOf)) await movie(id);
}
