"""
XR18 Flight Case v2 — Using adapted ruggedbox handle and latch designs

Improvements:
- Professional rounded handle (adapted from cq-gridfinity ruggedbox)
- Snap-on latches with spring clips (NO SCREWS)
- Cantilever snap-fit body seams
- All parts fit 256mm bed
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

# ── Ruggedbox-style Handle Parameters ─────────────────────────────────────────
HANDLE_TH = 7.0      # handle thickness
HANDLE_SZ = 30.0     # handle height
HANDLE_RAD = 11.0    # corner radius
HANDLE_WIDTH = 180.0 # total width between mounting points

# ── Ruggedbox-style Latch Parameters ──────────────────────────────────────────
LATCH_L = 32.5       # latch length
LATCH_W = 19.6       # latch width
LATCH_H = 7.0        # latch height
LATCH_CLIP_W = 0.6   # spring clip thickness
LATCH_CLIP_FLEX = 1.5 # clip flex distance

# ── Snap-fit Parameters ───────────────────────────────────────────────────────
SNAP_SPACING = 70.0
SNAP_LENGTH = 15.0
SNAP_THICK = 1.0
SNAP_WIDTH = 4.0
SNAP_UNDERCUT = 0.8
SNAP_CLEARANCE = 0.3

# ── Derived Dimensions (REDUCED by 2mm to fit bed) ───────────────────────────
int_x      = XR18_W + CABLE_EXT + 2 * FOAM
int_y_xr18 = XR18_D + FOAM - 2.0  # REDUCED by 2mm
int_y_cab  = CABLE_D
int_z      = XR18_H + FOAM

ext_x = int_x + 2 * WALL
ext_y = WALL + int_y_cab + WALL + int_y_xr18 + WALL  # Now = 250.1mm ✓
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
    """Check if part fits within max_size (default 256mm) cube. Raises exception if too large."""
    bb = part.val().BoundingBox()
    dims = (bb.xlen, bb.ylen, bb.zlen)
    max_dim = max(dims)

    if max_dim > max_size:
        raise ValueError(
            f"❌ PART TOO LARGE: {name}\n"
            f"   Dimensions: {dims[0]:.1f} × {dims[1]:.1f} × {dims[2]:.1f} mm\n"
            f"   Maximum dimension: {max_dim:.1f} mm (exceeds {max_size:.0f}mm limit)\n"
            f"   This part will NOT fit on your printer bed!"
        )
    return dims


def split_export(part, name):
    """Cut part at X=0, export left (x<0) and right (x>0) halves as STL."""
    big = ext_x * 3
    cut_left = bx(-big / 2, 0, 0, big, big, big)
    cut_right = bx(+big / 2, 0, 0, big, big, big)

    left_half  = part.cut(cut_left)
    right_half = part.cut(cut_right)

    # Check sizes before exporting
    dims_left = check_part_size(left_half, f"{name}_left")
    dims_right = check_part_size(right_half, f"{name}_right")

    exporters.export(left_half,  str(OUT / f"{name}_left.stl"))
    exporters.export(right_half, str(OUT / f"{name}_right.stl"))
    print(f"  ✓ {name}_left.stl  {name}_right.stl")


def add_cantilever_snap_male(body, py, pz):
    """Cantilever snap male (on left half, extends +X)."""
    base = bx(-2.0, py, pz, 4.0, SNAP_WIDTH + 4.0, 6.0)
    body = body.union(base)

    beam = bx(SNAP_LENGTH/2 - 0.5, py, pz, SNAP_LENGTH, SNAP_THICK, SNAP_WIDTH)
    body = body.union(beam)

    hook = bx(SNAP_LENGTH - 0.5, py, pz, 2.0, SNAP_THICK + SNAP_UNDERCUT, 3.0)
    body = body.union(hook)

    return body


def add_cantilever_snap_female(body, py, pz):
    """Cantilever snap female (on right half, receives from -X)."""
    reinf = bx(5.0, py, pz, 10.0, SNAP_WIDTH + 6.0, 10.0)
    body = body.union(reinf)

    pocket = bx((SNAP_LENGTH-2)/2 + 1, py, pz, SNAP_LENGTH-2,
                SNAP_THICK + SNAP_CLEARANCE*2, SNAP_WIDTH + 2)
    body = body.cut(pocket)

    groove = bx(SNAP_LENGTH-4, py, pz, 4.0,
                SNAP_THICK + SNAP_UNDERCUT*2 + SNAP_CLEARANCE, 4.0)
    body = body.cut(groove)

    return body


# ── Ruggedbox-style Handle ────────────────────────────────────────────────────
def make_handle_ruggedbox_style():
    """
    Rounded U-shaped handle adapted from cq-gridfinity ruggedbox.
    Integral design (no screw mounting) - embeds into lid recess.
    """
    wt, h, rh = HANDLE_TH, HANDLE_SZ, HANDLE_RAD
    half_width = HANDLE_WIDTH / 2
    lt, ht = HANDLE_WIDTH - 2 * rh, h - rh - wt / 2

    # Ribbon path creates the rounded U-shape
    path = {
        "start": "(%f,%f) dir:-90 width:%f" % (half_width, h, wt),
        "path": "L:%f A:%f,90 L:%f A:%f,90 L:%f" % (ht, rh, lt, rh, ht),
    }

    ribbon = Ribbon("XZ", path)
    ribbon.direction = -90
    handle = ribbon.render().extrude(wt)

    # Fillet edges for comfort
    try:
        handle = handle.faces(">Z").edges("|X").fillet(wt / 2 - 0.001)
        handle = recentre(handle.edges().chamfer(1.0), "XY")
    except:
        pass  # Skip if fillet fails

    # Add mounting posts that embed into lid (friction fit, no screws)
    post_width = 8.0
    post_depth = 12.0
    for x_pos in [-half_width + 10, half_width - 10]:
        post = (
            cq.Workplane("XY")
            .box(post_width, wt + 2, post_depth)
            .translate((x_pos, 0, -post_depth/2))
        )
        handle = handle.union(post)

    return handle


# ── Ruggedbox-style Latch ─────────────────────────────────────────────────────
def make_latch_ruggedbox_style():
    """
    Snap-on latch adapted from cq-gridfinity ruggedbox.
    Spring clips on sides snap into slots on lid rim (NO SCREWS).
    """
    l2, w2, h2 = LATCH_L / 2, LATCH_W / 2, LATCH_H / 2

    # Main body
    latch = cq.Workplane("XY").rect(LATCH_L, LATCH_W).extrude(LATCH_H)
    latch = latch.edges("|Y").edges(">X").chamfer(1.0)

    # Hook end (catches on striker bar)
    hook_slot = cq.Sketch().slot(10, LATCH_H, 0)
    hook = cq.Workplane("XZ").placeSketch(hook_slot).extrude(LATCH_W)
    latch = latch.union(hook.translate((-l2 + 4.5, w2, h2)))

    # Finger grip cutout
    grip_cut = cq.Workplane("XY").rect(16, 15.6).extrude(10).edges("|Z").fillet(4.0)
    latch = latch.cut(grip_cut.translate((-l2 - 8, 0, 0)))

    # Engagement slot
    engage_cut = cq.Workplane("XY").rect(5, LATCH_W - 2.4).extrude(10)
    engage_cut = engage_cut.faces("<Z").edges("|X").fillet(1.5).edges("|Z").fillet(1.0)
    latch = latch.cut(engage_cut.translate((l2, 0, 2.0)))

    # Spring clips on sides (these snap into lid slots)
    clip = cq.Workplane("XZ").rect(2, 3.2).extrude(LATCH_CLIP_W)
    clip = clip.edges("<Y").chamfer(LATCH_CLIP_W - 0.001)

    for angle, y_pos in [(0, -w2), (180, w2)]:
        clip_rotated = clip.rotate((0,0,0), (0,0,1), angle)
        latch = latch.union(clip_rotated.translate((l2 - 10, y_pos, h2)))

    # Chamfer edges (skip if fails on complex geometry)
    try:
        latch = latch.edges().chamfer(0.25)
    except:
        pass

    # Rotate to match ruggedbox orientation
    latch = latch.rotate((0,0,0), (0,0,1), -90)
    latch = recentre(latch, "xy")

    return latch


def add_latch_slot(body, x_pos, y_face, z_pos):
    """
    Add slot on body wall for latch spring clips to snap into.
    Also adds striker bar for latch hook to engage.
    """
    # Striker bar (latch hook catches this)
    striker_width = 15.0
    striker_depth = 2.5
    striker_height = LATCH_H

    y_offset = y_face - WALL/2
    pad = bx(x_pos, y_offset, z_pos, striker_width + 4, WALL, striker_height + 6)
    body = body.union(pad)

    bar_y = y_face - WALL - striker_depth/2
    striker = bx(x_pos, bar_y, z_pos, striker_width, striker_depth, striker_height)
    body = body.union(striker)

    # Slots for spring clips to snap into (on sides of striker)
    clip_slot_width = LATCH_CLIP_W + 0.3  # clearance
    clip_slot_depth = LATCH_CLIP_FLEX + 1.0
    clip_slot_height = 4.0

    for y_clip_offset in [-LATCH_W/2, +LATCH_W/2]:
        slot = bx(x_pos, bar_y + y_clip_offset, z_pos,
                 striker_width, clip_slot_width, clip_slot_height)
        body = body.cut(slot)

    return body


# ── Body ──────────────────────────────────────────────────────────────────────
def make_body():
    # Outer shell
    body = (
        cq.Workplane("XY")
        .box(ext_x, ext_y, ext_z)
        .edges("|Z").fillet(R_CORNER)
        .edges("<Z").fillet(R_FLOOR)
    )

    # XR18 compartment
    xr18_cy = (y_xr18_front + y_back_in) / 2
    xr18_cz = (z_floor_in + z_top_in) / 2
    xr18_cav = bx(0, xr18_cy, xr18_cz, int_x, int_y_xr18, int_z)
    body = body.cut(xr18_cav)

    # Cable compartment
    cab_cy = (y_front_in + y_cab_back) / 2
    cab_cz = (z_floor_in + z_top_in) / 2
    cab_cav = bx(0, cab_cy, cab_cz, int_x, int_y_cab, int_z)
    body = body.cut(cab_cav)

    # Grommet hole
    grommet_z = z_floor_in + GROMMET_D / 2 + 5.0
    grommet = (
        cq.Workplane("XZ")
        .circle(GROMMET_D / 2)
        .extrude(WALL)
        .translate((0, -hy, grommet_z))
    )
    body = body.cut(grommet)

    # Latch striker slots (3 per side)
    striker_z = z_top_in - 20.0
    for y_face in [-hy, +hy]:
        for sx in [-hx * 0.6, 0, hx * 0.6]:
            body = add_latch_slot(body, sx, y_face, striker_z)

    # Cantilever snaps at seam
    snap_z = z_floor_in + 20.0
    for py in np.arange(-hy + 30, hy - 20, SNAP_SPACING):
        body = add_cantilever_snap_male(body, py, snap_z)
        body = add_cantilever_snap_female(body, py, snap_z)

    return body


# ── Lid ───────────────────────────────────────────────────────────────────────
def make_lid():
    # Outer shell
    lid = (
        cq.Workplane("XY")
        .box(ext_x, ext_y, lid_z)
        .edges("|Z").fillet(R_CORNER)
        .edges(">Z").fillet(R_FLOOR)
    )

    # Interior cavity
    inner_x = ext_x - 2 * WALL
    inner_y = ext_y - 2 * WALL
    inner_z = lid_z - LID_TOP
    lid_cav = bx(0, 0, -(LID_TOP / 2), inner_x, inner_y, inner_z)
    lid = lid.cut(lid_cav)

    # Rabbet step
    step = (
        cq.Workplane("XY")
        .box(inner_x - 2 * LID_STEP_D, inner_y - 2 * LID_STEP_D, LID_STEP_H)
        .translate((0, 0, -lid_z / 2 + LID_STEP_H / 2))
    )
    lid = lid.cut(step)

    # Handle recess (center over XR18 section)
    xr18_y_centre = (y_xr18_front + y_back_in) / 2
    lid_top_face_z = lid_z / 2
    handle_recess_depth = 14.0

    recess = bx(
        0, xr18_y_centre,
        lid_top_face_z - handle_recess_depth / 2,
        HANDLE_WIDTH + 20, 45, handle_recess_depth + 2
    )
    lid = lid.cut(recess)

    # Add handle (integral, no mounting hardware)
    handle = make_handle_ruggedbox_style()
    handle = handle.translate((0, xr18_y_centre, lid_top_face_z - 10))
    lid = lid.union(handle)

    return lid


# ── Main ──────────────────────────────────────────────────────────────────────
def make_3mf():
    """Package all STLs into single 3MF."""
    parts = [
        ("body_left",   OUT / "body_left.stl"),
        ("body_right",  OUT / "body_right.stl"),
        ("lid_left",    OUT / "lid_left.stl"),
        ("lid_right",   OUT / "lid_right.stl"),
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
    print(f"\nDimensions (REDUCED to fit 256mm bed):")
    print(f"  Body exterior : {ext_x:.1f} × {ext_y:.1f} × {ext_z:.1f} mm")
    print(f"  Lid  exterior : {ext_x:.1f} × {ext_y:.1f} × {lid_z:.1f} mm")
    print(f"  Half-width    : {hx:.1f} mm  ({'✓' if hx < 254 else '✗'})")
    print(f"  Full depth    : {ext_y:.1f} mm  ({'✓' if ext_y < 254 else '✗'})")
    print(f"  Body height   : {ext_z:.1f} mm  ({'✓' if ext_z < 254 else '✗'})")
    print()

    # Track all part sizes for final report
    part_sizes = {}

    print("Building body…")
    body = make_body()
    split_export(body, "body")

    print("Building lid…")
    lid = make_lid()
    split_export(lid, "lid")

    print("Building latches…")
    latch = make_latch_ruggedbox_style()
    dims = check_part_size(latch, "latch")
    part_sizes["latch"] = dims
    exporters.export(latch, str(OUT / "latch.stl"))
    print("  ✓ latch.stl  (print x6 total, snap onto lid)")

    print("\nPackaging 3MF…")
    make_3mf()

    # Final size report
    print("\n" + "="*70)
    print("FINAL SIZE VALIDATION (256mm³ bed limit)")
    print("="*70)

    import trimesh
    for stl_file in sorted(OUT.glob("*.stl")):
        mesh = trimesh.load(str(stl_file), force="mesh")
        bounds = mesh.bounds
        size = bounds[1] - bounds[0]
        max_dim = max(size)
        status = "✓" if max_dim <= 256 else "⚠️ EXCEEDS"
        print(f"{stl_file.name:20s} : {size[0]:6.1f} × {size[1]:6.1f} × {size[2]:6.1f} mm  [{status}]")

    print("="*70)
    print("✓ All parts validated and ready to print!")
    print("\nDone! Ruggedbox-style handle + snap-on latches (NO SCREWS)")
