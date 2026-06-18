"""
XR18 flight case — build123d + cad-khana.

Coordinate frame:
    origin = bottom-centre of body footprint
    +X     = right (long axis; body split seam at X = 0)
    +Y     = back  (cable section toward −Y, XR18 back wall toward +Y)
    +Z     = up
    z = 0  = outer floor datum

Printing orientation: each half is printed base-down.
  body/lid halves stay below a 250 mm XY envelope to leave slicer margin.

Seam joining:
  Wall-contained seam keys bridge the split only inside the front, divider, and
  back wall strips. A shallow floor tongue keeps the bottom aligned.
"""

from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Compound,
    Cone,
    Cylinder,
    Location,
    Part,
    Plane,
    Pos,
    Polygon,
    Rectangle,
    Rot,
    extrude,
    export_stl,
    fillet,
    loft,
)

from cad_khana.mechanism.assembly import Assembly
from cad_khana.mechanism.check import check
from cad_khana.printability.inspect import inspect
from cad_khana.printability.methods import FDM


# ---------------------------------------------------------------------------
# 1. Parameters
# ---------------------------------------------------------------------------

# Behringer XR18 bounding box (with rack ears)
XR18_W = 333.0
XR18_D = 140.0
XR18_H = 150.0

# Foam lining — 3/4″ on floor, left wall, right wall, back wall
FOAM_T = 19.05

# Structural walls
WALL_T      = 5.5   # front / back / dividing wall thickness
END_WALL_T  = 6.0   # left / right end wall thickness
FLOOR_T     = 8.0   # floor thickness

# Cable section depth (router + power strip, front of case). The router is only
# 23 mm thick, so this bay gives up 3 mm to make the exterior ribs more robust
# without increasing the overall build-plate footprint.
CABLE_D = 66.0

# Lid
LID_WALL_H    = 38.0
LID_TOP_T     = 10.0
LID_CLEARANCE = 0.5
LID_LIP_DEPTH = 8.0
LID_LIP_T = 4.0
LID_LIP_CLEARANCE = 0.4
LID_LIP_LEAD_H = 1.5
LID_LIP_LEAD_IN = 1.0
LID_LIP_ROOT_H = 4.0

# Power cable grommet through front wall
GROMMET_D = 55.0
GROMMET_Z = 40.0   # Z centre

# Low pass-through in the divider wall between XR18 and cable/router bays.
CABLE_PASS_W = 50.8
CABLE_PASS_H = 50.8
CABLE_PASS_Z0 = FLOOR_T

# Fold-flat handle on lid top. The handle well is recessed into the thicker
# top plate and the separate handle STL lies flush when folded down.
HANDLE_WELL_X = 160.0
HANDLE_WELL_Y = 60.0
HANDLE_WELL_D = 7.0
HANDLE_T = 7.0
HANDLE_BAR_W = 12.0
HANDLE_PIVOT_X = 58.0
HANDLE_PIVOT_Y = -22.0
HANDLE_HOLE_D = 3.4
HANDLE_PIVOT_SWING_CLR = 0.3
HANDLE_PIVOT_BOSS_R = HANDLE_T / 2 - HANDLE_PIVOT_SWING_CLR
HANDLE_LUG_W = 5.0
HANDLE_LUG_D = 12.0
HANDLE_LUG_CLR = 0.6

assert HANDLE_T <= HANDLE_WELL_D
assert (
    abs(HANDLE_PIVOT_Y) + HANDLE_PIVOT_BOSS_R
    <= HANDLE_WELL_Y / 2
), "Handle pivot boss does not fit inside the recessed well"
assert HANDLE_PIVOT_BOSS_R > HANDLE_HOLE_D / 2

# Edge softening
OUTER_FILLET_R = 3.0

# Ruggedized exterior ribs. The 4.5 mm projection replaces 3 mm removed from
# the secondary bay, keeping the total Y envelope unchanged. The sampled end
# profile grows by less than 1 mm outward per 1 mm of Z, so either the body's
# upright orientation or the lid's upside-down orientation prints without a
# horizontal leading shelf.
RIB_EXT = 4.5
RIB_W = 12.0
RIB_BELT_H = 16.0
RIB_END_ROUND_H = 6.0
RIB_END_Z_MARGIN_BODY = 28.0
RIB_END_Z_MARGIN_LID = 6.0
RIB_END_Y_OFFSET = 58.0
RIB_BELT_Z_BODY = 80.0
RIB_BELT_Z_LID = 18.0
RIB_FACE_X_OFFSET = 92.0

# Wall-contained seam keys. These live within the thicker wall strips rather
# than on the exterior envelope or inside usable equipment cavities.
SEAM_KEY_L = 18.0
SEAM_KEY_ANCHOR = 6.0
SEAM_KEY_W = 2.4
SEAM_KEY_H = 15.0
SEAM_KEY_CLR = 0.25
SEAM_DETENT_H = 0.65
SEAM_DETENT_L = 5.0
SEAM_DETENT_X_CLR = 1.25
SEAM_LEAD_IN_L = 4.0
SEAM_LEAD_IN_W = 1.4
SEAM_LEAD_IN_H = 8.0
# The upper row sits close to the open rim so the joined halves cannot twist
# apart at the top of the body sidewalls. Its 15 mm key leaves 5.55 mm of wall
# above it at the current 177.05 mm body height.
SEAM_KEY_ZS_BODY = (28.0, 78.0, 128.0, 164.0)
SEAM_KEY_ZS_LID = (16.5,)

FIT_CLR = 0.2

# Printed cam/toggle latch mounting stations. Dimensions measured from the
# Schemattic "Toggle Latch" 12 mm 3MF (MakerWorld model USff1d990b84b2f):
# parts 1 and 2 have two M3 holes 26.415 mm apart, with each row 5.93 mm from
# the closure seam. Four identical stations sit on the front/back faces.
LATCH_XS = (-95.0, 95.0)
LATCH_ASSEMBLED_D = 14.7
LATCH_CLOSED_H = 50.0
LATCH_BAY_W = 48.0
LATCH_BAY_D = 15.0
LATCH_BAY_SIDE_T = 3.0
LATCH_BAY_BACK_T = 6.0
LATCH_BAY_BODY_H = 38.0
LATCH_BAY_LID_H = LATCH_BAY_BODY_H
LATCH_BAY_TOTAL_H = LATCH_BAY_BODY_H + LATCH_BAY_LID_H
LATCH_HOLE_D = 4.0
LATCH_INSERT_DEPTH = 5.0
LATCH_SCREW_SP = 26.415
LATCH_ROW_FROM_SEAM = 5.93
LATCH_TEST_PLATE_H = 36.0
LATCH_TEST_SEAM_W = 0.6
LATCH_TEST_SEAM_D = 0.5

assert LATCH_BAY_D >= LATCH_ASSEMBLED_D + 0.25
assert LATCH_BAY_TOTAL_H >= LATCH_CLOSED_H + 2.0
assert LATCH_BAY_LID_H <= LID_WALL_H

# Lower seam fit: segmented floor tabs keep the bottom aligned without forcing
# one long mortise to print and slide perfectly across the whole case depth.
FLOOR_TONGUE_D = 6.0
FLOOR_TONGUE_T = 3.0
FLOOR_TONGUE_SEGMENT_COUNT = 5
FLOOR_TONGUE_SEGMENT_W = 28.0
FLOOR_TONGUE_LEAD_IN_D = 2.0
FLOOR_TONGUE_LEAD_IN_Y_REDUCTION = 2.0
FLOOR_TONGUE_LEAD_IN_Z_REDUCTION = 1.0
FLOOR_GROOVE_X_CLR = 0.5
FLOOR_GROOVE_Y_CLR = 0.6
FLOOR_GROOVE_Z_CLR = 0.8
FLOOR_GROOVE_MOUTH_D = 1.5
FLOOR_GROOVE_MOUTH_Z_EXTRA = 0.8

# TPU corner bumpers. Each bumper wraps three faces and is retained by one M3
# screw through an inset PETG retainer plate into a heat-set insert.
BUMPER_LEG_X = 28.0
BUMPER_LEG_Y = 28.0
BUMPER_LEG_Z = 22.0
BUMPER_T = 8.0
BUMPER_CLR = 0.35
BUMPER_SCREW_D = 3.4
BUMPER_SCREW_HEAD_D = 6.5
BUMPER_SCREW_HEAD_H = 4.2
BUMPER_INSERT_D = 4.0
BUMPER_INSERT_DEP = 7.5
BUMPER_HOLE_INSET = 14.0
BUMPER_FILLET_R = 4.0
BUMPER_RETAINER_W = 14.0
BUMPER_RETAINER_T = 5.0
BUMPER_RETAINER_RECESS_D = 6.8
BUMPER_RETAINER_SURFACE_INSET = 0.9
BUMPER_RETAINER_CLR = 0.25
BUMPER_BUTTON_D = 7.0
BUMPER_BUTTON_H = 3.0
BUMPER_BUTTON_STEM_D = 5.0
BUMPER_BUTTON_STEM_H = 1.0
BUMPER_BUTTON_RAMP_H = 1.6
BUMPER_BUTTON_INSET = 14.0
BUMPER_BUTTON_SOCKET_CLR = 0.60
BUMPER_BUTTON_SOCKET_LIP = 0.8

# Small PETG snap-fit coupon using the same seam key and detent geometry as the
# case. Print these before the full case to validate clearance and snap force.
SNAP_TEST_BLOCK_X = 2 * (SEAM_KEY_L + SEAM_KEY_CLR + 1.0)
SNAP_TEST_BLOCK_Y = WALL_T
SNAP_TEST_BLOCK_Z = 26.0

