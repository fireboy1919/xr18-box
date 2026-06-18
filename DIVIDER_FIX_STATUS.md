# Multiboard Divider Fix Status

Last updated: 2026-06-16 (left-divider retrofit and corrected future wall-tab ramp)

## User-Reported Problems

1. The Multiboard divider did not reach the box walls because the original
   divider and track were 350 mm wide while the cavity is 371.1 mm wide.
2. The wall tabs had insufficient gripping geometry.
3. The already printed box half must not be reprinted.
4. The updated divider currently contains floating or disconnected regions.

## Box Half Identification

- `body_right` is the half with the divider cable hole. The existing physical
  print must remain usable, but its generated STL is now corrected for any
  future reprint.
- `body_left` is the no-hole half that has not yet been printed. Its wall tabs
  can be corrected.

## Implemented Box Changes

`assembly.py` currently:

- Extends the unprinted left box track to the cavity wall at X `-185.55`.
- Retains the right track endpoint at the cable passthrough for compatibility
  with the already printed right half.
- Uses the proven test-coupon detent profile on both production box halves.
- Places those detents directly around the divider's true outer border at the
  cavity wall.
- Preserves the test profile's triangular lead-in, border pocket, and
  retaining shoulder.
- Uses an 8 mm fully formed engagement band at normal row stations and a 2 mm
  band at the limited-height top station.
- Removes the production-only supplemental arm and grip bump.

The future-print `body_right.stl` now intentionally differs from the already
printed physical right half. The divider retains right-side compatibility
bridges for that legacy print.

The corrected unprinted box half is:

```text
outputs/body_left.stl
```

The corrected future-print right half is:

```text
outputs/body_right.stl
```

## Divider Retrofit

`generate_multiboard_divider.py` currently:

- Generates a 16-column source field and crops it to the 371.1 mm cavity.
- Preserves the original 14-column center field, runner endpoints, and center
  mating geometry.
- Extends the panel 10.55 mm beyond the old 350 mm track on each outer edge.
- Extends the left box track to the wall at X `-185.55` and keeps a 2 mm
  closed-end margin, with the left runner at source X `-183.55..0` mm.
- Keeps the right runner at source X `0..132.75` mm because of the cable pass.
- Places the finished outer borders at the cavity edges, X `-185.55` and
  X `+185.55`.
- Preserves the extended partial Multiboard cells instead of cutting large
  openings through them at every tab station.
- Uses localized, full-thickness grip bridges from the true right outer border
  to the original X `+175` engagement line for the already printed legacy
  `body_right`.
- Adds 0.2 mm effective preload only on the upward print face at the original
  tab engagement line.
- The left border is held directly by the production detents and no longer
  carries an obsolete internal compatibility bridge.
- For the current physical box, `multiboard_divider_left.stl` now has a
  retrofit thickness relief on the outer left side strip: the outermost
  1.5 mm of that strip is 5.9 mm thick instead of the normal 6.4 mm. This
  reduces squeeze from the already-too-stiff wall holders without reprinting a
  box half.
- Right-side bridges align with the unchanged legacy 1 mm grip bands.

## Future Box Holder Correction

`assembly.py` now keeps the proven test coupon geometry unchanged, but relaxes
the production box-side Multiboard holders:

- production mouth clearance increased from 0.35 mm to 0.55 mm per side
- production detent overlap reduced from 0.5 mm to 0.2 mm per side
- production arm width reduced from 3.5 mm to 2.4 mm
- production lead-in is derived from the original test snap slope:
  `3.0 / (0.35 + 0.5) = 3.529412`
- with the current production clearance and overlap, that makes the lead-in
  `2.647059 mm`, so the ramp has exactly the same slope as the test snap

This is intended for future full box prints only. It does not change the
already printed physical `body_right`.

Current divider outputs:

```text
outputs/multiboard_divider_left.stl
outputs/multiboard_divider_right.stl
```

The center-crossing Multiboard connector features remain assigned to the right
half, matching the original mating behavior.

## Verified Before the Floating-Region Report

- `khana build assembly.py` completed successfully.
- `khana render assembly.py --format png` completed successfully.
- `outputs/mechanism.json`: `ok`, zero failed assertions.
- `outputs/closed_printed/mechanism.json`: `ok`, zero failed assertions.
- `outputs/snap_test/mechanism.json`: `ok`, zero failed assertions.
- Both body printability reports have status `ok`.
- `git diff --check -- assembly.py generate_multiboard_divider.py` passed.
- The earlier supplemental-bump approach was later replaced by the exact
  test-style detent profile described below.

## Confirmed Root Causes

The previous retrofit was wrong in three separate ways:

1. It intentionally omitted the real side borders at X `-185.55` and
   X `+185.55`.
2. It added continuous rails at the old X `-175` and X `+175` panel edges,
   visually and structurally recreating the original 350 mm border.
3. It subtracted the full 10.55 mm extension at every wall-tab station even
   though the panel fits between the two face-mounted tab arms. This left
   ragged outer cell fragments instead of an extended Multiboard field.

The prior preload correction also put pads on both panel faces. Although those
pads overlapped the rail, the lower pads made the main panel start 0.2 mm above
the print bed when the STL was laid flat.

## Current Generator Safeguards

- `_check_z_connectivity()` rejects extras that do not overlap the panel body.
- `_check_single_printable_solid()` uses manifold decomposition and rejects a
  divider half with more than one positive-volume printable solid.
- Generation rejects a divider whose completed geometry does not have a flat
  `Z=0` print base.

## Current Regenerated Results

- `outputs/multiboard_divider_left.stl`: 185.55 x 156.04 x 6.40 mm.
  The outer left retrofit strip is locally thinned to 5.9 mm.
- `outputs/multiboard_divider_right.stl`: 192.87 x 156.04 x 6.60 mm. The extra
  width is the normal center-crossing Multiboard connector geometry.
- Each output contains exactly one positive-volume printable solid.
- Both outputs have their main panel on a continuous `Z=0` print base.
- The 14-column and 16-column source fields have identical center features.
- Both generated box halves now contain the relaxed future-print production
  detents. The physical legacy right half remains supported by the divider's
  X `+175` compatibility bridges.
- Current verification on 2026-06-16:
  - `outputs/mechanism.json`: `ok`, 3 assertions, zero failures
  - `outputs/closed_printed/mechanism.json`: `ok`, 8 assertions, zero failures
  - `outputs/handle_swing/mechanism.json`: `ok`, 19 assertions, zero failures
  - `outputs/latch_clearance/mechanism.json`: `ok`, 1 assertion, zero failures
  - `outputs/body_left-printability.json`: `ok`
  - `outputs/body_right-printability.json`: `ok`
  - `outputs/divider_multiboard_slot_test-printability.json`: `ok`

## Worktree Note

The repository contains many pre-existing modified, deleted, generated, and
untracked files. Do not revert unrelated work. The files directly relevant to
this task are:

```text
assembly.py
generate_multiboard_divider.py
outputs/body_left.stl
outputs/body_right.stl
outputs/multiboard_divider_left.stl
outputs/multiboard_divider_right.stl
```
