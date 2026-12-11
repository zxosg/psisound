import { spawn } from 'node:child_process';
import { closeSync, openSync } from 'node:fs';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { registerHooks } from 'node:module';
import { createServer } from 'node:net';
import { join, resolve } from 'node:path';
import { once } from 'node:events';
import { pathToFileURL } from 'node:url';

const [upstream, bootloader, card, output, attach = '22', guestLog, launchFile] = process.argv.slice(2);
if (!upstream || !bootloader || !card || !output || !/^\d+$/.test(attach)
    || Number(attach) < 8 || Number(attach) > 40
    || (guestLog && !/^(fingerprint|once|stress)$/.test(guestLog)) || (launchFile && !guestLog)) {
  throw new Error('usage: wp5_plp.mjs UPSTREAM BOOTLOADER CARD EMPTY_OUTPUT_DIR [ATTACH_SECOND=22] [fingerprint|once|stress] [LAUNCH_PLAN.json]');
}
const frontendUrl = pathToFileURL(resolve(upstream, 'frontend') + '/').href;
registerHooks({
  resolve(specifier, context, next) {
    try {
      return next(specifier, context);
    } catch (error) {
      if (error.code !== 'ERR_MODULE_NOT_FOUND' || !context.parentURL?.startsWith(frontendUrl)
          || !specifier.startsWith('.') || /\.[a-z]+$/i.test(specifier)) throw error;
      return next(specifier + '.ts', context);
    }
  },
});
const { PlpClient } = await import(
  pathToFileURL(resolve(upstream, 'frontend/src/lib/plp/client-spec.ts')).href
);
const plan = launchFile ? JSON.parse(await readFile(launchFile, 'utf8')) : null;
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const launchFlags = [];
if (plan) {
  if (!Array.isArray(plan.taps) || plan.taps.length < 1 || plan.taps.length > 32
      || typeof plan.stage !== 'string' || typeof plan.launcher !== 'string') {
    throw new Error('Launch plan requires a staged artifact directory, .opo launcher and ordered taps');
  }
  let previous = 45;
  for (const [at, x, y] of plan.taps) {
    if (!Number.isFinite(at) || at < previous || at > 100
        || !Number.isInteger(x) || x < 0 || x >= 640
        || !Number.isInteger(y) || y < 0 || y >= 480) {
      throw new Error('Launch taps must be in time order between 45 and 100 seconds and on screen');
    }
    previous = at;
    launchFlags.push('--tap-seq', String(at), String(x), String(y));
  }
}
const tmp = await mkdtemp('/tmp/psisound-plp-');
const socketPath = join(tmp, 'uart');
const server = createServer();
let child;
let connection;
let client;
let timer;
try {
  server.listen(socketPath);
  await once(server, 'listening');
  const log = openSync(resolve(output, 'uart.log'), 'wx');
  try {
    child = spawn(resolve(upstream, 'harness/run'), [
      resolve(bootloader), '--device', 'netbook', '--card-path', resolve(card),
      '--boot-seconds', '3', '--post-attach-seconds', plan ? '127' : '77', '--quiet-logs',
      ...launchFlags,
      '--serial-attach', '3', attach, '--serial-attach', '3', String(Number(attach) + 2),
      '--serial-capture', resolve(output, 'uart.bin'), '--serial-bridge-socket', socketPath,
    ], {
      cwd: resolve(output), stdio: ['ignore', log, log],
      env: {
        PATH: process.env.PATH, LC_ALL: 'C', PSION_REALTIME: '1',
        PSION_RTC_SEED: '2d3f0b00', PSION_TAP_HOLD_FRAMES: '4',
        PSION_NB_NO_RECPATCH: '1', PSION_S7_REAL_OSCR: '1', PSION_NB_NATIVE_CF: '1', PSION_NB_NATIVE_CF_NO_HANDOFF: '1',
      },
    });
  } finally { closeSync(log); }

  const start = Date.now();
  const ended = once(child, 'exit').then(([code, signal]) => {
    throw new Error(`Harness exited before PLP completion (${code ?? signal})`);
  });
  const watchdog = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error('PLP wall-clock watchdog expired')), plan ? 145000 : 95000);
  });
  await Promise.race([ended, watchdog, (async () => {
    [connection] = await once(server, 'connection');
    let chunks = [];
    connection.on('data', chunk => chunks.push(chunk));
    connection.on('error', () => child.kill());
    client = new PlpClient(
      () => {
        const bytes = Buffer.concat(chunks);
        chunks = [];
        return bytes;
      },
      bytes => { connection.write(bytes); return bytes.length; },
      { pollHz: 50, protocol: 'rfsv32', conSeq: 4, onState: state => console.log(state) },
    );
    client.start();
    await delay(Math.max(0, (Number(attach) + 1) * 1000 - (Date.now() - start)));
    await client.connect(25000);
    console.log(JSON.stringify({ drives: await client.listDrives() }));
    if (guestLog) {
      if (plan) {
        const files = {
          fingerprint: ['PsiAudioProbe.exe'],
          once: ['PsiAudioOnce.exe', 'PsiAudioDiag.ldd'],
          stress: ['PsiAudioStress.exe', 'PsiAudioDiag.ldd', 'once.log'],
        }[guestLog];
        await client.makeDirAll('C:\\PsiAudioM1');
        for (const file of files) {
          const content = await readFile(resolve(plan.stage, file));
          const destination = `C:\\PsiAudioM1\\${file}`;
          await client.uploadFile(destination, content);
          if (!Buffer.from(await client.downloadFile(destination)).equals(content)) {
            throw new Error(`Upload readback failed for ${file}`);
          }
        }
        // The launcher is the final upload, so a recorded launch cannot see
        // a staged launcher until the entire executable set was read back.
        const launcher = await readFile(resolve(plan.launcher));
        await client.uploadFile('C:\\WP5Run.opo', launcher);
        if (!Buffer.from(await client.downloadFile('C:\\WP5Run.opo')).equals(launcher)) {
          throw new Error('Launcher upload readback failed');
        }
        if (Date.now() - start > (plan.taps[0][0] - 3) * 1000) {
          throw new Error('Upload did not complete before the planned launch');
        }
      }
      const resultPath = `C:\\PsiAudioM1\\${guestLog}.log`;
      let partial;
      const deadline = start + (plan ? 125000 : 70000);
      while (Date.now() < deadline) {
        try {
          partial = Buffer.from(await client.downloadFile(resultPath));
          if (/(?:^|\r\n)result=-?\d+\r\n$/.test(partial.toString('ascii'))) {
            await writeFile(resolve(output, `${guestLog}.log`), partial, { flag: 'wx' });
            return;
          }
        } catch (error) {
          if (!/failed: -(1|12)$/.test(error.message)) throw error;
        }
        await delay(500);
      }
      if (partial) await writeFile(resolve(output, `${guestLog}.partial.log`), partial, { flag: 'wx' });
      throw new Error('Guest diagnostic did not write a complete result before the deadline');
    } else {
      const marker = Buffer.from('PsiSound WP5 harmless file transport marker\n');
      await client.uploadFile('C:\\WP5.TXT', marker);
      const downloaded = await client.downloadFile('C:\\WP5.TXT');
      if (!Buffer.from(downloaded).equals(marker)) throw new Error('PLP round trip mismatch');
      console.log('RFSV32 upload and download verified');
      try {
        const fromCard = await client.downloadFile('D:\\WP5.TXT');
        if (!Buffer.from(fromCard).equals(marker)) throw new Error('CF marker mismatch');
        console.log('FAT16 guest read verified');
      } catch (error) {
        if (!/failed: -18$/.test(error.message)) throw error;
        console.error('Guest CompactFlash not ready (-18)');
        process.exitCode = 2;
      }
    }
  })()]);
} finally {
  clearTimeout(timer);
  client?.stop();
  connection?.destroy();
  if (child && child.exitCode === null && child.signalCode === null) {
    const exited = once(child, 'exit');
    child.kill('SIGKILL');
    await exited;
  }
  server.close();
  await rm(tmp, { recursive: true, force: true });
}
