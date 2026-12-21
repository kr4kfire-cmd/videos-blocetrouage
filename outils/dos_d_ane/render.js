// node render.js <sortie.mp4> [t1,t2,...]
const puppeteer = require('/root/rend/node_modules/puppeteer-core'); const { spawn } = require('child_process'); const fs = require('fs');
(async () => {
  const [out, shots] = process.argv.slice(2); const D = __dirname;
  const veh = fs.readFileSync(D + '/veh.js', 'utf8'); const { VEH } = require(D + '/veh.js');
  const sims = '[' + VEH.map(v => fs.readFileSync(`${D}/sim_${v.id}.json`, 'utf8')).join(',') + ']';
  const html = `<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0"><canvas id="c"></canvas><script>${fs.readFileSync('/root/rend/node_modules/three/build/three.min.js', 'utf8')}</script>
<script>${veh}</script><script>window.SIMS=${sims};</script><script>${fs.readFileSync(D + '/scene.js', 'utf8')}</script></body></html>`;
  fs.writeFileSync('/tmp/dos_page.html', html);
  const b = await puppeteer.launch({ executablePath: '/opt/pw-browsers/chromium', headless: 'new', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--force-color-profile=srgb'] });
  const pg = await b.newPage(); await pg.setViewport({ width: 1080, height: 1920 });
  pg.on('console', m => console.log('PAGE:', m.text())); pg.on('pageerror', e => { console.error('ERR', e.message); process.exit(1); });
  await pg.goto('file:///tmp/dos_page.html'); await pg.evaluate(() => window.READY);
  const total = await pg.evaluate(() => window.getTotal()); console.log('total', total.toFixed(2));
  fs.writeFileSync(D + '/timeline.json', JSON.stringify(await pg.evaluate(() => window.getTimeline())));
  const grab = async t => { const u = await pg.evaluate(t => { window.renderFrame(t); return document.getElementById('c').toDataURL('image/jpeg', 0.93); }, t); return Buffer.from(u.split(',')[1], 'base64'); };
  if (shots) { for (const t of shots.split(',').map(Number)) fs.writeFileSync(`${out}_${t}.jpg`, await grab(t)); await b.close(); return; }
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const N = Math.ceil(total * 30); const t0 = Date.now();
  for (let f = 0; f < N; f++) { const buf = await grab(f / 30); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); if (f % 150 === 0) console.log(f, '/', N, ((Date.now() - t0) / 1000).toFixed(0) + 's'); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); console.log('done', out);
})();
