"""The scan for tas (2026-12-17, docs/design/system/wishes-lock.md): on the DN2 a tas on DDR bypasses the copyback
cache and left the wishes table's lock taken from boot, so cbuild and check_coldfire refuse every tas in our code.
TAS_OP must catch each of objdump's forms and nothing else."""

from dnfw.patch.cbuild import TAS_OP

TAS_LINES = (
    "46a8ea00:\t4af9 46ad 0748 \ttas 0x46ad0748",      # 1.1.1's try_take (absolute long)
    "46a8eab6:\t4ad0           \ttas %a0@",
    "  1234:\t4ae9 0004      \ttas %a1@(4)",
    "  1238:\t4ae8 0004      \ttas %a0@(4)",
)
NOT_TAS = (
    "46a8ea06:\t4a80           \ttstl %d0",
    "46a8ea08:\t4a39 46ad 0748 \ttstb 0x46ad0748",
    "46a8ea0e:\t4aa8 0004      \ttstl %a0@(4)",
    "46a8ea12:\t4afc           \tillegal",
    "46a8ea14:\t56c0           \tsne %d0",
)


def test_every_tas_form_is_caught():
    for ln in TAS_LINES:
        assert TAS_OP.search(ln), ln


def test_tst_and_illegal_are_not_tas():
    for ln in NOT_TAS:
        assert not TAS_OP.search(ln), ln


def test_a_whole_disassembly_gives_each_tas_once():
    text = "\n".join(TAS_LINES + NOT_TAS)
    assert len(TAS_OP.findall(text)) == len(TAS_LINES)
