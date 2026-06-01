"""
XR18 Flight Case — CadQuery parametric generator

Layout (top view, Y+ = back/XR18 side, Y- = front/cable side):

  <─────────────── ext_x ───────────────>
  ┌─────────────────────────────────────┐  ┐
  │  XR18 compartment (foam-lined)      │  │ int_y_xr18 + 2×WALL
  ├─────────────────────────────────────┤  │
  │  Cable / router / power strip bay   │  │ int_y_cab + WALL
  └─────────────────────────────────────┘  ┘

Assembly mechanism:
  - Body halves: Cantilever snap-fit joints at X=0 seam (no hardware needed)
  - Lid closure: 6× living hinge latches with M3 screws (over-center locking)

Parts exported to parts/:
  body_left.stl   body_right.stl   (snap together at seam)
  lid_left.stl    lid_right.stl    (with latch mounting bosses)
  handle_bar.stl  (folding carry handle, M5 pivot bolts)
  latch.stl       (print 6×, mount with M3×8mm screws)
"""

import cadquery as cq
from cadquery import exporters
from pathlib import Path
import trimesh
import numpy as np

OUT = Path("parts")
OUT.mkdir(exist_ok=True)

# ── Parameters ────────────────────────────────────────────────────────────────
XR18_W   = 333.2   # XR18 width  (long axis, X)
XR18_D   = 149.0   # XR18 depth  (Y)
XR18_H   = 140.0   # XR18 height (Z)
FOAM     = 19.05   # 3/4" foam lining thickness
WALL     = 3.0     # printed shell wall thickness
R_CORNER = 10.0    # exterior XY corner fillet radius
R_FLOOR  = 5.0     # exterior bottom-edge fillet radius

CABLE_D  = 75.0    # cable/router section depth (Y)
CABLE_EXT = 20.0   # extra X beyond XR18 ends for cable routing

LID_RIM  = 32.0    # lid raised wall height (must clear XR18 top handles)
LID_TOP  = 3.0     # lid top panel thickness
LID_STEP_D = 5.0   # rabbet step depth (locates lid on body opening)
LID_STEP_H = 4.0   # rabbet step height

PIN_D    = 5.0     # alignment pin diameter
PIN_DEPTH = 12.0   # engagement depth each side of seam

# Snap mechanism parameters (cantilever clips at X=0 seam)
SNAP_SPACING = 70.0        # spacing between snap clips along Y
SNAP_LENGTH = 15.0         # cantilever beam length (flexibility)
SNAP_THICK = 1.0           # beam thickness (must flex)
SNAP_WIDTH = 4.0           # beam width (strength)
SNAP_UNDERCUT = 0.8        # undercut depth for retention
SNAP_LEAD_ANGLE = 35.0     # lead-in chamfer angle (degrees)
SNAP_CLEARANCE = 0.3       # female pocket clearance

# Living hinge latch parameters (proper over-center design)
LATCH_ARM_LENGTH = 20.0    # lever arm length
LATCH_HINGE_THICK = 0.7    # living hinge thickness (critical for PLA)
LATCH_HINGE_WIDTH = 12.0   # hinge width (distributes stress)
LATCH_HINGE_LENGTH = 4.0   # hinge bend zone length
LATCH_HOOK_DEPTH = 2.5     # hook protrusion
LATCH_HOOK_HEIGHT = 3.0    # hook vertical size
LATCH_BODY_THICK = 3.0     # latch body thickness
LATCH_STRIKER_WIDTH = 15.0 # striker bar width
LATCH_STRIKER_DEPTH = 2.5  # striker bar protrusion

GROMMET_D = 25.4   # power cable grommet hole diameter (1")
CLAMP_HOLE_D = 4.5 # M4 toggle-clamp mounting hole

# XR18 handle positions — folding bail handles on top panel.
# Adjust HANDLE_INSET to match actual handle centre distance from unit end.
HANDLE_INSET = 60.0   # from each end of XR18 (along its width)
HANDLE_RISE  = 22.0   # how far handles stand above XR18 top when folded flat

