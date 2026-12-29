"""The RAM guard's own logic, without an emulator (scripts/emulib/ramguard.py, 2026-11-17).

`no_dma` rows (lfo4's LFO state arrays): any DMA or uncached-alias write into them fails, whatever it
writes and whether or not the byte was armed; the CPU writes them freely (they are state).
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

from emulib import ramguard  # noqa: E402

ALIAS = ramguard.ALIAS
STATE = 0x46808000


def _guard():
    g = ramguard.Guard([
        {"name": "code", "load": 0x46A40000, "code": "4e754e75", "const_end": 0x46A40004},
        {"name": "LFO state LIVE", "load": STATE, "code": "00" * 16, "const_end": STATE, "no_dma": True},
    ])
    g.started = True
    return g


def test_dma_into_lfo_state_fails_even_unarmed():
    g = _guard()
    g.host_write(STATE + 4, b"\x12\x34", dma=True)
    assert g.n_bad == 1 and g.bad[0]["chunk"] == "LFO state LIVE" and g.bad[0]["by"] == "dma"


def test_alias_write_into_lfo_state_fails():
    g = _guard()
    g._check(STATE + ALIAS + 8, b"\x01", "cpu")             # noqa: SLF001
    assert g.n_bad == 1


def test_cpu_writes_lfo_state_freely():
    g = _guard()
    g._check(STATE, b"\x7f\x00\x01", "cpu")                  # noqa: SLF001
    g._check(STATE + 15, b"\xff", "cpu")                     # noqa: SLF001
    assert g.n_bad == 0


def test_dma_outside_the_rows_is_not_ours():
    g = _guard()
    g.host_write(STATE + 0x1000, b"\xff" * 64, dma=True)
    assert g.n_bad == 0


def test_the_code_row_keeps_its_old_rule():
    g = _guard()
    g.host_write(0x46A40000, bytes.fromhex("4e754e75"), dma=False)    # the loader: armed
    g._check(0x46A40000, b"\x00", "cpu")                     # noqa: SLF001
    assert g.n_bad == 1


def test_build_rows_without_an_image_has_no_state_rows():
    rows = ramguard.build_rows()
    assert not any(r.get("no_dma") for r in rows)


# (lamp ABI 1.2) the ColdFire module pool row: no build bytes; a module's code and constants (cf_mod_at, cf_mod_cend,
# cf_mods_in of them) are written only by cf_commit (the writer range); DMA anywhere in the pool fails
POOL, AT, CEND, NIN, W = 0x46880000, 0x46A70000, 0x46A70080, 0x46A70100, (0x46A60000, 0x46A60100)


def _pool_guard(spans):
    g = ramguard.Guard([{"name": "the ColdFire module pool", "pool": True, "load": POOL, "size": 0x80000, "code": "",
                         "const_end": POOL, "mods": [AT, CEND], "mods_n": NIN, "mods_max": 32, "writer": list(W)}])
    mem = {NIN: len(spans).to_bytes(4, "big"),
           AT: b"".join(lo.to_bytes(4, "big") for lo, _ in spans),
           CEND: b"".join(hi.to_bytes(4, "big") for _, hi in spans)}
    g._read = lambda addr, n: mem[addr][:n]
    g.started = True
    return g


def test_a_write_into_a_modules_code_fails():
    g = _pool_guard([(POOL, POOL + 0x100)])
    g._pool_check(POOL + 0x10, 4, "cpu", 0x40001000)
    assert g.n_bad == 1 and g.bad[0]["chunk"] == "the ColdFire module pool"


def test_the_loader_writes_a_modules_code():
    g = _pool_guard([(POOL, POOL + 0x100)])
    g._pool_check(POOL + 0x10, 4, "cpu", W[0] + 8)
    assert g.n_bad == 0


def test_a_modules_data_and_free_room_are_state():
    g = _pool_guard([(POOL, POOL + 0x100)])
    g._pool_check(POOL + 0x100, 4, "cpu", 0x40001000)
    g._pool_check(POOL + 0x8000, 4, "cpu", 0x40001000)
    assert g.n_bad == 0


def test_an_alias_write_into_a_modules_code_fails_even_from_the_loader():
    g = _pool_guard([(POOL, POOL + 0x100)])
    g._pool_check(POOL + ALIAS + 0x20, 2, "cpu", W[0] + 8)
    assert g.n_bad == 1


def test_dma_into_the_pool_fails():
    g = _pool_guard([])
    g.host_write(POOL + 0x8000, b"\x00\x01", dma=True)
    assert g.n_bad == 1 and g.bad[0]["by"] == "dma"


def test_the_pool_row_has_no_chunk_bytes():
    g = _pool_guard([])
    assert g.rows == [] and len(g.pools) == 1
