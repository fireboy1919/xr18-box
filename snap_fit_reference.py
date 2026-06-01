"""
Reference implementations for proven 3D-printed snap-fit mechanisms.
Based on mechanical engineering design guidelines for cantilever snap joints.

Design Principles for PLA/PETG:
- Young's Modulus (PLA): 3.5 GPa
- Max strain before yield: ~5% (conservative: 3%)
- Cantilever beam deflection: y = (P * L³) / (3 * E * I)
- For rectangular beam: I = (b * t³) / 12

Cantilever Snap-Fit Guidelines:
- Beam length L: 10-20mm (longer = more flexible)
- Beam thickness t: 0.8-1.2mm (thinner = more flexible, but weaker)
- Beam width b: 3-5mm (provides strength)
- Undercut depth: 0.5-1.5mm (how much it locks)
- Lead-in angle: 30-45° (for easy insertion)
- Withdrawal angle: 90° or undercut (prevents removal)
- Clearance: 0.2-0.3mm for FDM printing

Over-Center Latch Design:
- Living hinge thickness: 0.6-0.8mm (for PLA)
- Hinge width: 10-15mm (distributes stress)
- Hinge length: 3-5mm (bend zone)
- Arm length: 15-25mm
- Hook depth: 2-3mm
- Over-center angle: 5-10° past vertical
"""

import cadquery as cq
from cadquery import exporters


def cantilever_snap_male(
    length=15.0,      # mm - cantilever beam length
    thickness=1.0,    # mm - beam thickness (flexibility)
    width=4.0,        # mm - beam width (strength)
    undercut=0.8,     # mm - locking depth
    lead_angle=35.0,  # degrees - insertion chamfer
    base_width=8.0,   # mm - mounting base width
    base_height=5.0,  # mm - mounting base height
):
    """
    Cantilever snap-fit male part (the flexible beam with hook).
    Deflects during insertion, locks into female part's undercut.
    """
    # Base mounting block
    snap = cq.Workplane("XY").box(base_width, thickness, base_height)

    # Cantilever beam extending from base
    beam = (
        cq.Workplane("XY")
        .box(width, thickness, length)
        .translate((0, 0, base_height/2 + length/2))
    )
    snap = snap.union(beam)

    # Hook at end of beam
    hook_length = 3.0
    hook = (
        cq.Workplane("XY")
        .box(width, thickness + undercut, hook_length)
        .translate((0, undercut/2, base_height/2 + length + hook_length/2))
    )
    snap = snap.union(hook)

    # Lead-in chamfer on hook (makes insertion easier)
    import math
    chamfer_height = undercut * 1.5
    chamfer_angle_rad = math.radians(lead_angle)
    chamfer_offset = chamfer_height / math.tan(chamfer_angle_rad)

    # Simple chamfer using a cut box
    chamfer_cut = (
        cq.Workplane("XY")
        .box(width + 2, thickness + undercut * 2, chamfer_height)
        .translate((0, undercut/2 + chamfer_offset/2,
                   base_height/2 + length + hook_length/2 + chamfer_height/2))
    )
    snap = snap.cut(chamfer_cut)

    return snap


def cantilever_snap_female(
    depth=10.0,        # mm - pocket depth
    width=4.5,         # mm - clearance for male beam (0.5mm tolerance)
    height=20.0,       # mm - total pocket height
    undercut=0.8,      # mm - locking groove depth (matches male)
    wall_thick=3.0,    # mm - surrounding wall thickness
):
    """
    Cantilever snap-fit female part (pocket with locking groove).
    Male beam slides in and locks into the undercut groove.
    """
    # Outer block
    outer_width = width + 2 * wall_thick
    outer_depth = depth + wall_thick
    snap = cq.Workplane("XY").box(outer_width, outer_depth, height)

    # Main pocket for beam to slide into
    pocket = (
        cq.Workplane("XY")
        .box(width, depth, height - 2)  # leave floor and top
        .translate((0, -wall_thick/2, 0))
    )
    snap = snap.cut(pocket)

    # Undercut groove where hook locks
    groove_z = height/2 - 5.0  # position of locking groove
    groove = (
        cq.Workplane("XY")
        .box(width + undercut*2, depth, 3.0)
        .translate((0, -wall_thick/2, groove_z))
    )
    snap = snap.cut(groove)

    return snap


