import {createElement as h} from 'react';
import {Easing, interpolate} from 'remotion';

// In a single tracking shot, the same three clippings become one proposed rule.
// The mark comes from a human pen. Its imprint follows the rule to the next draft.
const ink = '#10121B';
const paper = '#F3F1E7';
const lime = '#C5FF52';
const iris = '#AB9AFF';
const opening = 'We’re excited to announce';
const examples = [
  'Your bowls are ready.',
  'The glaze samples have arrived.',
  'We can save your seat until Friday.',
];
const smooth = Easing.bezier(0.64, 0, 0.21, 1);

const mix = (a, b, t) => a + (b - a) * t;
const tween = (frame, a, b, easing = smooth) => interpolate(frame, [a, b], [0, 1], {
  easing, extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
});
const group = (props, ...children) => h('g', props, ...children);
const rect = (x, y, width, height, fill, props = {}) =>
  h('rect', {x, y, width, height, fill, ...props});
const circle = (cx, cy, r, fill, props = {}) => h('circle', {cx, cy, r, fill, ...props});
const path = (d, fill, props = {}) => h('path', {d, fill, ...props});
const line = (d, stroke, strokeWidth, extra) =>
  path(d, 'none', {stroke, strokeWidth, strokeLinecap: 'round', strokeLinejoin: 'round', ...extra});
const type = (words, x, y, fontSize, options = {}) =>
  h('text', {x, y, fill: ink, fontSize, fontFamily: 'Arial', fontWeight: 700, ...options}, words);
const book = (words, x, y, size, props) =>
  type(words, x, y, size, {fontFamily: 'Georgia', fontStyle: 'italic', fontWeight: 400, ...props});
const slug = (words, x, y, size, props) =>
  type(words, x, y, size, {fontFamily: 'Menlo', fontWeight: 400, letterSpacing: 1.7, ...props});

// These are SVG attribute transforms so the same artwork renders without a DOM.
function pen(x, y, scale, angle = 0) {
  if (scale <= 0) return null;
  return group({transform: `translate(${x} ${y}) rotate(${angle - 46}) scale(${scale})`},
    path('M0 0 Q31 -10 59 -25 L98 -19 L98 19 L59 25 Q31 10 0 0', ink),
    path('M6 -1 L59 -21 L80 -16 L80 16 L59 21 L6 1 L47 1 L47 -1Z', lime),
    circle(53, 0, 7, ink),
    rect(79, -28, 210, 56, ink, {rx: 27}),
    rect(85, -25, 40, 50, ink, {rx: 7}),
    rect(113, -25, 10, 50, iris),
    rect(130, -25, 4, 50, paper),
    rect(145, -17, 116, 6, iris, {rx: 3}),
    circle(259, 3, 9, lime));
}

const cut = (k) => k * 29 + 18;
function reveal(f, k) {
  if (k === 0) return 1;
  return tween(f, 39 + (k - 1) * 18, 46 + (k - 1) * 20);
}
function copy(frame, k) {
  const shift = tween(frame, cut(k) + 17, cut(k) + 37);
  const y = 210 + 192 * k;
  const move = tween(frame, 112 + k * 3, 143 + k * 3);
  const text = examples[k];
  return group({transform: `translate(${-1240 * move} ${y})`, opacity: reveal(frame, k) * (1 - move), key: k},
    slug('0' + (k + 1), 89, 0, 23, {opacity: 0.64}),
    line('M86 115 H1354', ink, 1.6, {opacity: 0.17}),
    type(shift > 0.48 ? text : text[0].toLowerCase() + text.slice(1), 163, 84 - 62 * shift,
      mix(58, 48, shift), {letterSpacing: -1.6}));
}

