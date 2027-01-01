// Loads src/appRuntime.ts (the app's own script, unchanged) into a Node VM with a
// minimal DOM stub, so the scoring and rendering functions can be called and
// asserted on without a browser. Read-only: nothing here writes to the app.
'use strict';
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');


const ctx2d = new Proxy({}, {
  get: (t, p) => {
    if (p === 'measureText') return () => ({ width: 10 });
    if (p === 'createLinearGradient' || p === 'createRadialGradient' || p === 'createPattern') return () => ({ addColorStop() {} });
    if (p === 'canvas') return { width: 1080, height: 1350 };
    if (p === 'getImageData') return () => ({ data: [] });
    return () => undefined;
  },
  set: () => true
});

function makeEl(id) {
  const el = {
    id: id || '',
    innerHTML: '',
    textContent: '',
    value: '',
    checked: false,
    disabled: false,
    dataset: {},
    style: {},
    children: [],
    classList: {
      _s: new Set(),
      add(c) { this._s.add(c); },
      remove(c) { this._s.delete(c); },
      contains(c) { return this._s.has(c); },
      toggle(c, on) { if (on === undefined) { this._s.has(c) ? this._s.delete(c) : this._s.add(c); } else if (on) { this._s.add(c); } else { this._s.delete(c); } }
    },
    addEventListener() {},
    removeEventListener() {},
    appendChild(c) { this.children.push(c); return c; },
    insertBefore(c) { this.children.push(c); return c; },
    insertAdjacentHTML() {},
    remove() {},
    setAttribute() {},
    removeAttribute() {},
    getAttribute() { return null; },
    hasAttribute() { return false; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    closest() { return null; },
    focus() {},
    click() {},
    getBoundingClientRect() { return { top: 0, left: 0, width: 0, height: 0 }; },
    getContext() { return ctx2d; },
    toDataURL() { return 'data:image/png;base64,'; },
    width: 1080,
    height: 1350,
    getElementsByTagName() { return []; }
  };
  return el;
}

function loadApp() {
  const src = fs.readFileSync(process.env.RT || path.join(ROOT, 'src/appRuntime.ts'), 'utf8');
  const lines = src.split('\n');
  // strip the TypeScript wrapper: "export function bootApp(): void {" and its closing brace
  const start = lines.findIndex(l => l.indexOf('export function bootApp()') === 0);
  if (start < 0) throw new Error('bootApp wrapper not found');
  let end = lines.length - 1;
  while (end > start && lines[end].trim() === '') end--;
  if (lines[end].trim() !== '}') throw new Error('unexpected last line: ' + JSON.stringify(lines[end]));
  const body = lines.slice(start + 1, end).join('\n');

  const elCache = {};
  const document = {
    getElementById(id) { if (!elCache[id]) elCache[id] = makeEl(id); return elCache[id]; },
    createElement(tag) { return makeEl(tag); },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    getElementsByTagName() { return []; },
    addEventListener() {},
    body: makeEl('body')
  };

  const sandbox = {
    document,
    console,
    performance: { now: () => 0 },
    setTimeout: () => 0,
    clearTimeout: () => {},
    setInterval: () => 0,
    clearInterval: () => {},
    Math, Date, JSON, Object, Array, String, Number, Boolean, RegExp, Error, isNaN, parseInt, parseFloat
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  sandbox.window.scrollY = 0;
  sandbox.window.scrollTo = () => {};

  const ctx = vm.createContext(sandbox);
  const expose = `
globalThis.__api = {
  render, recomputeW, dimScore, composite, bootstrap, answerUnder, rowHtml, simulate,
  renderResult, renderMap, paintRows, stateTable, DATA, DIMS, MANIFEST, PRESETS, MAP_PATHS,
  get W(){return W}, setW(w){Object.assign(W,w)},
  get PRIO(){return PRIO}, setPrio(p){PRIO=p; recomputeW()},
  get FLOOR_DIM(){return FLOOR_DIM}, get FLOOR_VAL(){return FLOOR_VAL},
  setFloor(d,v){FLOOR_DIM=d; FLOOR_VAL=v},
  get COV(){return COV}, setCov(v){COV=v},
  get KIDS(){return KIDS}, setKids(v){KIDS=v},
  get STATE(){return STATE}, setState(v){STATE=v},
  stateOf, hashStr, scale, basis, chipValue, sourceLine, yearsOf, whyLine, dimLabel, IND_SCALE,
  DRAWS, MISS_BOUNDS, bandRows, floorClass, dimInterval, canonicalKey, detail
};`;
  vm.runInContext(body + '\n' + expose, ctx, { filename: 'appRuntime.ts' });
  const api = ctx.__api;
  api.__ctx = ctx;
  api.__els = elCache;
  api.__source = src;
  return api;
}

module.exports = { loadApp, ROOT };
