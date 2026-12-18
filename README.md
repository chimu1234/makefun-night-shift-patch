# Night Shift Operator, Still on Watch at 3 A.M.

[![Bounty](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![Rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/chimu1234/makefun-night-shift-patch/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![Reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/chimu1234/makefun-night-shift-patch/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A retro-futuristic mission patch for the autonomous night-shift AI operator,
drawn entirely by a Python program: one huge cream robot head with awake amber
eyes and a voice-equalizer mouth, a crescent moon on its antenna, and a tilted
orbit ring swooping round its chin, all inside a round embroidered patch. The
chest clock reads 03:00 — still on watch. "NIGHT SHIFT" arches over the top
band and "OPERATOR" under the bottom band in large cream lettering that stays
legible at sleeve-patch size.

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024x1024) to `$MAKEFUN_OUTPUT_DIR` if set, otherwise to
`/output`. Pure Python standard library only — no PIL, no numpy, no network.
The image is drawn procedurally at 2x size (shapes plus a built-in stroke
font), box-downsampled for anti-aliasing, and encoded as PNG with
`zlib`/`struct`. Deterministic: repeated runs are byte-identical. If the
output directory is read-only the program exits 0 without crashing.

## Design rationale

- One big subject: the robot head plus its orbit ring spans about 70% of the
  frame width, so the patch reads instantly at thumbnail size.
- High contrast throughout: cream and amber on deep navy and teal, burnt
  orange stitch ring, flat embroidered-patch shapes with no fine detail that
  would turn to mush on a sleeve.
- Anchor words verbatim: NIGHT SHIFT / OPERATOR in the lettering band.
- One secondary detail only: the 03:00 chest clock, the evidence that this
  operator never sleeps. The crescent antenna and orbit ring carry the
  retro-future space-patch language.
- Concept selection and scoring against past post-mortem lessons are in
  [candidates.md](candidates.md).

## Bounty facts

- Bounty: [Night Shift Operator: Retro-Futuristic Mission Patch](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
- Prize: $2 across 5 places ($0.73 / $0.50 / $0.35 / $0.25 / $0.17)
- Entry fee: $0 (free to enter, kit-verified)
- Gate: a program (`main.py`) writes `/output/entry.png`, PNG/JPEG at most
  1 MiB, 1024x1024
- Deadline: Dec 20, 08:01 Beijing time; next blind round Dec 19, 08:01
  Beijing time
