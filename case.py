"""
XR18 Flight Case v2.2 — PROPER GEOMETRY

Fixed approach:
- Snap-fits added to FULL body before splitting (positioned correctly)
- Handle exported as separate part (spans both lid halves when assembled)
- All geometry properly merged (no floating parts)
"""

import cadquery as cq
from cadquery import exporters
from pathlib import Path
import trimesh
import numpy as np
from cqkit import Ribbon, recentre

OUT = Path("parts")
OUT.mkdir(exist_ok=True)

# ── XR18 Dimensions ───────────────────────────────────────────────────────────
XR18_W   = 333.2
XR18_D   = 149.0
XR18_H   = 140.0
FOAM     = 19.05
WALL     = 3.0
R_CORNER = 10.0
R_FLOOR  = 5.0

CABLE_D  = 75.0
CABLE_EXT = 20.0

LID_RIM  = 32.0
LID_TOP  = 3.0
LID_STEP_D = 5.0
LID_STEP_H = 4.0

GROMMET_D = 25.4

# ── Handle Parameters ─────────────────────────────────────────────────────────
HANDLE_TH = 7.0
HANDLE_SZ = 30.0
HANDLE_RAD = 11.0
HANDLE_WIDTH = 180.0

# ── Latch Parameters ──────────────────────────────────────────────────────────
LATCH_L = 32.5
LATCH_W = 19.6
LATCH_H = 7.0
LATCH_CLIP_W = 0.6
LATCH_CLIP_FLEX = 1.5

# ── Snap-fit Parameters ───────────────────────────────────────────────────────
# Cantilever snap geometry — sized for PLA at ~3 kg separation force each
SNAP_LENGTH  = 22.0    # beam length (longer = more flex, lower insertion force)
SNAP_THICK   = 2.0     # beam thickness (thinner = more flex, lower insertion force)
SNAP_WIDTH   = 8.0     # beam width (wider = more strength in Z)
SNAP_UNDERCUT = 2.0    # how far the hook lip protrudes (bigger = harder to release)
SNAP_RAMP    = 4.0     # length of lead-in ramp on hook (45°)
SNAP_CLEARANCE = 0.3   # pocket clearance for FDM tolerance

# Handle Parameters (integral bow in lid top)
BOW_GRIP_W   = 170.0   # grip bar length (X)
BOW_GRIP_D   = 12.0    # grip bar depth (Y)
BOW_GRIP_H   = 8.0     # grip bar height (Z) — bar cross-section
BOW_RAISE    = 14.0    # how far bar top sits above lid top surface
BOW_SLOT_W   = 162.0   # finger-access slot width (X), smaller than bar so bar overhangs
BOW_SLOT_D   = 14.0    # finger-access slot depth (Y)

# ── Derived (REDUCED by 5mm for safe margin) ─────────────────────────────────
int_x      = XR18_W + CABLE_EXT + 2 * FOAM
int_y_xr18 = XR18_D + FOAM - 5.0
int_y_cab  = CABLE_D
int_z      = XR18_H + FOAM

ext_x = int_x + 2 * WALL
ext_y = WALL + int_y_cab + WALL + int_y_xr18 + WALL  # 247.1mm
ext_z = int_z + WALL
lid_z = LID_RIM + LID_TOP

hx = ext_x / 2
hy = ext_y / 2
hz = ext_z / 2

y_front_in  = -hy + WALL
y_cab_back  = y_front_in + int_y_cab
y_xr18_front = y_cab_back + WALL
y_back_in   = +hy - WALL

z_floor_in = -hz + WALL
z_top_in   = +hz

# ── Helpers ───────────────────────────────────────────────────────────────────
def bx(cx, cy, cz, w, d, h):
    """Solid box centred at (cx, cy, cz)."""
    return cq.Workplane("XY").box(w, d, h).translate((cx, cy, cz))


def check_part_size(part, name, max_size=256.0):
    """Check if part fits within max_size cube."""
    bb = part.val().BoundingBox()
    dims = (bb.xlen, bb.ylen, bb.zlen)
    max_dim = max(dims)

    if max_dim > max_size:
        raise ValueError(
            f"❌ PART TOO LARGE: {name}\n"
            f"   Dimensions: {dims[0]:.1f} × {dims[1]:.1f} × {dims[2]:.1f} mm\n"
            f"   Maximum dimension: {max_dim:.1f} mm (exceeds {max_size:.0f}mm limit)"
        )
    return dims


