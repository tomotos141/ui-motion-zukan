import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { chromium } from 'playwright-core';

const execFileAsync = promisify(execFile);
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');
const itemsPath = path.join(rootDir, 'docs', 'data', 'items.json');
const gifsDir = path.join(rootDir, 'docs', 'gifs');
const tmpDir = path.join(rootDir, '.tmp-frames');
const stageUrl = pathToFileURL(path.join(__dirname, 'stage.html')).href;
const richStageUrl = pathToFileURL(path.join(__dirname, 'stage-rich.html')).href;
const RICH_CATS = new Set(['ux', 'design', 'marketing', 'ai', 'voice', 'git', 'cloudflare', 'db', 'security', 'ops', 'web', 'dev', 'slide', 'video', 'hiring', 'mgmt']);

const filterIds = process.argv.slice(2);

async function main() {
  const raw = JSON.parse(await fs.readFile(itemsPath, 'utf8'));
  const targets = filterIds.length
    ? raw.items.filter((it) => filterIds.includes(it.id))
    : raw.items;

  if (targets.length === 0) {
    throw new Error(`No matching items for: ${filterIds.join(', ')}`);
  }

  await fs.mkdir(gifsDir, { recursive: true });
  await fs.mkdir(tmpDir, { recursive: true });

  const browser = await chromium.launch({
    channel: 'chrome',
    headless: true,
    args: ['--disable-gpu', '--no-sandbox']
  });

  const page = await browser.newPage({
    viewport: { width: 360, height: 220 },
    deviceScaleFactor: 1
  });
  let loadedUrl = '';
  let totalBytes = 0;

  for (let idx = 0; idx < targets.length; idx++) {
    const item = targets[idx];
    const isRich = RICH_CATS.has(item.category);
    const targetUrl = isRich ? richStageUrl : stageUrl;
    const fps = isRich ? 10 : 15;
    const frames = isRich ? 60 : 36;

    if (loadedUrl !== targetUrl) {
      await page.goto(targetUrl, { waitUntil: 'load' });
      loadedUrl = targetUrl;
    }

    const frameDir = path.join(tmpDir, item.id);
    await fs.rm(frameDir, { recursive: true, force: true });
    await fs.mkdir(frameDir, { recursive: true });

    await page.evaluate((id) => window.__initDemo(id), item.id);
    await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('img')];
      await Promise.all(imgs.map((img) => img.complete ? Promise.resolve() : new Promise((r) => { img.onload = r; img.onerror = r; })));
    });

    for (let f = 0; f < frames; f++) {
      const t = f / frames;
      await page.evaluate((p) => window.__setProgress(p), t);
      const outPng = path.join(frameDir, `frame_${String(f).padStart(3, '0')}.png`);
      await page.screenshot({ path: outPng, type: 'png' });
    }

    const outGif = path.join(gifsDir, `${item.id}.gif`);
    await execFileAsync('ffmpeg', [
      '-y',
      '-framerate', String(fps),
      '-i', path.join(frameDir, 'frame_%03d.png'),
      '-vf', 'split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle',
      '-loop', '0',
      outGif
    ]);

    const stat = await fs.stat(outGif);
    totalBytes += stat.size;
    const kb = (stat.size / 1024).toFixed(1);
    console.log(`[${idx + 1}/${targets.length}] ${item.id}.gif (${kb} KB)`);
    await fs.rm(frameDir, { recursive: true, force: true });
  }

  await browser.close();
  await fs.rm(tmpDir, { recursive: true, force: true });

  console.log(`\nDone! ${targets.length} GIFs generated. Total: ${(totalBytes / 1024 / 1024).toFixed(2)} MB`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