# Removable Multiboard divider wall panels. These print flat as left/right
# halves and slide into simple slots on the cable/router side of the divider.
MULTIBOARD_GRID = 25.0
MULTIBOARD_COLS = 14
MULTIBOARD_ROWS = 6
MULTIBOARD_PANEL_W = MULTIBOARD_COLS * MULTIBOARD_GRID
MULTIBOARD_PANEL_H = MULTIBOARD_ROWS * MULTIBOARD_GRID
MULTIBOARD_PANEL_T = 6.4
MULTIBOARD_PANEL_CLR = 0.35
MULTIBOARD_TRACK_BOSS_W = 14.0
MULTIBOARD_TRACK_BOSS_H = 2.0
MULTIBOARD_PANEL_Z0 = FLOOR_T + MULTIBOARD_TRACK_BOSS_H - 0.45
MULTIBOARD_RUNNER_END_MARGIN = 2.0
# The official edge cells join the 2 mm border in two narrow bands per 25 mm
# grid row. One production clip sits in the clear center of every row so the
# wall is supported evenly from bottom to top without landing on those joins.
MULTIBOARD_SIDE_CLIP_H = 8.0
MULTIBOARD_SIDE_CLIP_ZS = tuple(
    row * MULTIBOARD_GRID + MULTIBOARD_GRID / 2
    for row in range(MULTIBOARD_ROWS)
)
# The final field-to-border join leaves only 2.8 mm of clear side border above
# it. A short supplemental hook uses that space to support the very top without
# sitting on the join or preventing the main row-centered hook from engaging.
MULTIBOARD_TOP_CLIP_H = 2.0
MULTIBOARD_TOP_CLIP_Z = MULTIBOARD_PANEL_H - 1.4
MULTIBOARD_TOP_CLIP_EDGE_CLR = 0.4
MULTIBOARD_EDGE_JOIN_BANDS = tuple(
    band
    for row in range(MULTIBOARD_ROWS)
    for band in (
        (row * MULTIBOARD_GRID + 2.8, row * MULTIBOARD_GRID + 7.6),
        (row * MULTIBOARD_GRID + 17.4, row * MULTIBOARD_GRID + 22.2),
    )
)
MULTIBOARD_EDGE_JOIN_CLR = 0.8
MULTIBOARD_Y_SLOT_D = 6.4
MULTIBOARD_Y_SLOT_NECK_W = 3.6
MULTIBOARD_Y_SLOT_CLR = 0.35
MULTIBOARD_TEST_EDGE_T = 6.4
MULTIBOARD_TEST_EDGE_BORDER = 2.0
MULTIBOARD_TEST_DETENT_ARM_W = 3.5
MULTIBOARD_TEST_DETENT_H = 14.0
MULTIBOARD_TEST_DETENT_LEAD_IN_D = 3.0
MULTIBOARD_TEST_DETENT_OVERLAP = 0.5
MULTIBOARD_TEST_DETENT_ANCHOR = 0.6
# Production wall holders need to be easier than the small test coupon because
# a full divider engages many clips at once. Keep the test coupon unchanged,
# but make box-side holders more compliant and less aggressive. The insertion
# ramp keeps the same slope as the proven test snap.
MULTIBOARD_PROD_PANEL_CLR = 0.55
MULTIBOARD_PROD_DETENT_ARM_W = 2.4
MULTIBOARD_PROD_DETENT_OVERLAP = 0.2
MULTIBOARD_TEST_RAMP_SLOPE = MULTIBOARD_TEST_DETENT_LEAD_IN_D / (
    MULTIBOARD_PANEL_CLR + MULTIBOARD_TEST_DETENT_OVERLAP
)
MULTIBOARD_PROD_DETENT_LEAD_IN_D = MULTIBOARD_TEST_RAMP_SLOPE * (
    MULTIBOARD_PROD_PANEL_CLR + MULTIBOARD_PROD_DETENT_OVERLAP
)
MULTIBOARD_TEST_COUPON_W = 20.0
MULTIBOARD_TEST_COUPON_D = 68.0
MULTIBOARD_TEST_COUPON_H = 60.0
MULTIBOARD_TEST_TRACK_BOSS_W = 14.0
MULTIBOARD_TEST_TRACK_BOSS_H = 2.0

for _clip_z in MULTIBOARD_SIDE_CLIP_ZS:
    _clip_lo = _clip_z - MULTIBOARD_SIDE_CLIP_H / 2
    _clip_hi = _clip_z + MULTIBOARD_SIDE_CLIP_H / 2
    assert all(
        _clip_hi + MULTIBOARD_EDGE_JOIN_CLR <= join_lo
        or _clip_lo - MULTIBOARD_EDGE_JOIN_CLR >= join_hi
        for join_lo, join_hi in MULTIBOARD_EDGE_JOIN_BANDS
    ), f"Multiboard side clip at Z={_clip_z} overlaps an edge-to-border join"

_top_clip_lo = MULTIBOARD_TOP_CLIP_Z - MULTIBOARD_TOP_CLIP_H / 2
_top_clip_hi = MULTIBOARD_TOP_CLIP_Z + MULTIBOARD_TOP_CLIP_H / 2
assert (
    _top_clip_lo
    >= MULTIBOARD_EDGE_JOIN_BANDS[-1][1] + MULTIBOARD_TOP_CLIP_EDGE_CLR
)
assert (
    _top_clip_hi
    <= MULTIBOARD_PANEL_H - MULTIBOARD_TOP_CLIP_EDGE_CLR
)


# ---------------------------------------------------------------------------
# 2. Derived dimensions
# ---------------------------------------------------------------------------

# XR18 compartment interior
XR18_CAV_X = XR18_W + 2 * FOAM_T    # 371.1 mm
XR18_CAV_Y = XR18_D + FOAM_T        # 159.05 mm
XR18_CAV_Z = XR18_H + FOAM_T        # 169.05 mm

CABLE_CAV_X = XR18_CAV_X

# Body exterior
BODY_X = XR18_CAV_X + 2 * END_WALL_T    # 383.1 mm
BODY_Y = WALL_T + CABLE_D + WALL_T + XR18_CAV_Y + WALL_T   # 240.05 mm
BODY_Z = XR18_CAV_Z + FLOOR_T       # 177.05 mm

LID_H = LID_TOP_T + LID_WALL_H      # 48 mm
CABLE_PASS_X = BODY_X / 2 - END_WALL_T - CABLE_PASS_W / 2

# Key Y positions
_HY           = BODY_Y / 2          # 120.025 mm
FRONT_INNER_Y = -_HY + WALL_T       # -116.025 mm
CABLE_WALL_Y  = FRONT_INNER_Y + CABLE_D     # -47.025 mm
DIV_WALL_Y    = CABLE_WALL_Y + WALL_T       # -43.025 mm
BACK_INNER_Y  = _HY - WALL_T        # +116.025 mm
FRONT_WALL_CY = -_HY + WALL_T / 2
DIV_WALL_CY = CABLE_WALL_Y + WALL_T / 2
BACK_WALL_CY = _HY - WALL_T / 2

XR18_CAV_CY  = DIV_WALL_Y + XR18_CAV_Y / 2
CABLE_CAV_CY = (FRONT_INNER_Y + CABLE_WALL_Y) / 2

XR18_PROXY_CY = DIV_WALL_Y + XR18_D / 2
XR18_PROXY_CZ = FLOOR_T + FOAM_T + XR18_H / 2   # 102.05 mm

_FLOOR_TONGUE_W = BODY_Y - 2 * WALL_T
_FLOOR_TONGUE_SEGMENT_SPACING = (
    0.0
    if FLOOR_TONGUE_SEGMENT_COUNT == 1
    else (_FLOOR_TONGUE_W - FLOOR_TONGUE_SEGMENT_W)
    / (FLOOR_TONGUE_SEGMENT_COUNT - 1)
)
_FLOOR_TONGUE_SEGMENT_YS = tuple(
    -_FLOOR_TONGUE_W / 2
    + FLOOR_TONGUE_SEGMENT_W / 2
    + i * _FLOOR_TONGUE_SEGMENT_SPACING
    for i in range(FLOOR_TONGUE_SEGMENT_COUNT)
)
_SEAM_KEY_SPECS = (
    (FRONT_WALL_CY, +1),
    (BACK_WALL_CY, -1),
)
_LID_SEAM_KEY_SPECS = (
    (FRONT_WALL_CY, +1),
    (BACK_WALL_CY, -1),
)

LATCH_BODY_Z = BODY_Z - LATCH_ROW_FROM_SEAM
LATCH_LID_Z = LATCH_ROW_FROM_SEAM
_LATCH_FACE_EXTRA = RIB_EXT
_X_FACE_EXTRA = max(RIB_EXT, BUMPER_BUTTON_H)

assert BODY_Z - LATCH_BAY_BODY_H - (
    LATCH_BAY_D + LATCH_BAY_BACK_T
) >= 0.0
assert LATCH_BAY_LID_H == LATCH_BAY_BODY_H
assert LATCH_BAY_D <= 16.0, "Latch recess roof bridge is too deep"
assert LID_LIP_LEAD_H < LID_LIP_DEPTH
assert (
    LID_LIP_T + LID_LIP_CLEARANCE - LID_CLEARANCE
    <= LID_LIP_ROOT_H
), "Lid lip root taper exceeds a support-free 45-degree slope"

# ---------------------------------------------------------------------------
# 3. Part functions
# ---------------------------------------------------------------------------

def _filleted(part: Part, radius: float) -> Part:
    """Round all currently exposed edges of a simple solid."""
    return fillet(part.edges(), radius=radius)


_RIB_PROFILE_SAMPLES = (
    (0.0, 0.0),
    (0.125, 0.103),
    (0.250, 0.212),
    (0.375, 0.328),
    (0.500, 0.450),
    (0.625, 0.578),
    (0.750, 0.713),
    (0.875, 0.853),
    (1.0, 1.0),
)