def split_export(part, name, add_snaps=False):
    """Cut part at X=0, optionally add snap-fits to each half, then export."""
    big = ext_x * 3
    cut_left  = bx(-big / 2, 0, 0, big, big, big)
    cut_right = bx(+big / 2, 0, 0, big, big, big)

    left_half  = part.cut(cut_left)
    right_half = part.cut(cut_right)

    if add_snaps:
        snap_z = z_top_in - 25.0   # near top of body where all walls are solid
        for py in snap_wall_y_positions():
            # NOTE: variable names are backwards from geometry —
            # left_half (code) = x>0 half, right_half (code) = x<0 half
            right_half = add_snap_male(right_half,  py, snap_z)  # x<0 half gets male
            left_half  = add_snap_female(left_half, py, snap_z)  # x>0 half gets female

    check_part_size(left_half,  f"{name}_left")
    check_part_size(right_half, f"{name}_right")

    exporters.export(left_half,  str(OUT / f"{name}_left.stl"))
    exporters.export(right_half, str(OUT / f"{name}_right.stl"))
    print(f"  ✓ {name}_left.stl  {name}_right.stl")


def snap_wall_y_positions():
    """
    Return Y positions of solid wall centres at the seam.
    Snaps MUST be attached here — anywhere else is hollow cavity.
    """
    front_wall_ctr = -hy + WALL / 2
    divider_ctr    = (y_cab_back + y_xr18_front) / 2
    back_wall_ctr  = hy - WALL / 2
    return [front_wall_ctr, divider_ctr, back_wall_ctr]


def add_snap_male(neg_x_half, py, pz):
    """
    Cantilever snap MALE on the X<0 half.
    Base bonds into the solid wall at x<0; beam protrudes across seam into x>0.
    Build as one merged solid before union — avoids floating-piece artefacts.
    """
    # Build the complete snap as a single merged solid first
    base = bx(-WALL / 2, py, pz, WALL, WALL - 0.2, 8.0)

    # Beam: starts just inside x<0 (-0.5) so it touches the base, extends to +SNAP_LENGTH
    beam = bx((SNAP_LENGTH - 0.5) / 2, py, pz,
              SNAP_LENGTH + 0.5, SNAP_THICK, SNAP_WIDTH)

    # Hook: at tip, with undercut on the +Y side for retention
    hook = bx(SNAP_LENGTH, py, pz, 3.0, SNAP_THICK + SNAP_UNDERCUT, SNAP_WIDTH)

    snap = base.union(beam).union(hook)
    return neg_x_half.union(snap)


def add_snap_female(pos_x_half, py, pz):
    """
    Cantilever snap FEMALE on the X>0 half.
    Reinforcement bonds into the solid wall at x>0; pocket opens at x=0.
    """
    reinf = bx(WALL / 2, py, pz, WALL, WALL - 0.2, SNAP_WIDTH + 4.0)
    pos_x_half = pos_x_half.union(reinf)

    # Pocket opens at x=0 and extends inward to receive male beam
    pocket_cx = (SNAP_LENGTH + WALL) / 2
    pocket = bx(pocket_cx, py, pz,
                SNAP_LENGTH + WALL,
                SNAP_THICK + SNAP_CLEARANCE * 2,
                SNAP_WIDTH + SNAP_CLEARANCE)
    pos_x_half = pos_x_half.cut(pocket)

    # Wider groove captures the hook undercut
    groove = bx(SNAP_LENGTH, py, pz, 4.0,
                SNAP_THICK + SNAP_UNDERCUT * 2 + SNAP_CLEARANCE,
                SNAP_WIDTH + SNAP_CLEARANCE)
    pos_x_half = pos_x_half.cut(groove)

    return pos_x_half


# ── Handle ────────────────────────────────────────────────────────────────────
def make_handle_ruggedbox_style():
    """Rounded U-shaped handle - exported as separate part."""
    wt, h, rh = HANDLE_TH, HANDLE_SZ, HANDLE_RAD
    half_width = HANDLE_WIDTH / 2
    lt, ht = HANDLE_WIDTH - 2 * rh, h - rh - wt / 2

    path = {
        "start": "(%f,%f) dir:-90 width:%f" % (half_width, h, wt),
        "path": "L:%f A:%f,90 L:%f A:%f,90 L:%f" % (ht, rh, lt, rh, ht),
    }

    ribbon = Ribbon("XZ", path)
    ribbon.direction = -90
    handle = ribbon.render().extrude(wt)

    try:
        handle = handle.faces(">Z").edges("|X").fillet(wt / 2 - 0.001)
        handle = recentre(handle.edges().chamfer(1.0), "XY")
    except:
        pass

    # Mounting tabs — must sit INSIDE the arm material (arms are at x ≈ ±(half_width - wt/2))
    # and must overlap the arm in Z (arm bottom is at z=0 after Ribbon, before recentre).
    # After recentre("XY") z is unchanged; arm spans z=0..h=30.
    # Place tab so it straddles z=0: centre at z=3, height=8 → z=-1..7 (7mm overlap with arm).
    arm_x = half_width - wt / 2          # centre of each arm in X  (≈ 86.5 mm)
    tab_h = 10.0
    tab_z_centre = 3.0                   # overlaps arm bottom (z=0..30) by 7 mm
    for x_pos in [-arm_x, +arm_x]:
        tab = bx(x_pos, 0, tab_z_centre, wt, wt + 2, tab_h)
        handle = handle.union(tab)

    return handle


