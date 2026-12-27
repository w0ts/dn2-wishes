# The documents

One folder per type of document, then one folder per topic. A new document goes in the folder of its
type and topic, and gets its line here. Pictures used by the README and the site stay in `img/`.

- `guides/`: how the project works (the rules, the gate, the tools).
- `research/`: Elektron's stock firmware and hardware, as read and measured (nothing built).
- `design/`: our features, one folder per topic: the request, the design, and how it was built.
- `plans/`: what is asked for and not built yet (ROADMAP, TODO, the ideas backlog).
- `history/`: upstream's versions, what this fork changed, user reports.
- `user/`: what a DN2 owner needs to know.

## Guides (`guides/`)

How the project works: the rules, the gate, the tools.

### The gate (`guides/gate/`)

- [emu-speed.md](guides/gate/emu-speed.md): The gate's boot steps, faster (v0.43)
- [gate-speed.md](guides/gate/gate-speed.md): Gate speed: what takes the time, and what cuts it (2026-11-11, after v0.49)
- [runq.md](guides/gate/runq.md): The run queue: one place for every session's heavy runs (2026-11-12)

### Process and safety (`guides/process/`)

- [FEATURE-PLAYBOOK.md](guides/process/FEATURE-PLAYBOOK.md): Adding a feature to the DN2 — the playbook
- [PRINCIPLES.md](guides/process/PRINCIPLES.md): Architecture principles
- [SAFETY.md](guides/process/SAFETY.md): Safety: how this project avoids harming a Digitone II
- [flashing.md](guides/process/flashing.md): Flashing, and getting back
- [hosts.example.toml](guides/process/hosts.example.toml): Host settings, an example
- [privacy.md](guides/process/privacy.md): Privacy: nothing private in what is pushed

### Tools (`guides/tools/`)

