// The writer half of scripts/presets_layout.py: a +Drive preset bank made to match a layout (presets_sets.BANKS), through
// stock's own file API and DNX's code for it (third_party/multitone/third_party/DNX, AGPL-3.0): listLibraryBank,
// readStoredFile, safeWriteFile (overwrite only with its backup hook), compareStored, deleteRequest.
// Run by presets_layout.py with DNX's tsx; not meant to be run by hand.
//
//   tsx presets_layout.mts PLAN.json --core DNX/packages/core/src --backup DIR (--save | --write) [--fake USED]
//
// PLAN.json: {bank, items: [{slot, file, name, stored (hex)}], kept: [slots left as they are]}.
// --save   read only: lists the bank and reads every occupied slot into DIR (NNN.payload, the stored form a write takes
//          back as it is, and index.json: the listing). Nothing is written.
// --write  needs DIR/index.json from a --save of this bank whose listing is the bank's listing now (else refused);
//          per planned slot: the same name and bytes already there: left; else written (an occupied slot through
//          safeWriteFile's overwrite, its backup hook checking that DIR holds that slot's bytes as they are now); then
//          every occupied slot that is neither planned nor kept is deleted (DIR holds its bytes); then the bank listed
//          and every planned slot read back by name and bytes, every kept slot as before, every other slot empty.
// --fake USED: an in-memory bank whose slots USED ("1-40,42") hold filler sounds, for the dry run of both modes.
import { mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";

interface Item { slot: number; file: string; name: string; stored: string }
interface Plan { bank: string; items: Item[]; kept: number[] }
interface Frame { msgId: number; respId: number; code: number; body: Uint8Array; isResponse: boolean; terminated: boolean }
interface Transport { request(bytes: Uint8Array, msgId: number, timeoutMs: number): Promise<Frame> }
interface Slot { index: number; name: string; occupied: boolean; writable: boolean }

const argv = process.argv.slice(2);
const opt = (k: string): string | undefined => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; };
const planPath = argv[0]!;
const core = opt("--core")!;
const backupDir = opt("--backup")!;
const save = argv.includes("--save");
const write = argv.includes("--write");
const fakeUsed = opt("--fake");

const log = (s: string): void => { process.stdout.write(`LOG ${s}\n`); };
const fromHex = (h: string): Uint8Array => Uint8Array.from(h.match(/../g)!.map((b) => parseInt(b, 16)));
const toHex = (b: Uint8Array): string => Buffer.from(b).toString("hex");
const n3 = (i: number): string => String(i).padStart(3, "0");

const mod = async (p: string): Promise<any> => import(pathToFileURL(`${core}/${p}`).href);
const api = await mod("device/api.ts");
const storage = await mod("device/storage.ts");
const library = await mod("device/library.ts");
const session = await mod("device/storagesession.ts");
const swrite = await mod("device/storagewrite.ts");
const safe = await mod("device/safewrite.ts");

let nextId = 8192;
const ids = (): number => { const id = nextId; nextId = nextId + 64 > 60000 ? 8192 : nextId + 64; return id; };
const T = 5000;
// the storage version the DN2 stamps at +9..+12 ("0049" in the repo's files, "0062" stored by 1.12) and its own bank/slot
// at +23/+24: a correct write differs there
const STAMPED: ReadonlySet<number> = new Set([9, 10, 11, 12]);

function stdioTransport(): Transport {
  const waiting = new Map<number, (f: Frame) => void>();
  createInterface({ input: process.stdin }).on("line", (line) => {
    if (!line.startsWith("RX ")) return;
    let f: Frame;
    try { f = api.decodeMessage(fromHex(line.slice(3).trim())); } catch { return; }
    const w = f.isResponse ? waiting.get(f.respId) : undefined;
    if (w) { waiting.delete(f.respId); w(f); }
  });
  return {
    request(bytes, msgId, timeoutMs) {
      return new Promise((resolve, reject) => {
        const t = setTimeout(() => { waiting.delete(msgId); reject(new Error(`no answer to message ${msgId} in ${timeoutMs} ms`)); }, timeoutMs);
        waiting.set(msgId, (f) => { clearTimeout(t); resolve(f); });
        process.stdout.write(`TX ${toHex(bytes)}\n`);
      });
    },
  };
}