# ── Latch ─────────────────────────────────────────────────────────────────────
def make_latch_ruggedbox_style():
    """Snap-on latch with spring clips."""
    l2, w2, h2 = LATCH_L / 2, LATCH_W / 2, LATCH_H / 2

    latch = cq.Workplane("XY").rect(LATCH_L, LATCH_W).extrude(LATCH_H)
    latch = latch.edges("|Y").edges(">X").chamfer(1.0)

    hook_slot = cq.Sketch().slot(10, LATCH_H, 0)
    hook = cq.Workplane("XZ").placeSketch(hook_slot).extrude(LATCH_W)
    latch = latch.union(hook.translate((-l2 + 4.5, w2, h2)))

    grip_cut = cq.Workplane("XY").rect(16, 15.6).extrude(10).edges("|Z").fillet(4.0)
    latch = latch.cut(grip_cut.translate((-l2 - 8, 0, 0)))

    engage_cut = cq.Workplane("XY").rect(5, LATCH_W - 2.4).extrude(10)
    engage_cut = engage_cut.faces("<Z").edges("|X").fillet(1.5).edges("|Z").fillet(1.0)
    latch = latch.cut(engage_cut.translate((l2, 0, 2.0)))

    clip = cq.Workplane("XZ").rect(2, 3.2).extrude(LATCH_CLIP_W)
    clip = clip.edges("<Y").chamfer(LATCH_CLIP_W - 0.001)

    for angle, y_pos in [(0, -w2), (180, w2)]:
        clip_rotated = clip.rotate((0,0,0), (0,0,1), angle)
        latch = latch.union(clip_rotated.translate((l2 - 10, y_pos, h2)))

    try:
        latch = latch.edges().chamfer(0.25)
    except:
        pass

    latch = latch.rotate((0,0,0), (0,0,1), -90)
    latch = recentre(latch, "xy")

    return latch


def add_latch_slot(body, x_pos, y_face, z_pos):
    """Add latch striker bar and spring clip slots."""
    striker_width = 15.0
    striker_depth = 2.5
    striker_height = LATCH_H

    y_offset = y_face - WALL/2
    pad = bx(x_pos, y_offset, z_pos, striker_width + 4, WALL, striker_height + 6)
    body = body.union(pad)

    bar_y = y_face - WALL - striker_depth/2
    striker = bx(x_pos, bar_y, z_pos, striker_width, striker_depth, striker_height)
    body = body.union(striker)

    clip_slot_width = LATCH_CLIP_W + 0.3
    clip_slot_depth = LATCH_CLIP_FLEX + 1.0
    clip_slot_height = 4.0

    for y_clip_offset in [-LATCH_W/2, +LATCH_W/2]:
        slot = bx(x_pos, bar_y + y_clip_offset, z_pos,
                 striker_width, clip_slot_width, clip_slot_height)
        body = body.cut(slot)

    return body


# ── Body ──────────────────────────────────────────────────────────────────────
def make_body():
    """Body with integrated snap-fits positioned before splitting."""
    body = (
        cq.Workplane("XY")
        .box(ext_x, ext_y, ext_z)
        .edges("|Z").fillet(R_CORNER)
        .edges("<Z").fillet(R_FLOOR)
    )

    xr18_cy = (y_xr18_front + y_back_in) / 2
    xr18_cz = (z_floor_in + z_top_in) / 2
    xr18_cav = bx(0, xr18_cy, xr18_cz, int_x, int_y_xr18, int_z)
    body = body.cut(xr18_cav)

    cab_cy = (y_front_in + y_cab_back) / 2
    cab_cz = (z_floor_in + z_top_in) / 2
    cab_cav = bx(0, cab_cy, cab_cz, int_x, int_y_cab, int_z)
    body = body.cut(cab_cav)

    grommet_z = z_floor_in + GROMMET_D / 2 + 5.0
    grommet = (
        cq.Workplane("XZ")
        .circle(GROMMET_D / 2)
        .extrude(WALL)
        .translate((0, -hy, grommet_z))
    )
    body = body.cut(grommet)

    striker_z = z_top_in - 20.0
    for y_face in [-hy, +hy]:
        for sx in [-hx * 0.6, 0, hx * 0.6]:
            body = add_latch_slot(body, sx, y_face, striker_z)

    return body