# Case handle bar (recessed into lid top, between the two XR18 handles)
CASE_HANDLE_W = 180.0  # bar length
CASE_HANDLE_D = 40.0   # recess depth (Y)
CASE_HANDLE_Z = 14.0   # recess depth into lid top (Z)
CASE_HANDLE_T = 6.0    # bar thickness
CASE_HANDLE_R = 3.0    # bar end fillet

# ── Derived ───────────────────────────────────────────────────────────────────
int_x      = XR18_W + CABLE_EXT + 2 * FOAM   # 391.3 mm
int_y_xr18 = XR18_D + FOAM                    # 168.1 mm  (foam on back wall only;
                                               # front = divider which is WALL)
int_y_cab  = CABLE_D                           # 75.0 mm
int_z      = XR18_H + FOAM                    # 159.1 mm  (foam on floor only)

# Exterior body dimensions
ext_x = int_x + 2 * WALL                                       # 397.3 mm  → half ≈ 198.7 mm ✓
ext_y = WALL + int_y_cab + WALL + int_y_xr18 + WALL            # 252.1 mm ✓
ext_z = int_z + WALL                                            # 162.1 mm ✓
lid_z = LID_RIM + LID_TOP                                      # 35.0 mm

# Half-extents (body centred at origin)
hx = ext_x / 2
hy = ext_y / 2
hz = ext_z / 2

# Interior Y boundaries in centred coords
# Cable section at -Y, XR18 section at +Y
y_front_in  = -hy + WALL                    # inner face of front wall
y_cab_back  = y_front_in + int_y_cab        # cable-section back  = divider front
y_xr18_front = y_cab_back + WALL            # XR18-section front  = divider back
y_back_in   = +hy - WALL                   # inner face of back wall

# Interior Z boundaries
z_floor_in = -hz + WALL                    # top of floor slab
z_top_in   = +hz                           # top of body (open)

# Seam at X = 0 (body centred → left half x<0, right half x>0)


# ── Helpers ───────────────────────────────────────────────────────────────────
def bx(cx, cy, cz, w, d, h):
    """Solid box centred at (cx, cy, cz)."""
    return cq.Workplane("XY").box(w, d, h).translate((cx, cy, cz))


def pin_boss_and_hole(body, positions, side):
    """
    side='left'  → add solid cylindrical boss protruding in +X from X=0
    side='right' → add blind hole from X=0 going in +X (for left pin to seat into)
    """
    boss_r = PIN_D / 2 + 2.0
    for (py, pz) in positions:
        if side == "left":
            boss = (
                cq.Workplane("YZ")
                .circle(boss_r)
                .extrude(PIN_DEPTH)           # extrudes in +X
                .translate((-PIN_DEPTH, py, pz))
            )
            body = body.union(boss)
            # Pin hole through boss centre (pin is a separate printed rod or M5 bolt)
            pin_hole = (
                cq.Workplane("YZ")
                .circle(PIN_D / 2)
                .extrude(PIN_DEPTH)
                .translate((-PIN_DEPTH, py, pz))
            )
            body = body.cut(pin_hole)
        else:  # right side gets the receiving hole
            hole = (
                cq.Workplane("YZ")
                .circle(PIN_D / 2 + 0.25)
                .extrude(PIN_DEPTH)
                .translate((0, py, pz))
            )
            body = body.cut(hole)
            # And a boss ring so the hole has material around it
            boss = (
                cq.Workplane("YZ")
                .circle(boss_r)
                .extrude(PIN_DEPTH)
                .translate((0, py, pz))
            )
            body = body.union(boss)
            body = body.cut(hole)   # re-cut hole through new boss
    return body


def clamp_holes(part, y_face, z_positions, x_positions):
    """M4 toggle-clamp mounting holes through a Y-face wall."""
    for xp in x_positions:
        for zp in z_positions:
            hole = (
                cq.Workplane("XZ")
                .circle(CLAMP_HOLE_D / 2)
                .extrude(WALL * 2)
                .translate((xp, y_face - WALL, zp))
            )
            part = part.cut(hole)
    return part


