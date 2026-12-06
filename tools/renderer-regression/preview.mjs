/** Exercise LikeC4's actual interactive preview, with the production slot. */
import { chromium } from 'playwright';
import { createServer } from 'node:net';
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { captureDom, preparePage } from './dom.mjs';

const root = process.cwd();
const output = process.argv[2];
const portServer = createServer();
await new Promise(resolve => portServer.listen(0, '127.0.0.1', resolve));
const port = portServer.address().port;
await new Promise(resolve => portServer.close(resolve));
const server = spawn(process.execPath, [join(root, 'node_modules/likec4/bin/likec4.mjs'),
  'start', 'proposals/demerzel-target', '--customization',
  join(root, 'tools/proposal-renderer/dark.tsx'), '--no-app-config',
  '--listen', '127.0.0.1', '--port', String(port)],
{ cwd: root, stdio: ['ignore', 'pipe', 'pipe'] });
let log = '';
server.stdout.on('data', data => { log += data; });
server.stderr.on('data', data => { log += data; });
let browser;
try {
  const url = `http://127.0.0.1:${port}`;
  const deadline = Date.now() + 60000;
  while (true) {
    if (server.exitCode !== null) throw new Error(`Preview exited: ${log}`);
    try { if ((await fetch(url)).ok) break; } catch {}
    if (Date.now() > deadline) throw new Error(`Preview did not start: ${log}`);
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await preparePage(page);
  for (const view of ['target_containers', 'diff_containers']) {
    await page.goto(`${url}/view/${view}/`);
    const result = await captureDom(page);
    writeFileSync(join(output, `${view}.json`), JSON.stringify(result));
  }
} finally {
  await browser?.close();
  server.kill('SIGTERM');
  await new Promise(resolve => {
    if (server.exitCode !== null) resolve();
    else server.once('exit', resolve);
  });
}