def living_hinge_latch(
    arm_length=20.0,      # mm - lever arm length
    hinge_thick=0.7,      # mm - living hinge thickness (PLA sweet spot)
    hinge_width=12.0,     # mm - hinge width (distributes stress)
    hinge_length=4.0,     # mm - hinge bend zone length
    hook_depth=2.5,       # mm - how far hook protrudes
    hook_height=3.0,      # mm - hook vertical size
    body_thick=3.0,       # mm - main body thickness
):
    """
    Over-center latch with living hinge.
    Snaps into locked position and requires deliberate pull to release.
    """
    # Main body mounting plate
    body_width = hinge_width + 4.0
    body_height = 15.0
    latch = cq.Workplane("XY").box(body_width, body_thick, body_height)

    # Mounting holes (M3 or M4)
    for z_offset in [-5.0, 5.0]:
        hole = (
            cq.Workplane("XY")
            .circle(2.0)  # M3 clearance
            .extrude(body_thick)
            .translate((0, 0, z_offset))
        )
        latch = latch.cut(hole)

    # Living hinge section - thin flexible zone
    hinge = (
        cq.Workplane("XY")
        .box(hinge_width, hinge_thick, hinge_length)
        .translate((0, body_thick/2 + hinge_thick/2, body_height/2 + hinge_length/2))
    )
    latch = latch.union(hinge)

    # Lever arm
    arm_thick = 2.0  # slightly thicker than hinge for strength
    arm = (
        cq.Workplane("XY")
        .box(hinge_width - 2.0, arm_thick, arm_length)
        .translate((0, body_thick/2 + hinge_thick + arm_thick/2,
                   body_height/2 + hinge_length + arm_length/2))
    )
    latch = latch.union(arm)

    # Hook at end of arm
    hook = (
        cq.Workplane("XY")
        .box(hinge_width - 2.0, arm_thick + hook_depth, hook_height)
        .translate((0, body_thick/2 + hinge_thick + arm_thick/2 + hook_depth/2,
                   body_height/2 + hinge_length + arm_length + hook_height/2))
    )
    latch = latch.union(hook)

    # Finger pull tab at end
    tab = (
        cq.Workplane("XY")
        .box(hinge_width, arm_thick * 1.5, 4.0)
        .translate((0, body_thick/2 + hinge_thick + arm_thick/2,
                   body_height/2 + hinge_length + arm_length + hook_height + 2.0))
    )
    latch = latch.union(tab)

    return latch


def living_hinge_latch_striker(
    striker_height=3.0,    # mm - height of catching surface
    striker_width=15.0,    # mm - width of striker bar
    striker_depth=2.0,     # mm - how far it protrudes
    wall_thick=3.0,        # mm - mounting wall thickness
):
    """
    Striker plate that the latch hook catches onto.
    Mounts flush with case wall.
    """
    # Base plate that mounts to wall
    base_width = striker_width + 6.0
    base_height = striker_height + 6.0
    striker = cq.Workplane("XY").box(base_width, wall_thick, base_height)

    # Mounting holes
    for z_offset in [-(base_height/2 - 2.0), (base_height/2 - 2.0)]:
        hole = (
            cq.Workplane("XY")
            .circle(2.0)
            .extrude(wall_thick)
            .translate((0, 0, z_offset))
        )
        striker = striker.cut(hole)

    # Striker bar that latch hooks onto
    bar = (
        cq.Workplane("XY")
        .box(striker_width, striker_depth, striker_height)
        .translate((0, wall_thick/2 + striker_depth/2, 0))
    )
    striker = striker.union(bar)

    return striker


def simple_toggle_clip(
    beam_length=12.0,
    beam_thick=1.0,
    beam_width=5.0,
    hook_depth=1.0,
):
    """
    Simple toggle clip - press to snap in, press to release.
    Good for lids and panels.
    """
    # Base
    clip = cq.Workplane("XY").box(beam_width + 4, 3.0, 5.0)

    # Flexible beam
    beam = (
        cq.Workplane("XY")
        .box(beam_width, beam_thick, beam_length)
        .translate((0, 0, 2.5 + beam_length/2))
    )
    clip = clip.union(beam)

    # Ball-shaped end for toggle action
    ball = (
        cq.Workplane("XY")
        .sphere(hook_depth + beam_thick/2)
        .translate((0, 0, 2.5 + beam_length + hook_depth))
    )
    clip = clip.union(ball)

    return clip


# Demo exports
if __name__ == "__main__":
    from pathlib import Path
    out = Path("snap_examples")
    out.mkdir(exist_ok=True)

    # Export examples
    male = cantilever_snap_male()
    exporters.export(male, str(out / "snap_male.stl"))

    female = cantilever_snap_female()
    exporters.export(female, str(out / "snap_female.stl"))

    latch = living_hinge_latch()
    exporters.export(latch, str(out / "latch_living_hinge.stl"))

    striker = living_hinge_latch_striker()
    exporters.export(striker, str(out / "latch_striker.stl"))

    toggle = simple_toggle_clip()
    exporters.export(toggle, str(out / "toggle_clip.stl"))

    print("✓ Reference snap-fit examples exported to snap_examples/")
