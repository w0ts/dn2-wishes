"""(2.0 stage 3 item 3) What a host build of csrc/inserts/ins.c needs besides it: genies.c and a stub for the lamps'
descriptions. The helpers live in dnfw.inserts.host_c (the SHARC runner's insstop step builds ins.c the same way)."""
from __future__ import annotations

from dnfw.inserts import host_c as _H

GENIES = _H.GENIES
FLAGS = _H.genie_flags()
sources = _H.genie_sources
no_lamp = _H.no_lamp
# (main's double STOP, merged 2026-12-14) ins.c reads stock's stop-all word (INS_STOP_ALL, a ColdFire address): a host
# build that has no harness word for it reads none (no stop-all); dnfw.inserts.host_c.build_lib gives its own word
NO_STOP_ALL = "-DINS_STOP_ALL=0u"
