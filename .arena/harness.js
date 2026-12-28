const fs = require('fs');
const path = '/home/user/math-teach-skill/assets/';
const FA = "۰۱۲۳۴۵۶۷۸۹";
function toFa(v){return String(v).replace(/[0-9]/g,d=>FA[+d]);}
function el(kind){
  const o = {
    kind, attrs:{}, _text:'',
    setAttribute(a){ Object.assign(this.attrs,a); return this; },
    setFirstPoint(p){ this.p1=p; return this; },
    setSecondPoint(p){ this.p2=p; return this; },
    moveTo(p){ this.pos=p; return this; },
    setText(t){ this._text=t; return this; },
    setOpacity(){ return this; },
    setStroke(){ return this; },
  };
  if (kind === 'polygon') o.vertices = [el('point'),el('point'),el('point'),el('point')];
  return o;
}
function makeBoard(){
  return {
    create(kind, args, opts){
      if(!Array.isArray(args)) throw new Error('bad args for '+kind);
      return el(kind);
    },
    update(){},
    removeObject(){}
  };
}
function makeHelpers(board){
  const still = {};
  return {
    toFa,
    toFaDecimal(v){ return toFa(String(Math.round(v*100)/100)).replace('.','٫'); },
    point: (x,y,c) => board.create('point',[x,y],still),
    segment: (a,b,c,w,d) => { if(!Array.isArray(a)||!Array.isArray(b)) throw new Error('segment args not arrays'); return board.create('segment',[a,b],still); },
    label: (x,y,t,c,s,an) => { const e = board.create('text',[x,y,t],still); e._text=t; return e; },
    curve: (f,c,w) => board.create('functiongraph',[f],still),
    dashed: (a,b,c) => board.create('segment',[a,b],still),
    polyline: (p,c,w) => board.create('curve',[p,p],still),
    arrow: (a,b,c) => board.create('arrow',[a,b],still),
    band: (x1,x2,y,c) => board.create('segment',[[x1,y],[x2,y]],still),
    hollow: (x,y,c) => board.create('point',[x,y],still),
    show: (list,flag) => { if(!Array.isArray(list)) throw new Error('show needs an array'); for(const it of list){ if(!it||typeof it.setAttribute!=='function') throw new Error('show item is not an element'); it.setAttribute({visible:!!flag}); } },
    axes: () => board.create('segment',[[0,0],[1,1]],still),
  };
}
const files = fs.readdirSync(path).filter(f => f.startsWith('chem11-ch1-'));
let fails = 0;
for (const f of files){
  try{
    global.window = {};
    eval(fs.readFileSync(path+f,'utf8'));
    const fn = global.window.initCustomMathGraph;
    if (typeof fn !== 'function') throw new Error('initCustomMathGraph missing');
    let seen = null;
    global.window.Hesaban1Stage = {
      toFa,
      toFaDecimal: v => toFa(String(v)),
      start(board, cfg){
        seen = cfg;
        const scene = cfg.scene(board, makeHelpers(board));
        const startVal = cfg.slider ? cfg.slider.start : 0;
        for (let s=0;s<6;s++) scene.paint({step:s, value:startVal});
        if (scene.onSlider) { scene.onSlider({step:2, value:startVal}); scene.onSlider({step:3, value:(cfg.slider?cfg.slider.max:3)}); }
        if (cfg.slider && typeof cfg.slider.format === 'function') cfg.slider.format(cfg.slider.start);
        for (const st of cfg.steps) if (typeof st.text !== 'string') throw new Error('bad step text');
      }
    };
    fn(makeBoard());
    console.log('ok  ', f, '| steps', seen.steps.length, '| hook', seen.hook);
  }catch(e){
    fails++;
    console.log('FAIL', f, '|', e.message);
  }
}
process.exit(fails ? 1 : 0);
