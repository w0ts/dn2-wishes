# MATRIX EDIT (Wishes 2.0, command 88): the app's spec

Decided by the User 2026-12-17 and being built in dn2-wishes 2.0 (not on the DN2 yet). Received from the wishes session.
The app stays read-only on the matrix until a build with it is on the DN2.

## Framing

Same as USB MODE (87): `F0 00 20 3C 7D 01 pack7(u16 seq [bit 15 = 0], u8 cmd, args) F7`; replies carry `cmd | 0x80`
and a status. No REMOTE CONTROL needed. Sources are Wishes' five only.

## cmd 88, first arg u8 op

| op | args |
|---|---|
| 0 LIST | u8 track (255 = active) |
| 1 ADD, 2 DEPTH | u8 track, u8 src, u8 dest (record code), u16 depth (0..0x7FFE, 0x4000 = none), u8 base_gen (0xFF = no check). DEPTH 0x4000 removes |
| 3 MUTE | u8 track, u8 src, u8 dest, u8 on, u8 base_gen |
| 4 REMOVE | u8 track, u8 src, u8 dest, u8 base_gen |
| 5 NOTICES | u16 lease_s (0 = off); any 88 request renews the lease |

- src: 0-2 LFO1-3, 3 ENV1 (AMP envelope), 4 ENV2 or LFO 4 (a track whose ENV2 is OFF runs LFO 4:
  WT_MX_ENV byte 6 = 2; its routes are src 4, max 4; its DEST is its first route). The old LFO4 (records 324/329)
  is gone.
- A route is addressed by (src, dest), first match.
- Edit replies mean QUEUED: ver, op, ticket (1..255, never 0), queued, track. The DN2 applies them in its UI pass
  with the popups' own limits (LFO pool 11 incl. the DESTs, 8 heard, 4 per ENV, 16 in the record; LFO controls 1..24
  only as an LFO's first route; src 4 never into 0xE0..0xE7). Results: read with LIST.

## LIST answer (max 135 B)

ver, op, track, gen, flags, queued, pool used /11, LFO record routes /8, ENV1 /4, ENV2 /4, the last 8
{ticket, reason} newest first, n, then n x {src | 0x80 muted | 0x40 first route | 0x20 silent, dest, u16 depth}.

flags: b0 LFO 4 on, b1 not editable, b2 record not read yet, b3 locked, b4 DN2 popup open, b5 converted,
b6 notices on.

## Status and reasons

Status: 0 ok, 2 bad args, 5 ask again, 6 not now.

Reasons: 0 done, 1 MIDI track, 2 dest not offered, 3 LFO control first-route only, 4 itself, 5 full, 6 exists,
7 no such route, 8 can't mute, 9 record not read yet, 10 locked, 11 record full, 12 DN2 popup open on that track
(refused), 13 stale gen, 14 dropped (kit changed), 15 not now.

## cmd 89: notice (push only)

u16 push seq, 0xD9, 0, ver 1, u16 changed-track mask, 16 x u8 gen. At most one per 200 ms, only while NOTICES is on.

## For the app

- Live routes come from LIST, never from the kit (`0e`) + GET: `0e` very likely keeps the OLD link after a
  route-only edit until stock re-serialises the sound (a whole-sound change or a SAVE), and GET refuses dirty
  records [R by wishes; being measured on the DN2].
- Edits: send with the gen from the last LIST as base_gen; then LIST (or wait for the 89 notice) and show the
  ticket's reason next to the knob when it is not 0.
- NOTICES on while the window is open, renewed by the regular requests; refresh the changed tracks with LIST.