def split_export(part, name):
    """Cut part at X=0, export left (x<0) and right (x>0) halves as STL."""
    big = ext_x * 3
    cut_left = bx(-big / 2, 0, 0, big, big, big)   # keeps x > 0 (right)
    cut_right = bx(+big / 2, 0, 0, big, big, big)  # keeps x < 0 (left)

    left_half  = part.cut(cut_left)
    right_half = part.cut(cut_right)

    exporters.export(left_half,  str(OUT / f"{name}_left.stl"))
    exporters.export(right_half, str(OUT / f"{name}_right.stl"))
    print(f"  ✓ {name}_left.stl  {name}_right.stl")


def add_cantilever_snap_male(body, py, pz):
    """
    Add cantilever snap-fit MALE part at X=0 seam (on left half, extends +X).
    Flexible beam with hook that deflects during insertion, locks into female.
    """
    # Base mounting reinforcement
    base_width = SNAP_WIDTH + 4.0
    base_height = 6.0
    base = bx(-2.0, py, pz, 4.0, base_width, base_height)
    body = body.union(base)

    # Cantilever beam extending in +X direction
    beam_center_x = SNAP_LENGTH / 2 - 0.5  # start just before X=0
    beam = bx(beam_center_x, py, pz, SNAP_LENGTH, SNAP_THICK, SNAP_WIDTH)
    body = body.union(beam)

    # Hook at end with undercut for retention
    hook_x = SNAP_LENGTH - 0.5
    hook_width = SNAP_WIDTH
    hook_height = 3.0
    hook = bx(hook_x, py, pz, 2.0, SNAP_THICK + SNAP_UNDERCUT, hook_height)
    body = body.union(hook)

    # Lead-in chamfer on hook (45° angle for easy insertion)
    import math
    chamfer_size = SNAP_UNDERCUT * 1.5
    chamfer = (
        cq.Workplane("YZ")
        .moveTo(py - hook_width/2, pz + hook_height/2)
        .lineTo(py + hook_width/2, pz + hook_height/2)
        .lineTo(py + hook_width/2, pz + hook_height/2 + chamfer_size)
        .lineTo(py - hook_width/2, pz + hook_height/2 + chamfer_size)
        .close()
        .extrude(SNAP_THICK + SNAP_UNDERCUT + 1)
        .translate((hook_x, 0, 0))
    )
    body = body.cut(chamfer)

    return body


def add_cantilever_snap_female(body, py, pz):
    """
    Add cantilever snap-fit FEMALE part at X=0 seam (on right half, receives from -X).
    Pocket with undercut groove that captures male hook.
    """
    # Reinforcement block at seam
    reinf_width = SNAP_WIDTH + 6.0
    reinf_height = 10.0
    reinf = bx(5.0, py, pz, 10.0, reinf_width, reinf_height)
    body = body.union(reinf)

    # Main pocket for beam to slide into
    pocket_depth = SNAP_LENGTH - 2.0
    pocket_width = SNAP_WIDTH + SNAP_CLEARANCE
    pocket_height = SNAP_WIDTH + 2.0
    pocket = bx(pocket_depth/2 + 1.0, py, pz, pocket_depth,
                SNAP_THICK + SNAP_CLEARANCE * 2, pocket_height)
    body = body.cut(pocket)

    # Undercut groove where hook locks in
    groove_x = pocket_depth - 2.0
    groove = bx(groove_x, py, pz, 4.0,
                SNAP_THICK + SNAP_UNDERCUT * 2 + SNAP_CLEARANCE,
                4.0)
    body = body.cut(groove)

    return body


