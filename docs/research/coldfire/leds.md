# The front panel's LEDs (OS 1.11), and the recorder trigs on the [TRIG] LEDs (v0.45)

Read from the disassembly in 2026-11. The layout was checked against the emulator snapshot.
Grades: [D] disassembly, [M] measured in the snapshot, [I] inferred.

## The stock path

- **The LEDs live on the front-panel microcontroller**, reached over UART8 [D]. Transmit goes
  through a 4 KB ring: pointer `0x4058d5c4`, write index `0x4058d5d4`, routine `0x4000220c`.
- **`0x40132148(id, value)` is the driver** [D].
  - It maps a logical id to a physical one through `0x401f3604`: n goes to n − 1, and id 0 has no LED.
  - It keeps the last value sent for each LED at `0x466b7420[phys]` (54 bytes).
  - It sends `[0xB9, phys, value]`, and only when the value has changed.
  - Blinking: `0x40131f60`, timer `0x40131ede`.
- **`LedManager`** is a singleton [D, layout M]. Its pointer is at `0x446478e0` and its getter is `0x4018aabc`.
  - Modes are at `+40 + 4·id`, values at `+256 + 4·id`.
  - `0x4002c318(lm, id, mode, value)` is the only route to the driver.
  - **It returns at once if the LED already has a mode this refresh: the first write wins.**
- **The refresh is `0x4002c854(x)`, with screen = x + 64** [D]. It runs when the screen's `+33` is set:
  1. clears both arrays (`0x4002c3c6`);
  2. walks the views with `jsr 0x4011d3b2(screen)` at `0x4002c880`; each view's virtual +8 claims the LEDs it sets;
  3. sets every LED nobody claimed to mode 1, value 1 (unlit/backlight) and flushes (`0x4002c3ee`).

  `0x4011d314(screen)` marks the screen's LEDs dirty; `View::ledsDirty` (`0x4011c7f2`) reaches it.
- **The trig keys are logical ids 26..41** [M]. The vector at `0x4059cda4` holds them.

## Colours

The value is a **palette index**. At init the palette is uploaded with `[0xB5, idx, r, g, b]` [D],
in three sets, one per LED INTENSITY setting.

- **0** off.
- **1** the backlight white.
- **Eight hues, 16 levels each, brightest last:**
  - red 2..17
  - green 18..33
  - blue 34..49
  - yellow 50..65
  - cyan 66..81
  - magenta 82..97
  - white 98..113
  - orange 114..129
- **130..135** special colours: 132 and 133 light blue, 134 warm white.

Modes: 1 unlit (forced to value 1), 2 steady, 3 and 4 blinking (4 faster).

## v0.45: recorder trigs on the [TRIG] LEDs (`csrc/sampler/rec.c` `bn_led_walk`, `bn_led_poll`)

The owner, 2026-11-07: "a different color for rec trigs ... only visible when rec window is open".

**The hook.** `LED_SITE` = `0x4002c880`. The compose's `jsr 0x4011d3b2(screen)` becomes `jsr bn_led_walk`:
- While the BOUNCE REC panel is up (`bn_active()`), it first claims the 16 trig LEDs, then runs stock's walk.
  Because the first write wins, no stock view can light them.
- When the panel is closed it only runs stock's walk.

**What each step shows:**

| step | colour | mode, palette index |
|---|---|---|
| recorder trig | red | 2, 17 |
| one-shot armed | yellow | 2, 65 |
| one-shot spent | dim yellow | 2, 54 |
| the playing step | white | 2, 113 |
| empty, or past the pattern's length | unlit | 1, 1 |

**Keeping them current.** `bn_led_poll`, called from `rt_poll` on every UI pass, marks the screen's LEDs dirty whenever what they should show changes:
- the panel opens or closes;
- a trig is placed;
- the page turns;
- the playhead moves.

So they follow at once, and go back to stock's the moment the panel closes.

**The gate.** `rectrig`, in the panel section:
- [TRIG 3]'s LED is red and the other trig LEDs are unlit;
- removed, it is unlit again;
- closed, all 16 equal stock's from before the panel opened, and nothing more is claimed.

Not verified on hardware: the colours as seen. The LED INTENSITY sets scale them.

## The PAGE LEDs (v0.53, NiKo)

Logical ids **42..49** are the eight page LEDs (two rows of four under FX and MOD). Measured in the
emulator on stock's code (2026-11-13), mode 2 throughout:

| state | palette |
|---|---|
| the page being edited, in grid recording | 33 (bright green) |
| the pattern's other pages | 10 (dim red) |
| pages past the pattern's length | 2 (near-off) |

Outside grid recording no page is green. Stock moves the green with PAGE.

