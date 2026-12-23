"""Multitone in Wishes: pinned copies of the Multitone repository's registry and its kit's readers.

    registry/firmwares.txt, formats.txt, lamps.txt   the Multitone repository's registry/ (w0ts/multitone)
    registry.py                                      its conformance/mtkit/registry.py
    identity.py                                      its conformance/mtkit/identity.py, and the build date written too
                                                     (layout 2; the kit's only reads it)

The registry's files and registry.py are copies, byte for byte, of the submodule's (third_party/multitone;
test/test_mtfw.py compares them); a registry change is made there first, by pull request, then copied here.
"""