// ---- the dry run's +Drive: one bank in memory (list, read, write with overwrite, delete) -------------------------
function fakeTransport(bank: string, used: Set<number>): Transport {
  const store = new Map<number, { name: string; bytes: Uint8Array }>();
  const filler = (i: number): Uint8Array => { const b = new Uint8Array(64).fill(0x11); b[29] = 1; b[23] = bank.charCodeAt(0) - 65; b[24] = (i - 1) & 0xff; return b; };
  for (const i of used) store.set(i, { name: `USED ${n3(i)}`, bytes: filler(i) });
  const slotOf = (body: Uint8Array): number => {
    const m = new RegExp(`/soundbanks/${bank}/(\\d+)`).exec(Buffer.from(body).toString("latin1"));
    if (!m) throw new Error(`fake: no ${bank} slot path in ${toHex(body)}`);
    return +m[1]!;
  };
  const u32 = (v: number): number[] => [(v >>> 24) & 0xff, (v >>> 16) & 0xff, (v >>> 8) & 0xff, v & 0xff];
  let open = 0, staged: number[] = [], target = 0;
  return {
    request(request: Uint8Array, msgId: number): Promise<Frame> {
      const { code, body } = api.decodeMessage(request);
      const reply = (b: number[]): Frame => ({ msgId, respId: msgId, code: code | api.RESPONSE_BIT, body: Uint8Array.from(b), isResponse: true, terminated: true });
      const S = storage.StorageCode;
      switch (code) {
        case S.List: {
          const out: number[] = [1, ...u32(1), ...u32(0), ...u32(256)];
          for (let i = 1; i <= 256; i++) {
            const o = store.get(i);
            out.push(...Buffer.from(o ? o.name : "", "latin1"), 0, 0, 2, ...u32(i), ...u32(359), 0, 0x7e, o ? 1 : 0, o ? 1 : 0);
          }
          return Promise.resolve(reply(out));
        }
        case S.Open: open = slotOf(body); return Promise.resolve(reply([1, 0, 0, 0, 1, 0, 0, 8, 0, 1]));
        case S.Read: {
          const seq = ((body[4] ?? 0) << 24) | ((body[5] ?? 0) << 16) | ((body[6] ?? 0) << 8) | (body[7] ?? 0);
          if (seq === 0) return Promise.resolve(reply([1, 0, 0, 0, 1, 0x40, 0x12, 0xc3, 0x44, 0x41, 0xbc, 0xff, 0x90, 0, 0xff, 0xff, 0xff, 0xff, 0, 0, 0, 0]));
          const data = [...(store.get(open)?.bytes ?? new Uint8Array())];
          return Promise.resolve(reply([1, 0, 0, 0, 1, ...u32(1), 0, 0, 3, 0xe8, 1, 0, 0, 0, 0, ...u32(data.length), ...data]));
        }
        case S.Close: return Promise.resolve(reply([1, 0, 0, 0, 1, 0, 0, 0, 0x81]));
        case S.WriteOpen: target = slotOf(body); staged = []; return Promise.resolve(reply([1, 0, 0, 0, 7]));
        case S.Write: staged.push(...body.subarray(16)); return Promise.resolve(reply([1, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 1, 0]));
        case S.WriteClose: {
          const b = Uint8Array.from(staged);
          b[23] = bank.charCodeAt(0) - 65; b[24] = (target - 1) & 0xff;
          store.set(target, { name: fakeNames.get(target) ?? "?", bytes: b });
          return Promise.resolve(reply([1, 0, 0, 0, 7, 0, 0, 1, 0]));
        }
        case S.Delete: store.delete(slotOf(body)); return Promise.resolve(reply([1]));
        default: return Promise.reject(new Error(`fake: unexpected 0x${code.toString(16)}`));
      }
    },
  };
}
const fakeNames = new Map<number, string>();   // the fake names a written slot by the plan (the DN2 reads the sound's own)

function parseUsed(s: string): Set<number> {
  const out = new Set<number>();
  for (const part of s.split(",").filter(Boolean)) {
    const [a, b] = part.split("-").map(Number);
    for (let i = a!; i <= (b ?? a!); i++) out.add(i);
  }
  return out;
}

async function listBank(io: Transport, bank: string): Promise<Slot[]> {
  const b = await library.listLibraryBank(io, "preset", bank, { msgId: ids(), timeoutMs: T });
  if (b.entries.length !== library.BANK_SIZE.preset) throw new Error(`bank ${bank} listed ${b.entries.length} slots, not ${library.BANK_SIZE.preset}`);
  return b.entries.map((e: Slot) => ({ index: e.index, name: e.name, occupied: e.occupied, writable: e.writable }));
}

async function readSlot(io: Transport, bank: string, i: number): Promise<Uint8Array> {
  const path = library.slotPath("preset", bank, i);
  return (await session.readStoredFile(path, { transport: io, ...swrite.readFormOption(path), msgId: ids(), timeoutMs: T })).bytes;
}

const sameListing = (a: Slot[], b: Slot[]): boolean =>
  a.length === b.length && a.every((e, k) => e.index === b[k]!.index && e.name === b[k]!.name && e.occupied === b[k]!.occupied);

async function doSave(io: Transport, bank: string): Promise<number> {
  const slots = await listBank(io, bank);
  mkdirSync(backupDir, { recursive: true });
  const used = slots.filter((e) => e.occupied);
  for (const e of used) writeFileSync(`${backupDir}/${n3(e.index)}.payload`, await readSlot(io, bank, e.index));
  writeFileSync(`${backupDir}/index.json`, JSON.stringify({ bank, slots }, null, 1));
  log(`RESULT bank ${bank}: ${used.length} occupied slots read into ${backupDir} (index.json + NNN.payload); nothing written`);
  return 0;
}