FLEX REC's PAGE key turns its own page (`bn_page`) and is not passed to stock, so before v0.53
stock's green stayed on its own page (NiKo's photos: RECORD lit, the screen 1/4 then 2/4, the green
on page 4 throughout). From v0.53 `bn_led_walk` claims 42..49 while FLEX REC is up, in the same
scheme: `bn_page` green, the pattern's other pages dim red, the rest near-off. Closed, they are
stock's again. Gate: `flexcore` (64 steps, PAGE twice: page 3 green).

## The VOICE key's LED and PARA (2026-11-19, OS 1.12)

The User: "if the current track is paraphonic ... we should colour the button pink"; magenta 91 chosen (as bright as
stock's UNISON teal), stock's white kept while the VOICE menu is open.

**Stock 1.12** [D, M]:
- The firmware's LED name table (0x401f393c, a `char *` per logical id): 1 TRACK, 2 KEYBOARD, 3 FUNCTION, 4 PATTERN,
  5 SONG, 6 PRESET MENU, 7 GLOBAL, **8 VOICE**, 9 TEMPO, 10 RECORD, 11 PLAY, 12 STOP, 13 YES, 14 NO, 15..18 UP DOWN
  LEFT RIGHT, 19 PAGE, 20..25 the parameter page keys, 26..41 the [TRIG] keys, 42..49 PAGE1..8, 50 ARP, 51 PLUS,
  52 STACK, 53 MINUS. Physical = logical − 1 (0x401f3a14): VOICE is phys 7.
- 1.12's addresses: LED_SET 0x4002c318 (it calls the driver 0x40132428 at once: `[0xB9, phys, value]` when the value
  changed, the last one per phys at 0x466b8420), the compose 0x4002c854, LED_DIRTY 0x4011d5f4, the palette upload
  0x40132388 (`[0xB5, idx, r, g, b]`, 6-bit RGB, entries 2..135 from 0x4020905c + 402 per LED INTENSITY set).
- MainScreenView (0x40060842) lights VOICE teal (2, 131) when the active track's UNISON is on
  (`0x40029126(x, t)`), unless a view above claimed VOICE (its claimed mask's bit 8); otherwise the compose gives it
  the backlight (1, 1). VoiceMenuView (0x40028990) lights it white (2, 113) while the menu is up. Never blinking.
- 131 is 8/28/28 (teal) at LED INTENSITY's middle. The palette has no pink; magenta is 82..97 (R = B, G = 0).

**The build** (`csrc/para/led.c`, coldfire.py VOICE_LED_SITE 0x40060d6e): MainScreenView's `jsr 0x40029126` becomes
`jsr pu_voice_led`. On a PARA ON track (ANALOG 2 or JUNO, MOD not 0) it lights VOICE (2, 91) itself and answers
"UNISON off"; elsewhere it answers stock's test. So magenta replaces the teal and the backlight on the main screen
only; the VOICE menu's white and any view above that claims VOICE stay stock's. `pu_led_poll` (rt_poll, every UI
pass) asks for a compose when the active track's PARA state changes. Gate: `voiceled` (scripts/emu_voiceled.py).

## The play mode on PTN / SONG (2026-12-02, OS 1.12)

The User: "could the song and ptn button be dimmed on when in song or pattern mode, to reflect the current mode".

**Stock 1.12** [D, M] (scripts/emu_modeled.py, stock alone through the same keys): PATTERN is LED id 4, SONG id 5
(phys 3, 4). The play mode is project settings + 48 (u32 at the odd address 0x42432a91: 0 pattern, 1 song, 2 chain;
getter 0x40047386, setter 0x40047320). Stock lights neither key for the mode: on the main screen both get the backlight
(1, 1) in pattern, song and chain mode. It lights [PTN] white (2, 113) while the pattern select view is up ([PTN] held)
and [SONG] white (2, 113) while the song popup is up ([SONG] held; the popup stays after the key is let go until a
[SONG] tap). Stock's own `jsr 0x4002c318` with SONG, white: 0x4007b8aa.

**The build** (`csrc/modeled/led.c`): `ml_led` runs in `bn_led_walk` AFTER stock's view walk and claims the mode's key
steady dim white (2, 102: white level 5, 16/16/16 at LED INTENSITY's middle; stock's white 113 is 48/48/48): SONG in
song mode, PTN in pattern and chain mode. The first write wins, so wherever a stock view lit the key it stays exactly
stock's; only the backlight the compose would give it is replaced. `ml_poll` (rt_poll) asks one compose when the mode
changes. Gate: the `cue` step runs `emu_modeled.py` (stock 1.12 and the build through the same keys; every state's
PATTERN / SONG equal to stock's but the mode's key where stock leaves it unlit, and the driver's bytes). The livectl
comparisons with stock (stages 8, 10, 11) count (2, 102) on ids 4 / 5 as stock's backlight (`same_but_mode_led`).
Not verified on hardware: how 102 looks next to the backlight.