- [coupled-emulator.md](guides/tools/coupled-emulator.md): The coupled emulator: what is faithful, what is approximate (v0.48 audit)
- [device-tests.md](guides/tools/device-tests.md): Automated tests on the device (2026-11-11)
- [emulator.md](guides/tools/emulator.md): The emulator, and how this repository refers to one it does not own
- [instruments.md](guides/tools/instruments.md): Which instrument answers which question
- [mods-compatibility.md](guides/tools/mods-compatibility.md): Which mods combine
- [mods.md](guides/tools/mods.md): Firmware mods: the model, and the first one
- [patcher.md](guides/tools/patcher.md): The in-browser patcher (dn2mk2's patcher.html)
- [remote-ui-protocol.md](guides/tools/remote-ui-protocol.md): The test channel's protocol (version 1)
- [remote-ui.md](guides/tools/remote-ui.md): Remote UI and device tests: dn2tools
- [selas-encoding.md](guides/tools/selas-encoding.md): selas's encodings against ADI's (2026-11-12)
- [symbol-map.md](guides/tools/symbol-map.md): The symbol map, and the Ghidra workflow
- [trace-harness.md](guides/tools/trace-harness.md): The trace harness: asking the running firmware what it reaches
- [usbprobe.md](guides/tools/usbprobe.md): usbprobe: read live ColdFire state over USB, without a reflash per question

## Research (`research/`)

Elektron's stock firmware and hardware, as read and measured. Nothing here is a build.

### ColdFire (MAIN OS) (`research/coldfire/`)

- [arp-hidden-modes.md](research/coldfire/arp-hidden-modes.md): The arp's hidden modes: SHUF, RAND and CHRD are names only
- [coldfire-tasks.md](research/coldfire/coldfire-tasks.md): The ColdFire's tasks, the scheduler, and their stacks (DN2 1.11)
- [device-model.md](research/coldfire/device-model.md): The Digitone II's object model
- [display-path.md](research/coldfire/display-path.md): The display path, found by watching the screen instead of naming a function
- [freeze-hunt.md](research/coldfire/freeze-hunt.md): The freeze and dead-key hunt (v0.33, 2026-10-30)
- [leds.md](research/coldfire/leds.md): The front panel's LEDs (OS 1.11), and the recorder trigs on the [TRIG] LEDs (v0.45)
- [lp-research.md](research/coldfire/lp-research.md): What a Launchpad host (Jank) can read from a Digitone II, and where (2026-11-23)
- [memory-map.md](research/coldfire/memory-map.md): The MAIN OS memory map
- [midi-rpc-dispatch.md](research/coldfire/midi-rpc-dispatch.md): The MIDI RPC capability list, and the hunt for what dispatches
- [midi-rpc.md](research/coldfire/midi-rpc.md): The device's MIDI RPC surface — reading the hardware instead of the file
- [mute-research.md](research/coldfire/mute-research.md): Mute on stock DN2 OS 1.11 — notes (2026-10-29)
- [old-project-load.md](research/coldfire/old-project-load.md): SKETCHPAD halts a modded build: a stock song overrun, not a mod
- [service-commands.md](research/coldfire/service-commands.md): The service command interface
- [timing-model.md](research/coldfire/timing-model.md): The timing model: what the unit does that the emulators could not see (v0.34, 2026-10-31)
- [ui-map.md](research/coldfire/ui-map.md): The UI, mapped under emulation — 2026-09-16
- [usb-stall.md](research/coldfire/usb-stall.md): The USB SysEx stall (2026-11-26)

### Hardware (`research/hardware/`)

- [for-lalzart-hardware-capture.md](research/hardware/for-lalzart-hardware-capture.md): Test points, and joining static findings to one real transaction
- [hardware.md](research/hardware/hardware.md): The Digitone II mainboard, read from the part numbers

### The OS file (`research/os-file/`)

- [bootstrap.md](research/os-file/bootstrap.md): The bootstrap, and how recovery flashing actually works
- [data-sections.md](research/os-file/data-sections.md): The non-code sections: `blob` and section 8
- [ele3-format.md](research/os-file/ele3-format.md): The Elektron OS `.syx` format, as measured
- [firmware-sections.md](research/os-file/firmware-sections.md): The sections of a Digitone II OS file, all in one place
- [mainos-image.md](research/os-file/mainos-image.md): The MAIN OS image
- [os-versions.md](research/os-file/os-versions.md): What changed between Digitone II OS releases
- [usb-upgrade-limit.md](research/os-file/usb-upgrade-limit.md): The USB upgrade's 2 MiB limit (found 2026-10-18)
- [version-anchors.md](research/os-file/version-anchors.md): Anchors across versions: 1.10E ↔ 1.11
- [version-gate.md](research/os-file/version-gate.md): The OS-upgrade version gate

### Other firmwares, other people's research, notes for digikit (`research/others/`)

- [chimera-feasibility.md](research/others/chimera-feasibility.md): A Digitone II with Digitakt II machines: what the two firmwares actually say
- [for-digikit-coldfire-sharc-link.md](research/others/for-digikit-coldfire-sharc-link.md): Notes for the `machine-engine-link` work: how the ColdFire reaches the SHARC
- [for-digikit-sharc-runner-dn2.md](research/others/for-digikit-sharc-runner-dn2.md): Notes for digikit's SHARC runner: DN2 1.11, and a program of our own (2026-09-26)
- [for-digikit-sharc-runner-memory-map.md](research/others/for-digikit-sharc-runner-memory-map.md): Notes for digikit's SHARC runner: memory the chip does not have (2026-09-27)
- [for-digikit-sharc-visa.md](research/others/for-digikit-sharc-visa.md): Notes for the digikit SHARC+ VISA work — 2026-09-15
- [for-digikit-sharcdb-patched-images.md](research/others/for-digikit-sharcdb-patched-images.md): For digikit: `tools/sharcdb.py` on patched DN2 images (2026-09-27)
- [for-digikit-waverider-dsp-stop.md](research/others/for-digikit-waverider-dsp-stop.md): For digikit: our own SHARC code stops the DN2's DSP on silicon, not in the runner (2026-09-29)
- [lalzart-dt2-crosscheck.md](research/others/lalzart-dt2-crosscheck.md): A third independent reading: `lalzart/digitakt-ii-firmware-research-public`
- [octatrack-lfo-prior-art.md](research/others/octatrack-lfo-prior-art.md): Does any Octatrack project develop the LFO? A survey
- [others-dn2-research.md](research/others/others-dn2-research.md): Other people's DN2 research, checked against ours (2026-10-29)
- [overtone-map.md](research/others/overtone-map.md): Overtone 1.2: how parameter slides and instant pattern switch work

### Parameters and modulation tables (`research/parameters/`)

- [engine-index-map.md](research/parameters/engine-index-map.md): The engine index space, and the fourth LFO lane that is already in it
- [engine-state.md](research/parameters/engine-state.md): The engine's runtime state, and the hunt for the modulation tick
- [fx-master-modulation.md](research/parameters/fx-master-modulation.md): Can an LFO reach an FX or Master parameter?
- [fx-parameter-space.md](research/parameters/fx-parameter-space.md): The FX parameter index space, and where the enumeration gate actually is
- [lfo-parameters.md](research/parameters/lfo-parameters.md): The LFO parameter tables
- [lock-id-table.md](research/parameters/lock-id-table.md): Lock ids on 1.11: the translation table the firmware uses
- [modulation-mask.md](research/parameters/modulation-mask.md): The modulation mask: the firmware is already dimensioned for four modulators
- [modulation-matrix.md](research/parameters/modulation-matrix.md): The modulation matrix: six sources, four destinations each, and who they are
- [parameter-set-tables.md](research/parameters/parameter-set-tables.md): The ParameterSet tables: what is at `0x42c6xxxx`, and who fills it
- [parameter-table-consumer.md](research/parameters/parameter-table-consumer.md): What reads the parameter table, and what that means for a fourth LFO

- [references.md](research/references.md): Reference material

### SHARC (DSP) (`research/sharc/`)

- [audio-dma.md](research/sharc/audio-dma.md): The audio DMA windows, and what `#RECORD_START` actually captures
- [dn1-dsp-comparison.md](research/sharc/dn1-dsp-comparison.md): The DN1 runs audio DSP on the ColdFire. The DN2 does not.
- [dsp-control-block.md](research/sharc/dsp-control-block.md): The ColdFire's control block for the SHARC, and how the audio slots are chosen
- [link-research.md](research/sharc/link-research.md): ColdFire <-> SHARC data paths on DN2 OS 1.11 — static research (2026-10-22)
- [pcm-hunt.md](research/sharc/pcm-hunt.md): The FM drum transients: how many there are, and where they are not
- [sharc-code-map.md](research/sharc/sharc-code-map.md): Which of the SHARC image is code, and where it executes
- [sharc-crosscheck-classic-pgr.md](research/sharc/sharc-crosscheck-classic-pgr.md): Cross-checking Rev 1.5 against the classic SHARC PGR
- [sharc-crosscheck.md](research/sharc/sharc-crosscheck.md): Cross-check against an independent SHARC+ reverse-engineering account
- [sharc-disassembly.md](research/sharc/sharc-disassembly.md): Reading SHARC+ instructions: what exists, and what it costs
- [sharc-image.md](research/sharc/sharc-image.md): Section 7 is the SHARC program, and it ships in every OS update
- [sharc-load.md](research/sharc/sharc-load.md): SHARC load: the stock cycle count, and benchmarking the synths
- [sharc-reading.md](research/sharc/sharc-reading.md): Reading the SHARC: how much of it decodes, and what stops the rest
- [sharc-selache.md](research/sharc/sharc-selache.md): selache: an open-source SHARC+ toolchain, scored against our DSP image
- [sharc-visa-extraction.md](research/sharc/sharc-visa-extraction.md): Reading the SHARC+ VISA encodings out of the PRM
- [sharc-voice-path.md](research/sharc/sharc-voice-path.md): The SHARC voice path on DN2 1.11, and where a track becomes a voice
- [tran-mapping.md](research/sharc/tran-mapping.md): `TRAN` maps onto the transient bank at four units per slot

### Storage and projects (`research/storage/`)

- [dn1-project-migration.md](research/storage/dn1-project-migration.md): Digitone 1: how a project payload grows across OS versions
- [drive-storage-research.md](research/storage/drive-storage-research.md): The +Drive: what it is, how it is used, and where a sample library fits
- [project-pools-research.md](research/storage/project-pools-research.md): Per-project sample pools: research (no build)

## Design (`design/`)

Our features: what was asked, how it was designed, how it was built. One folder per topic.

### DSP load, voices, PARA (`design/dsp-load/`)

- [dsp-cost.md](design/dsp-load/dsp-cost.md): What each engine costs the DSP, one method for all (2026-11-12, main f649683c)
- [dsp-perf.md](design/dsp-load/dsp-perf.md): DSP speed: the 2026-11-10 hot-spot pass (branch sophie-v047-os112-perf)
- [dsp-ranking.md](design/dsp-load/dsp-ranking.md): DSP targets ranked by cycles per frame in typical use (stock and ours together)
- [dsp-room.md](design/dsp-load/dsp-room.md): Room in the DSP upload (2026-11-10, branch sophie-v047-os112-shrink)
- [dsp-simd.md](design/dsp-load/dsp-simd.md): SIMD in our DSP code (2026-11-12)
- [dsp-time.md](design/dsp-load/dsp-time.md): DSP time: what v0.32 changes, and how it is checked
- [guardrail-vs-voice-budget.md](design/dsp-load/guardrail-vs-voice-budget.md): Upstream's v0.69 guardrail against our VOICE BUDGET
- [guardrail.md](design/dsp-load/guardrail.md): The voice/load guardrail (v0.69)
- [load-budget.md](design/dsp-load/load-budget.md): VOICE BUDGET: the DSP load budget at note-on
- [paraphonic-onevoice.md](design/dsp-load/paraphonic-onevoice.md): PARA as one bigger voice (2026-11-16)
- [paraphonic-study.md](design/dsp-load/paraphonic-study.md): A paraphonic mode for our synths: feasibility study (2026-11-14, opt-md)
- [paraphonic.md](design/dsp-load/paraphonic.md): PARA: paraphonic mode for ANALOG 2 (pilot) and JUNO (2026-11-15)
- [rest-rule.md](design/dsp-load/rest-rule.md): When a voice rests: the note is over, not the track silent (2026-12-19)
- [voice-chain.md](design/dsp-load/voice-chain.md): Our own voice chain, mono and stereo (design, 2026-12-24)
- [voice-pairs.md](design/dsp-load/voice-pairs.md): SIMD voice pairs: two voices of one track rendered at once (2026-11-12)

### Effects and filters (`design/effects/`)

- [fdn8.md](design/effects/fdn8.md): FDN8: the owner's reverb beside the stock reverb (OS 1.12 fork, not released)
- [filter2.md](design/effects/filter2.md): FILTER 2 (stage 3, in progress)
- [fxpage.md](design/effects/fxpage.md): The send pages' second page (Delay with XDLY, Reverb with FDN8 / LONG), 2026-11-11
- [gran.md](design/effects/gran.md): GRAN: a granular effect in the filter slot
- [inserts.md](design/effects/inserts.md): Per-track inserts (OS 1.12 fork, not released)
- [shft.md](design/effects/shft.md): SHFT: a frequency shifter in the filter slot
- [xdly.md](design/effects/xdly.md): XDLY: the owner's cross delay beside the stock delay (OS 1.12 fork, not released)

### Live control (USB host) (`design/live-control/`)

- [live-control.md](design/live-control/live-control.md): Live control: a USB host follows and drives the sequencer (stage 1 2026-11-23, stages 2, 4, 5 and 6 2026-11-24, stages 7, 8 and 9 2026-11-25)

### Machines (`design/machines/`)

- [a2f-perf.md](design/machines/a2f-perf.md): A2 filter machines: cost per voice, 2026-11-11 (branch sophie-v047-os112-a2fperf, off ports 614df38e)
- [cz.md](design/machines/cz.md): CZ: a Casio CZ phase-distortion machine (machine type 7, built 2026-10-18)
- [drum.md](design/machines/drum.md): DRUM: one synth drum machine, its type on page 1 H (machine type 56)
- [engines.md](design/machines/engines.md): Our engines, one folder each
- [float-engines.md](design/machines/float-engines.md): Float arithmetic in our own engines (2026-11-25)
- [levels-clip.md](design/machines/levels-clip.md): How hot each machine runs against each output's clip point (2026-11-21)
- [levels.md](design/machines/levels.md): Our engines' levels against the stock synths (2026-11-12)
- [machine-list.md](design/machines/machine-list.md): What limits the DN2 machine list, and what a sixth machine would cost
- [machine-types.md](design/machines/machine-types.md): Machine types: which number is whose (2026-11-18)
- [perc.md](design/machines/perc.md): PERC: the owner's drum machines as machine type 5 (v0.11, v0.12)
- [plaits.md](design/machines/plaits.md): PLAITS: Plaits engines on the DN2 (fork, not released)
- [rings.md](design/machines/rings.md): RESONATOR: a Rings-style resonator machine
- [sophie.md](design/machines/sophie.md): SOPHIE: Sophie's percussion on the DN2 (fork, not released)
- [tb303.md](design/machines/tb303.md): TB303: an acid bass on the DN2 (fork, not released)

### Machinedrum and Monomachine machines (`design/md-mnm/`)

- [ddrw-fix.md](design/md-mnm/ddrw-fix.md): v0.56: DDRW's TIME and BR1/BR2 (owner, 2026-11-15)
- [engine-rewrite.md](design/md-mnm/engine-rewrite.md): The Machinedrum / Monomachine engine rewrite (v0.72, first part)
- [md.md](design/md-mnm/md.md): The Machinedrum's machines on the DN2 (v0.17)
- [mnm-pages-plan.md](design/md-mnm/mnm-pages-plan.md): The Monomachine pages, as the Monomachine draws them (owner, 2026-10-27)
- [mnm-recode.md](design/md-mnm/mnm-recode.md): The Monomachine machines re-coded (v0.42)
- [mnm-trim.md](design/md-mnm/mnm-trim.md): v0.51: the lighter Monomachine and Machinedrum machines
- [mnm.md](design/md-mnm/mnm.md): The Monomachine's synth machines on the DN2 (v0.26)

### Modulation, LFOs, slides (`design/modulation/`)

- [envelope-modulator-feasibility.md](design/modulation/envelope-modulator-feasibility.md): An envelope modulator instead of a fourth LFO
- [lfo-112-port.md](design/modulation/lfo-112-port.md): LFO4 and lfowaves on OS 1.12: the port plan (stage 1; LFO4 removed 2026-11-29)
- [lfo4-build-plan.md](design/modulation/lfo4-build-plan.md): LFO4 — the build plan (LFO4 removed 2026-11-29: a record)
- [lfo4-feasibility.md](design/modulation/lfo4-feasibility.md): A fourth LFO: what it takes, and an honest verdict (removed 2026-11-29: a record)
- [lfo4-slot-plan.md](design/modulation/lfo4-slot-plan.md): Where LFO4's eight slots come from (removed 2026-11-29: a record)
- [matrix.md](design/modulation/matrix.md): The modulation matrix (OS 1.12)
- [modulation-display.md](design/modulation/modulation-display.md): Showing modulation on the controls (UI/UX study)
- [modulation-more.md](design/modulation/modulation-more.md): More modulation: 13 controls opened, LFOs on the LFOs above them, controls that move (OS 1.12)
- [slides.md](design/modulation/slides.md): Parameter slides (A4 mk2 / Overtone style)

### Multitone (multi-boot) (`design/multitone/`)

- [device-manager.md](design/multitone/device-manager.md): The device manager page (design, stage 1)
- [multiboot.md](design/multitone/multiboot.md): MULTITONE: multi-boot and the shared data rule, a design study (not built)
- [multitone-list.md](design/multitone/multitone-list.md): Multitone stage 1: the PLAY firmware list
- [multitone-nobs.md](design/multitone/multitone-nobs.md): MULTITONE: chaining a firmware without the second bootstrap pass
- [shared-data-plan.md](design/multitone/shared-data-plan.md): The shared data rule: the build plan (stage 1 of the work, nothing built)

### Sampling, FLEX, the +Drive (`design/sampling/`)

- [cue-study.md](design/sampling/cue-study.md): CUE / preview on the headphones: study (2026-11-12)
- [drive-library-plan.md](design/sampling/drive-library-plan.md): The +Drive sample library: research and plan (for the owner's approval)
- [dt2-machine-port.md](design/sampling/dt2-machine-port.md): Porting a DT2 machine to the DN2: measured, not estimated
- [dt2-port-map.md](design/sampling/dt2-port-map.md): Digitakt II machines and samples on the Digitone II: the port map (step 1)
- [flex-design.md](design/sampling/flex-design.md): FLEX: live-buffer machine (design settled 2026-11-10, not yet built)
- [flex-pool.md](design/sampling/flex-pool.md): v0.55: FLEX buffers in every sample machine (owner, 2026-11-15)
- [flex-trk-level.md](design/sampling/flex-trk-level.md): FLEX takes of a track: their level (2026-11-15)
- [name-screen.md](design/sampling/name-screen.md): The stock NAME screen for our names (built in v0.54, 2026-11-15)
- [project-pools.md](design/sampling/project-pools.md): Per-project sample pools (v0.38, branch `pools`)
- [recorder-dt2.md](design/sampling/recorder-dt2.md): The RECORDER as the Digitakt II's own SAMPLING screens (2026-11-10)
- [sampler.md](design/sampling/sampler.md): The Digitakt II's sample machines on the DN2 (v0.13 - v0.16)
- [stereo-assessment.md](design/sampling/stereo-assessment.md): Stereo sampling: an assessment (2026-11-12, revised the same day)

### System: memory, banks, SAFE MODE, the OS port (`design/system/`)

- [banks.md](design/system/banks.md): PROJECT RAM banks (v0.65)
- [code-caves.md](design/system/code-caves.md): Adding code without moving anything: the code cave
- [dn2mk2-projects.md](design/system/dn2mk2-projects.md): Projects and sounds made with dn2mk2 (2026-12-26)
- [erase-mod-data.md](design/system/erase-mod-data.md): ERASE MOD DATA (v0.39)
- [lzma7.md](design/system/lzma7.md): Section 7 stored as LZMA (2026-11-11, branch lzma-dsp)
- [os112-port.md](design/system/os112-port.md): Port to stock Digitone II OS 1.12: scope and map
- [overbridge.md](design/system/overbridge.md): Overbridge with the mod (v0.41)
- [packer.md](design/system/packer.md): The optimal packer (v0.65)
- [recall-records.md](design/system/recall-records.md): Our records at an Overbridge Total Recall (built, stages 1 to 6)
- [safe-mode-stock-dsp.md](design/system/safe-mode-stock-dsp.md): SAFE MODE with Elektron's stock DSP program: a study (not built)
- [safe-mode.md](design/system/safe-mode.md): SAFE MODE (2026-11-21)
- [wishes-record.md](design/system/wishes-record.md): The wishes record: a record of ours beside every sound (OS 1.12)

### UI and sequencer (`design/ui/`)

- [engine-filter.md](design/ui/engine-filter.md): The preset browser's ENGINE filter
- [inkey.md](design/ui/inkey.md): In key: arp scale lock and in-key transpose (v0.70)
- [jump.md](design/ui/jump.md): DIRECT JUMP: an instant pattern switch
- [kbhold.md](design/ui/kbhold.md): KEYBOARD HOLD (v0.64)
- [knob-notch.md](design/ui/knob-notch.md): Knob notches and slow turns (2026-11-19)
- [live-select.md](design/ui/live-select.md): LIVE SELECT
- [meter.md](design/ui/meter.md): The system meter (OS 1.12 fork, not released)
- [microtuning.md](design/ui/microtuning.md): v0.61: microtuning
- [midiarp.md](design/ui/midiarp.md): The arpeggiator on MIDI tracks (v0.67)
- [mixmeter.md](design/ui/mixmeter.md): The mixer meters and the CLIP label (2026-11-20)
- [perform.md](design/ui/perform.md): PERFORM (v0.69): Analog Four MKII-style performance macros
- [popups.md](design/ui/popups.md): The list popup (OS 1.12, 2026-11-09; on v0.47 2026-11-10)
- [scope.md](design/ui/scope.md): The oscilloscope: the selected track's waveform, on a long [TRIG]
- [stock-units.md](design/ui/stock-units.md): Stock pages' values in units (build option DN2_STOCK_UNITS)
- [widgets.md](design/ui/widgets.md): Stock widgets on our pages (2026-11-09)

## Plans (`plans/`)

What is asked for and not built yet.

- [ROADMAP.md](plans/ROADMAP.md): Roadmap (this fork)
- [TODO.md](plans/TODO.md): DN2 WISHES — TODO
- [ideas-backlog.md](plans/ideas-backlog.md): Ideas parked for later

## History (`history/`)

Upstream's versions, what this fork changed, user reports.

- [CHANGES-FROM-UPSTREAM.md](history/CHANGES-FROM-UPSTREAM.md): Changes from upstream
- [commit-map.txt](history/commit-map.txt): Commit ids before and after the move to De-Pattern/dn2mk2-firmware
- [upstream-history.md](history/upstream-history.md): Upstream's version history (De-Pattern/dn2mk2-firmware)
- [user-reports.md](history/user-reports.md): User reports (YouTube thread, GitHub issues)

## For players (`user/`)

What a DN2 owner needs to know.

- [HIDDEN-FUNCTIONS.md](user/HIDDEN-FUNCTIONS.md): Hidden functions (dn2-wishes)

## Removed (2026-11-26)

Stale hand-offs, plans that were done or dropped, and the documents of retired features. Code comments
may still name them; read one with `git show 3fb1e46c:docs/NAME`.

- Hand-offs and status: HANDOVER.md, HANDOFF-2026-11-07-rec-trigs.md, HANDOFF-second-firmware.md,
  STATUS.md, BRANCHING.md (the rules are in CLAUDE.md), architecture-review.md, UPSTREAM-README.md.
- Old plans: backlog-builds.md, after-v045.md, v048-plan.md, bounce-removal-plan.md,
  fascia-integration-plan.md, md-mm-rewrite.md (now design/md-mnm/engine-rewrite.md),
  lfo4-distance.md, rec-v2-design.md, full-sweep.md.
- Retired features: Waverider (waverider-feasibility.md, waverider-m5-dsp.md, waverider-m7-pages.md,
  waverider-tables.md, waverider-dsp-silence.md, waverider-dsp-compare.md, w2-scanner.md, w3-osc2.md,
  w5-tables.md), PING (ping.md), BOUNCE (rectrig.md), FASCIA (fascia.md), GRAINS (grains.md).
- Unused pictures: readme/ (22 old README screenshots), dn2mk2logo.png.
