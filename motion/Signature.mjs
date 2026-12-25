import {createElement as h} from 'react';
import {interpolate,Easing} from 'remotion';

const ink='#10121B',paper='#F3F1E7',lime='#C5FF52',iris='#AB9AFF';
const lerp=(a,b,t)=>a+(b-a)*t;
const go=(f,a,b)=>interpolate(f,[a,b],[0,1],{
  easing:Easing.bezier(.63,0,.18,1),extrapolateLeft:'clamp',extrapolateRight:'clamp'});
const font='Georgia';
const g=(props,...children)=>h('g',props,...children);
const label=(x,y,t,size,props={})=>h('text',{fontFamily:'Menlo',x,y,fill:paper,fontSize:size,...props},t);
const path=(d,fill,props={})=>h('path',{d,fill,...props});
const line=(x,y,a,b,stroke,width=1,opacity=1)=>h('line',{x1:x,y1:y,x2:a,y2:b,stroke,strokeWidth:width,opacity,strokeLinecap:'round'});
const box=(x,y,width,height,fill,rx=0)=>h('rect',{x,y,width,height,fill,rx});
const dot=(cx,cy,r,fill)=>h('circle',{cx,cy,r,fill});
const range=n=>Array.from({length:n},(_,i)=>i);

// Each counter curls inwards like a closing quote. The break at the crossing
// keeps the silhouette legible even on a small repository avatar.
export function Mark({x=0,y=0,size=120}){
  const stroke=(d,c,w=18)=>path(d,'none',{stroke:c,strokeWidth:w,strokeLinecap:'round'});
  return g({transform:'translate('+x+' '+y+') scale('+size/120+')'},
    stroke('M24 89 C79 89 41 23 94 23',iris),
    dot(94,23,15,iris),dot(24,89,15,iris),
    stroke('M24 25 C79 25 41 91 94 91',ink,30),
    stroke('M24 25 C79 25 41 91 94 91',lime),
    dot(24,25,15,lime),dot(94,91,15,lime),
    path('M9 25 Q11 48 32 49 L25 36 Z',lime),
    path('M109 91 Q107 68 86 67 L93 80 Z',lime),
    path('M9 89 Q11 66 32 65 L25 78 Z',iris),
    path('M109 23 Q107 46 86 47 L93 34 Z',iris));
}

const sentences=['Ever lose an hour to a handle?', 'I pulled six for this little blue jug.',
  'Tried a seventh.', 'Went and ate a sandwich.'];
const lengths=sentences.map(s=>s.split(' ').length);
const starts=[0,7,15,18];
const total=lengths.reduce((a,b)=>a+b,0);

function manuscript(f){
  const knit=go(f,144,193);
  const wash=go(f,127,155);
  return g({},
    g({opacity:1-wash},
      label(92,84,'01    /    SOCIAL POST',26,{fill:iris,letterSpacing:2}),
      label(1348,84,'SENTENCE LENGTH',24,{textAnchor:'end',letterSpacing:2}),
      line(92,116,1348,116,paper,1,.32)),
    ...sentences.map((s,i)=>{
      const n=lengths[i], y=240+i*128, start=i*18+4, slide=go(f,80+i*8,117+i*8);
      const read=go(f,start,start+22);
      const move=go(f,115+i*7,156+i*7);
      const x=lerp(100,236,slide);
      const cell=128;
      return g({key:i},
        g({opacity:(1-slide)*(1-wash)},
          label(100,y,s,70,{fontFamily:font,fontStyle:i%2?'normal':'italic',letterSpacing:-1.7}),
          line(102,y+24,102+read*(s.length*29),y+24,i%2?iris:lime,4,1-slide)),
        g({opacity:read*(1-move)},
          label(1342,y,('0'+n).slice(-2),80,{fontFamily:'Arial',fontWeight:700,textAnchor:'end',fill:i%2?iris:lime})),
        ...range(n).map(j=>{
          const jump=go(f,136+(starts[i]+j)*.9,173+(starts[i]+j)*.9);
          const to=starts[i]+j;
          const cx=lerp(x+j*cell,148+to*51.5,jump);
          const cy=lerp(y+25-44*slide,405,jump);
          const w=lerp(100,24,jump), ht=lerp(7+64*slide,52+15*n,jump);
          return g({key:j,opacity:go(f,start+2*j,start+2*j+11)*(1-knit)},
            box(cx-w*jump/2,cy-ht/2,w,ht,i%2?iris:lime,ht<20?4:14));
        }));
    }));
}

