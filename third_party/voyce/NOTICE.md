# Voyce's reference and sound bank, vendored for the Voyce genie's gate step

**Voyce**, a singing voice machine for the Digitone II: <https://github.com/shhimhuntingrabbits/digivoice-voyce>, commit
`f5f3f61e54ab69a9e3ab0b2925b1e962ab194a85`. Its code is **AGPL-3.0-or-later** (`LICENSE` here, Voyce's own copy; the
same licence as Wishes). Voyce derives from dnfw (angellinares/dn2_firmware_explore, AGPL-3.0-or-later); its
`CREDITS.md` (here, unchanged) names everyone it stands on, and its `README.md` (here, unchanged) its licence terms.

**The voices:** VocalSet: A Singing Voice Dataset, by Julia Wilkins, Prem Seetharaman, Alison Wahl and Bryan Pardo,
ISMIR 2018, doi:10.5281/zenodo.1442513, **CC BY 4.0** (<https://creativecommons.org/licenses/by/4.0/>). Voyce cut,
levelled, resampled and compressed them for its bank (`data/voice_packs/`). This credit travels with the sound bank and
with any lamp or firmware that holds it.

Why it is here: the gate step `voyce` (scripts/voyce_genie_check.py) holds the genie to Voyce's own Python reference
(dnfw.voyce.ref runs `engine/voyce/vy_ref.py` from this folder). These are exactly the files that run reads (traced:
every file opened and every module imported under the copy), at their own paths, unchanged. The engine Voyce runs on
the DSP is vendored, with Wishes' changes, in `src/dnfw/voyce/vendor` (its own NOTICE.md). The pickle is read only
through dnfw.voyce.ref's restricted unpickler (the two numpy globals it names).

| file | bytes | sha256 (Voyce's file at f5f3f61) |
|---|---|---|
| `data/voice_packs/voice_chip_bank_261220-120445/manifest.json` | 17,336 | `e8ae0470f0c4ced87f43945b5f89433612de30718e239a2b0d8c68770bcb31f2` |
| `data/voice_packs/voice_chip_bank_261220-120445/part1.vsb` | 165,836 | `1c55091768a283607ffe22fc80e244fee39d4a9412685db8e8cef296e15d95e9` |
| `data/voice_packs/voice_chip_bank_261220-120445/part2.vsb` | 162,904 | `b53fd8efd2cdc9b1292397691e4eee3541710066debf0eb726b02a15b2af9e0d` |
| `data/voice_packs/voice_chip_bank_261220-120445/part3.vsb` | 165,808 | `332acf36872fcc5b87bf26e516c02195e0e6f120345d852602991b98d2dd4c4d` |
| `data/voice_packs/voice_chip_bank_261220-120445/part4.vsb` | 163,936 | `f0181814c258e6b58ed53e6206e652020cef75e249ad411bf5e65387769c9d96` |
| `data/voice_packs/voice_synth3_bank_261220-004911.pkl` | 14,540,818 | `ae1f56e612af020ad87f24bc226f84f1ea0e2bb83d9d21313c54b3e2a115d6ca` |
| `engine/samples/vocalset_study_261219/vt.py` | 3,105 | `62d6fd10aee7c6a2348e6e8f1079f84d419554afa534826731e2333826cb854a` |
| `engine/samples/voice_chip_261220/vc_bank.py` | 11,548 | `75907d696a575d6711174df0883445f3b46d8d5154c02fedbd9ab9253acd5bfe` |
| `engine/samples/voice_chip_261220/vc_codec.py` | 6,987 | `32a306dfd741f009c300095506fb646f5bfcd14675eaf2a74bc3f951f16ef4b9` |
| `engine/samples/voice_chip_261220/vc_ref.py` | 35,169 | `9fb815c18eccd40f577fd2c6f04469e94b75cf16ad81244375ec6862f0457158` |
| `engine/samples/voice_chip_261220/vc_sylls.py` | 6,842 | `c4744792c3068c327a58cbfced9f163fc853e5e858d64ff2373199ac0b95c57a` |
| `engine/samples/voice_synth_261219/vsynth.py` | 9,396 | `8cbcf785b70b6b0859bd8ed2d8afe392003f8b252b2b76066338bb46a1997c93` |
| `engine/samples/voice_synth_v3_261219/tuned.json` | 7,523 | `980f978aafef0cfd7411dd2301a7e1e3cab01dc4a19dbca3f32d722f2626f0be` |
| `engine/samples/voice_synth_v3_261219/vsynth3.py` | 22,150 | `c9deecc2a34e181a231368619da17dbc055cb68729712616838f40649264161e` |
| `engine/voyce/vy_ref.py` | 5,723 | `fbd181ce06a3b10e52c6a95d1e58bf2b134bf3094d816492c4d986d73398386a` |
| `tools/vox_cf/fullsynth_plan_261220/bank_sizes_lists.py` | 445 | `d49188fb7655da1bbcd6994905354971aa4416f90b0ff8ec433c3a44e3d91b37` |
| `tools/vox_cf/vs_const.py` | 1,693 | `cfb64d522b5c64d9b3e2bbc29772a17f182bb1fbebe9bc2e702307cb4a6ead44` |
| `tools/vox_cf/vs_data.py` | 6,038 | `f7b5a221963b2c6fb79cec31e5781f5e83d49bd305f825b94a07c15e05e0644c` |
| `tools/vox_cf/vs_ref.py` | 8,661 | `e81f9c5787cd8477a251d3d075519db7af77697b846c259e7cfa64ad37d7567f` |
| `LICENSE` | 34,523 | `0d96a4ff68ad6d4b6f1f30f713b18d5184912ba8dd389f86aa7710db079abcb0` |
| `README.md` | 5,474 | `3f75ada9ff48dbe5d6d57e5a4905104c0f9dc171b3958979ab3a59dfa57f907e` |
| `CREDITS.md` | 6,732 | `6b2e8dd60d752a5ee76782a68922b24ca42fb3a8f0cd672afde7c09042aaf966` |

Git keeps text files with LF line ends (the repository's `.gitattributes`): a file Voyce keeps with CRLF has another
sha256 in a checkout; its content is otherwise the same.
