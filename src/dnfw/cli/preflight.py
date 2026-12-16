"""`dnfw preflight STOCK BUILD`: the safety gate on a finished build file.

`dnfw mods apply` runs this itself before it writes. Run it again on the exact
file you are about to send to the instrument (docs/guides/process/SAFETY.md). A build that carries a Multitone
registry line other than 0 (Wishes, from 1.1.0) is a guest: it is installed into a +Drive slot, never flashed, and is
checked against stage 1's bounds instead of the 2 MiB USB upgrade buffer (dnfw.safety rule 6).
"""

import pathlib

from .. import safety
from ..firmware.load import load
from ..multitone import guestfit
from .files import read_image

NAME = "preflight"
HELP = "check a build against the stock 1.12 image it came from, before flashing or installing it"


def configure(parser) -> None:
    parser.add_argument("stock", type=pathlib.Path, help="Elektron's Digitone II OS 1.12 (.syx or .zip)")
    parser.add_argument("build", type=pathlib.Path, help="the .syx you intend to flash (or, a Multitone guest, to install)")


def run(args) -> int:
    stock = load(read_image(args.stock))
    build = read_image(args.build)
    ok, text = safety.report(safety.preflight(stock, build))
    print(text)
    if guestfit.target(build) == guestfit.GUEST:
        print("\nPASS: fits a Multitone slot as far as bytes can say; install it into a slot, never flash it."
              if ok else "\nFAIL: do not install this file.")
    else:
        print("\nPASS: safe to flash as far as bytes can say. Follow docs/guides/process/SAFETY.md for the rest."
              if ok else "\nFAIL: do not flash this file.")
    return 0 if ok else 1