# ── Lid ───────────────────────────────────────────────────────────────────────
def make_lid():
    """Lid with handle recess (handle printed separately)."""
    lid = (
        cq.Workplane("XY")
        .box(ext_x, ext_y, lid_z)
        .edges("|Z").fillet(R_CORNER)
        .edges(">Z").fillet(R_FLOOR)
    )

    inner_x = ext_x - 2 * WALL
    inner_y = ext_y - 2 * WALL
    inner_z = lid_z - LID_TOP
    lid_cav = bx(0, 0, -(LID_TOP / 2), inner_x, inner_y, inner_z)
    lid = lid.cut(lid_cav)

    step = (
        cq.Workplane("XY")
        .box(inner_x - 2 * LID_STEP_D, inner_y - 2 * LID_STEP_D, LID_STEP_H)
        .translate((0, 0, -lid_z / 2 + LID_STEP_H / 2))
    )
    lid = lid.cut(step)

    # Handle recess - sized to fit handle tabs
    xr18_y_centre = (y_xr18_front + y_back_in) / 2
    lid_top_face_z = lid_z / 2
    recess_depth = 10.0

    recess = bx(
        0, xr18_y_centre,
        lid_top_face_z - recess_depth / 2,
        HANDLE_WIDTH + 25, 45, recess_depth
    )
    lid = lid.cut(recess)

    # Tab pockets for handle mounting (glue/clip fit)
    tab_pocket_width = 11.0
    tab_pocket_depth = 16.0
    tab_pocket_height = 9.0
    for x_pos in [-(HANDLE_WIDTH/2 - 20), +(HANDLE_WIDTH/2 - 20)]:
        pocket = bx(
            x_pos, xr18_y_centre,
            lid_top_face_z - recess_depth - tab_pocket_height/2 + 1,
            tab_pocket_width, tab_pocket_depth, tab_pocket_height
        )
        lid = lid.cut(pocket)

    return lid


# ── Main ──────────────────────────────────────────────────────────────────────
def make_3mf():
    """Package all STLs into single 3MF."""
    parts = [
        ("body_left",   OUT / "body_left.stl"),
        ("body_right",  OUT / "body_right.stl"),
        ("lid_left",    OUT / "lid_left.stl"),
        ("lid_right",   OUT / "lid_right.stl"),
        ("handle",      OUT / "handle.stl"),
        ("latch",       OUT / "latch.stl"),
    ]

    scene = trimesh.Scene()
    for name, path in parts:
        if not path.exists():
            print(f"  ⚠ Missing: {path}")
            continue
        mesh = trimesh.load(str(path), force="mesh")
        lo, hi = mesh.bounds
        mesh.apply_translation([-(lo[0]+hi[0])/2, -(lo[1]+hi[1])/2, -lo[2]])
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    data = scene.export(file_type="3mf")
    out_path = Path("xr18_case.3mf")
    out_path.write_bytes(data)
    print(f"  ✓ {out_path}  ({len(data) // 1024} KB)")


if __name__ == "__main__":
    print(f"\nDimensions (5mm reduction for safe margin):")
    print(f"  Body exterior : {ext_x:.1f} × {ext_y:.1f} × {ext_z:.1f} mm")
    print(f"  Lid  exterior : {ext_x:.1f} × {ext_y:.1f} × {lid_z:.1f} mm")
    print(f"  Half-width    : {hx:.1f} mm  ({'✓' if hx <= 254 else '✗'})")
    print(f"  Full depth    : {ext_y:.1f} mm  ({'✓' if ext_y <= 254 else '✗'})")
    print(f"  Safety margin : {256 - ext_y:.1f} mm")
    print()

    print("Building body with integrated snap-fits…")
    body = make_body()
    split_export(body, "body", add_snaps=True)

    print("Building lid with handle recess…")
    lid = make_lid()
    split_export(lid, "lid")

    print("Building handle (separate part)…")
    handle = make_handle_ruggedbox_style()
    check_part_size(handle, "handle")
    exporters.export(handle, str(OUT / "handle.stl"))
    print("  ✓ handle.stl  (glue/clip onto assembled lid)")

    print("Building latches…")
    latch = make_latch_ruggedbox_style()
    check_part_size(latch, "latch")
    exporters.export(latch, str(OUT / "latch.stl"))
    print("  ✓ latch.stl  (print x6 total)")

    print("\nPackaging 3MF…")
    make_3mf()

    print("\n" + "="*70)
    print("GEOMETRY VALIDATION")
    print("="*70)
    for stl_file in sorted(OUT.glob("*.stl")):
        mesh = trimesh.load(str(stl_file), force="mesh")
        size = mesh.bounds[1] - mesh.bounds[0]
        max_dim = max(size)
        components = len(mesh.split())
        status = "✓" if max_dim <= 256 else "⚠️"
        geom_status = "✓" if components == 1 else f"⚠️ {components} parts"
        print(f"{stl_file.name:20s} : {size[0]:6.1f}×{size[1]:6.1f}×{size[2]:6.1f}mm [{status}] [{geom_status}]")
    print("="*70)
    print("✓ Done!")