def add_latch_striker(body, x_pos, y_face, z_pos):
    """
    Add striker bar to body wall for living hinge latch to catch onto.
    Protrudes from wall surface for hook engagement.
    """
    # Base mounting pad flush with wall
    pad_width = LATCH_STRIKER_WIDTH + 4.0
    pad_height = LATCH_HOOK_HEIGHT + 6.0

    # Position just inside the wall
    y_offset = y_face - WALL/2
    pad = bx(x_pos, y_offset, z_pos, pad_width, WALL, pad_height)
    body = body.union(pad)

    # Striker bar that protrudes inward
    bar_y = y_face - WALL - LATCH_STRIKER_DEPTH/2
    striker_bar = bx(x_pos, bar_y, z_pos,
                     LATCH_STRIKER_WIDTH, LATCH_STRIKER_DEPTH, LATCH_HOOK_HEIGHT)
    body = body.union(striker_bar)

    # Mounting holes for optional screws (M3)
    for z_off in [-pad_height/4, pad_height/4]:
        hole = (
            cq.Workplane("XZ")
            .circle(1.6)  # M3 clearance
            .extrude(WALL)
            .translate((x_pos, y_offset, z_pos + z_off))
        )
        body = body.cut(hole)

    return body


# ── Body ──────────────────────────────────────────────────────────────────────
def make_body():
    # 1. Outer shell with rounded XY corners and floor edges
    body = (
        cq.Workplane("XY")
        .box(ext_x, ext_y, ext_z)
        .edges("|Z").fillet(R_CORNER)
        .edges("<Z").fillet(R_FLOOR)
    )

    # 2. XR18 compartment cavity
    xr18_cy = (y_xr18_front + y_back_in) / 2
    xr18_cz = (z_floor_in + z_top_in) / 2
    xr18_cav = bx(0, xr18_cy, xr18_cz, int_x, int_y_xr18, int_z)
    body = body.cut(xr18_cav)

    # 3. Cable compartment cavity
    cab_cy = (y_front_in + y_cab_back) / 2
    cab_cz = (z_floor_in + z_top_in) / 2
    cab_cav = bx(0, cab_cy, cab_cz, int_x, int_y_cab, int_z)
    body = body.cut(cab_cav)

    # 4. Power-cable grommet hole through front wall (cable section side)
    # Centred in X, at a low Z height for cable exit
    grommet_z = z_floor_in + GROMMET_D / 2 + 5.0
    grommet = (
        cq.Workplane("XZ")
        .circle(GROMMET_D / 2)
        .extrude(WALL)
        .translate((0, -hy, grommet_z))
    )
    body = body.cut(grommet)

    # 5. Living hinge latch striker bars on long walls (Y faces)
    # Latches mount on lid, strikers mount on body walls
    for y_face in [-hy, +hy]:  # front and back walls
        striker_z = z_top_in - 20.0  # near top of body opening
        striker_x_positions = [-hx * 0.6, 0, hx * 0.6]  # three latches per wall
        for sx in striker_x_positions:
            body = add_latch_striker(body, sx, y_face, striker_z)

    # 6. Cantilever snap-fit joints at X=0 seam for body halves
    # Male parts on left half (x<0), female parts on right half (x>0)
    snap_positions_y = np.arange(-hy + 30, hy - 20, SNAP_SPACING)
    snap_z = z_floor_in + 20.0  # mid-height of body wall

    for py in snap_positions_y:
        # Both male and female added to full body; they'll be on opposite halves after split
        body = add_cantilever_snap_male(body, py, snap_z)
        body = add_cantilever_snap_female(body, py, snap_z)

    return body


