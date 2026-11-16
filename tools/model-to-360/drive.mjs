import { chromium } from '/opt/node-tools/node_modules/playwright-core/index.mjs';
import fs from 'fs';
const [,, mode='test', W='1080', H='810'] = process.argv;
const b = await chromium.launch({ args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport:{ width:800, height:600 } });
p.on('console', m=>console.log('console:',m.text())); p.on('pageerror', e=>console.log('pageerror',e.message));
const cfg = JSON.parse(fs.readFileSync('cfg.json','utf8'));
await p.addInitScript(({W,H,cfg})=>{ window.RW=+W; window.RH=+H; window.PALETTE=cfg.palette; window.AO_DIRS=cfg.aoDirs; window.PRIMCOL=cfg.primcol||null; window.PARTS=cfg.parts; window.COLORWAY=cfg.colorway; window.BOUND_PRIMS=cfg.boundPrims; }, {W,H,cfg});
await p.goto('http://localhost:8790/render.html');
await p.waitForFunction(()=>window.READY||window.ERR, null, {timeout: 600000});
const err = await p.evaluate(()=>window.ERR); if (err) { console.log('ERR', err); process.exit(1); }
console.log(JSON.stringify(await p.evaluate(()=>window.BOUNDS)));
const angles = mode==='test' ? cfg.testAngles : Array.from({length:cfg.frames},(_,i)=>cfg.start + i*360/cfg.frames*cfg.dir);
fs.mkdirSync(mode, {recursive:true});
for (let i=0;i<angles.length;i++){
  const url = await p.evaluate(([a,o])=>window.renderAngle(a,o), [angles[i], cfg.view]);
  fs.writeFileSync(`${mode}/r${String(i).padStart(3,'0')}.png`, Buffer.from(url.split(',')[1],'base64'));
}
await b.close();
