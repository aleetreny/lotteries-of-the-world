// node web/tools/render_art.mjs  (necesita playwright-core y Google Chrome; cwebp para comprimir)
import {createRequire} from 'module';import {execFileSync} from 'child_process';import fs from 'fs';import http from 'http';import path from 'path';
const require=createRequire(process.env.PW_DIR?process.env.PW_DIR+'/':import.meta.url);const {chromium}=require('playwright-core');
const root=path.resolve(import.meta.dirname,'..');
const srv=http.createServer((q,r)=>{try{const f=fs.readFileSync(path.join(root,decodeURI(q.url.split('?')[0])));if(q.url.endsWith('.html'))r.setHeader('content-type','text/html');r.end(f)}catch{r.statusCode=404;r.end()}}).listen(0);
const b=await chromium.launch({channel:'chrome'});const p=await b.newPage();p.on('console',m=>console.log(m.text()));p.on('pageerror',e=>console.log(e));
await p.goto(`http://localhost:${srv.address().port}/tools/art.html`);
const r=await p.evaluate(()=>go());
for(const [k,v] of Object.entries(r)){const t=`/tmp/${k}.png`;fs.writeFileSync(t,Buffer.from(v,'base64'));execFileSync('cwebp',['-quiet','-q','82','-alpha_q','90',t,'-o',`${root}/art/${k}.webp`]);console.log(k,fs.statSync(`${root}/art/${k}.webp`).size)}
// versiones pequeñas para el teléfono
for(const [k,w,q] of [['fortuna',1080,80],['ring',900,80],['mist',900,80],['backdrop',1100,76]])execFileSync('cwebp',['-quiet','-q',String(q),'-alpha_q','88','-resize',String(w),'0',`/tmp/${k}.png`,'-o',`${root}/art/${k}-sm.webp`]);
await p.setViewportSize({width:2400,height:1990});await p.screenshot({path:'/tmp/f.jpg',type:'jpeg',quality:70});
await b.close();srv.close();