def _rounded_rib_profile(
    wall_face: float,
    outward_dir: int,
    z0: float,
    z1: float,
) -> list[tuple[float, float]]:
    """Symmetric support-free rib profile in an outward/Z plane."""
    transition_h = min(RIB_END_ROUND_H, (z1 - z0) / 2)
    outer_face = wall_face + outward_dir * RIB_EXT
    points = [(wall_face, z0)]

    for z_fraction, depth_fraction in _RIB_PROFILE_SAMPLES[1:]:
        points.append(
            (
                wall_face + outward_dir * RIB_EXT * depth_fraction,
                z0 + transition_h * z_fraction,
            )
        )

    if z1 - z0 > 2 * transition_h:
        points.append((outer_face, z1 - transition_h))

    for z_fraction, depth_fraction in reversed(_RIB_PROFILE_SAMPLES[:-1]):
        points.append(
            (
                wall_face + outward_dir * RIB_EXT * depth_fraction,
                z1 - transition_h * z_fraction,
            )
        )

    return points


def _x_face_rib(
    x_face: float,
    x_dir: int,
    y_c: float,
    y_len: float,
    z_c: float,
    z_len: float,
) -> Part:
    """Rib on an X-facing wall, extruded along Y."""
    with BuildPart() as rib:
        y_max = y_c + y_len / 2
        with BuildSketch(Plane.XZ.offset(-y_max)):
            Polygon(
                *_rounded_rib_profile(
                    x_face,
                    x_dir,
                    z_c - z_len / 2,
                    z_c + z_len / 2,
                ),
                align=None,
            )
        extrude(amount=y_len)
    return rib.part


def _y_face_rib(
    y_face: float,
    y_dir: int,
    x_c: float,
    x_len: float,
    z_c: float,
    z_len: float,
) -> Part:
    """Rib on a Y-facing wall, extruded along X."""
    with BuildPart() as rib:
        with BuildSketch(Plane.YZ.offset(x_c - x_len / 2)):
            Polygon(
                *_rounded_rib_profile(
                    y_face,
                    y_dir,
                    z_c - z_len / 2,
                    z_c + z_len / 2,
                ),
                align=None,
            )
        extrude(amount=x_len)
    return rib.part


def _rugged_end_wall_ribs(
    height: float,
    belt_z: float,
    z_margin: float,
) -> Part:
    """Symmetrically rounded ribs on the X end walls."""
    ribs = Part()
    rib_h = height - 2 * z_margin

    for x_dir in (-1, +1):
        x_face = x_dir * BODY_X / 2
        for y_c in (-RIB_END_Y_OFFSET, RIB_END_Y_OFFSET):
            ribs = ribs + _x_face_rib(
                x_face,
                x_dir,
                y_c,
                RIB_W,
                height / 2,
                rib_h,
            )

        ribs = ribs + _x_face_rib(
            x_face,
            x_dir,
            0,
            BODY_Y - 2 * (BUMPER_LEG_Y + 10.0),
            belt_z,
            RIB_BELT_H,
        )

    return ribs


def _rugged_front_back_ribs(
    height: float,
    belt_z: float,
    z_margin: float,
    include_vertical: bool = True,
) -> Part:
    """Symmetrically rounded ribs on the front and back walls."""
    ribs = Part()
    rib_h = height - 2 * z_margin

    for y_dir in (-1, +1):
        y_face = y_dir * BODY_Y / 2
        if include_vertical:
            for x_c in (-RIB_FACE_X_OFFSET, RIB_FACE_X_OFFSET):
                ribs = ribs + _y_face_rib(
                    y_face,
                    y_dir,
                    x_c,
                    RIB_W,
                    height / 2,
                    rib_h,
                )

        ribs = ribs + _y_face_rib(
            y_face,
            y_dir,
            0,
            BODY_X - 2 * (BUMPER_LEG_X + 10.0),
            belt_z,
            RIB_BELT_H,
        )

    return ribs


def _wall_seam_key(y_c: float, detent_dir: int, z_c: float) -> Part:
    """Male seam key embedded in a solid wall strip on body_right/lid_right."""
    body_l = SEAM_KEY_L + SEAM_KEY_ANCHOR - SEAM_LEAD_IN_L
    body_x = (-SEAM_KEY_L + SEAM_LEAD_IN_L + SEAM_KEY_ANCHOR) / 2
    lead = Pos(0, y_c, z_c) * loft(
        [
            Plane.YZ.offset(-SEAM_KEY_L) * Rectangle(SEAM_LEAD_IN_W, SEAM_LEAD_IN_H),
            Plane.YZ.offset(-SEAM_KEY_L + SEAM_LEAD_IN_L)
            * Rectangle(SEAM_KEY_W, SEAM_KEY_H),
        ],
        ruled=True,
    )
    key = Pos(body_x, y_c, z_c) * Box(
        body_l,
        SEAM_KEY_W,
        SEAM_KEY_H,
    )
    detent = Pos(
        -SEAM_KEY_L + SEAM_LEAD_IN_L + SEAM_DETENT_L / 2,
        y_c + detent_dir * (SEAM_KEY_W / 2 + SEAM_DETENT_H / 2),
        z_c,
    ) * Box(
        SEAM_DETENT_L,
        SEAM_DETENT_H,
        SEAM_KEY_H * 0.65,
    )
    return lead + key + detent


def _wall_seam_key_pocket(y_c: float, detent_dir: int, z_c: float) -> Part:
    """Pocket cut into body_left/lid_left wall strip for the seam key."""
    shaft_l = SEAM_KEY_L + 2 * SEAM_KEY_CLR
    shaft = Pos(-shaft_l / 2, y_c, z_c) * Box(
        shaft_l,
        SEAM_KEY_W + 2 * SEAM_KEY_CLR,
        SEAM_KEY_H + 2 * SEAM_KEY_CLR,
    )
    detent_recess = Pos(
        -SEAM_KEY_L + SEAM_LEAD_IN_L + SEAM_DETENT_L / 2,
        y_c + detent_dir * (SEAM_KEY_W / 2 + SEAM_DETENT_H / 2),
        z_c,
    ) * Box(
        SEAM_DETENT_L + 2 * SEAM_DETENT_X_CLR,
        SEAM_DETENT_H + 2 * SEAM_KEY_CLR,
        SEAM_KEY_H * 0.65 + 2 * SEAM_KEY_CLR,
    )
    return shaft + detent_recess


def _floor_tongue() -> Part:
    """Segmented floor tenons on body_right, protruding into body_left."""
    tabs = Part()
    body_d = FLOOR_TONGUE_D - FLOOR_TONGUE_LEAD_IN_D
    tip_w = FLOOR_TONGUE_SEGMENT_W - FLOOR_TONGUE_LEAD_IN_Y_REDUCTION
    tip_t = FLOOR_TONGUE_T - FLOOR_TONGUE_LEAD_IN_Z_REDUCTION
    for y_c in _FLOOR_TONGUE_SEGMENT_YS:
        tabs += Pos(-body_d / 2, y_c, FLOOR_T / 2) * Box(
            body_d,
            FLOOR_TONGUE_SEGMENT_W,
            FLOOR_TONGUE_T,
        )
        tabs += Pos(0, y_c, FLOOR_T / 2) * loft(
            [
                Plane.YZ.offset(-FLOOR_TONGUE_D)
                * Rectangle(tip_w, tip_t),
                Plane.YZ.offset(-body_d)
                * Rectangle(FLOOR_TONGUE_SEGMENT_W, FLOOR_TONGUE_T),
            ],
            ruled=True,
        )
    return tabs


def _floor_groove() -> Part:
    """Matching segmented floor mortises in body_left with print clearance."""
    grooves = Part()
    groove_d = FLOOR_TONGUE_D + FLOOR_GROOVE_X_CLR
    groove_w = FLOOR_TONGUE_SEGMENT_W + FLOOR_GROOVE_Y_CLR
    groove_t = FLOOR_TONGUE_T + FLOOR_GROOVE_Z_CLR
    mouth_t = groove_t + FLOOR_GROOVE_MOUTH_Z_EXTRA
    for y_c in _FLOOR_TONGUE_SEGMENT_YS:
        grooves += Pos(-groove_d / 2, y_c, FLOOR_T / 2) * Box(
            groove_d,
            groove_w,
            groove_t,
        )
        grooves += Pos(-FLOOR_GROOVE_MOUTH_D / 2, y_c, FLOOR_T / 2) * Box(
            FLOOR_GROOVE_MOUTH_D,
            groove_w + FLOOR_GROOVE_Y_CLR,
            mouth_t,
        )
    return grooves


