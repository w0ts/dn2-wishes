"""Total Recall with a NEW project that was never saved (docs/design/system/recall-records.md, "What a host may ignore"): what its
first GET sends, what the DN2's image differs in after the SET of that very answer, who writes it, and whether a route set
on T1 arrives on a DN2 with an empty +Drive. The part `new` of emu_recall_set.py's case `set`.
"""

from __future__ import annotations

import emu_recall as ER
import emu_recall_set as ES
import emu_recall_wide as EW

NEW = 0x400428C0                                           # stock's NEW (project, slot)
KITS, KIT, SOUND = 11_403_776, 10_752, 359                             # 129 kits in an image: 0 the one that plays, 1..128
SOUND0, LANE = 60, [36 + 8 * k for k in range(7)]          # a kit's 16 sounds; a sound's link: seven words
KIT_WORD = SOUND0 + 16 * SOUND + 4                # the kit's word that a save writes otherwise than NEW
ALLOWED = ("the project's id", "a sound's link", f"a kit's byte {KIT_WORD}")              # the host rule
ROUTE = (0, 40, 0x6000)                                    # LFO1 -> a sound page's parameter (slot 40), depth


def image_now(b):
    return bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES))


def place(at):
    """an image's byte -> the field it is in, as far as the host rule needs it"""
    if at < 512:
        return "the project's id" if 24 <= at < 28 else "the image's head"
    k, off = divmod(at - KITS, KIT)
    if 0 <= k < 129:
        t, in_sound = divmod(off - SOUND0, SOUND)
        if 0 <= t < 16:
            return f"a sound's link, kit {k}" if any(x <= in_sound < x + 2 for x in LANE) else f"a sound's byte {in_sound}, kit {'0' if not k else '1..128'}"
        return f"a kit's byte {off}, kit {'0' if not k else '1..128'}"
    return "elsewhere"


def apart(x, y):
    """{field: (bytes, the first three)}"""
    out = {}
    for at, (p, q) in enumerate(zip(x, y, strict=True)):
        if p != q:
            n, first = out.setdefault(place(at), (0, []))
            out[place(at)] = n + 1, [*first, (hex(at), f"{p:02x}->{q:02x}")][:3]
    return out


def links(image):
    """the 16 links of the kit that plays, as seven words each, or None"""
    out = []
    for t in range(16):
        at = KITS + SOUND0 + t * SOUND
        words = [image[at + x:at + x + 2].hex() for x in LANE]
        out.append(" ".join(words) if any(w != "0000" for w in words) else None)
    return out


def writers(b, run, *offsets):
    """RUN, and who writes these bytes of the working image: {offset: [(our code or stock's, the value after)]}"""
    from dnfw.mods import waverider as W          # (local: the harness sets the path first)
    ranges = W.c_code_ranges(b.layout)               # (2026-12-27, cfcold) the renderer's chunk and its cold half
    ours = type("Ours", (), {"__contains__": lambda self, pc: any(lo <= pc < hi for lo, hi in ranges)})()
    seen = {at: [] for at in offsets}
    hooks = []
    for at in offsets:
        def on(u, access, address, size, value, user, at=at):
            pc = u.reg_read(b.PC)
            seen[at].append(("ours" if pc in ours else "stock's", hex(pc), hex(value)))
        hooks.append(b.uc.hook_add(b.WRITE, on, begin=ER.WORK_IMAGE + at, end=ER.WORK_IMAGE + at + 1))
    b.uc.ctl_flush_tb()
    run()
    b.unhook(hooks)
    return {hex(at): v[-4:] for at, v in seen.items()}


def ui(b):
    """UI passes with the matrix's: it makes the playing kit's sounds its own (atten.c)"""
    for _ in range(4):
        b.call("mx_poll")
        b.passes(1)
    b.settle()


def fresh_project(b):
    """stock's NEW and its worker's jobs, then a power-off: the live project is the one stock brings back from the working image,
    and none of its sounds has a record of ours (the round on the DN2, 2026-12-18)"""
    b.m.write(b.scratch, bytes(32))
    for at in b.fresh_table():                               # (NEW itself leaves none since 2026-12-18: emu_newproject.py)
        b.m.write(at, bytes(4))
    b.stock(NEW, b.proj, 0xFFFFFFFF)
    b.worker()
    work = image_now(b)
    b.block(True)
    b.power_on(work, b.fresh_table())
    b.block(False)


def asked(b):
    """GET as a host asks, the worker's queue as it is -> (answer, image, records)"""
    from dnfw.recall import trailer as T
    got = b.get(jobs=True)
    frame, rest = T.split(got)
    return got, ER.lz4_unpack(frame), [r.data.hex() for r in T.parse(rest, frame).records] if rest else []


def route_of(b):
    """T1's record: its routes, as the matrix reads them"""
    n = b.guest(b.syms["mxr_get"], 0, b.scratch + 0x400)
    return bytes(b.m.read(b.scratch + 0x400, n)).hex() if 0 < n < 200 else ""