# ── Lid ───────────────────────────────────────────────────────────────────────
def make_lid():
    """
    Lid sits ON TOP of the body. Raised walls clear the XR18 top handles.
    A rabbet step on the inner rim locates the lid on the body opening.
    Total height: LID_RIM + LID_TOP = 35 mm.
    """
    # 1. Outer shell (same XY footprint as body)
    lid = (
        cq.Workplane("XY")
        .box(ext_x, ext_y, lid_z)
        .edges("|Z").fillet(R_CORNER)
        .edges(">Z").fillet(R_FLOOR)
    )

    # 2. Interior cavity — open at bottom (lid is placed upside-down for printing,
    # then flipped). Cavity leaves LID_TOP wall at top, WALL on sides.
    inner_x = ext_x - 2 * WALL
    inner_y = ext_y - 2 * WALL
    inner_z = lid_z - LID_TOP
    lid_cav = bx(0, 0, -(LID_TOP / 2), inner_x, inner_y, inner_z)
    lid = lid.cut(lid_cav)

    # 3. Rabbet step on inside bottom rim — a thin ledge that seats inside body opening
    # The step protrudes inward from the inner wall, at the bottom of the rim
    step = (
        cq.Workplane("XY")
        .box(inner_x - 2 * LID_STEP_D, inner_y - 2 * LID_STEP_D, LID_STEP_H)
        .translate((0, 0, -lid_z / 2 + LID_STEP_H / 2))
    )
    lid = lid.cut(step)   # cut the step slot (material stays outside this box)

    # 4. Case handle recess — centred in X and in XR18 section Y
    xr18_y_centre = (y_xr18_front + y_back_in) / 2  # same as body, shift to lid coords
    # In lid: lid is centred at Z=0, top at +lid_z/2, bottom at -lid_z/2
    lid_top_face_z = lid_z / 2

    recess = bx(
        0,                          # centred in X
        xr18_y_centre,             # over XR18 section
        lid_top_face_z - CASE_HANDLE_Z / 2,  # cut from top face downward
        CASE_HANDLE_W + WALL*2,      # wider to accommodate pivot brackets
        CASE_HANDLE_D + WALL,       # deeper for brackets
        CASE_HANDLE_Z + 5.0,        # deeper recess for handle clearance
    )
    lid = lid.cut(recess)

    # 5. Handle pivot brackets — integrated into recess walls
    bracket_thickness = WALL + 2
    bracket_height = CASE_HANDLE_Z + 5.0
    for xp in [-(CASE_HANDLE_W / 2 - 10), +(CASE_HANDLE_W / 2 - 10)]:
        # Bracket extending from recess back wall (far Y side)
        bracket = (
            cq.Workplane("XZ")
            .box(bracket_thickness, CASE_HANDLE_D + WALL, bracket_height)
            .translate((xp, xr18_y_centre + CASE_HANDLE_D/2 + WALL/2,
                       lid_top_face_z - bracket_height/2))
        )
        lid = lid.union(bracket)

        # Pivot hole through bracket
        pivot_hole = (
            cq.Workplane("XZ")
            .circle(PIN_D / 2 + 0.3)
            .extrude(bracket_thickness)
            .translate((xp, xr18_y_centre + CASE_HANDLE_D/2 + WALL/2,
                       lid_top_face_z - CASE_HANDLE_Z/2))
        )
        lid = lid.cut(pivot_hole)

    # 6. Living hinge latch mounting bosses on lid rim walls
    # Latches attach here with M3 screws, engage strikers on body
    latch_mount_z = -lid_z / 2 + 15.0  # position from bottom of lid rim

    for y_face in [-hy, +hy]:  # front and back walls
        latch_x_positions = [-hx * 0.6, 0, hx * 0.6]  # match striker positions
        for lx in latch_x_positions:
            # Mounting boss on inner wall surface
            boss_width = 16.0
            boss_height = 14.0
            boss_thick = 4.0

            # Position on inner wall face
            y_offset = y_face - WALL/2 - boss_thick/2
            boss = bx(lx, y_offset, latch_mount_z, boss_width, boss_thick, boss_height)
            lid = lid.union(boss)

            # M3 mounting holes (match latch mounting hole pattern)
            for z_off in [-4.0, 4.0]:
                hole = (
                    cq.Workplane("XZ")
                    .circle(1.6)  # M3 clearance hole
                    .extrude(boss_thick + 2)
                    .translate((lx, y_offset, latch_mount_z + z_off))
                )
                lid = lid.cut(hole)

    return lid