def _latch_recess_ywall(
    clear_z0: float,
    clear_z1: float,
    ramp_dir: "int | None",
) -> tuple[Part, Part]:
    """Inset latch wells on the front and back walls.

    The mounting face is LATCH_BAY_D behind the nominal exterior. The body
    uses a support-free ramp below its well. The lid well runs to the interior
    floor so the 15 mm-deep roof prints as a short bridge, leaving the full
    linkage envelope clear.
    """
    total_d = LATCH_BAY_D + LATCH_BAY_BACK_T
    outer_w = LATCH_BAY_W + 2 * LATCH_BAY_SIDE_T
    clear_h = clear_z1 - clear_z0
    structure_z1 = clear_z1 + (0.4 if ramp_dir is None else 0.0)
    structure_h = structure_z1 - clear_z0
    additions = Part()
    cuts = Part()

    for y_dir in (-1, +1):
        y_outer = y_dir * BODY_Y / 2
        y_mount = y_dir * (BODY_Y / 2 - LATCH_BAY_D)
        y_inner = y_dir * (BODY_Y / 2 - total_d)

        for x_c in LATCH_XS:
            back = Pos(
                x_c,
                (y_mount + y_inner) / 2,
                (clear_z0 + structure_z1) / 2,
            ) * Box(
                outer_w,
                LATCH_BAY_BACK_T,
                structure_h,
            )

            sides = Part()
            for x_dir in (-1, 1):
                sides = sides + Pos(
                    x_c + x_dir * (LATCH_BAY_W + LATCH_BAY_SIDE_T) / 2,
                    (y_outer + y_inner) / 2,
                    (clear_z0 + structure_z1) / 2,
                ) * Box(
                    LATCH_BAY_SIDE_T,
                    total_d,
                    structure_h,
                )

            ramp_part = Part()
            if ramp_dir is not None:
                ramp_edge_z = clear_z0 if ramp_dir < 0 else clear_z1
                ramp_root_z = ramp_edge_z + ramp_dir * total_d
                with BuildPart() as ramp:
                    with BuildSketch(Plane.YZ.offset(x_c - outer_w / 2)):
                        Polygon(
                            (y_outer, ramp_root_z),
                            (y_outer, ramp_edge_z),
                            (y_inner, ramp_edge_z),
                            align=None,
                        )
                    extrude(amount=outer_w)
                ramp_part = ramp.part

            outside_extra = RIB_EXT + 1.0
            cut_outer_y = y_outer + y_dir * outside_extra
            cut_inner_y = y_mount - y_dir * 0.2
            cuts = cuts + Pos(
                x_c,
                (cut_outer_y + cut_inner_y) / 2,
                (clear_z0 + clear_z1) / 2,
            ) * Box(
                LATCH_BAY_W,
                abs(cut_outer_y - cut_inner_y),
                clear_h + 0.4,
            )
            additions = additions + back + sides + ramp_part

    return additions, cuts


def _latch_clearance_envelope_ywall(
    clear_z0: float,
    clear_z1: float,
) -> Part:
    """Conservative swept volume for either half of the toggle latch."""
    margin = 0.2
    envelope = Part()
    for y_dir in (-1, +1):
        y_outer = y_dir * BODY_Y / 2
        y_mount = y_dir * (BODY_Y / 2 - LATCH_BAY_D)
        y_c = (y_outer + y_mount) / 2
        for x_c in LATCH_XS:
            envelope = envelope + Pos(
                x_c,
                y_c,
                (clear_z0 + clear_z1) / 2,
            ) * Box(
                LATCH_BAY_W - 2 * margin,
                LATCH_BAY_D - 2 * margin,
                clear_z1 - clear_z0 - 2 * margin,
            )
    return envelope


def _latch_insert_holes_ywall(z_c: float) -> Part:
    """Blind M3 heat-set insert pockets in each recessed mounting face."""
    holes = Part()
    for y_dir in (-1, +1):
        y_mount = y_dir * (BODY_Y / 2 - LATCH_BAY_D)
        rotation = Rot(90 * y_dir, 0, 0)
        for x_c in LATCH_XS:
            holes = holes + (
                Pos(
                    x_c - LATCH_SCREW_SP / 2,
                    y_mount - y_dir * LATCH_INSERT_DEPTH / 2,
                    z_c,
                )
                * rotation
                * Cylinder(LATCH_HOLE_D / 2, LATCH_INSERT_DEPTH)
                + Pos(
                    x_c + LATCH_SCREW_SP / 2,
                    y_mount - y_dir * LATCH_INSERT_DEPTH / 2,
                    z_c,
                )
                * rotation
                * Cylinder(LATCH_HOLE_D / 2, LATCH_INSERT_DEPTH)
            )
    return holes


def latch_mount_test_plate() -> Part:
    """Rigid mounting coupon for assembling and operating one toggle latch."""
    plate_t = LATCH_BAY_BACK_T
    plate = Pos(0, 0, plate_t / 2) * Box(
        LATCH_BAY_W,
        LATCH_TEST_PLATE_H,
        plate_t,
    )

    insert_pockets = Part()
    for x_dir in (-1, 1):
        for seam_dir in (-1, 1):
            insert_pockets = insert_pockets + (
                Pos(
                    x_dir * LATCH_SCREW_SP / 2,
                    seam_dir * LATCH_ROW_FROM_SEAM,
                    plate_t - LATCH_INSERT_DEPTH / 2,
                )
                * Rot(180, 0, 0)
                * Cylinder(
                    LATCH_HOLE_D / 2,
                    LATCH_INSERT_DEPTH,
                )
            )

    seam_mark = Pos(
        0,
        0,
        plate_t - LATCH_TEST_SEAM_D / 2,
    ) * Box(
        LATCH_BAY_W + 2.0,
        LATCH_TEST_SEAM_W,
        LATCH_TEST_SEAM_D + 0.1,
    )
    return plate - insert_pockets - seam_mark


def _multiboard_edge_detent(
    x_dir: int,
    z_c: float,
    wall_face_y: float = 0.0,
    height: float = MULTIBOARD_TEST_DETENT_H,
    engagement_height: "float | None" = None,
    panel_clearance: float = MULTIBOARD_PANEL_CLR,
    arm_w: float = MULTIBOARD_TEST_DETENT_ARM_W,
    lead_in_d: float = MULTIBOARD_TEST_DETENT_LEAD_IN_D,
    overlap: float = MULTIBOARD_TEST_DETENT_OVERLAP,
) -> Part:
    """Surface-mounted side arm with an inward barb and open border pocket."""
    shoulder_y = (
        wall_face_y
        - MULTIBOARD_TEST_EDGE_BORDER
        - panel_clearance
    )
    tip_y = shoulder_y - lead_in_d
    panel_half = MULTIBOARD_TEST_EDGE_T / 2
    arm_inner_x = panel_half + panel_clearance
    arm_outer_x = arm_inner_x + arm_w
    hook_inner_x = panel_half - overlap
    root_y = wall_face_y + MULTIBOARD_TEST_DETENT_ANCHOR
    support_rise = root_y - tip_y
    total_height = (
        support_rise + engagement_height
        if engagement_height is not None
        else height
    )

    def sx(x: float) -> float:
        return x_dir * x

    # The arm stays outside the panel thickness. Only the triangular barb
    # reaches inward, leaving a clear 2.35 mm pocket between its shoulder and
    # the wall for the 2 mm Multiboard end border.
    profile_xy = [
        (sx(arm_inner_x), root_y),
        (sx(arm_outer_x), root_y),
        (sx(arm_outer_x), tip_y),
        (sx(arm_inner_x), tip_y),
        (sx(hook_inner_x), shoulder_y),
        (sx(arm_inner_x), shoulder_y),
    ]

    with BuildPart() as part:
        with BuildSketch(Plane.XY):
            Polygon(*profile_xy, align=None)
        extrude(amount=height)

    # Intersect the plan-view barb with a YZ support envelope. Its lower face
    # rises one millimetre per millimetre of projection, producing a printable
    # 45-degree underside instead of a horizontal overhang.
    x_span = 2 * (arm_outer_x + 1.0)
    placement_z = z_c
    if engagement_height is not None:
        # z_c denotes the center of the fully formed hook. The tapered support
        # grows below that clear engagement band and roots directly in the wall.
        height = total_height
        placement_z = z_c - support_rise / 2
    with BuildPart() as support:
        with BuildSketch(Plane.YZ.offset(-x_span / 2)):
            Polygon(
                (root_y, 0.0),
                (root_y, height),
                (tip_y, height),
                (tip_y, support_rise),
                align=None,
            )
        extrude(amount=x_span)

    return Pos(0, 0, placement_z - height / 2) * (part.part & support.part)


def _divider_multiboard_mount() -> tuple[Part, Part]:
    """Centerline track and end-wall hooks replacing the solid divider wall."""
    end_wall_inner_x = XR18_CAV_X / 2
    pass_left = CABLE_PASS_X - CABLE_PASS_W / 2
    track_top_z = FLOOR_T + MULTIBOARD_TRACK_BOSS_H
    bulb_r = MULTIBOARD_Y_SLOT_D / 2
    bulb_z = track_top_z - bulb_r - 0.45

    additions = Part()
    cuts = Part()

    # Each case half carries its own channel. The unprinted left channel reaches
    # its end wall. The right channel remains bounded by the cable passthrough,
    # matching the already printed right half.
    track_segments = (
        (
            -end_wall_inner_x,
            0.0,
            -end_wall_inner_x + MULTIBOARD_RUNNER_END_MARGIN,
            0.0,
        ),
        (0.0, pass_left, 0.0, pass_left - MULTIBOARD_RUNNER_END_MARGIN),
    )
    for boss_x0, boss_x1, slot_x0, slot_x1 in track_segments:
        additions = additions + Pos(
            (boss_x0 + boss_x1) / 2,
            DIV_WALL_CY,
            FLOOR_T + MULTIBOARD_TRACK_BOSS_H / 2,
        ) * Box(
            boss_x1 - boss_x0,
            MULTIBOARD_TRACK_BOSS_W,
            MULTIBOARD_TRACK_BOSS_H,
        )

        slot_len = slot_x1 - slot_x0
        cuts = cuts + (
            Pos((slot_x0 + slot_x1) / 2, DIV_WALL_CY, bulb_z)
            * Rot(0, 90, 0)
            * Cylinder(bulb_r, slot_len)
            + Pos(
                (slot_x0 + slot_x1) / 2,
                DIV_WALL_CY,
                (bulb_z + track_top_z) / 2,
            )
            * Box(
                slot_len,
                MULTIBOARD_Y_SLOT_NECK_W,
                track_top_z - bulb_z + 0.2,
            )
        )

    # The split seam is the runner entry for both halves.
    cuts = cuts + Pos(0, DIV_WALL_CY, track_top_z - 1.0) * Box(
        8.0,
        MULTIBOARD_Y_SLOT_D + 2.5,
        2.0,
    )

    # Localized hooks grow directly from each end wall around the divider's
    # outer border. Production uses the same local detent profile as the proven
    # test coupon. Their full hook bands occupy the clear center of each
    # Multiboard row; the printable 45-degree roots extend downward to the wall.
    clip_support_rise = (
        MULTIBOARD_TEST_EDGE_BORDER
        + MULTIBOARD_PROD_PANEL_CLR
        + MULTIBOARD_PROD_DETENT_LEAD_IN_D
        + MULTIBOARD_TEST_DETENT_ANCHOR
    )
    for end_dir in (-1, 1):
        wall_x = end_dir * end_wall_inner_x
        rotation = -90 if end_dir > 0 else 90
        clip_stations = (
            *((z, MULTIBOARD_SIDE_CLIP_H) for z in MULTIBOARD_SIDE_CLIP_ZS),
            (MULTIBOARD_TOP_CLIP_Z, MULTIBOARD_TOP_CLIP_H),
        )
        for z_local, clip_height in clip_stations:
            z_c = MULTIBOARD_PANEL_Z0 + z_local
            clip_bottom = (
                z_c
                - clip_height / 2
                - clip_support_rise
            )
            if end_dir > 0 and clip_bottom < CABLE_PASS_Z0 + CABLE_PASS_H:
                continue
            for panel_side in (-1, 1):
                additions = additions + (
                    Pos(wall_x, DIV_WALL_CY, 0)
                    * Rot(0, 0, rotation)
                    * _multiboard_edge_detent(
                        panel_side,
                        z_c,
                        engagement_height=clip_height,
                        panel_clearance=MULTIBOARD_PROD_PANEL_CLR,
                        arm_w=MULTIBOARD_PROD_DETENT_ARM_W,
                        lead_in_d=MULTIBOARD_PROD_DETENT_LEAD_IN_D,
                        overlap=MULTIBOARD_PROD_DETENT_OVERLAP,
                    )
                )

    return additions, cuts


