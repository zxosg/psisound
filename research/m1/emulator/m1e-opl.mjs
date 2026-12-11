import { execFileSync, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { once } from 'node:events';
import { closeSync, openSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { registerHooks } from 'node:module';
import { createServer } from 'node:net';
import { basename, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { setTimeout as sleep } from 'node:timers/promises';

const [upstream, harness, boot, reference, card, packageDir, validator, out, build, audioProfile = 'strict'] = process.argv.slice(2);
const romHashes = {
  450: 'ff27cf57144a803701ddb7f63682604ad236f50c39caba7b75153a9dbb26cf18',
  254: '290cf0f2f30b88cb4d4f1eef0cd0783384b1337ac8c834abf45323a6ce611b9e',
};
if (audioProfile !== 'strict' && (audioProfile !== 'verified-450' || build !== '450')) throw new Error('Unsupported audio profile');
if (!romHashes[build]) throw new Error('usage: m1e-opl.mjs UPSTREAM HARNESS LOADER OS_IMAGE CARD PACKAGE VALIDATOR NEW_DIR BUILD');
const sha = data => createHash('sha256').update(data).digest('hex');
const bootHash = '76d18f8b9cc86a7a338274d151b14ef4bdb36d86402e169debc3e56313cc7d1a';
const driverHash = 'c0b193550522e1c52770678796356c60b269bb13d476b23694433c54b036b729';
const expectedNames = ['PsiAudioProbe.exe', 'PsiAudioOnce.exe', 'PsiAudioStress.exe', 'PsiAudioDiag.ldd', 'M1ELaunch.opo'];
const manifest = new Map((await readFile(resolve(packageDir, 'SHA256SUMS'), 'ascii')).trim().split('\n').map(line => {
  const match = /^([a-f0-9]{64})  ([a-z0-9_.-]+)$/i.exec(line);
  if (!match) throw new Error('Invalid manifest entry');
  return [match[2], match[1]];
}));
const artifacts = new Map();
for (const name of expectedNames) {
  const bytes = await readFile(resolve(packageDir, name));
  if (sha(bytes) !== manifest.get(name)) throw new Error(`Invalid package hash for ${name}`);
  artifacts.set(name, bytes);
}
if (manifest.get('PsiAudioDiag.ldd') !== driverHash) throw new Error('Wrong diagnostic driver');
const header = await readFile(reference);
const cardBytes = await readFile(card);
const cardHash = sha(cardBytes);
if (sha(header) !== romHashes[build] || sha(await readFile(boot)) !== bootHash
   || cardBytes.indexOf(header) < 0) throw new Error('The local reference and boot card must contain the same pinned OS image');
const revision = execFileSync('git', ['-C', upstream, 'rev-parse', 'HEAD'], {encoding: 'utf8'}).trim();
if (revision !== '774e230e8f9e9c4cf188b164910f6bb8d54609c6') throw new Error('Wrong upstream revision');
execFileSync('git', ['-C', upstream, 'diff', '--quiet', 'HEAD']);
const frontend = pathToFileURL(resolve(upstream, 'frontend') + '/').href;
registerHooks({
  resolve(specifier, context, next) {
    try { return next(specifier, context); } catch (error) {
      if (error.code !== 'ERR_MODULE_NOT_FOUND' || !context.parentURL?.startsWith(frontend)
          || !specifier.startsWith('.') || /\.[a-z]+$/i.test(specifier)) throw error;
      return next(specifier + '.ts', context);
    }
  },
});
const { PlpClient } = await import(new URL('src/lib/plp/client-spec.ts', frontend));
const target = 'C:\\PsiAudioM1\\';
const deadline = (promise, ms, message) => {
  let timer;
  return Promise.race([promise, new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error(message)), ms);
  })]).finally(() => clearTimeout(timer));
};
const output = resolve(out);
await mkdir(output, { mode: 0o700 });
const result = { build: Number(build), audioProfile, gitRevision: revision, harnessSha256: sha(await readFile(harness)),
  cardSha256: cardHash, romSha256: sha(header), manifest: Object.fromEntries(manifest), phases: {} };
