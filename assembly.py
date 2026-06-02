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

from build123d import Box, Cylinder, Location, Part, Pos, Rot, export_stl, fillet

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
WALL_T      = 4.0   # front / back / dividing wall thickness
END_WALL_T  = 6.0   # left / right end wall thickness
FLOOR_T     = 8.0   # floor thickness

# Cable section depth (router + power strip, front of case)
CABLE_D = 69.0

# Lid
LID_WALL_H    = 30.0
LID_TOP_T     = 10.0
LID_CLEARANCE = 0.3

# Power cable grommet through front wall
GROMMET_D = 30.0
GROMMET_Z = 40.0   # Z centre

# Fold-flat handle on lid top. The handle well is recessed into the thicker
# top plate and the separate handle STL lies flush when folded down.
HANDLE_WELL_X = 160.0
HANDLE_WELL_Y = 60.0
HANDLE_WELL_D = 7.0
HANDLE_T = 5.0
HANDLE_BAR_W = 12.0
HANDLE_PIVOT_X = 58.0
HANDLE_PIVOT_Y = -22.0
HANDLE_HOLE_D = 3.4
HANDLE_LUG_W = 5.0
HANDLE_LUG_D = 12.0
HANDLE_LUG_CLR = 0.6

# Edge softening
OUTER_FILLET_R = 3.0

# Ruggedized exterior ribs. Keep protrusions shallow so the printed halves stay
# comfortably below a 256 mm bed dimension after the XR18 depth correction.
RIB_EXT = 3.0
RIB_W = 8.0
RIB_END_Z_MARGIN = 28.0
RIB_END_Y_OFFSET = 58.0
RIB_BELT_Z_BODY = 80.0
RIB_BELT_Z_LID = 18.0
RIB_FACE_X_OFFSET = 92.0

# Wall-contained seam keys. These live within existing 4 mm wall strips rather
# than on the exterior envelope or inside usable equipment cavities.
SEAM_KEY_L = 18.0
SEAM_KEY_ANCHOR = 6.0
SEAM_KEY_W = 3.0
SEAM_KEY_H = 15.0
SEAM_KEY_CLR = 0.25
SEAM_DETENT_H = 0.45
SEAM_DETENT_L = 5.0
SEAM_KEY_ZS_BODY = (28.0, 78.0, 128.0)
SEAM_KEY_ZS_LID = (16.5,)

FIT_CLR = 0.2

# Printed cam/toggle latch mounting stations. Geometry derived from 3MF
# analysis of MakerWorld model 625647 (Toggle Latch by Schemattic): latch plate
# holes are 36.28 mm apart. Four identical stations sit on the front/back faces.
# The pads are full-height vertical strips, so they print without support and
# give the insert zone about 8 mm effective thickness.
LATCH_XS = (-95.0, 95.0)
LATCH_PAD_W    = 48.0
LATCH_PAD_D    = 4.0
LATCH_HOLE_D   =  4.0
LATCH_SCREW_SP = 36.3

# Lower seam fit: a 6 mm-deep tongue/groove in the floor keeps the bottom aligned.
FLOOR_TONGUE_D = 6.0
FLOOR_TONGUE_T = 3.0

# TPU corner bumpers. Each bumper wraps three faces and is retained by one M3
# screw through an inset PETG retainer plate into a heat-set insert.
BUMPER_LEG_X = 28.0
BUMPER_LEG_Y = 28.0
BUMPER_LEG_Z = 22.0
BUMPER_T = 4.0
BUMPER_CLR = 0.35
BUMPER_SCREW_D = 3.4
BUMPER_SCREW_HEAD_D = 6.5
BUMPER_SCREW_HEAD_H = 2.2
BUMPER_INSERT_D = 4.0
BUMPER_INSERT_DEP = 5.5
BUMPER_HOLE_INSET = 14.0
BUMPER_FILLET_R = 0.8
BUMPER_RETAINER_W = 18.0
BUMPER_RETAINER_T = 3.0
BUMPER_RETAINER_RECESS_D = 3.6
BUMPER_RETAINER_SURFACE_INSET = 0.6
BUMPER_RETAINER_CLR = 0.25

