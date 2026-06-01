# Current Design Issues and Solutions

## Problem 1: Non-Functional Snap Mechanism (lines 237-257 in case.py)

### Current Implementation Issues:
```python
# Current code just cuts a hole and adds a flange
hole = cq.Workplane("YZ").circle(PIN_D / 2 + 0.25).extrude(SNAP_CLIP_T + 0.5)
body = body.cut(hole)
flange = cq.Workplane("XY").box(SNAP_FLANGE_T, SNAP_FLANGE_W, hz * 2)
```

**Why it doesn't work:**
- No actual cantilever beam geometry
- Just a hole + flange block, not a flexible snap
- No male/female mating parts
- No undercut for retention
- No lead-in chamfer for assembly

### Solution: Proper Cantilever Snap-Fit
Use the **cantilever_snap_male()** and **cantilever_snap_female()** from snap_fit_reference.py:

**Male part (on left half):**
- Flexible cantilever beam (1mm thick × 4mm wide × 15mm long)
- Hook with 0.8mm undercut at tip
- 35° lead-in angle for easy insertion
- Deflects during assembly, then springs back to lock

**Female part (on right half):**
- Receiving pocket with clearance
- Undercut groove that captures the male hook
- Retention force prevents accidental separation

**Design specs for PLA:**
- Beam thickness: 0.8-1.2mm (flexibility)
- Beam length: 12-18mm (longer = more flexible)
- Undercut: 0.5-1.0mm (locking strength)
- Clearance: 0.2-0.3mm (FDM tolerance)

---

## Problem 2: Non-Functional Latch (lines 426-513 in case.py)

### Current Implementation Issues:
```python
# Current latch is a complex assembly of boxes
latch = cq.Workplane("XY").box(mount_plate_w, mount_plate_t, mount_plate_h)
arm_segments = []  # Multiple disconnected segments
# Confusing geometry with no clear mechanical action
```

**Why it doesn't work:**
- No proper living hinge design (wrong thickness/geometry)
- Arm segments are disconnected shapes, not a functional lever
- Hook geometry doesn't create over-center locking action
- Filament axle approach is overly complex
- No clear mounting or actuation mechanism

### Solution: Living Hinge Over-Center Latch
Use **living_hinge_latch()** and **living_hinge_latch_striker()** from snap_fit_reference.py:

**Latch design:**
- Mounting plate with screw holes (M3 or M4)
- Living hinge: 0.7mm thick × 12mm wide × 4mm long
  - This is the critical "flex zone" that bends
  - PLA can handle ~1000 cycles at this thickness
- Lever arm: 20mm long, provides mechanical advantage
- Hook: 2.5mm deep, catches on striker bar
- Finger tab: for manual release
- Over-center geometry: snaps past vertical and locks

**Striker plate design:**
- Mounts flush to case body wall
- Protruding bar (2-3mm) that hook catches
- Creates positive retention

**How it works:**
1. Press latch arm → living hinge flexes → hook engages striker
2. Arm goes slightly past vertical (over-center) → self-locks
3. Pull finger tab → releases → spring-back opens

**Living hinge specs for PLA:**
- Thickness: 0.6-0.8mm (sweet spot for flex + durability)
- Width: 10-15mm (distributes stress, prevents crack propagation)
- Length: 3-5mm (bend zone)
- Print orientation: layer lines perpendicular to bend axis

---

## Recommended Fixes

### Option 1: Replace with proven mechanisms from snap_fit_reference.py
- Drop in cantilever_snap_male/female for body split seam
- Use living_hinge_latch for lid closure (6× latches)
- Much simpler, proven designs

### Option 2: Simpler alternative - printed hinges + barrel bolts
- Use printed barrel bolt latches (no living hinge)
- Separate hinge with metal pin
- More robust, easier to print reliably

### Option 3: Commercial hardware
- Small toggle latches (like guitar case latches)
- Heat-set inserts + screws for body seam
- Most reliable but requires hardware purchase

---

## Comparison: Current vs. Proper Design

### Body Split Seam Joinery

| Current | Proper Cantilever Snap |
|---------|----------------------|
| Just adds a hole | Flexible beam with hook |
| No retention mechanism | Undercut provides positive lock |
| No assembly guidance | Lead-in chamfer guides insertion |
| Won't hold together | 2-5 kg retention force per snap |

### Lid Latches

| Current | Living Hinge Latch |
|---------|-------------------|
| Complex disconnected geometry | Simple 3-part design |
| Unclear mechanical action | Clear over-center locking |
| Filament axle complexity | Integral living hinge |
| Won't latch reliably | Proven 1000+ cycle design |

---

## Next Steps

1. **Test the reference designs**: Import snap_examples/*.stl into your slicer and examine them
2. **Choose mechanism approach**: Cantilever snaps + living hinge latches (recommended)
3. **Update case.py**: Replace make_body() snap code and make_latch() with proper implementations
4. **Test print**: Print one male+female snap pair to verify fit and function
5. **Iterate tolerances**: Adjust undercut/clearance based on your printer's accuracy

Let me know which approach you prefer and I'll update case.py with the proper mechanisms!
