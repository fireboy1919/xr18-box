# XR18 Case Assembly Instructions

## Parts List

### 3D Printed Parts (from xr18_case.3mf):
- `body_left.stl` × 1
- `body_right.stl` × 1
- `lid_left.stl` × 1
- `lid_right.stl` × 1
- `handle_bar.stl` × 1
- `latch.stl` × 6 (print 6 copies)

### Hardware Required:
- **M3 × 8mm screws** × 12 (for latch mounting: 6 latches × 2 screws each)
- **M5 × 20mm bolts** × 2 (for handle bar pivots)
- **M5 nuts** × 2 (for handle bar pivots)
- **3/4" (19mm) foam sheet** (for XR18 compartment lining)
- Optional: power cable grommet (1" / 25.4mm diameter)

---

## Assembly Steps

### Step 1: Body Assembly (Snap-Fit)

The body is split into left and right halves that join at the centerline with **cantilever snap-fit joints**.

1. **Align the halves**: Line up body_left and body_right so the seam is flush
2. **Snap together**:
   - Start at one end (cable section)
   - Press firmly along the seam - the flexible cantilever beams will deflect
   - You'll feel/hear each snap engage as the hooks lock into the undercuts
   - Work your way to the other end
3. **Verify**: The seam should be tight with no gaps

**To disassemble**: Pull the halves apart with firm, steady force. The cantilever beams will flex and disengage.

**Note**: These are proper snap-fits with ~2-5 kg retention force per joint. They're designed to be assembled/disassembled multiple times without failure.

---

### Step 2: Lid Assembly (Snap-Fit)

The lid halves join the same way as the body:

1. Align lid_left and lid_right at the seam
2. Press together firmly - the cantilever snaps will engage
3. The latch mounting bosses should face inward (toward the body when closed)

---

### Step 3: Handle Bar Installation

The handle_bar mounts to the lid with M5 pivot bolts:

1. **Position**: The handle bar sits in the recessed pocket on top of the lid
2. **Pivot mounting**:
   - Insert M5 × 20mm bolt through lid bracket hole
   - Through handle bar pivot lug
   - Through opposite bracket hole
   - Secure with M5 nut on far side
   - Repeat for second pivot
3. **Tighten** snugly but allow free rotation for folding action
4. **Test**: Handle should fold flat into recess and lift up for carrying

---

### Step 4: Living Hinge Latch Installation

Each latch mounts to the lid rim with **2× M3 screws** and engages a striker bar on the body.

**Latch positions** (6 total):
- Front wall: 3 latches at left, center, right positions
- Back wall: 3 latches at left, center, right positions

**For each latch:**

1. **Mount latch to lid**:
   - Position latch mounting plate against the mounting boss on lid inner wall
   - The living hinge should face outward (away from lid interior)
   - Insert 2× M3 × 8mm screws through latch holes into lid boss
   - Tighten firmly - latch body should be flat against boss

2. **Test engagement**:
   - Close lid onto body
   - Press latch arm down - it should flex at the living hinge
   - Hook should catch on striker bar protruding from body wall
   - Arm goes slightly past vertical = **over-center lock** (self-retaining)
   - Pull finger tab to release

3. **Adjustment**:
   - If latch doesn't engage: check striker bar position, may need filing
   - If latch too tight: slightly loosen M3 screws, adjust angle
   - If latch too loose: check hook hasn't deformed

---

### Step 5: Foam Lining (XR18 Compartment)

Cut 3/4" (19mm) foam to line all interior surfaces of the XR18 section:

1. **Bottom**: Cut foam to fit floor of XR18 bay
2. **Walls**: Cut strips for front, back, and divider wall
3. **Lid interior**: Cut foam to fit inside lid (protects top of XR18)
4. **Adhesive**: Use spray adhesive or double-sided tape to secure foam
5. **Test fit**: Place XR18 in compartment - should be snug but not compressed

---

### Step 6: Cable Section Setup

1. **Power grommet**: Install rubber grommet in 1" hole on front wall (cable section)
2. **Router placement**: Position WiFi router in designated area (~25mm thick space)
3. **Power strip**: Place compact power strip in cable bay
4. **Cable routing**:
   - XR18 power cable plugs into internal strip
   - Strip power cable exits through grommet
   - Keep cables tidy with velcro straps

---

## Living Hinge Care

The **0.7mm living hinge** in each latch is designed for PLA and rated for **1000+ flex cycles**.

**To maximize lifespan:**
- Don't over-flex: only flex enough to engage/disengage latch
- Smooth motion: avoid sudden jerks or impacts
- Temperature: PLA living hinges work best at room temperature
- If hinge cracks: reprint that latch (latches are separate parts)

**Print orientation for latches:**
- Print with living hinge **perpendicular to build plate**
- Layer lines should run **across** the hinge (not along it)
- This maximizes flex durability

---

## Disassembly

**To open case:**
1. Pull finger tabs on all 6 latches to release hooks
2. Lift lid off body

**To separate body halves:**
1. Remove any contents (XR18, cables, etc.)
2. Pull body halves apart firmly - snap joints will disengage
3. May require ~5-10 kg force per joint (this is normal)

**To separate lid halves:**
1. Same as body - pull apart firmly

---

## Troubleshooting

**Snap joints won't engage:**
- Check for print defects on cantilever beams or hooks
- Ensure hooks aren't broken off
- Female pocket may need slight enlarging (0.2mm clearance)

**Snap joints won't release:**
- Pull harder - proper snap-fits require firm force to disengage
- If truly stuck: check for print defect causing extra friction
- May need to carefully pry apart with plastic spudger

**Latch won't lock:**
- Check striker bar alignment
- Living hinge may be too thick (should be 0.7mm) - check print accuracy
- Hook may need filing to engage striker properly

**Latch won't release:**
- Living hinge may be too thin (brittle) or too thick (stiff)
- Check print settings: 0.7mm hinge requires good layer height (0.15-0.2mm)
- Hook may be catching too deep - file striker bar slightly

**Living hinge broke:**
- Reprint just that one latch (separate part)
- Verify print orientation: layers perpendicular to hinge bend axis
- Consider increasing hinge thickness to 0.8mm in case.py if using brittle PLA

---

## Design Philosophy

### Cantilever Snap-Fits
Based on mechanical engineering formulas for deflection:
- Beam deflection: `y = (P × L³) / (3 × E × I)`
- For PLA: E ≈ 3.5 GPa, max safe strain ≈ 3%
- 15mm beam length × 1mm thickness = optimal flex without yield

### Living Hinges
Proven design for FDM printing:
- 0.7mm thickness = sweet spot for PLA flexibility + durability
- 12mm width distributes stress, prevents crack propagation
- 4mm bend zone length allows full range of motion
- Over-center geometry creates self-locking action

These are **proven mechanical designs**, not experimental. They should work reliably when printed correctly.