# Small PETG snap-fit coupon using the same seam key and detent geometry as the
# case. Print these before the full case to validate clearance and snap force.
SNAP_TEST_BLOCK_X = 2 * (SEAM_KEY_L + SEAM_KEY_CLR + 1.0)
SNAP_TEST_BLOCK_Y = WALL_T
SNAP_TEST_BLOCK_Z = 26.0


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

LID_H = LID_TOP_T + LID_WALL_H      # 40 mm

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
_SEAM_KEY_SPECS = (
    (FRONT_WALL_CY, +1),
    (DIV_WALL_CY, +1),
    (BACK_WALL_CY, -1),
)
_LID_SEAM_KEY_SPECS = (
    (FRONT_WALL_CY, +1),
    (BACK_WALL_CY, -1),
)

LATCH_BODY_Z = BODY_Z - 8.0
LATCH_LID_Z = 8.0
_LATCH_FACE_EXTRA = max(RIB_EXT, LATCH_PAD_D)

# ---------------------------------------------------------------------------
# 3. Part functions
# ---------------------------------------------------------------------------

def _filleted(part: Part, radius: float) -> Part:
    """Round all currently exposed edges of a simple solid."""
    return fillet(part.edges(), radius=radius)


def _rugged_end_wall_ribs(height: float, belt_z: float) -> Part:
    """Raised ribs on the X end walls, borrowed from rugged box side supports."""
    ribs = Part()
    rib_h = max(1.0, height - 2 * RIB_END_Z_MARGIN)
    rib_z = height / 2

    for x_dir in (-1, +1):
        x_c = x_dir * (BODY_X / 2 + RIB_EXT / 2)
        for y_c in (-RIB_END_Y_OFFSET, RIB_END_Y_OFFSET):
            ribs = ribs + Pos(x_c, y_c, rib_z) * Box(RIB_EXT, RIB_W, rib_h)

        ribs = ribs + Pos(x_c, 0, belt_z) * Box(
            RIB_EXT,
            BODY_Y - 2 * (BUMPER_LEG_Y + 10.0),
            RIB_W,
        )

    return ribs


def _rugged_front_back_ribs(height: float, belt_z: float) -> Part:
    """Raised ribs on front/back faces, kept shallow for bed clearance."""
    ribs = Part()
    rib_h = max(1.0, height - 2 * RIB_END_Z_MARGIN)
    rib_z = height / 2

    for y_dir in (-1, +1):
        y_c = y_dir * (BODY_Y / 2 + RIB_EXT / 2)
        for x_c in (-RIB_FACE_X_OFFSET, RIB_FACE_X_OFFSET):
            ribs = ribs + Pos(x_c, y_c, rib_z) * Box(RIB_W, RIB_EXT, rib_h)

        ribs = ribs + Pos(0, y_c, belt_z) * Box(
            BODY_X - 2 * (BUMPER_LEG_X + 10.0),
            RIB_EXT,
            RIB_W,
        )

    return ribs


def _wall_seam_key(y_c: float, detent_dir: int, z_c: float) -> Part:
    """Male seam key embedded in a solid wall strip on body_right/lid_right."""
    x_c = (-SEAM_KEY_L + SEAM_KEY_ANCHOR) / 2
    key = Pos(x_c, y_c, z_c) * Box(
        SEAM_KEY_L + SEAM_KEY_ANCHOR,
        SEAM_KEY_W,
        SEAM_KEY_H,
    )
    detent = Pos(
        -SEAM_KEY_L + SEAM_DETENT_L / 2,
        y_c + detent_dir * (SEAM_KEY_W / 2 + SEAM_DETENT_H / 2),
        z_c,
    ) * Box(
        SEAM_DETENT_L,
        SEAM_DETENT_H,
        SEAM_KEY_H * 0.65,
    )
    return key + detent


