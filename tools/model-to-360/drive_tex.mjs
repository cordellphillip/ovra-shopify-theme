import { chromium } from '/opt/node-tools/node_modules/playwright-core/index.mjs';
import fs from 'fs';
const [,, mode='test', W='960', H='720', anglesArg='0,90,180,270'] = process.argv;
const cfg = JSON.parse(fs.readFileSync(process.env.CFG || 'cfg_tex.json','utf8'));
const b = await chromium.launch({ args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport:{ width:800, height:600 } });
p.on('console', m=>console.log('console:',m.text())); p.on('pageerror', e=>console.log('pageerror',e.message));
await p.addInitScript(({W,H,cfg})=>{ Object.assign(window, { RW:+W, RH:+H, GLB:'model.glb', AO_DIRS:cfg.aoDirs, AO_SKIP:cfg.aoSkip, MAT:cfg.mat, NM_STRENGTH:cfg.nm, SHEEN:cfg.sheen }); }, {W,H,cfg});
const t0=Date.now();
await p.goto('http://localhost:8791/render_tex.html');
await p.waitForFunction(()=>window.READY||window.ERR, null, {timeout: 1800000, polling: 2000});
const err = await p.evaluate(()=>window.ERR); if (err) { console.log('ERR', err); process.exit(1); }
console.log('setup s', ((Date.now()-t0)/1000).toFixed(0), JSON.stringify(await p.evaluate(()=>({b:window.BOUNDS.mn.concat(window.BOUNDS.mx).map(v=>+v.toFixed(3)), s:window.SETUP}))));
const angles = mode==='frames' ? Array.from({length:cfg.frames},(_,i)=>cfg.start + i*360/cfg.frames) : anglesArg.split(',').map(Number);
fs.mkdirSync(mode, {recursive:true});
for (let i=0;i<angles.length;i++){
  const t1=Date.now();
  const url = await p.evaluate(([a,o])=>window.renderAngle(a,o), [angles[i], cfg.view]);
  fs.writeFileSync(`${mode}/r${String(i).padStart(3,'0')}.png`, Buffer.from(url.split(',')[1],'base64'));
  console.log('frame', i, angles[i], ((Date.now()-t1)/1000).toFixed(1)+'s');
}
await b.close();
