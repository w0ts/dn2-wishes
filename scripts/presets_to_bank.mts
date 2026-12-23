// The writer half of scripts/presets_to_bank.py: presets into a +Drive preset bank's EMPTY slots, through stock's
// own file API (0x53 list, 0x54-0x56 read, 0x57-0x59 write) and DNX's code for it (third_party/multitone/third_party/DNX,
// AGPL-3.0): listLibraryBank, safeWriteFile (the empty-slot rule, the read-back), readStoredFile, compareStored.
// Run by presets_to_bank.py with DNX's tsx; not meant to be run by hand.
//
//   tsx presets_to_bank.mts PLAN.json --core DNX/packages/core/src [--write] [--fake USED]
//
// PLAN.json: {bank: "B", items: [{file, name, stored (hex)}]} in the order they go.
// Without --fake the wire is this process's stdin/stdout: "TX <hex>" lines out (a SysEx message for the DN2), "RX <hex>"
// lines in (every Elektron API message the DN2 sent); everything else printed is a log line ("LOG ...", "RESULT ...").
// --fake USED: an in-memory +Drive instead (USED: the occupied slots of the bank, "1-40,42,200"), for the dry run.
//
// What it does, and refuses:
//   1. lists the bank (read only) and picks the first N empty slots from the first empty one; fewer empty slots than
//      presets, a protected slot among them, or a listing that is not whole: nothing is written;
//   2. without --write it stops there (the plan, printed);
//   3. with --write, per preset: a fresh listing, the slot must still be empty, safeWriteFile (refuses an occupied or
//      unknown slot itself; reads the file back and compares, the device's own bank/slot stamps +23/+24 excused);
//      the first failure stops the rest;
//   4. lists the bank again and reads every written slot back: its name is the preset's, its bytes are what was sent,
//      and every other slot of the bank has the name and state it had before.
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";

interface Item { file: string; name: string; stored: string }
interface Plan { bank: string; items: Item[] }
interface Frame { msgId: number; respId: number; code: number; body: Uint8Array; isResponse: boolean; terminated: boolean }
interface Transport { request(bytes: Uint8Array, msgId: number, timeoutMs: number): Promise<Frame> }
interface Slot { index: number; name: string; occupied: boolean; writable: boolean }

const argv = process.argv.slice(2);
const opt = (k: string): string | undefined => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; };
const planPath = argv[0]!;
const core = opt("--core")!;
const write = argv.includes("--write");
const fakeUsed = opt("--fake");

const log = (s: string): void => { process.stdout.write(`LOG ${s}\n`); };
const fromHex = (h: string): Uint8Array => Uint8Array.from(h.match(/../g)!.map((b) => parseInt(b, 16)));
const toHex = (b: Uint8Array): string => Buffer.from(b).toString("hex");

const mod = async (p: string): Promise<any> => import(pathToFileURL(`${core}/${p}`).href);
const api = await mod("device/api.ts");
const storage = await mod("device/storage.ts");
const library = await mod("device/library.ts");
const session = await mod("device/storagesession.ts");
const swrite = await mod("device/storagewrite.ts");
const safe = await mod("device/safewrite.ts");

// message ids from 8192 up (Transfer's are below); each call gets a fresh block of 64
let nextId = 8192;
const ids = (): number => { const id = nextId; nextId = nextId + 64 > 60000 ? 8192 : nextId + 64; return id; };

