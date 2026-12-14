// Nagrywa scenę 3D z scena.html klatka po klatce do mp4.
// node render.js <gra> <sekundy> <plik.mp4> [dni] [killfeed.json] [--podglad t1,t2]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');

const [gra, sek, plik, dni = '30', killPlik] = process.argv.slice(2);
const podglad = process.argv.includes('--podglad') ? process.argv[process.argv.indexOf('--podglad') + 1].split(',').map(Number) : null;
const W = 1080, H = 880, FPS = 30;
const DIR = __dirname;

const typy = { '.html': 'text/html', '.js': 'text/javascript' };
const srv = http.createServer((req, res) => {
  const p = path.join(DIR, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(DIR) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': typy[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const port = srv.address().port;
  const kill = killPlik ? fs.readFileSync(killPlik, 'utf8') : '[]';
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await b.newPage({ viewport: { width: W, height: H } });
  page.on('console', m => { if (m.type() === 'error') console.error('[strona]', m.text()); });
  page.on('pageerror', e => console.error('[strona]', e.message));
  const url = `http://127.0.0.1:${port}/scena.html?gra=${gra}&w=${W}&h=${H}&dni=${dni}&kill=${encodeURIComponent(kill)}`;
  await page.goto(url);
  await page.waitForFunction('window.gotowe === true', null, { timeout: 120000 });

  if (podglad) {
    for (const t of podglad) {
      const d = await page.evaluate(t => window.render(t), t);
      fs.writeFileSync(`${plik}_${t}.jpg`, Buffer.from(d.split(',')[1], 'base64'));
    }
  } else {
    const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(FPS), '-i', '-',
      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', plik], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.ceil(+sek * FPS);
    const start = Date.now();
    for (let i = 0; i < n; i++) {
      const d = await page.evaluate(t => window.render(t), i / FPS);
      if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.error(`${gra}: ${i}/${n} (${((Date.now() - start) / (i + 1)).toFixed(0)} ms/kl.)`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await b.close(); srv.close();
})().catch(e => { console.error(e); process.exit(1); });