def _wall_seam_key_pocket(y_c: float, detent_dir: int, z_c: float) -> Part:
    """Pocket cut into body_left/lid_left wall strip for the seam key."""
    shaft = Pos(-(SEAM_KEY_L + SEAM_KEY_CLR) / 2, y_c, z_c) * Box(
        SEAM_KEY_L + SEAM_KEY_CLR,
        SEAM_KEY_W + 2 * SEAM_KEY_CLR,
        SEAM_KEY_H + 2 * SEAM_KEY_CLR,
    )
    detent_recess = Pos(
        -SEAM_KEY_L + SEAM_DETENT_L / 2,
        y_c + detent_dir * (SEAM_KEY_W / 2 + SEAM_DETENT_H / 2),
        z_c,
    ) * Box(
        SEAM_DETENT_L + SEAM_KEY_CLR,
        SEAM_DETENT_H + 2 * SEAM_KEY_CLR,
        SEAM_KEY_H * 0.65 + 2 * SEAM_KEY_CLR,
    )
    return shaft + detent_recess


def _floor_tongue() -> Part:
    """6 mm floor tongue on body_right, protruding into body_left."""
    return Pos(-FLOOR_TONGUE_D / 2, 0, FLOOR_T / 2) * Box(
        FLOOR_TONGUE_D, _FLOOR_TONGUE_W, FLOOR_TONGUE_T
    )


def _floor_groove() -> Part:
    """Matching floor groove in body_left with assembly clearance."""
    return Pos(-(FLOOR_TONGUE_D + FIT_CLR) / 2, 0, FLOOR_T / 2) * Box(
        FLOOR_TONGUE_D + FIT_CLR,
        _FLOOR_TONGUE_W + 2 * FIT_CLR,
        FLOOR_TONGUE_T + FIT_CLR,
    )


def _latch_pads_ywall(height: float) -> Part:
    """Full-height exterior latch pads on front/back walls."""
    pads = Part()
    for y_dir in (-1, +1):
        y_c = y_dir * (BODY_Y / 2 + LATCH_PAD_D / 2)
        for x_c in LATCH_XS:
            pads = pads + Pos(x_c, y_c, height / 2) * Box(
                LATCH_PAD_W,
                LATCH_PAD_D,
                height,
            )
    return pads


def _latch_insert_holes_ywall(z_c: float) -> Part:
    """Through holes for M3 heat-set inserts in the front/back latch pads."""
    holes = Part()
    hole_len = WALL_T + LATCH_PAD_D + 2.0
    for y_dir in (-1, +1):
        y_c = y_dir * BODY_Y / 2
        for x_c in LATCH_XS:
            holes = holes + (
                Pos(x_c - LATCH_SCREW_SP / 2, y_c, z_c)
                * Rot(90, 0, 0)
                * Cylinder(LATCH_HOLE_D / 2, hole_len)
                + Pos(x_c + LATCH_SCREW_SP / 2, y_c, z_c)
                * Rot(90, 0, 0)
                * Cylinder(LATCH_HOLE_D / 2, hole_len)
            )
    return holes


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
    """Separate fold-flat handle; install with M5 screws/pins through lid lugs."""
    arm_len = HANDLE_WELL_Y - 16.0
    grip_y = HANDLE_WELL_Y / 2 - HANDLE_BAR_W / 2 - 6.0
    arm_y = (HANDLE_PIVOT_Y + grip_y) / 2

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
    holes = (
        Pos(-HANDLE_PIVOT_X, HANDLE_PIVOT_Y, HANDLE_T / 2)
        * Rot(0, 90, 0)
        * Cylinder((HANDLE_HOLE_D + FIT_CLR) / 2, HANDLE_BAR_W + 2)
        + Pos(HANDLE_PIVOT_X, HANDLE_PIVOT_Y, HANDLE_T / 2)
        * Rot(0, 90, 0)
        * Cylinder((HANDLE_HOLE_D + FIT_CLR) / 2, HANDLE_BAR_W + 2)
    )
    return _filleted(handle, 0.8) - holes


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