def divider_multiboard_slot_test() -> Part:
    """Minimal wall/floor coupon with a locally reinforced rounded Y-slot."""
    wall_face_y = 0.0
    wall = Pos(0, WALL_T / 2, MULTIBOARD_TEST_COUPON_H / 2) * Box(
        MULTIBOARD_TEST_COUPON_W,
        WALL_T,
        MULTIBOARD_TEST_COUPON_H,
    )
    floor = Pos(0, -MULTIBOARD_TEST_COUPON_D / 2, FLOOR_T / 2) * Box(
        MULTIBOARD_TEST_COUPON_W,
        MULTIBOARD_TEST_COUPON_D,
        FLOOR_T,
    )
    track_boss = Pos(
        0,
        -MULTIBOARD_TEST_COUPON_D / 2,
        FLOOR_T + MULTIBOARD_TEST_TRACK_BOSS_H / 2,
    ) * Box(
        MULTIBOARD_TEST_TRACK_BOSS_W,
        MULTIBOARD_TEST_COUPON_D,
        MULTIBOARD_TEST_TRACK_BOSS_H,
    )

    # The floor slot runs toward the wall. The rounded lower cavity captures
    # the insert's runner; the narrow top neck prevents upward pullout. Only
    # the narrow boss around the track is taller than the actual case floor.
    slot_len = MULTIBOARD_TEST_COUPON_D
    track_top_z = FLOOR_T + MULTIBOARD_TEST_TRACK_BOSS_H
    bulb_r = MULTIBOARD_Y_SLOT_D / 2
    bulb_z = track_top_z - bulb_r - 0.45
    bulb = (
        Pos(0, -slot_len / 2, bulb_z)
        * Rot(90, 0, 0)
        * Cylinder(bulb_r, slot_len)
    )
    neck = Pos(0, -slot_len / 2, (bulb_z + track_top_z) / 2) * Box(
        MULTIBOARD_Y_SLOT_NECK_W,
        slot_len,
        track_top_z - bulb_z + 0.2,
    )
    entry_chamfer = Pos(0, -slot_len + 3.0, track_top_z - 1.0) * Box(
        MULTIBOARD_Y_SLOT_D + 2.5,
        6.0,
        2.0,
    )
    floor = floor + track_boss - bulb - neck - entry_chamfer

    # One-way retaining bumps sit close to the wall. The Multiboard edge rests
    # in the short pocket at the wall; pulling out hits the detent shoulder,
    # while insertion rides over the gradual ramp.
    detents = Part()
    for z_c in (24.0, 46.0):
        for x_dir in (-1, 1):
            detents = detents + _multiboard_edge_detent(x_dir, z_c, wall_face_y)

    return wall + floor + detents


def _handle_recess() -> Part:
    """Top-side recess so the folding handle sits flush."""
    return Pos(0, 0, LID_H - HANDLE_WELL_D / 2) * Box(
        HANDLE_WELL_X,
        HANDLE_WELL_Y,
        HANDLE_WELL_D,
    )


def _handle_lugs() -> Part:
    """Pivot lugs inside the recessed lid handle well."""
    lug_z = LID_H - HANDLE_WELL_D + HANDLE_T / 2
    lugs = Part()
    for x_c in (-HANDLE_PIVOT_X, HANDLE_PIVOT_X):
        for lug_dir in (-1, +1):
            lug_x = x_c + lug_dir * (
                HANDLE_BAR_W / 2 + HANDLE_LUG_CLR / 2 + HANDLE_LUG_W / 2
            )
            lug = Pos(lug_x, HANDLE_PIVOT_Y, lug_z) * Box(
                HANDLE_LUG_W,
                HANDLE_LUG_D,
                HANDLE_T,
            )
            hole = (
                Pos(lug_x, HANDLE_PIVOT_Y, lug_z)
                * Rot(0, 90, 0)
                * Cylinder(HANDLE_HOLE_D / 2, HANDLE_LUG_W + 2)
            )
            lugs = lugs + lug - hole
    return lugs


def folding_handle() -> Part:
    """Separate fold-flat handle; install with M3 screws/pins through lid lugs."""
    grip_y = HANDLE_WELL_Y / 2 - HANDLE_BAR_W / 2 - 6.0
    # The arms start at the pivot axis. Material behind that axis would sweep
    # downward into the recess floor as the handle is raised.
    arm_front_y = grip_y + 2.0
    arm_len = arm_front_y - HANDLE_PIVOT_Y
    arm_y = (HANDLE_PIVOT_Y + arm_front_y) / 2

    handle = (
        Pos(0, grip_y, HANDLE_T / 2) * Box(
            2 * HANDLE_PIVOT_X + HANDLE_BAR_W,
            HANDLE_BAR_W,
            HANDLE_T,
        )
        + Pos(-HANDLE_PIVOT_X, arm_y, HANDLE_T / 2) * Box(
            HANDLE_BAR_W,
            arm_len,
            HANDLE_T,
        )
        + Pos(HANDLE_PIVOT_X, arm_y, HANDLE_T / 2) * Box(
            HANDLE_BAR_W,
            arm_len,
            HANDLE_T,
        )
    )
    handle = _filleted(handle, 0.8)
    for x_c in (-HANDLE_PIVOT_X, HANDLE_PIVOT_X):
        handle = handle + (
            Pos(x_c, HANDLE_PIVOT_Y, HANDLE_T / 2)
            * Rot(0, 90, 0)
            * Cylinder(HANDLE_PIVOT_BOSS_R, HANDLE_BAR_W)
        )

    holes = (
        Pos(-HANDLE_PIVOT_X, HANDLE_PIVOT_Y, HANDLE_T / 2)
        * Rot(0, 90, 0)
        * Cylinder(HANDLE_HOLE_D / 2, HANDLE_BAR_W + 2)
        + Pos(HANDLE_PIVOT_X, HANDLE_PIVOT_Y, HANDLE_T / 2)
        * Rot(0, 90, 0)
        * Cylinder(HANDLE_HOLE_D / 2, HANDLE_BAR_W + 2)
    )
    return handle - holes


def _handle_swing_location(angle_deg: float, lid_base_z: float = 0.0) -> Location:
    """Place the handle at an angle about its installed screw axis."""
    pivot_z = lid_base_z + LID_H - HANDLE_WELL_D + HANDLE_T / 2
    return (
        Pos(0, HANDLE_PIVOT_Y, pivot_z)
        * Rot(angle_deg, 0, 0)
        * Pos(0, -HANDLE_PIVOT_Y, -HANDLE_T / 2)
    )


def snap_test_male() -> Part:
    """Small coupon carrying the same detented seam key as body_right/lid_right."""
    y_c = 0.0
    z_c = SNAP_TEST_BLOCK_Z / 2
    base = Pos(SNAP_TEST_BLOCK_X / 4, y_c, z_c) * Box(
        SNAP_TEST_BLOCK_X / 2,
        SNAP_TEST_BLOCK_Y,
        SNAP_TEST_BLOCK_Z,
    )
    return base + _wall_seam_key(y_c, +1, z_c)


def snap_test_female() -> Part:
    """Small coupon with the matching seam-key pocket used by body_left/lid_left."""
    y_c = 0.0
    z_c = SNAP_TEST_BLOCK_Z / 2
    base = Pos(-SNAP_TEST_BLOCK_X / 4, y_c, z_c) * Box(
        SNAP_TEST_BLOCK_X / 2,
        SNAP_TEST_BLOCK_Y,
        SNAP_TEST_BLOCK_Z,
    )
    return base - _wall_seam_key_pocket(y_c, +1, z_c)


def _bumper_insert_holes_zface(z_face: float, z_dir: int) -> Part:
    """Blind M3 insert holes for TPU bumper screws in the bottom/top face."""
    z_hole_c = z_face - z_dir * BUMPER_INSERT_DEP / 2
    holes = Part()
    for x_dir in (-1, +1):
        for y_dir in (-1, +1):
            holes = holes + (
                Pos(
                    x_dir * (BODY_X / 2 - BUMPER_HOLE_INSET),
                    y_dir * (BODY_Y / 2 - BUMPER_HOLE_INSET),
                    z_hole_c,
                )
                * Cylinder(BUMPER_INSERT_D / 2, BUMPER_INSERT_DEP)
            )
    return holes