// ---- the wire: stdin/stdout (the Python bridge holds the MIDI port) ---------------------------------------------
function stdioTransport(): Transport {
  const waiting = new Map<number, (f: Frame) => void>();
  createInterface({ input: process.stdin }).on("line", (line) => {
    if (!line.startsWith("RX ")) return;
    let f: Frame;
    try { f = api.decodeMessage(fromHex(line.slice(3).trim())); } catch { return; }
    const w = f.isResponse ? waiting.get(f.respId) : undefined;   // matched by id: other traffic is ignored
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

// ---- the dry run's +Drive: one bank in memory, replies shaped as DNX's own tests shape them ----------------------
function fakeTransport(bank: string, used: Set<number>): Transport & { store: Map<number, { name: string; bytes: Uint8Array }> } {
  const store = new Map<number, { name: string; bytes: Uint8Array }>();
  const filler = (i: number): Uint8Array => { const b = new Uint8Array(64).fill(0x11); b[29] = 1; b[24] = (i - 1) & 0xff; return b; };
  for (const i of used) store.set(i, { name: `USED ${String(i).padStart(3, "0")}`, bytes: filler(i) });
  const protectedSlot = 256;                      // the bank's last slot reads write-protected (factory content)
  const slotOf = (body: Uint8Array): number => {
    const m = new RegExp(`/soundbanks/${bank}/(\\d+)`).exec(Buffer.from(body).toString("latin1"));
    if (!m) throw new Error(`fake: no ${bank} slot path in ${toHex(body)}`);
    return +m[1]!;
  };
  const u32 = (v: number): number[] => [(v >>> 24) & 0xff, (v >>> 16) & 0xff, (v >>> 8) & 0xff, v & 0xff];
  let open = 0, staged: number[] = [], target = 0, writes = 0;
  const t: any = {
    store,
    request(request: Uint8Array, msgId: number): Promise<Frame> {
      const { code, body } = api.decodeMessage(request);
      const reply = (b: number[]): Frame => ({ msgId, respId: msgId, code: code | api.RESPONSE_BIT, body: Uint8Array.from(b), isResponse: true, terminated: true });
      const S = storage.StorageCode;
      switch (code) {
        case S.List: {
          const out: number[] = [1, ...u32(1), ...u32(0), ...u32(256)];
          for (let i = 1; i <= 256; i++) {
            const o = store.get(i);
            out.push(...Buffer.from(o ? o.name : "", "latin1"), 0, 0, 2, ...u32(i), ...u32(359),
              0, i === protectedSlot ? 0x12 : 0x7e, o ? 1 : 0, o ? 1 : 0);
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
        case S.WriteOpen:
          target = slotOf(body); staged = [];
          if (store.has(target)) throw new Error(`fake: a write was opened on occupied slot ${target}`);
          return Promise.resolve(reply([1, 0, 0, 0, 7]));
        case S.Write: staged.push(...body.subarray(16)); return Promise.resolve(reply([1, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 1, 0]));
        case S.WriteClose: {
          const b = Uint8Array.from(staged);
          b[23] = bank.charCodeAt(0) - 65; b[24] = (target - 1) & 0xff;     // the device's own stamps
          const name = nameOfStored(b);
          store.set(target, { name, bytes: b });
          writes++;
          return Promise.resolve(reply([1, 0, 0, 0, 7, 0, 0, 1, 0]));
        }
        default: return Promise.reject(new Error(`fake: unexpected 0x${code.toString(16)} (only list, read and write are used)`));
      }
    },
    get writes() { return writes; },
  };
  return t;
}
// the fake names a written slot as the DN2 does, from the sound itself: the plan carries it beside the bytes
const namesByStored = new Map<string, string>();
const nameOfStored = (b: Uint8Array): string => { const c = Uint8Array.from(b); c[23] = 0; c[24] = 0; return namesByStored.get(toHex(c)) ?? "?"; };

function parseUsed(s: string): Set<number> {
  const out = new Set<number>();
  for (const part of s.split(",").filter(Boolean)) {
    const [a, b] = part.split("-").map(Number);
    for (let i = a!; i <= (b ?? a!); i++) out.add(i);
  }
  return out;
}

// The 4 ASCII digits at +9..+12 are the storage version the DN2 stamps on every file it stores (the repo's presets say
// "0049", stock 1.12 stores them as "0062"; measured on B085, 2026-12-21): a correct write differs there.
const VERSION_STAMP: ReadonlySet<number> = new Set([9, 10, 11, 12]);


// ---- the job -----------------------------------------------------------------------------------------------------
async function listBank(io: Transport, bank: string): Promise<Slot[]> {
  const b = await library.listLibraryBank(io, "preset", bank, { msgId: ids(), timeoutMs: 5000 });
  if (b.entries.length !== library.BANK_SIZE.preset) throw new Error(`bank ${bank} listed ${b.entries.length} slots, not ${library.BANK_SIZE.preset}`);
  return b.entries.map((e: Slot) => ({ index: e.index, name: e.name, occupied: e.occupied, writable: e.writable }));
}

async function main(): Promise<number> {
  const plan: Plan = JSON.parse(readFileSync(planPath, "utf8"));
  const bank = plan.bank;
  if (!/^[A-H]$/.test(bank)) throw new Error(`bank ${bank}: A..H only`);
  for (const it of plan.items) {
    const s = fromHex(it.stored);
    if (s[29] !== 1) throw new Error(`${it.file}: not the stored form (+29 is not 1)`);
    s[23] = 0; s[24] = 0;
    namesByStored.set(toHex(s), it.name);
  }
  const io: Transport = fakeUsed !== undefined ? fakeTransport(bank, parseUsed(fakeUsed)) : stdioTransport();

  const before = await listBank(io, bank);
  const used = before.filter((e) => e.occupied);
  const firstEmpty = before.find((e) => !e.occupied);
  log(`bank ${bank}: ${used.length} of 256 used, ${256 - used.length} empty; first empty ${firstEmpty ? `${bank}${String(firstEmpty.index).padStart(3, "0")}` : "none"}`);
  const empties = before.filter((e) => !e.occupied && firstEmpty && e.index >= firstEmpty.index);
  if (empties.length < plan.items.length) { log(`REFUSED: ${empties.length} empty slots from the first empty one, ${plan.items.length} presets: nothing written`); return 2; }
  const slots = empties.slice(0, plan.items.length);
  const locked = slots.filter((e) => !e.writable);
  if (locked.length) { log(`REFUSED: write-protected empty slot(s) ${locked.map((e) => e.index).join(", ")} among the targets: nothing written`); return 2; }
  plan.items.forEach((it, i) => log(`plan ${bank}${String(slots[i]!.index).padStart(3, "0")} <- ${it.name}  (${it.file}, ${it.stored.length / 2} bytes)`));
  log(`plan: ${plan.items.length} presets into ${bank}${String(slots[0]!.index).padStart(3, "0")}..${bank}${String(slots.at(-1)!.index).padStart(3, "0")}${slots.at(-1)!.index - slots[0]!.index + 1 !== slots.length ? " (used slots between them are skipped)" : ""}`);
  if (!write) { log("read only (no --write): nothing written"); return 0; }

  const done: { slot: number; item: Item }[] = [];
  for (const [i, it] of plan.items.entries()) {
    const want = slots[i]!.index;
    const fresh = (await listBank(io, bank)).find((e) => e.index === want)!;   // "a listing taken now"
    if (fresh.occupied) { log(`STOPPED: ${bank}${want} is no longer empty (it holds "${fresh.name}"); ${done.length} written`); return 3; }
    const r = await safe.safeWriteFile({
      gate: () => {}, transport: io, path: library.slotPath("preset", bank, want), name: it.name, bytes: fromHex(it.stored),
      target: { name: fresh.name, kind: "file", index: want, occupied: false, writable: fresh.writable },
      confirm: (rev: { replacing?: string; target: { occupied?: boolean } }) => rev.replacing === undefined && rev.target.occupied === false,
      msgId: ids(), verifyMsgId: ids(), timeoutMs: 5000, stamped: VERSION_STAMP,
    });
    if (r.cancelled || !r.committed || !r.verified) {
      log(`STOPPED at ${bank}${want} (${it.name}): committed ${r.committed}, verified ${r.verified}${r.mismatches.length ? `, ${r.mismatches.map((m: { reason: string }) => m.reason).join("; ")}` : ""}; ${done.length} written before it`);
      return 4;
    }
    done.push({ slot: want, item: it });
    log(`wrote ${bank}${String(want).padStart(3, "0")} <- ${it.name} (read back: same bytes)`);
  }

  // the check after: names, bytes, and nothing else moved
  const after = await listBank(io, bank);
  const bad: string[] = [];
  const ours = new Map(done.map((d) => [d.slot, d.item]));
  for (const e of after) {
    const it = ours.get(e.index);
    if (it) {
      if (!e.occupied || e.name.trim() !== it.name.trim()) bad.push(`${bank}${e.index}: holds "${e.name}" (occupied ${e.occupied}), expected "${it.name}"`);
      const got = await session.readStoredFile(library.slotPath("preset", bank, e.index), { transport: io, ...swrite.readFormOption(library.slotPath("preset", bank, e.index)), msgId: ids(), timeoutMs: 5000 });
      const mm = safe.compareStored(fromHex(it.stored), got.bytes, VERSION_STAMP);
      if (mm.length) bad.push(`${bank}${e.index} (${it.name}): ${mm.map((m: { reason: string }) => m.reason).join("; ")}`);
    } else {
      const was = before.find((b) => b.index === e.index)!;
      if (was.occupied !== e.occupied || was.name !== e.name) bad.push(`${bank}${e.index}: was "${was.name}" (occupied ${was.occupied}), now "${e.name}" (occupied ${e.occupied}): not ours`);
    }
  }
  if (bad.length) { bad.forEach((b) => log(`CHECK FAILED ${b}`)); return 5; }
  log(`RESULT ${done.length} written into bank ${bank}, every one read back by name and bytes; the other ${256 - done.length} slots unchanged`);
  return 0;
}

main().then((rc) => process.exit(rc), (e) => { log(`ERROR ${e instanceof Error ? e.message : String(e)}`); process.exit(1); });