const tmp = await mkdtemp('/tmp/psisound-m1e-');
const socket = join(tmp, 'uart');
const server = createServer();
let child;
let connection;
let client;
let exited;
let sequenceFinished = false;
try {
  server.listen(socket);
  await once(server, 'listening');
  const log = openSync(resolve(output, 'harness.log'), 'wx');
  try {
    const row = build === '450' ? '439' : '142';
    const args = [resolve(boot), '--device', 'netbook', '--card-path', resolve(card),
      '--boot-seconds', '3', '--post-attach-seconds', '142', '--tap-seq', '44', '78', row,
      '--tap-seq', '44.20', '78', row, '--serial-attach', '3', '22', '--serial-attach', '3', '24',
      '--serial-capture', 'uart.bin', '--serial-bridge-socket', socket, '--pc-sample-hz', '64',
      '--screenshot-every', '10', 'frame', '--screenshot', 'last.pgm',
      '--summary-json', 'harness-summary.json'];
    child = spawn(resolve(harness), args, {
      cwd: output, stdio: ['ignore', log, log],
      env: { PATH: process.env.PATH, LC_ALL: 'C', PSION_REALTIME: '1', PSION_RTC_SEED: '2d3f0b00',
        ...(audioProfile === 'strict' ? {PSION_NB_STRICT_ROM: '1'} : {}), PSION_NB_NO_RECPATCH: '1', PSION_S7_REAL_OSCR: '1',
        PSION_TAP_HOLD_FRAMES: '4', PSION_NB_NATIVE_CF: '1', PSION_NB_NATIVE_CF_NO_HANDOFF: '1',
        PSIAUDIO_M1E_ROM_BYTES: String(header.length - 256) },
    });
  } finally { closeSync(log); }
  exited = once(child, 'exit');
  const premature = exited.then(([code, signal]) => {
    result.harnessExit = code ?? signal;
    if (!sequenceFinished) throw new Error(`Harness exited during the guest sequence (${code ?? signal})`);
  });
  const sequence = async () => {
    [connection] = await once(server, 'connection');
    let chunks = [];
    connection.on('data', chunk => chunks.push(chunk));
    connection.on('error', error => console.error(error));
    client = new PlpClient(
      () => { const data = Buffer.concat(chunks); chunks = []; return data; },
      bytes => { connection.write(bytes); return bytes.length; },
      {pollHz: 50, protocol: 'rfsv32', conSeq: 4, chunkSize: 1024, requestTimeoutMs: 12000,
        onState: state => console.log('PLP', state)},
    );
    client.start();
    await sleep(23000);
    await client.connect(30000);
    console.log('Guest drives', await client.listDrives());
    await client.makeDirAll(target);
    const get = path => client.downloadFile(path).then(bytes => Buffer.from(bytes));
    const put = async (targetPath, bytes) => {
      await client.uploadFile(targetPath, bytes);
      if (sha(await get(targetPath)) !== sha(bytes)) throw new Error(`Upload readback mismatch for ${basename(targetPath)}`);
      console.log('Uploaded and verified', targetPath, sha(bytes));
    };
    const byName = name => put(target + name, artifacts.get(name));
    const publishRequest = async phase => {
      const staging = target + phase + '.pending';
      const ready = target + phase + '.req';
      await put(staging, Buffer.from('run\r\n'));
      // RFSV32 RENAME (0x1f) takes two length-prefixed ASCII names. The
      // host never opens the published name, so the guest can delete it
      // as soon as the server completes this same-directory rename.
      const rfsv = client.rfsv;
      if (!rfsv) throw new Error('Remote Link disconnected before request publication');
      const encodeName = name => {
        const bytes = Buffer.from(name, 'ascii');
        const field = Buffer.alloc(2 + bytes.length);
        field.writeUInt16LE(bytes.length);
        bytes.copy(field, 2);
        return field;
      };
      const header = Buffer.alloc(4);
      header.writeUInt16LE(0x1f);
      header.writeUInt16LE(rfsv.nextOpId(), 2);
      const reply = await rfsv.send(Buffer.concat([header, encodeName(staging), encodeName(ready)]), false);
      if (reply.status !== 0) throw new Error(`RENAME(${staging}, ${ready}) failed: ${reply.status}`);
      console.log('Published closed request', ready);
    };
    const waitFor = async (name, complete, ms = 35000) => {
      const until = Date.now() + ms;
      let partial;
      while (Date.now() < until) {
        try {
          partial = await get(target + name);
          if (complete.test(partial.toString('ascii'))) return partial;
        } catch (error) {
          if (!/failed: -(1|12|14|21)$/.test(error.message)) throw error;
        }
        await sleep(350);
      }
      if (partial) await writeFile(resolve(output, name + '.partial'), partial);
      throw new Error(`Guest deadline waiting for ${name}`);
    };
    await put('C:\\Documents\\0WP5PROBE.opo', artifacts.get('M1ELaunch.opo'));
    const ready = await waitFor('ready.ack', /ready=1\r\n$/);
    await writeFile(resolve(output, 'ready.ack'), ready);
    const ran = new Set();
    const phase = async (guestPhase, label) => {
      const ackName = guestPhase + '.ack';
      if (ran.has(guestPhase)) await client.deleteFile(target + ackName);
      ran.add(guestPhase);
      await publishRequest(guestPhase);
      const ack = await waitFor(ackName, /\r\nend=1\r\n$/, 55000);
      await writeFile(resolve(output, label + '.ack'), ack);
      const fields = Object.fromEntries(ack.toString('ascii').trim().split('\r\n').map(line => line.split('=')));
      if (fields.phase !== guestPhase || Number(fields.launcher_error) || Number(fields.thread) <= 0
          || !/^-?\d+$/.test(fields.exit_status)) throw new Error(`OPL launcher failed for ${label}: ${ack}`);
      const check = { exit: Number(fields.exit_status), thread: Number(fields.thread) };
      result.phases[label] = check;
      console.log(label, check);
      return check;
    };
    const guestLog = async (file, label, check) => {
      const bytes = await waitFor(file, /\r\nresult=-?\d+\r\n$/, 6000);
      await writeFile(resolve(output, label + '.log'), bytes);
      const text = bytes.toString('ascii');
      const code = Number(/\r\nresult=(-?\d+)\r\n$/.exec(text)[1]);
      if (code !== check.exit) throw new Error(`Guest result and thread exit differ for ${label}`);
      check.freeRamBytes = [...text.matchAll(/^free_ram_bytes=(\d+)\r?$/gm)].map(match => Number(match[1]));
      if (code !== 0) console.log(text);
      return { bytes, text };
    };
    const validate = (name, file = name) => execFileSync('python3', [resolve(validator), 'verify-log',
      '--build', build, '--phase', name, resolve(output, file + '.log')], {stdio: 'inherit'});
    const requireRejection = (check, text, code, marker) => {
      if (check.exit !== code || !text.includes(marker + '\r\n') || text.includes('ABOUT_TO_LOAD')
          || check.freeRamBytes.length) throw new Error(`Incorrect guest rejection for ${marker}`);
    };
    await byName('PsiAudioProbe.exe');
    const fp = await phase('probe', 'fingerprint');
    const priorProbe = await guestLog('fingerprint.log', 'fingerprint', fp);
    const duplicate = await phase('probe', 'existing-log');
    const unchanged = await get(target + 'fingerprint.log');
    await writeFile(resolve(output, 'existing-after.log'), unchanged);
    if (duplicate.exit !== -11 || !unchanged.equals(priorProbe.bytes)) {
      throw new Error('Exclusive existing-log guard did not return KErrAlreadyExists and preserve the log');
    }
    duplicate.pass = true;
    if (fp.exit !== 0) throw new Error(`Fingerprint blocked the lifecycle on Build ${build} (guest result ${fp.exit})`);
    validate('fingerprint');
    fp.pass = true;

    await byName('PsiAudioOnce.exe');
    const inert = Buffer.alloc(artifacts.get('PsiAudioDiag.ldd').length, 0x41);
    result.inertNegativeSha256 = sha(inert);
    await put(target + 'PsiAudioDiag.ldd', inert);
    const wrong = await phase('once', 'wrong-ldd');
    const bad = await guestLog('once.log', 'wrong-ldd', wrong);
    requireRejection(wrong, bad.text, -5, 'LDD_REJECTED');
    wrong.pass = true;
    await client.deleteFile(target + 'once.log');
    await byName('PsiAudioDiag.ldd');
    const single = await phase('once', 'once');
    const onceLog = await guestLog('once.log', 'once', single);
    validate('once');
    single.postUnloadDrives = await client.listDrives();
    single.pass = true;

    await byName('PsiAudioStress.exe');
    await client.deleteFile(target + 'once.log');
    const missing = await phase('stress', 'missing-once');
    const missingLog = await guestLog('stress.log', 'missing-once', missing);
    requireRejection(missing, missingLog.text, -18, 'ONCE_PASS_REQUIRED');
    missing.pass = true;
    await client.deleteFile(target + 'stress.log');
    await put(target + 'once.log', onceLog.bytes);
    const stress = await phase('stress', 'stress');
    await guestLog('stress.log', 'stress', stress);
    validate('stress');
    stress.postUnloadDrives = await client.listDrives();
    stress.pass = true;
  };
  try { await deadline(Promise.race([premature, sequence()]), 131000, 'M1-E execution watchdog'); }
  catch (error) {
    result.error = error.message;
    console.error(error);
    process.exitCode = 1;
  }
  sequenceFinished = true;
  if (client?.state === 'connected') {
    try { result.finalResponsiveDrives = await client.listDrives(); } catch { /* preserved in logs */ }
  }
  client?.stop();
  connection?.end();
  await deadline(exited, 120000, 'Emulator shutdown watchdog');
} catch (error) {
  console.error(error);
  result.error = error.message;
  process.exitCode = 1;
} finally {
  client?.stop();
  connection?.destroy();
  if (child && child.exitCode === null && child.signalCode === null) {
    const exited = once(child, 'exit');
    child.kill('SIGKILL');
    await exited;
  }
  server.close();
  await rm(tmp, {recursive: true, force: true});
  result.referencesUnchanged = sha(await readFile(reference)) === romHashes[build]
    && sha(await readFile(boot)) === bootHash && sha(await readFile(card)) === cardHash;
  if (!result.referencesUnchanged) process.exitCode = 1;
  await writeFile(resolve(output, 'result.json'), JSON.stringify(result, null, 2) + '\n');
}