def _bumper_insert_holes_endwall(z_c: float, x_wall: float, x_dir: int) -> Part:
    """Blind M3 insert holes for TPU corner bumper screws in one X end wall."""
    x_hole_c = x_wall - x_dir * BUMPER_INSERT_DEP / 2
    return (
        Pos(x_hole_c, -_HY + BUMPER_HOLE_INSET, z_c)
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(BUMPER_INSERT_D / 2, BUMPER_INSERT_DEP)
        + Pos(x_hole_c, _HY - BUMPER_HOLE_INSET, z_c)
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(BUMPER_INSERT_D / 2, BUMPER_INSERT_DEP)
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
    screw_y = y_corner - y_dir * BUMPER_HOLE_INSET
    screw_z = z_corner - z_dir * BUMPER_HOLE_INSET
    return x_corner, y_corner, z_corner, screw_y, screw_z, x_corner + x_dir * BUMPER_T


def corner_bumper(x_dir: int, y_dir: int, z_dir: int, local: bool = True) -> Part:
    """TPU corner cap with an inset retainer pocket and M3 clearance hole.

    z_dir = -1 for body bottom bumpers, +1 for lid top bumpers.  When local is
    true, the case corner is translated to the origin for standalone STL export.
    """
    x_corner, y_corner, z_corner, screw_y, screw_z, outer_x = _corner_bumper_frame(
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

    screw_x = x_corner + x_dir * BUMPER_T / 2
    screw = (
        Pos(screw_x, screw_y, screw_z)
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(BUMPER_SCREW_D / 2, BUMPER_T + 2)
    )

    retainer_pocket = Pos(
        outer_x - x_dir * BUMPER_RETAINER_RECESS_D / 2,
        screw_y,
        screw_z,
    ) * Box(
        BUMPER_RETAINER_RECESS_D,
        BUMPER_RETAINER_W + 2 * BUMPER_RETAINER_CLR,
        BUMPER_RETAINER_W + 2 * BUMPER_RETAINER_CLR,
    )

    bumper = _filleted(outer, BUMPER_FILLET_R) - inner - retainer_pocket - screw
    if local:
        return Pos(-x_corner, -y_corner, -z_corner) * bumper
    return bumper


def corner_bumper_retainer(x_dir: int, y_dir: int, z_dir: int, local: bool = True) -> Part:
    """Inset PETG retainer plate for a TPU bumper."""
    x_corner, y_corner, z_corner, screw_y, screw_z, outer_x = _corner_bumper_frame(
        x_dir, y_dir, z_dir
    )

    retainer = Pos(
        outer_x - x_dir * (BUMPER_RETAINER_SURFACE_INSET + BUMPER_RETAINER_T / 2),
        screw_y,
        screw_z,
    ) * Box(BUMPER_RETAINER_T, BUMPER_RETAINER_W, BUMPER_RETAINER_W)

    through = (
        Pos(outer_x - x_dir * BUMPER_RETAINER_RECESS_D / 2, screw_y, screw_z)
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(BUMPER_SCREW_D / 2, BUMPER_RETAINER_RECESS_D + 2)
    )
    head = (
        Pos(
            outer_x - x_dir * (BUMPER_RETAINER_SURFACE_INSET + BUMPER_SCREW_HEAD_H / 2),
            screw_y,
            screw_z,
        )
        * Rot(0, 90 * x_dir, 0)
        * Cylinder(BUMPER_SCREW_HEAD_D / 2, BUMPER_SCREW_HEAD_H)
    )

    part = _filleted(retainer, 0.4) - through - head
    if local:
        return Pos(-x_corner, -y_corner, -z_corner) * part
    return part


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

    latch_holes = _latch_insert_holes_ywall(LATCH_BODY_Z)
    bumper_holes = (
        _bumper_insert_holes_endwall(BUMPER_HOLE_INSET, BODY_X / 2, +1)
        + _bumper_insert_holes_endwall(BUMPER_HOLE_INSET, -BODY_X / 2, -1)
    )

    shell = (
        shell
        + _rugged_end_wall_ribs(BODY_Z, RIB_BELT_Z_BODY)
        + _rugged_front_back_ribs(BODY_Z, RIB_BELT_Z_BODY)
        + _latch_pads_ywall(BODY_Z)
    )

    return shell - xr18_cav - cable_cav - grommet - latch_holes - bumper_holes


def body_right(full: "Part | None" = None) -> Part:
    """Right half of body (X >= 0), carrying wall-contained seam keys."""
    b = full if full is not None else body()
    half = Pos(BODY_X / 4, 0, BODY_Z / 2) * Box(
        BODY_X / 2,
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
    half = Pos(-BODY_X / 4, 0, BODY_Z / 2) * Box(
        BODY_X / 2,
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


def lid() -> Part:
    """Lid — local frame: bottom at Z = 0.

    Outer walls match body exterior footprint (BODY_X × BODY_Y).
    Plug hangs from the bottom, slides into body with LID_CLEARANCE gap.
    """
    outer = _filleted(Pos(0, 0, LID_H / 2) * Box(BODY_X, BODY_Y, LID_H), OUTER_FILLET_R)

    plug_x = XR18_CAV_X - 2 * LID_CLEARANCE
    plug_y = BODY_Y - 2 * WALL_T - 2 * LID_CLEARANCE
    inner = Pos(0, 0, LID_WALL_H / 2) * Box(plug_x, plug_y, LID_WALL_H)

    latch_holes = _latch_insert_holes_ywall(LATCH_LID_Z)
    bumper_holes = (
        _bumper_insert_holes_endwall(LID_H - BUMPER_HOLE_INSET, BODY_X / 2, +1)
        + _bumper_insert_holes_endwall(LID_H - BUMPER_HOLE_INSET, -BODY_X / 2, -1)
    )

    outer = (
        outer - _handle_recess()
        + _rugged_end_wall_ribs(LID_H, RIB_BELT_Z_LID)
        + _rugged_front_back_ribs(LID_H, RIB_BELT_Z_LID)
        + _latch_pads_ywall(LID_H)
        + _handle_lugs()
    )

    return outer - inner - latch_holes - bumper_holes


def lid_right(full: "Part | None" = None) -> Part:
    """Right half of lid (X ≥ 0)."""
    ld = full if full is not None else lid()
    half = Pos(BODY_X / 4, 0, LID_H / 2) * Box(
        BODY_X / 2,
        BODY_Y + 2 * _LATCH_FACE_EXTRA + 2,
        LID_H + 2,
    )
    result = ld & half
    for y_c, detent_dir in _LID_SEAM_KEY_SPECS:
        for z_c in SEAM_KEY_ZS_LID:
            result = result + _wall_seam_key(y_c, detent_dir, z_c)
    return result


def lid_left(full: "Part | None" = None) -> Part:
    """Left half of lid (X ≤ 0)."""
    ld = full if full is not None else lid()
    half = Pos(-BODY_X / 4, 0, LID_H / 2) * Box(
        BODY_X / 2,
        BODY_Y + 2 * _LATCH_FACE_EXTRA + 2,
        LID_H + 2,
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
_handle_stowed_location = Location((0, 0, BODY_Z + LID_H - HANDLE_WELL_D))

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
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="snap_test_male",
    )
    inspect(
        _snap_test_female,
        method=FDM(up_axis=(0, 0, 1), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="snap_test_female",
    )
    export_stl(_bl, "outputs/body_left.stl")
    export_stl(_br, "outputs/body_right.stl")
    export_stl(_ll, "outputs/lid_left.stl")
    export_stl(_lr, "outputs/lid_right.stl")
    export_stl(folding_handle(), "outputs/folding_handle.stl")
    export_stl(_snap_test_male, "outputs/snap_test_male.stl")
    export_stl(_snap_test_female, "outputs/snap_test_female.stl")

    for x_dir in (-1, +1):
        for y_dir in (-1, +1):
            export_stl(
                corner_bumper(x_dir, y_dir, -1),
                f"outputs/tpu_bumper_body_{'right' if x_dir > 0 else 'left'}_{'back' if y_dir > 0 else 'front'}.stl",
            )
            export_stl(
                corner_bumper_retainer(x_dir, y_dir, -1),
                f"outputs/bumper_retainer_body_{'right' if x_dir > 0 else 'left'}_{'back' if y_dir > 0 else 'front'}.stl",
            )
            export_stl(
                corner_bumper(x_dir, y_dir, +1),
                f"outputs/tpu_bumper_lid_{'right' if x_dir > 0 else 'left'}_{'back' if y_dir > 0 else 'front'}.stl",
            )
            export_stl(
                corner_bumper_retainer(x_dir, y_dir, +1),
                f"outputs/bumper_retainer_lid_{'right' if x_dir > 0 else 'left'}_{'back' if y_dir > 0 else 'front'}.stl",
            )