def new(b, facts, notes, say):
    """a NEW project, GET, SET of that answer, GET; then the same with a route on T1 and a DN2 that has none of its records"""
    b.put_back()
    b.worker()
    inherits(b, notes, say)
    fresh_project(b)
    before_ui = image_now(b)                                 # what GET sent while nothing of ours had touched the sounds
    _, image0, records0 = asked(b)
    ui(b)
    table = len(b.table())
    _, image1, records1 = asked(b)
    notes["NEW, the first GET"] = {"links": [x for x in links(image0) if x], "records": records0, "why": b.u32("trc_why")}
    notes["NEW, a GET after our UI passes"] = {"links": links(image1), "records": records1, "entries": table,
                                               "why": b.u32("trc_why"), "differs from the first": apart(image0, image1)}
    say("NEW", notes["NEW, the first GET"], notes["NEW, a GET after our UI passes"])

    plain = ES.packed(ES.marked(before_ui, bytes(16)))       # (the test build's answer: the image as the worker left it)
    at_link, at_kit = KITS + SOUND0 + LANE[0], KITS + KIT + KIT_WORD

    def round_trip():
        b.send(plain)
        ui(b)
        b.worker()
        b.stock(ER.SERIALISE, ER.WORK_IMAGE, ER.LIVE, 0, 0xFFFFFFFF, b.scratch)
    who = writers(b, round_trip, at_link, at_kit)
    after = image_now(b)
    notes["that image recalled, then read back"] = {"differs": apart(before_ui, after), "who writes": who, "links": links(after),
        "the kit's bytes before": before_ui[at_kit - 12:at_kit + 16].hex(" "), "after": after[at_kit - 12:at_kit + 16].hex(" ")}
    say("SET of it", notes["that image recalled, then read back"])
    d = notes["that image recalled, then read back"]["differs"]
    facts["the DN2's round of 2026-12-18: 16 links of 13 B that differ, ours, and one word a kit, stock's, nothing else"] = (
        d.get("a sound's link, kit 0", (0,))[0] == 208 and d.get(f"a kit's byte {KIT_WORD}, kit 1..128", (0,))[0] == 128
        and all(k.startswith(ALLOWED) for k in d) and who[hex(at_link)][-1][0] == "ours" and who[hex(at_kit)][-1][0] == "stock's"
        and links(after)[1] == "5701 bbae e49e 51cf 5ea0 0010 e196")
    route_case(b, facts, notes, say)
    EW.picked(b, facts, notes, say, fresh_project, ui, asked)


def route_case(b, facts, notes, say):
    """T1 gets a route, no SAVE, no LOAD, GET; another DN2 with none of the records gets the answer"""
    from dnfw.recall import trailer as T
    fresh_project(b)
    ui(b)
    src, dest, dep = ROUTE
    first = b.guest(b.syms["mxr_add"], 0, src, dest, dep)    # (LFO1's DEST is free: stock's own fields, and the depth in the record)
    again = b.guest(b.syms["mxr_add"], 0, src, dest + 1, dep)      # (a route of the record)
    env2 = b.guest(b.syms["mxr_add"], 0, 4, dest + 2, 0x5000)
    want = route_of(b)
    links_before = [x for x in links(image_now(b)) if x]
    got, image, records = asked(b)
    frame, rest = T.split(got)
    say("route", {"why not": (first, again, env2), "T1's routes": want, "links in the image before the GET": len(links_before),
                  "links sent": len([x for x in links(image) if x]), "records sent": len(records), "why": b.u32("trc_why")})
    b.put_back()
    b.forget_cells(got)
    had = b.cells_of([r.hash for r in T.parse(rest, frame).records])
    other = route_of(b)
    b.send(got)
    there = route_of(b)
    ui(b)
    later, dest_now = route_of(b), b.guest(b.syms["mxr_dest"], 0, 0)
    depth = b.guest(b.syms["mxr_first_dep"], 0, 0)
    notes["a route on T1 of a NEW project, never saved"] = {
        "the edits' answers": (first, again, env2), "T1's routes": want, "links in the image before the GET": len(links_before),
        "records sent": records, "cells there before the SET": had, "T1 before the SET": other, "T1 after": there, "later": later,
        "LFO1's first route": (dest_now, hex(depth))}
    say("route, the other DN2", notes["a route on T1 of a NEW project, never saved"])
    facts["a route set on T1 of a NEW project, never saved or loaded: GET sends its record, and it is back on a DN2 without it"] = (
        (first, again, env2) == (0, 0, 0) and len(want) >= 16 and other != want and not had and there == later == want
        and (dest_now, depth) == (dest, dep))
    read = image_now_after(b)
    notes["and its read-back"] = apart(ES.marked(image, bytes(16)), read)
    say("read-back", notes["and its read-back"])
    got2, _, records2 = asked(b)
    facts["the next GET there sends the same records"] = sorted(records2) == sorted(records) and bool(got2)
    facts["read back, the image differs only where the host rule says"] = all(k.startswith(ALLOWED) for k in notes["and its read-back"])


def inherits(b, notes, say):
    """stock's NEW over a project whose T1 has routes: its record after it"""
    had = route_of(b)
    b.m.write(b.scratch, bytes(32))
    b.stock(NEW, b.proj, 0xFFFFFFFF)
    b.worker()
    ui(b)
    notes["T1's routes, before and after stock's NEW"] = had, route_of(b)
    say("NEW over a project with routes", notes["T1's routes, before and after stock's NEW"])


def image_now_after(b):
    b.worker()
    b.stock(ER.SERIALISE, ER.WORK_IMAGE, ER.LIVE, 0, 0xFFFFFFFF, b.scratch)
    return image_now(b)