def _bumper_mushroom_button_x(x_face: float, x_dir: int, y_c: float, z_c: float) -> Part:
    """Ramped mushroom button protruding from an X side face."""
    land_h = BUMPER_BUTTON_H - BUMPER_BUTTON_STEM_H - BUMPER_BUTTON_RAMP_H
    return (
        Pos(x_face + x_dir * BUMPER_BUTTON_STEM_H / 2, y_c, z_c)
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(BUMPER_BUTTON_STEM_D / 2, BUMPER_BUTTON_STEM_H)
        + Pos(
            x_face + x_dir * (BUMPER_BUTTON_STEM_H + land_h / 2),
            y_c,
            z_c,
        )
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(BUMPER_BUTTON_D / 2, land_h)
        + Pos(
            x_face
            + x_dir * (BUMPER_BUTTON_STEM_H + land_h + BUMPER_BUTTON_RAMP_H / 2),
            y_c,
            z_c,
        )
        * Rot(0, 90 * x_dir, 0)
        * Cone(BUMPER_BUTTON_D / 2, BUMPER_BUTTON_STEM_D / 2, BUMPER_BUTTON_RAMP_H)
    )


def _bumper_mushroom_button_y(y_face: float, y_dir: int, x_c: float, z_c: float) -> Part:
    """Ramped mushroom button protruding from a Y side face."""
    land_h = BUMPER_BUTTON_H - BUMPER_BUTTON_STEM_H - BUMPER_BUTTON_RAMP_H
    return (
        Pos(x_c, y_face + y_dir * BUMPER_BUTTON_STEM_H / 2, z_c)
        * Rot(-90 * y_dir, 0, 0)
        * Cylinder(BUMPER_BUTTON_STEM_D / 2, BUMPER_BUTTON_STEM_H)
        + Pos(
            x_c,
            y_face + y_dir * (BUMPER_BUTTON_STEM_H + land_h / 2),
            z_c,
        )
        * Rot(-90 * y_dir, 0, 0)
        * Cylinder(BUMPER_BUTTON_D / 2, land_h)
        + Pos(
            x_c,
            y_face
            + y_dir * (BUMPER_BUTTON_STEM_H + land_h + BUMPER_BUTTON_RAMP_H / 2),
            z_c,
        )
        * Rot(-90 * y_dir, 0, 0)
        * Cone(BUMPER_BUTTON_D / 2, BUMPER_BUTTON_STEM_D / 2, BUMPER_BUTTON_RAMP_H)
    )


def _bumper_side_buttons(z_corner: float, z_dir: int) -> Part:
    """PETG buttons on X/Y side faces that TPU bumpers press over."""
    buttons = Part()
    z_c = z_corner - z_dir * BUMPER_BUTTON_INSET
    for x_dir in (-1, +1):
        x_face = x_dir * BODY_X / 2
        for y_dir in (-1, +1):
            y_face = y_dir * BODY_Y / 2
            buttons = buttons + (
                _bumper_mushroom_button_x(
                    x_face,
                    x_dir,
                    y_face - y_dir * BUMPER_BUTTON_INSET,
                    z_c,
                )
                + _bumper_mushroom_button_y(
                    y_face,
                    y_dir,
                    x_face - x_dir * BUMPER_BUTTON_INSET,
                    z_c,
                )
            )
    return buttons


def _bumper_button_sockets(x_dir: int, y_dir: int, z_dir: int) -> Part:
    """Two-step TPU side sockets for the PETG mushroom buttons."""
    x_corner, y_corner, z_corner, _, _, _ = _corner_bumper_frame(x_dir, y_dir, z_dir)
    z_c = z_corner - z_dir * BUMPER_BUTTON_INSET
    neck_d = BUMPER_BUTTON_STEM_D + BUMPER_BUTTON_SOCKET_CLR
    head_d = BUMPER_BUTTON_D + BUMPER_BUTTON_SOCKET_CLR
    head_depth = BUMPER_BUTTON_H + BUMPER_BUTTON_SOCKET_CLR
    return (
        Pos(
            x_corner + x_dir * BUMPER_BUTTON_SOCKET_LIP / 2,
            y_corner - y_dir * BUMPER_BUTTON_INSET,
            z_c,
        )
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(neck_d / 2, BUMPER_BUTTON_SOCKET_LIP + 1)
        + Pos(
            x_corner + x_dir * (BUMPER_BUTTON_SOCKET_LIP + head_depth / 2),
            y_corner - y_dir * BUMPER_BUTTON_INSET,
            z_c,
        )
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(head_d / 2, head_depth)
        + Pos(
            x_corner - x_dir * BUMPER_BUTTON_INSET,
            y_corner + y_dir * BUMPER_BUTTON_SOCKET_LIP / 2,
            z_c,
        )
        * Rot(90, 0, 0)
        * Cylinder(neck_d / 2, BUMPER_BUTTON_SOCKET_LIP + 1)
        + Pos(
            x_corner - x_dir * BUMPER_BUTTON_INSET,
            y_corner + y_dir * (BUMPER_BUTTON_SOCKET_LIP + head_depth / 2),
            z_c,
        )
        * Rot(90, 0, 0)
        * Cylinder(head_d / 2, head_depth)
    )


def _range_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Part:
    """Box from min/max ranges."""
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(
        abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    )


def _corner_bumper_frame(x_dir: int, y_dir: int, z_dir: int) -> tuple[float, float, float, float, float, float]:
    """Corner and screw center for bumper/retainer geometry."""
    z_corner = 0.0 if z_dir < 0 else LID_H
    x_corner = x_dir * BODY_X / 2
    y_corner = y_dir * BODY_Y / 2
    screw_x = x_corner - x_dir * BUMPER_HOLE_INSET
    screw_y = y_corner - y_dir * BUMPER_HOLE_INSET
    return x_corner, y_corner, z_corner, screw_x, screw_y, z_corner + z_dir * BUMPER_T


def corner_bumper(x_dir: int, y_dir: int, z_dir: int, local: bool = True) -> Part:
    """TPU corner cap with an inset retainer pocket and M3 clearance hole.

    z_dir = -1 for body bottom bumpers, +1 for lid top bumpers.  When local is
    true, the case corner is translated to the origin for standalone STL export.
    """
    x_corner, y_corner, z_corner, screw_x, screw_y, outer_z = _corner_bumper_frame(
        x_dir, y_dir, z_dir
    )

    outer = _range_box(
        min(x_corner - x_dir * BUMPER_LEG_X, x_corner + x_dir * BUMPER_T),
        max(x_corner - x_dir * BUMPER_LEG_X, x_corner + x_dir * BUMPER_T),
        min(y_corner - y_dir * BUMPER_LEG_Y, y_corner + y_dir * BUMPER_T),
        max(y_corner - y_dir * BUMPER_LEG_Y, y_corner + y_dir * BUMPER_T),
        min(z_corner - z_dir * BUMPER_LEG_Z, z_corner + z_dir * BUMPER_T),
        max(z_corner - z_dir * BUMPER_LEG_Z, z_corner + z_dir * BUMPER_T),
    )
    inner = _range_box(
        min(x_corner - x_dir * (BUMPER_LEG_X + BUMPER_CLR), x_corner + x_dir * BUMPER_CLR),
        max(x_corner - x_dir * (BUMPER_LEG_X + BUMPER_CLR), x_corner + x_dir * BUMPER_CLR),
        min(y_corner - y_dir * (BUMPER_LEG_Y + BUMPER_CLR), y_corner + y_dir * BUMPER_CLR),
        max(y_corner - y_dir * (BUMPER_LEG_Y + BUMPER_CLR), y_corner + y_dir * BUMPER_CLR),
        min(z_corner - z_dir * (BUMPER_LEG_Z + BUMPER_CLR), z_corner + z_dir * BUMPER_CLR),
        max(z_corner - z_dir * (BUMPER_LEG_Z + BUMPER_CLR), z_corner + z_dir * BUMPER_CLR),
    )

    screw = (
        Pos(screw_x, screw_y, z_corner + z_dir * BUMPER_T / 2)
        * Cylinder(BUMPER_SCREW_D / 2, BUMPER_T + 2)
    )

    retainer_pocket = Pos(
        screw_x,
        screw_y,
        outer_z - z_dir * BUMPER_RETAINER_RECESS_D / 2,
    ) * Box(
        BUMPER_RETAINER_W + 2 * BUMPER_RETAINER_CLR,
        BUMPER_RETAINER_W + 2 * BUMPER_RETAINER_CLR,
        BUMPER_RETAINER_RECESS_D,
    )

    bumper = (
        _filleted(outer, BUMPER_FILLET_R)
        - inner
        - retainer_pocket
        - screw
        - _bumper_button_sockets(x_dir, y_dir, z_dir)
    )
    if local:
        return Pos(-x_corner, -y_corner, -z_corner) * bumper
    return bumper


def corner_bumper_retainer(x_dir: int, y_dir: int, z_dir: int, local: bool = True) -> Part:
    """Inset PETG retainer plate for a TPU bumper."""
    x_corner, y_corner, z_corner, screw_x, screw_y, outer_z = _corner_bumper_frame(
        x_dir, y_dir, z_dir
    )

    retainer = Pos(
        screw_x,
        screw_y,
        outer_z - z_dir * (BUMPER_RETAINER_SURFACE_INSET + BUMPER_RETAINER_T / 2),
    ) * Box(BUMPER_RETAINER_W, BUMPER_RETAINER_W, BUMPER_RETAINER_T)

    through = (
        Pos(screw_x, screw_y, outer_z - z_dir * BUMPER_RETAINER_RECESS_D / 2)
        * Cylinder(BUMPER_SCREW_D / 2, BUMPER_RETAINER_RECESS_D + 2)
    )
    head = (
        Pos(
            screw_x,
            screw_y,
            outer_z - z_dir * (BUMPER_RETAINER_SURFACE_INSET + BUMPER_SCREW_HEAD_H / 2),
        )
        * Cylinder(BUMPER_SCREW_HEAD_D / 2, BUMPER_SCREW_HEAD_H)
    )

    part = _filleted(retainer, 0.4) - through - head
    if local:
        return Pos(-x_corner, -y_corner, -z_corner) * part
    return part