function clipping(frame, k) {
  const strike = tween(frame, cut(k), cut(k) + 16, Easing.bezier(0.39, 0, 0.37, 1));
  const lift = tween(frame, cut(k) + 17, cut(k) + 37);
  const fold = tween(frame, 117 + k * 3, 159 + k * 3);
  const flatten = tween(frame, 157, 175);
  const ride = tween(frame, 239, 277);
  const sweep = tween(frame, 287, 316);
  const startY = 210 + 192 * k;
  const arc = k === 0 ? 32 : 79;
  const x = mix(mix(mix(544, 1153, lift), 652, fold), 649, ride);
  const y = mix(mix(startY - 15 - arc * Math.sin(lift * Math.PI), 466 + (k - 1) * (1 - flatten) * 26, fold),
    314, ride) - 222 * sweep;
  const angle = mix((k - 1) * 4 * lift, (k - 1) * (1 - flatten) * 4, fold);
  const size = mix(mix(mix(1, 0.477, lift), 1.05, fold), 1.24, ride);
  return group({key: 'strip-' + k, transform: `translate(${x} ${y}) rotate(${angle}) scale(${size})`,
    opacity: reveal(frame, k) * (k === 2 ? 1 : 1 - flatten) * (1 - sweep)},
    rect(-402, -49, 804 * strike, 98, iris, {rx: 2}),
    book(opening, 0, 16, 64, {textAnchor: 'middle', fill: ink}),
    strike > 0 && path('M-390 7 C-247 -12 27 3 381 -7 Q394 -7 392 -1 Q259 6 -386 13 Z',
      ink, {transform: `translate(-390 0) scale(${strike} 1) translate(390 0)`}));
}

function cuttingPen(f) {
  if (f < 7 || f > 102) return null;
  const k = Math.max(0, Math.min(2, Math.floor((f - cut(0)) / 29)));
  const n = f - cut(k);
  const down = tween(n, -11, 0);
  const stroke = tween(n, 0, 16, Easing.bezier(0.39, 0, 0.37, 1));
  const back = k < 2 ? tween(n, 16, 29) : 0;
  const exit = k === 2 ? tween(n, 16, 26) : 0;
  const tilt = Math.sin(back * Math.PI);
  const x = 154 + 782 * (stroke - back) + 52 * exit;
  const y = 204 + 192 * (k + back) - 13 * (stroke - back) - 57 * (1 - down + exit) - 55 * tilt;
  const twist = 8 + 7 * (stroke - back) + 22 * tilt;
  const turn = k === 0 ? tween(n, 5, 15) - tween(n, 16, 26) : 0;
  return pen(x, y, (down - exit) * (0.82 - 0.27 * tilt - 0.48 * turn), twist);
}

function stamp(f) {
  const hit = tween(f, 199, 209, Easing.bezier(0.6, 0, 0.85, 0.4));
  const bounce = Math.sin(Math.PI * tween(f, 209, 217));
  const travel = tween(f, 239, 277);
  const settle = tween(f, 287, 316);
  const cx = mix(1202, 1224, travel);
  const cy = mix(568, 313, travel) - settle * 136;
  const size = (1.85 - hit * 0.85 + bounce * 0.072) * (1 - 0.33 * travel);
  return group({opacity: Math.min(1, hit * 3) * (1 - settle),
    transform: `translate(${cx} ${cy}) rotate(${-26 + 14 * hit + 23 * travel}) scale(${size})`},
    circle(0, 0, 141, ink),
    circle(0, 0, 132, 'none', {stroke: lime, strokeWidth: 3}),
    circle(0, 0, 121, 'none', {stroke: lime, strokeWidth: 1.5, strokeDasharray: '2 7'}),
    line('M-35 -47 L-12 -21 L44 -81', lime, 14),
    type('APPROVED', 0, 27, 38, {textAnchor: 'middle', letterSpacing: -0.8, fill: lime}),
    slug('BY YOU', 0, 65, 23, {textAnchor: 'middle', fill: paper}));
}