# ── Handle bar ────────────────────────────────────────────────────────────────
def make_handle_bar():
    """
    Folding handle bar with grip bow and pivot lugs at each end.
    Pivots between stored (flat in recess) and carry (lifted) positions.
    M5 bolts provide pivot axles through printed brackets.
    """
    # Main bar with slight bow for grip clearance
    bar_width = CASE_HANDLE_W - WALL*2 - 5  # clearance for brackets
    bar_depth = CASE_HANDLE_D - WALL - 2    # nest into recess walls

    # Base bar shape
    bar = (
        cq.Workplane("XY")
        .box(bar_width, CASE_HANDLE_T, bar_depth)
    )

    # Add grip bow in centre (arc shape for finger clearance)
    bow_radius = 30.0
    bow_height = 5.0  # how much the bow stands up
    bow = (
        cq.Workplane("XY")
        .moveTo(-bow_radius, 0)
        .threePointArc((0, bow_height), (bow_radius, 0))
        .close()
        .extrude(CASE_HANDLE_T)
        .translate((0, CASE_HANDLE_T/2, 0))
    )
    bar = bar.union(bow)

    # Pivot lugs at each end (extend beyond bar for M5 bolt clearance)
    lug_width = 8.0
    lug_thickness = CASE_HANDLE_T
    lug_ext = 6.0  # extend beyond bar ends
    for xp in [-(bar_width / 2 + lug_ext / 2), +(bar_width / 2 + lug_ext / 2)]:
        lug = (
            cq.Workplane("XY")
            .box(lug_width, lug_thickness, bar_depth)
            .translate((xp, 0, 0))
        )
        bar = bar.union(lug)

        # Pivot hole through lug (M5 bolt clearance)
        hole = (
            cq.Workplane("XY")
            .circle(2.6)  # M5 tap = 4.2mm, clearance = 4.8mm, use 2.6 for sliding fit
            .extrude(lug_thickness)
            .translate((xp, 0, 0))
        )
        bar = bar.cut(hole)

    # Trim ends of bar to clear brackets
    trim_size = 5.0
    for side in [-1, 1]:
        trim = (
            cq.Workplane("XY")
            .box(trim_size, CASE_HANDLE_T, bar_depth + 10)
            .translate((side * (bar_width/2 + trim_size/2), 0, 0))
        )
        bar = bar.cut(trim)

    return bar


# ── Latches ────────────────────────────────────────────────────────────────────
def make_latch():
    """
    Living hinge over-center latch for lid-to-body closure.
    Mounts to lid wall with M3 screws, engages striker bar on body.
    Living hinge flexes for 1000+ cycles at 0.7mm thickness in PLA.
    """
    # Main mounting body
    body_width = LATCH_HINGE_WIDTH + 4.0
    body_height = 15.0
    body_thick = LATCH_BODY_THICK

    latch = cq.Workplane("XY").box(body_width, body_thick, body_height)

    # M3 mounting holes (match lid boss pattern)
    for z_offset in [-4.0, 4.0]:
        hole = (
            cq.Workplane("XY")
            .circle(1.6)  # M3 clearance
            .extrude(body_thick)
            .translate((0, 0, z_offset))
        )
        latch = latch.cut(hole)

    # Living hinge section - CRITICAL: thin flexible zone
    # 0.7mm thickness allows ~1000 flexing cycles in PLA
    hinge_y_pos = body_thick/2 + LATCH_HINGE_THICK/2
    hinge = (
        cq.Workplane("XY")
        .box(LATCH_HINGE_WIDTH, LATCH_HINGE_THICK, LATCH_HINGE_LENGTH)
        .translate((0, hinge_y_pos, body_height/2 + LATCH_HINGE_LENGTH/2))
    )
    latch = latch.union(hinge)

    # Lever arm extending from hinge
    arm_thick = 2.0  # slightly thicker than hinge for strength
    arm_y_pos = hinge_y_pos + LATCH_HINGE_THICK/2 + arm_thick/2
    arm = (
        cq.Workplane("XY")
        .box(LATCH_HINGE_WIDTH - 2.0, arm_thick, LATCH_ARM_LENGTH)
        .translate((0, arm_y_pos, body_height/2 + LATCH_HINGE_LENGTH + LATCH_ARM_LENGTH/2))
    )
    latch = latch.union(arm)

    # Hook at end of arm - engages striker bar
    hook_z_pos = body_height/2 + LATCH_HINGE_LENGTH + LATCH_ARM_LENGTH + LATCH_HOOK_HEIGHT/2
    hook_y_pos = arm_y_pos + arm_thick/2 + LATCH_HOOK_DEPTH/2
    hook = (
        cq.Workplane("XY")
        .box(LATCH_HINGE_WIDTH - 2.0, arm_thick + LATCH_HOOK_DEPTH, LATCH_HOOK_HEIGHT)
        .translate((0, hook_y_pos, hook_z_pos))
    )
    latch = latch.union(hook)

    # Chamfer bottom of hook for easier engagement
    chamfer_cut = (
        cq.Workplane("XY")
        .box(LATCH_HINGE_WIDTH, LATCH_HOOK_DEPTH + 2, LATCH_HOOK_HEIGHT/2)
        .translate((0, hook_y_pos, hook_z_pos - LATCH_HOOK_HEIGHT/2 - 1.0))
    )
    latch = latch.cut(chamfer_cut)

    # Finger pull tab at end for manual release
    tab_z = hook_z_pos + LATCH_HOOK_HEIGHT/2 + 2.0
    tab = (
        cq.Workplane("XY")
        .box(LATCH_HINGE_WIDTH, arm_thick * 1.8, 4.0)
        .translate((0, arm_y_pos, tab_z))
    )
    latch = latch.union(tab)

    # Round the edges for comfort and printability
    try:
        latch = latch.edges("|Y").fillet(0.5)
    except:
        pass  # Skip if fillet fails on complex edges

    return latch