def bumper_fit_test_corner(x_dir: int = -1, y_dir: int = -1, z_dir: int = -1) -> Part:
    """Small PETG case-corner coupon matching the TPU bumper retention features."""
    x_corner, y_corner, z_corner, screw_x, screw_y, _ = _corner_bumper_frame(
        x_dir, y_dir, z_dir
    )

    test_x = BUMPER_LEG_X + 8.0
    test_y = BUMPER_LEG_Y + 8.0
    test_z = BUMPER_LEG_Z + 8.0
    floor = _range_box(
        min(x_corner, x_corner - x_dir * test_x),
        max(x_corner, x_corner - x_dir * test_x),
        min(y_corner, y_corner - y_dir * test_y),
        max(y_corner, y_corner - y_dir * test_y),
        min(z_corner, z_corner - z_dir * FLOOR_T),
        max(z_corner, z_corner - z_dir * FLOOR_T),
    )
    x_wall = _range_box(
        min(x_corner, x_corner - x_dir * END_WALL_T),
        max(x_corner, x_corner - x_dir * END_WALL_T),
        min(y_corner, y_corner - y_dir * test_y),
        max(y_corner, y_corner - y_dir * test_y),
        min(z_corner, z_corner - z_dir * test_z),
        max(z_corner, z_corner - z_dir * test_z),
    )
    y_wall = _range_box(
        min(x_corner, x_corner - x_dir * test_x),
        max(x_corner, x_corner - x_dir * test_x),
        min(y_corner, y_corner - y_dir * WALL_T),
        max(y_corner, y_corner - y_dir * WALL_T),
        min(z_corner, z_corner - z_dir * test_z),
        max(z_corner, z_corner - z_dir * test_z),
    )

    z_c = z_corner - z_dir * BUMPER_BUTTON_INSET
    buttons = (
        _bumper_mushroom_button_x(
            x_corner,
            x_dir,
            y_corner - y_dir * BUMPER_BUTTON_INSET,
            z_c,
        )
        + _bumper_mushroom_button_y(
            y_corner,
            y_dir,
            x_corner - x_dir * BUMPER_BUTTON_INSET,
            z_c,
        )
    )

    insert = (
        Pos(screw_x, screw_y, z_corner - z_dir * BUMPER_INSERT_DEP / 2)
        * Cylinder(BUMPER_INSERT_D / 2, BUMPER_INSERT_DEP)
    )

    return Pos(-x_corner, -y_corner, -z_corner) * (
        _filleted(floor + x_wall + y_wall, 0.8) + buttons - insert
    )


def xr18_proxy(w: float = XR18_W, d: float = XR18_D, h: float = XR18_H) -> Part:
    """Bounding box of the Behringer XR18 (rack ears included). Centred at origin."""
    return Box(w, d, h)


def body() -> Part:
    """Case body — open at top, base at Z = 0.

    Floor FLOOR_T = 8 mm. Two cavities from the top: XR18 (+Y) and cable (−Y).
    """
    shell = _filleted(Pos(0, 0, BODY_Z / 2) * Box(BODY_X, BODY_Y, BODY_Z), OUTER_FILLET_R)

    xr18_cav = Pos(0, XR18_CAV_CY, FLOOR_T + XR18_CAV_Z / 2) * Box(
        XR18_CAV_X, XR18_CAV_Y, XR18_CAV_Z
    )

    cable_cav_z = BODY_Z - FLOOR_T
    cable_cav = Pos(0, CABLE_CAV_CY, FLOOR_T + cable_cav_z / 2) * Box(
        CABLE_CAV_X, CABLE_D, cable_cav_z
    )

    grommet = (
        Pos(0, FRONT_WALL_CY, GROMMET_Z)
        * Rot(90, 0, 0)
        * Cylinder(GROMMET_D / 2, WALL_T + 2)
    )
    divider_void = Pos(
        0,
        DIV_WALL_CY,
        FLOOR_T + (BODY_Z - FLOOR_T) / 2,
    ) * Box(
        XR18_CAV_X,
        WALL_T + 2.0,
        BODY_Z - FLOOR_T + 2.0,
    )

    bumper_holes = _bumper_insert_holes_zface(0.0, -1)

    shell = (
        shell
        + _rugged_end_wall_ribs(
            BODY_Z,
            RIB_BELT_Z_BODY,
            RIB_END_Z_MARGIN_BODY,
        )
        + _rugged_front_back_ribs(
            BODY_Z,
            RIB_BELT_Z_BODY,
            RIB_END_Z_MARGIN_BODY,
        )
        + _bumper_side_buttons(0.0, -1)
    )

    body_part = (
        shell
        - xr18_cav
        - cable_cav
        - grommet
        - divider_void
        - bumper_holes
    )

    latch_additions, latch_cuts = _latch_recess_ywall(
        BODY_Z - LATCH_BAY_BODY_H,
        BODY_Z,
        -1,
    )
    latch_holes = _latch_insert_holes_ywall(LATCH_BODY_Z)
    mount_additions, mount_cuts = _divider_multiboard_mount()
    return (
        body_part
        + latch_additions
        - latch_cuts
        - latch_holes
        + mount_additions
        - mount_cuts
    )


def body_right(full: "Part | None" = None) -> Part:
    """Right half of body (X >= 0), carrying wall-contained seam keys."""
    b = full if full is not None else body()
    half = Pos(BODY_X / 4 + _X_FACE_EXTRA / 2, 0, BODY_Z / 2) * Box(
        BODY_X / 2 + _X_FACE_EXTRA,
        BODY_Y + 2 * _LATCH_FACE_EXTRA + 2,
        BODY_Z + 2,
    )
    result = b & half

    result = result + _floor_tongue()

    for y_c, detent_dir in _SEAM_KEY_SPECS:
        for z_c in SEAM_KEY_ZS_BODY:
            if y_c == FRONT_WALL_CY and z_c < GROMMET_Z + GROMMET_D / 2:
                continue
            result = result + _wall_seam_key(y_c, detent_dir, z_c)

    return result


def body_left(full: "Part | None" = None) -> Part:
    """Left half of body (X <= 0), carrying wall-contained seam pockets."""
    b = full if full is not None else body()
    half = Pos(-BODY_X / 4 - _X_FACE_EXTRA / 2, 0, BODY_Z / 2) * Box(
        BODY_X / 2 + _X_FACE_EXTRA,
        BODY_Y + 2 * _LATCH_FACE_EXTRA + 2,
        BODY_Z + 2,
    )
    result = b & half

    result = result - _floor_groove()

    for y_c, detent_dir in _SEAM_KEY_SPECS:
        for z_c in SEAM_KEY_ZS_BODY:
            if y_c == FRONT_WALL_CY and z_c < GROMMET_Z + GROMMET_D / 2:
                continue
            result = result - _wall_seam_key_pocket(y_c, detent_dir, z_c)

    return result


def _lid_locating_lip() -> Part:
    """Internal perimeter ring that transfers lateral load into the body walls."""
    outer_x = XR18_CAV_X - 2 * LID_LIP_CLEARANCE
    outer_y = BODY_Y - 2 * WALL_T - 2 * LID_LIP_CLEARANCE
    inner_x = outer_x - 2 * LID_LIP_T
    inner_y = outer_y - 2 * LID_LIP_T
    straight_h = LID_LIP_DEPTH - LID_LIP_LEAD_H

    straight_top_z = 0.2
    straight_total_h = straight_h + straight_top_z
    straight = Pos(0, 0, (straight_top_z - straight_h) / 2) * (
        Box(outer_x, outer_y, straight_total_h)
        - Box(inner_x, inner_y, straight_total_h + 0.2)
    )

    lead_outer_x = outer_x - 2 * LID_LIP_LEAD_IN
    lead_outer_y = outer_y - 2 * LID_LIP_LEAD_IN
    lead_inner_x = inner_x - 2 * LID_LIP_LEAD_IN
    lead_inner_y = inner_y - 2 * LID_LIP_LEAD_IN
    lead_join_z = -straight_h + 0.1
    lead_outer = loft(
        [
            Plane.XY.offset(-LID_LIP_DEPTH)
            * Rectangle(lead_outer_x, lead_outer_y),
            Plane.XY.offset(lead_join_z) * Rectangle(outer_x, outer_y),
        ],
        ruled=True,
    )
    lead_inner = loft(
        [
            Plane.XY.offset(-LID_LIP_DEPTH)
            * Rectangle(lead_inner_x, lead_inner_y),
            Plane.XY.offset(lead_join_z) * Rectangle(inner_x, inner_y),
        ],
        ruled=True,
    )
    lip = straight + lead_outer - lead_inner

    # The toggle latches occupy the body/lid seam. Relieve the front and back
    # lip strips locally so the locating ring does not enter those four bays.
    notch_w = LATCH_BAY_W + 2 * LATCH_BAY_SIDE_T + 1.0
    notch_d = 2 * LID_LIP_T + 4.0
    notch_solids = []
    for y_dir in (-1, 1):
        y_c = y_dir * outer_y / 2
        for x_c in LATCH_XS:
            notch_solids.append(
                Pos(
                    x_c,
                    y_c,
                    -LID_LIP_DEPTH / 2,
                )
                * Box(
                    notch_w,
                    notch_d,
                    LID_LIP_DEPTH + 0.4,
                )
            )

    return lip - Compound(children=notch_solids)