function approval(f) {
  const gather = tween(f, 147, 163);
  const dismiss = tween(f, 239, 267);
  const stroke = tween(f, 184, 197);
  const reach = tween(f, 175, 184) - tween(f, 197, 206);

  const x = 209 + 258 * stroke;
  const y = 643 + 6 * Math.sin(stroke * 2 * Math.PI) - 15 * stroke;
  const d = Array.from({length: 36}, (_, i) => {
    const t = stroke * i / 35;
    return `${i ? 'L' : 'M'}${209 + 258 * t} ${643 + 6 * Math.sin(t * 2 * Math.PI) - 15 * t}`;
  }).join(' ');
  return group({opacity: gather * (1 - dismiss), transform: `translate(0 ${-33 * (1 - gather) - 240 * dismiss})`},
    slug('Proposed rule   /   3 edits', 720, 211, 33, {textAnchor: 'middle'}),
    type('Skip this opening.', 720, 336, 117, {textAnchor: 'middle', letterSpacing: -6}),
    group({opacity: tween(f, 156, 168)}, book('Your call.', 207, 607, 55)),
    stroke > 0 && line(d, ink, 7),
    pen(x, y, reach * 0.83, 16));
}

function nextDraft(f) {
  const arrive = tween(f, 239, 277);
  const remove = tween(f, 287, 316);
  const underline = tween(f, 316, 337);
  const open = remove > 0.45 ? 'Your mugs are ready.' : 'your mugs are ready.';
  return group({transform: `translate(0 ${435 * (1 - arrive)})`, opacity: arrive},
    type(open, 720, 523 - 80 * remove, 108 + 14 * remove,
      {textAnchor: 'middle', letterSpacing: -5.5}),
    group({opacity: 1 - remove}, slug('Flagged by your rule', 720, 647, 36, {textAnchor: 'middle'})),
    group({opacity: underline},
      path('M175 492 Q579 460 1250 475 L1240 494 Q607 480 171 508Z', iris,
        {transform: `translate(171 0) scale(${underline} 1) translate(-171 0)`}),
      book('Straight to the point.', 720, 614, 61, {textAnchor: 'middle'})),
    pen(171 + underline * 1070, 500 - 18 * underline, (tween(f, 310, 316) - tween(f, 337, 344)) * 0.8));
}

function imprint(frame) {
  const dial = tween(frame, 117, 156);
  const rise = tween(frame, 239, 277);
  const tags = ['Your edits', 'Weekly review', 'Next draft'];
  const phase = dial < 0.5 ? 0 : rise < 0.5 ? 1 : 2;
  return group({},
    line('M86 108 H1354', ink, 2),
    slug('VOICE ID DNA    /    CUSTOMER', 86, 80, 23),
    type(tags[phase], 1354, 82, 35, {textAnchor: 'end', letterSpacing: -1}),
    [0, 1, 2].map(i => group({key: i, transform: `translate(${661 + 59 * i} 749)`},
      circle(0, 0, 10, ink, {opacity: 0.18}))),
    rect(641 + 59 * (dial + rise), 740, 40, 18, ink, {rx: 9}),
    circle(661 + 59 * (dial + rise), 749, 5, lime));
}

export function EditFilm({frame}) {
  const close = 1 - tween(frame, 28, 56);
  const thump = Math.sin(Math.PI * tween(frame, 209, 214));
  const camera = `translate(169 ${210 + 181 * close + 4 * thump}) scale(${1 + 0.46 * close}) translate(-169 -210)`;
  return h('svg', {width: 1440, height: 810, xmlns: 'http://www.w3.org/2000/svg', viewBox: '0 0 1440 810'},
    rect(0, 0, 1440, 810, paper),
    group({transform: camera},
      examples.map((_, i) => copy(frame, i)),
      nextDraft(frame),
      examples.map((_, i) => clipping(frame, i)),
      approval(frame),
      cuttingPen(frame), stamp(frame)),
    rect(0, 0, 1440, 113, paper), rect(0, 717, 1440, 93, paper),
    imprint(frame));
}