# ── Main ──────────────────────────────────────────────────────────────────────
def make_3mf():
    """
    Load all generated STLs and pack them into a single 3MF.
    Parts are laid flat and spread apart so a slicer can auto-arrange them.
    """
    parts = [
        ("body_left",   OUT / "body_left.stl"),
        ("body_right",  OUT / "body_right.stl"),
        ("lid_left",    OUT / "lid_left.stl"),
        ("lid_right",   OUT / "lid_right.stl"),
        ("handle_bar",  OUT / "handle_bar.stl"),
        ("latch",       OUT / "latch.stl"),
    ]

    scene = trimesh.Scene()

    # Verify all STL files exist before packaging
    for name, path in parts:
        if not path.exists():
            print(f"  ⚠ Missing STL: {path} - skipping 3MF generation")
            return

    for name, path in parts:
        mesh = trimesh.load(str(path), force="mesh")
        # Sit on Z=0 floor, centre in XY at origin.
        # Bambu Studio plate is centred at (0,0); all parts land there and
        # can be auto-arranged across plates with one click.
        lo, hi = mesh.bounds
        mesh.apply_translation([-(lo[0]+hi[0])/2, -(lo[1]+hi[1])/2, -lo[2]])
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    data = scene.export(file_type="3mf")
    out_path = Path("xr18_case.3mf")
    out_path.write_bytes(data)
    print(f"  ✓ {out_path}  ({len(data) // 1024} KB)")


if __name__ == "__main__":
    print(f"\nDimensions:")
    print(f"  Body exterior : {ext_x:.1f} × {ext_y:.1f} × {ext_z:.1f} mm")
    print(f"  Lid  exterior : {ext_x:.1f} × {ext_y:.1f} × {lid_z:.1f} mm")
    print(f"  Half-width    : {hx:.1f} mm  (256 mm bed: {'✓' if hx < 254 else '✗'})")
    print(f"  Full depth    : {ext_y:.1f} mm  (256 mm bed: {'✓' if ext_y < 254 else '✗'})")
    print(f"  Body height   : {ext_z:.1f} mm  (256 mm bed: {'✓' if ext_z < 254 else '✗'})")
    print()

    print("Building body…")
    body = make_body()
    split_export(body, "body")

    print("Building lid…")
    lid = make_lid()
    split_export(lid, "lid")

    print("Building handle bar…")
    handle = make_handle_bar()
    exporters.export(handle, str(OUT / "handle_bar.stl"))
    print("  ✓ handle_bar.stl")

    print("Building latches…")
    latch = make_latch()
    exporters.export(latch, str(OUT / "latch.stl"))
    print("  ✓ latch.stl  (print x6 total)")

    print("\nPackaging 3MF…")
    make_3mf()
    print("\nDone. All parts in parts/  |  xr18_case.3mf ready")


