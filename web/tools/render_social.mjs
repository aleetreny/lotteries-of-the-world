// node web/tools/render_social.mjs [puerto]   Pinta web/art/social.png (1280×640) y los iconos con la portada real.
// Necesita la web servida en local, playwright-core (PW_DIR) y Google Chrome.
import { createRequire } from 'module'; import path from 'path';
const { chromium } = createRequire(process.env.PW_DIR ? process.env.PW_DIR + '/' : import.meta.url)('playwright-core');
const art = path.resolve(import.meta.dirname, '../art'), base = `http://localhost:${process.argv[2] || 4173}/`;
const b = await chromium.launch({ channel: 'chrome' });
const p = await b.newPage({ viewport: { width: 1280, height: 640 }, locale: 'en-GB', reducedMotion: 'reduce' });
await p.goto(base); await p.waitForSelector('.wheel canvas'); await p.waitForTimeout(700);
await p.addStyleTag({ content: `#bar,.play,.picked,#tabs{display:none!important}.poster{--R:392px!important;--cx:948px!important;--cy:322px!important;height:640px!important}
 .sky{background-position:78% 50%!important;background-size:1560px auto!important}.mist{height:450px!important;opacity:1;-webkit-mask:linear-gradient(90deg,#000 34%,#0000 56%)}
 .letters{inset:auto auto 44px 52px!important;padding:0!important}.letters h1{font-size:104px!important;line-height:.86!important;white-space:pre}` });
await p.evaluate(() => { document.querySelector('h1').textContent = 'Lotteries\nof the\nWorld'; dispatchEvent(new Event('resize')); }); await p.waitForTimeout(600);
await p.evaluate(() => { document.querySelector('h1').style.cssText = ''; });
await p.screenshot({ path: `${art}/social.png` });
// iconos: la rueda azul y el puntero rojo, con los radios
const icon = (s, r) => { let q = ''; for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, c = Math.cos(a), d = Math.sin(a); q += `<path d="M${256 + c * r * .66} ${256 + d * r * .66}L${256 + c * r} ${256 + d * r}" stroke="${i % 3 ? '#f8f1e0' : '#8fb0e2'}" stroke-width="${r * .115}"/>`; }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${s}" height="${s}" viewBox="0 0 512 512"><rect width="512" height="512" fill="#1238a0"/>${q}<circle cx="256" cy="256" r="${r * .5}" fill="#f8f1e0"/><path d="M${256 - r * 1.12} ${256 - r * .24}L${256 + r * .1} 256L${256 - r * 1.12} ${256 + r * .24}Z" fill="#e0341b"/></svg>`; };
for (const [n, s, r] of [['icon-180', 180, 205], ['icon-192', 192, 205], ['icon-512', 512, 205], ['icon-maskable', 512, 165]]) { await p.setViewportSize({ width: s, height: s }); await p.setContent(`<body style="margin:0">${icon(s, r)}`); await p.screenshot({ path: `${art}/${n}.png` }); }
await b.close();