function spectrum(f){
  const emerge=go(f,157,194), finish=go(f,216,282);
  const tilt=lerp(0,-67,finish);
  const axis=lerp(714,1066,finish);
  const cells=range(147).map(i=>{
    const u=i/146, a=u*9.85+f*.023-4.4;
    const z=Math.cos(a), sy=Math.sin(a);
    const weight=.6+.4*Math.sin(2.2*u+.22);
    const lift=go(f,166+u*17,214+u*17);
    const half=lerp(53+Math.sin(u*19)*26,199*weight,lift);
    const x=(u-.5)*lerp(1130,1360,finish);
    return {i,u,z,x,y:lerp(half*.7,sy*half,lift),half,lift,a};
  });
  const ribs=cells.map(({i,z,x,y,lift})=>{
    const angle=z*58*lift;
    const width=lerp(4,7,Math.abs(z));
    return g({key:i},
      line(x-angle,-y,x+angle,y,iris,width,.14+.46*(1-Math.abs(z))),
      i%6===0?line(x-angle,-y,x+angle,y,paper,1.8,.56):null);
  });
  const strands=cells.flatMap(({i,u,z,x,y,lift,a})=>[1,-1].map(side=>{
    const depth=z*side;
    const rad=lerp(9,32,(depth+1)/2)*lift+3;
    const cx=x+depth*58*lift, cy=side*y;
    const v=side>0?'leaf':'lilac';
    const deg=side*z*49;
    return {depth, el:g({key:i*side+'-'+side,transform:'translate('+cx+' '+cy+') rotate('+deg+')'},
      h('ellipse',{cx:0,cy:0,rx:rad*.67,ry:rad*1.48,fill:'url(#'+v+')',stroke:ink,strokeWidth:1.25}),
      h('ellipse',{cx:-rad*.25,cy:-rad*.5,rx:rad*.079,ry:rad*.64,fill:paper,opacity:.6}),
      h('ellipse',{cx:0,cy:0,rx:rad*.67,ry:rad*1.48,fill:ink,opacity:(1-depth)*.28})
    )};
  })).sort((a,b)=>a.depth-b.depth);
  return g({opacity:emerge,transform:'translate('+axis+' 405) rotate('+tilt+')'},
    ...strands.filter(s=>s.depth<0).map(s=>s.el), ...ribs,
    ...strands.filter(s=>s.depth>=0).map(s=>s.el));
}

function foil(id,colors){
  return h('linearGradient',{id,x1:'0%',y1:'0%',x2:'100%',y2:'28%'},
    ...colors.map((c,i)=>h('stop',{key:i,offset:i/(colors.length-1),stopColor:c})));
}
function brand(f){
  const reveal=go(f,245,288);
  const signature=go(f,282,318);
  const word={fontFamily:'Arial',fontWeight:700,letterSpacing:-9};
  return g({transform:'translate('+(-35*(1-reveal))+' 0)',opacity:reveal},
    h(Mark,{x:77,y:80,size:136}),
    label(85,381,'Voice ID',157,word),
    label(85,548,'DNA',177,{...word,fill:lime}),
    g({opacity:signature},
      line(95,626,96+445*signature,626,paper,1.3,.45),
      label(92,698,'Your writing, in focus.',45,{fontFamily:font,fontStyle:'italic',letterSpacing:-.45})));
}
export function Signature({frame:f}){
  return h('svg',{xmlns:'http://www.w3.org/2000/svg',width:1440,height:810,viewBox:'0 0 1440 810'},
    h('defs',{},
      foil('leaf',['#456009',lime,'#F6FFD9',lime,'#82A729','#29350D']),
      foil('lilac',['#3F3272',iris,'#F0E9FF',iris,'#6B5AB2','#362456'])),
    box(0,0,1440,810,ink),
    manuscript(f),spectrum(f),
    g({opacity:go(f,156,181)*(1-go(f,213,241))},
      label(720,109,'07    /    08    /    03    /    05',32,{textAnchor:'middle',fill:lime}),
      label(720,705,'The rhythm of four sentences.',58,{textAnchor:'middle',fontFamily:font,fontStyle:'italic'})),
    brand(f));
}