def _lid_inner_void() -> Part:
    """Lid cavity with a tapered seam collar supporting the locating lip."""
    plug_x = XR18_CAV_X - 2 * LID_CLEARANCE
    plug_y = BODY_Y - 2 * WALL_T - 2 * LID_CLEARANCE
    root_x = XR18_CAV_X - 2 * LID_LIP_CLEARANCE - 2 * LID_LIP_T
    root_y = BODY_Y - 2 * WALL_T - 2 * LID_LIP_CLEARANCE - 2 * LID_LIP_T

    root_void = loft(
        [
            Plane.XY * Rectangle(root_x, root_y),
            Plane.XY.offset(LID_LIP_ROOT_H) * Rectangle(plug_x, plug_y),
        ],
        ruled=True,
    )

    # Slight overlap avoids leaving a coincident face between the loft and the
    # main cavity during the boolean subtraction.
    overlap = 0.1
    upper_z0 = LID_LIP_ROOT_H - overlap
    upper_void = Pos(
        0,
        0,
        (upper_z0 + LID_WALL_H) / 2,
    ) * Box(
        plug_x,
        plug_y,
        LID_WALL_H - upper_z0,
    )
    return root_void + upper_void


def lid() -> Part:
    """Lid — local frame: bottom at Z = 0.

    Outer walls match body exterior footprint (BODY_X × BODY_Y).
    An internal perimeter lip extends below the seam and locates in the body.
    """
    outer = _filleted(Pos(0, 0, LID_H / 2) * Box(BODY_X, BODY_Y, LID_H), OUTER_FILLET_R)

    inner = _lid_inner_void()

    bumper_holes = _bumper_insert_holes_zface(LID_H, +1)

    outer = (
        outer - _handle_recess()
        + _rugged_end_wall_ribs(
            LID_H,
            RIB_BELT_Z_LID,
            RIB_END_Z_MARGIN_LID,
        )
        + _rugged_front_back_ribs(
            LID_H,
            RIB_BELT_Z_LID,
            RIB_END_Z_MARGIN_LID,
            include_vertical=False,
        )
        + _handle_lugs()
        + _bumper_side_buttons(LID_H, +1)
    )

    lid_part = outer - inner - bumper_holes + _lid_locating_lip()
    latch_additions, latch_cuts = _latch_recess_ywall(
        0.0,
        LATCH_BAY_LID_H,
        None,
    )
    latch_holes = _latch_insert_holes_ywall(LATCH_LID_Z)
    return lid_part + latch_additions - latch_cuts - latch_holes


def lid_right(full: "Part | None" = None) -> Part:
    """Right half of lid (X ≥ 0)."""
    ld = full if full is not None else lid()
    half = Pos(
        BODY_X / 4 + _X_FACE_EXTRA / 2,
        0,
        (LID_H - LID_LIP_DEPTH) / 2,
    ) * Box(
        BODY_X / 2 + _X_FACE_EXTRA,
        BODY_Y + 2 * _LATCH_FACE_EXTRA + 2,
        LID_H + LID_LIP_DEPTH + 2,
    )
    result = ld & half
    for y_c, detent_dir in _LID_SEAM_KEY_SPECS:
        for z_c in SEAM_KEY_ZS_LID:
            result = result + _wall_seam_key(y_c, detent_dir, z_c)
    return result


def lid_left(full: "Part | None" = None) -> Part:
    """Left half of lid (X ≤ 0)."""
    ld = full if full is not None else lid()
    half = Pos(
        -BODY_X / 4 - _X_FACE_EXTRA / 2,
        0,
        (LID_H - LID_LIP_DEPTH) / 2,
    ) * Box(
        BODY_X / 2 + _X_FACE_EXTRA,
        BODY_Y + 2 * _LATCH_FACE_EXTRA + 2,
        LID_H + LID_LIP_DEPTH + 2,
    )
    result = ld & half
    for y_c, detent_dir in _LID_SEAM_KEY_SPECS:
        for z_c in SEAM_KEY_ZS_LID:
            result = result - _wall_seam_key_pocket(y_c, detent_dir, z_c)
    return result


# ---------------------------------------------------------------------------
# 4. Assembly + mechanism assertions
# ---------------------------------------------------------------------------

_body = body()
_lid  = lid()
_handle = folding_handle()
_handle_stowed_location = _handle_swing_location(0.0, lid_base_z=BODY_Z)

assembly = (
    Assembly()
    .add("body", _body)
    .add(
        "xr18_proxy",
        xr18_proxy(),
        location=Location((0, XR18_PROXY_CY, XR18_PROXY_CZ)),
    )
    .add(
        "lid",
        _lid,
        location=Location((0, 0, BODY_Z)),
    )
    .add("folding_handle", _handle, location=_handle_stowed_location)
    .assert_no_interference("xr18_proxy", "body", name="xr18_fits_in_body")
    .assert_no_interference("lid",        "body", name="lid_closed_no_clash")
    .assert_no_interference("folding_handle", "lid", name="handle_stows_in_recess")
)


# ---------------------------------------------------------------------------
# 5. Diagnostics
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    check(assembly, out="outputs")

    _bl = body_left(_body)
    _br = body_right(_body)
    _ll = lid_left(_lid)
    _lr = lid_right(_lid)
    _snap_test_male = snap_test_male()
    _snap_test_female = snap_test_female()
    _divider_slot_test = divider_multiboard_slot_test()
    _latch_test_plate = latch_mount_test_plate()

    closed_printed = (
        Assembly()
        .add("body_left", _bl)
        .add("body_right", _br)
        .add("lid_left", _ll, location=Location((0, 0, BODY_Z)))
        .add("lid_right", _lr, location=Location((0, 0, BODY_Z)))
        .add("folding_handle", _handle, location=_handle_stowed_location)
        .assert_no_interference("body_left", "body_right", name="body_halves_close")
        .assert_no_interference("lid_left", "lid_right", name="lid_halves_close")
        .assert_no_interference("body_left", "lid_left", name="left_body_lid_close")
        .assert_no_interference("body_right", "lid_right", name="right_body_lid_close")
        .assert_no_interference("body_left", "lid_right", name="body_left_lid_right_clear")
        .assert_no_interference("body_right", "lid_left", name="body_right_lid_left_clear")
        .assert_no_interference("folding_handle", "lid_left", name="handle_lid_left_clear")
        .assert_no_interference("folding_handle", "lid_right", name="handle_lid_right_clear")
    )
    check(closed_printed, out="outputs/closed_printed")

    snap_test = (
        Assembly()
        .add("snap_test_male", _snap_test_male)
        .add("snap_test_female", _snap_test_female)
        .assert_no_interference(
            "snap_test_male",
            "snap_test_female",
            name="snap_test_coupons_mate",
        )
    )
    check(snap_test, out="outputs/snap_test")

    handle_swing = Assembly().add("lid", _lid)
    for angle in range(0, 91, 5):
        handle_name = f"folding_handle_{angle:02d}deg"
        handle_swing = (
            handle_swing
            .add(
                handle_name,
                _handle,
                location=_handle_swing_location(float(angle)),
            )
            .assert_no_interference(
                handle_name,
                "lid",
                name=f"handle_clears_lid_at_{angle:02d}deg",
            )
        )
    check(handle_swing, out="outputs/handle_swing")

    latch_clearance = (
        Assembly()
        .add("lid", _lid)
        .add(
            "latch_envelope",
            _latch_clearance_envelope_ywall(0.0, LATCH_BAY_LID_H),
        )
        .assert_no_interference(
            "latch_envelope",
            "lid",
            name="either_latch_half_clears_lid",
        )
    )
    check(latch_clearance, out="outputs/latch_clearance")

    # Seam sockets and blind insert holes intentionally create local thin/open
    # regions. Allow 90 deg overhang for pockets/holes.
    inspect(
        _bl,
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="body_left",
    )
    inspect(
        _br,
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="body_right",
    )

    inspect(
        _ll,
        method=FDM(up_axis=(0, 0, -1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="lid_left",
    )
    inspect(
        _lr,
        method=FDM(up_axis=(0, 0, -1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="lid_right",
    )
    inspect(
        folding_handle(),
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="folding_handle",
    )
    inspect(
        _snap_test_male,
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.6, overhang_max_deg=90.0),
        out="outputs",
        name="snap_test_male",
    )
    inspect(
        _snap_test_female,
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.6, overhang_max_deg=90.0),
        out="outputs",
        name="snap_test_female",
    )
    inspect(
        bumper_fit_test_corner(),
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="bumper_fit_test_corner",
    )
    inspect(
        _divider_slot_test,
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="divider_multiboard_slot_test",
    )
    inspect(
        _latch_test_plate,
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.8, overhang_max_deg=90.0),
        out="outputs",
        name="latch_mount_test_plate",
    )
    export_stl(_bl, "outputs/body_left.stl")
    export_stl(_br, "outputs/body_right.stl")
    export_stl(_ll, "outputs/lid_left.stl")
    export_stl(_lr, "outputs/lid_right.stl")
    export_stl(folding_handle(), "outputs/folding_handle.stl")
    export_stl(_snap_test_male, "outputs/snap_test_male.stl")
    export_stl(_snap_test_female, "outputs/snap_test_female.stl")
    export_stl(bumper_fit_test_corner(), "outputs/bumper_fit_test_corner.stl")
    export_stl(_divider_slot_test, "outputs/divider_multiboard_slot_test.stl")
    export_stl(_latch_test_plate, "outputs/latch_mount_test_plate.stl")

    # The four XY corners are mirror-equivalent physical parts. Export one
    # canonical body set and one canonical lid set; print four of each.
    export_stl(corner_bumper(-1, -1, -1), "outputs/tpu_bumper_body.stl")
    export_stl(corner_bumper_retainer(-1, -1, -1), "outputs/bumper_retainer_body.stl")
    export_stl(corner_bumper(-1, -1, +1), "outputs/tpu_bumper_lid.stl")
    export_stl(corner_bumper_retainer(-1, -1, +1), "outputs/bumper_retainer_lid.stl")