async function doWrite(io: Transport, plan: Plan): Promise<number> {
  const bank = plan.bank;
  if (!existsSync(`${backupDir}/index.json`)) { log(`REFUSED: no backup of bank ${bank} in ${backupDir} (--save first)`); return 2; }
  const saved = JSON.parse(readFileSync(`${backupDir}/index.json`, "utf8"));
  const now = await listBank(io, bank);
  if (saved.bank !== bank || !sameListing(saved.slots, now)) { log(`REFUSED: bank ${bank} changed since its backup in ${backupDir} (--save again)`); return 2; }
  const backedUp = (i: number): boolean => existsSync(`${backupDir}/${n3(i)}.payload`);
  const kept = new Set(plan.kept);
  const planned = new Map(plan.items.map((it) => [it.slot, it]));
  const locked = now.filter((e) => (planned.has(e.index) || (e.occupied && !kept.has(e.index))) && !e.writable);
  if (locked.length) { log(`REFUSED: write-protected slot(s) ${locked.map((e) => e.index).join(", ")}: nothing written`); return 2; }
  let wrote = 0, left = 0, deleted = 0;
  for (const it of plan.items) {
    const e = now.find((s) => s.index === it.slot)!;
    if (e.occupied && e.name.trim() === it.name.trim()
        && safe.compareStored(fromHex(it.stored), await readSlot(io, bank, it.slot), STAMPED).length === 0) { left++; continue; }
    if (e.occupied && !backedUp(it.slot)) { log(`STOPPED: ${bank}${n3(it.slot)} holds "${e.name}" and has no backup`); return 3; }
    fakeNames.set(it.slot, it.name);
    const r = await safe.safeWriteFile({
      gate: () => {}, transport: io, path: library.slotPath("preset", bank, it.slot), name: it.name, bytes: fromHex(it.stored),
      target: { name: e.name, kind: "file", index: it.slot, occupied: e.occupied, writable: e.writable },
      overwrite: e.occupied,
      onBackup: async (b: { bytes: Uint8Array }) => {
        const was = readFileSync(`${backupDir}/${n3(it.slot)}.payload`);
        if (Buffer.compare(Buffer.from(b.bytes), was) !== 0) throw new Error(`${bank}${n3(it.slot)}: its bytes differ from the backup`);
      },
      confirm: () => true, msgId: ids(), verifyMsgId: ids(), timeoutMs: T, stamped: STAMPED,
    });
    if (r.cancelled || !r.committed || !r.verified) {
      log(`STOPPED at ${bank}${n3(it.slot)} (${it.name}): committed ${r.committed}, verified ${r.verified}; ${wrote} written before it`);
      return 4;
    }
    wrote++;
    log(`wrote ${bank}${n3(it.slot)} <- ${it.name}${e.occupied ? ` (was "${e.name}")` : ""}`);
  }
  for (const e of now) {
    if (!e.occupied || planned.has(e.index) || kept.has(e.index)) continue;
    if (!backedUp(e.index)) { log(`STOPPED: ${bank}${n3(e.index)} holds "${e.name}" and has no backup`); return 3; }
    const id = ids();
    await io.request(storage.deleteRequest(id, library.slotPath("preset", bank, e.index)), id, T);
    deleted++;
    log(`deleted ${bank}${n3(e.index)} (was "${e.name}")`);
  }
  const after = await listBank(io, bank);
  const bad: string[] = [];
  for (const e of after) {
    const it = planned.get(e.index);
    if (it) {
      if (!e.occupied || e.name.trim() !== it.name.trim()) bad.push(`${bank}${n3(e.index)}: holds "${e.name}", expected "${it.name}"`);
      else {
        const mm = safe.compareStored(fromHex(it.stored), await readSlot(io, bank, e.index), STAMPED);
        if (mm.length) bad.push(`${bank}${n3(e.index)} (${it.name}): ${mm.map((m: { reason: string }) => m.reason).join("; ")}`);
      }
    } else if (kept.has(e.index)) {
      const was = now.find((b) => b.index === e.index)!;
      if (was.occupied !== e.occupied || was.name !== e.name) bad.push(`${bank}${n3(e.index)}: kept, but was "${was.name}", now "${e.name}"`);
    } else if (e.occupied) bad.push(`${bank}${n3(e.index)}: holds "${e.name}", expected empty`);
  }
  if (bad.length) { bad.forEach((b) => log(`CHECK FAILED ${b}`)); return 5; }
  log(`RESULT bank ${bank}: ${wrote} written, ${left} already right, ${deleted} deleted, ${kept.size} kept; every planned slot read back by name and bytes, the rest empty`);
  return 0;
}

async function main(): Promise<number> {
  const plan: Plan = JSON.parse(readFileSync(planPath, "utf8"));
  if (!/^[A-H]$/.test(plan.bank)) throw new Error(`bank ${plan.bank}: A..H only`);
  if (save === write) throw new Error("one of --save or --write");
  const io: Transport = fakeUsed !== undefined ? fakeTransport(plan.bank, parseUsed(fakeUsed)) : stdioTransport();
  return save ? doSave(io, plan.bank) : doWrite(io, plan);
}

main().then((rc) => process.exit(rc), (e) => { log(`ERROR ${e instanceof Error ? e.message : String(e)}`); process.exit(1); });
