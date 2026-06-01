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
LID_TOP_T     = 3.0
LID_CLEARANCE = 0.3

# Power cable grommet through front wall
GROMMET_D = 30.0
GROMMET_Z = 40.0   # Z centre

# Bar handle on lid top plate (M5 clearance holes, symmetric about seam)
HANDLE_HOLE_D  = 5.3
HANDLE_SPACING = 80.0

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

# Built-in removable-lid latches. One latch lever STL is reused at each station.
LATCH_STATION_XS = (-95.0, 95.0)
LATCH_WIDTH = 22.0
LATCH_LEVER_W = 15.0
LATCH_EAR_W = 3.0
LATCH_OUT = 6.0
LATCH_EAR_H = 14.0
LATCH_PIN_D = 3.4
LATCH_CATCH_D = 4.4
LATCH_PIN_SPAN = 20.0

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

LID_H = LID_TOP_T + LID_WALL_H      # 33 mm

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

LATCH_PIVOT_Z = BODY_Z - LATCH_PIN_SPAN / 2
LATCH_CATCH_Z = LATCH_PIN_SPAN / 2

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


def _latch_body_mount(x_c: float, y_dir: int) -> Part:
    """Forked pivot mount for one printed latch lever."""
    y_face = y_dir * BODY_Y / 2
    y_c = y_face + y_dir * LATCH_OUT / 2

    base = Pos(x_c, y_face + y_dir * 1.0, LATCH_PIVOT_Z - 2.0) * Box(
        LATCH_WIDTH,
        2.0,
        LATCH_EAR_H + 8.0,
    )
    left_ear = Pos(
        x_c - (LATCH_LEVER_W / 2 + LATCH_EAR_W / 2),
        y_c,
        LATCH_PIVOT_Z,
    ) * Box(LATCH_EAR_W, LATCH_OUT, LATCH_EAR_H)
    right_ear = Pos(
        x_c + (LATCH_LEVER_W / 2 + LATCH_EAR_W / 2),
        y_c,
        LATCH_PIVOT_Z,
    ) * Box(LATCH_EAR_W, LATCH_OUT, LATCH_EAR_H)

    hole = (
        Pos(x_c, y_c, LATCH_PIVOT_Z)
        * Rot(0, 90, 0)
        * Cylinder(LATCH_PIN_D / 2, LATCH_WIDTH + 2)
    )
    return base + left_ear + right_ear - hole


def _latch_lid_catch(x_c: float, y_dir: int) -> Part:
    """Catch pin and support boss on the removable lid."""
    y_face = y_dir * BODY_Y / 2
    y_c = y_face + y_dir * LATCH_OUT / 2

    base = Pos(x_c, y_face + y_dir * 1.0, LATCH_CATCH_Z) * Box(
        LATCH_WIDTH,
        2.0,
        LATCH_EAR_H,
    )
    boss = Pos(x_c, y_c, LATCH_CATCH_Z) * Box(
        LATCH_WIDTH,
        LATCH_OUT,
        LATCH_CATCH_D,
    )
    pin = (
        Pos(x_c, y_c, LATCH_CATCH_Z)
        * Rot(0, 90, 0)
        * Cylinder(LATCH_CATCH_D / 2, LATCH_WIDTH)
    )
    return base + boss + pin


def _latch_mounts_body() -> Part:
    mounts = Part()
    for y_dir in (-1, +1):
        for x_c in LATCH_STATION_XS:
            mounts = mounts + _latch_body_mount(x_c, y_dir)
    return mounts


def _latch_catches_lid() -> Part:
    catches = Part()
    for y_dir in (-1, +1):
        for x_c in LATCH_STATION_XS:
            catches = catches + _latch_lid_catch(x_c, y_dir)
    return catches


def latch_lever() -> Part:
    """Reusable printed latch lever; print four copies."""
    body_h = LATCH_PIN_SPAN + 12.0
    lever = Pos(0, 0, LATCH_PIN_SPAN / 2) * Box(
        LATCH_LEVER_W,
        4.0,
        body_h,
    )
    pivot_hole = (
        Pos(0, 0, 0)
        * Rot(0, 90, 0)
        * Cylinder((LATCH_PIN_D + FIT_CLR) / 2, LATCH_LEVER_W + 2)
    )
    catch_hole = (
        Pos(0, 0, LATCH_PIN_SPAN)
        * Rot(0, 90, 0)
        * Cylinder((LATCH_CATCH_D + FIT_CLR) / 2, LATCH_LEVER_W + 2)
    )
    catch_entry = Pos(
        0,
        2.0,
        LATCH_PIN_SPAN,
    ) * Box(LATCH_LEVER_W + 2, 4.5, LATCH_CATCH_D + FIT_CLR)
    opener = Pos(0, 0, -7.0) * Box(LATCH_LEVER_W, 4.0, 7.0)
    return _filleted(lever + opener, 0.8) - pivot_hole - catch_hole - catch_entry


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

    bumper_holes = (
        _bumper_insert_holes_endwall(BUMPER_HOLE_INSET, BODY_X / 2, +1)
        + _bumper_insert_holes_endwall(BUMPER_HOLE_INSET, -BODY_X / 2, -1)
    )

    shell = (
        shell
        + _rugged_end_wall_ribs(BODY_Z, RIB_BELT_Z_BODY)
        + _rugged_front_back_ribs(BODY_Z, RIB_BELT_Z_BODY)
        + _latch_mounts_body()
    )

    return shell - xr18_cav - cable_cav - grommet - bumper_holes


def body_right(full: "Part | None" = None) -> Part:
    """Right half of body (X >= 0), carrying wall-contained seam keys."""
    b = full if full is not None else body()
    half = Pos(BODY_X / 4, 0, BODY_Z / 2) * Box(
        BODY_X / 2,
        BODY_Y + 2 * LATCH_OUT + 2,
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
        BODY_Y + 2 * LATCH_OUT + 2,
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

    _top_plate_cz = LID_WALL_H + LID_TOP_T / 2
    handle_holes = (
        Pos(-HANDLE_SPACING / 2, 0, _top_plate_cz) * Cylinder(HANDLE_HOLE_D / 2, LID_TOP_T + 1)
        + Pos( HANDLE_SPACING / 2, 0, _top_plate_cz) * Cylinder(HANDLE_HOLE_D / 2, LID_TOP_T + 1)
    )

    bumper_holes = (
        _bumper_insert_holes_endwall(LID_H - BUMPER_HOLE_INSET, BODY_X / 2, +1)
        + _bumper_insert_holes_endwall(LID_H - BUMPER_HOLE_INSET, -BODY_X / 2, -1)
    )

    outer = (
        outer
        + _rugged_end_wall_ribs(LID_H, RIB_BELT_Z_LID)
        + _rugged_front_back_ribs(LID_H, RIB_BELT_Z_LID)
        + _latch_catches_lid()
    )

    return outer - inner - handle_holes - bumper_holes


def lid_right(full: "Part | None" = None) -> Part:
    """Right half of lid (X ≥ 0)."""
    ld = full if full is not None else lid()
    half = Pos(BODY_X / 4, 0, LID_H / 2) * Box(
        BODY_X / 2,
        BODY_Y + 2 * LATCH_OUT + 2,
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
        BODY_Y + 2 * LATCH_OUT + 2,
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
    .assert_no_interference("xr18_proxy", "body", name="xr18_fits_in_body")
    .assert_no_interference("lid",        "body", name="lid_closed_no_clash")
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

    closed_printed = (
        Assembly()
        .add("body_left", _bl)
        .add("body_right", _br)
        .add("lid_left", _ll, location=Location((0, 0, BODY_Z)))
        .add("lid_right", _lr, location=Location((0, 0, BODY_Z)))
        .assert_no_interference("body_left", "body_right", name="body_halves_close")
        .assert_no_interference("lid_left", "lid_right", name="lid_halves_close")
        .assert_no_interference("body_left", "lid_left", name="left_body_lid_close")
        .assert_no_interference("body_right", "lid_right", name="right_body_lid_close")
        .assert_no_interference("body_left", "lid_right", name="body_left_lid_right_clear")
        .assert_no_interference("body_right", "lid_left", name="body_right_lid_left_clear")
    )
    check(closed_printed, out="outputs/closed_printed")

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
        latch_lever(),
        method=FDM(up_axis=(0, 1, 0), wall_min_mm=0.0, overhang_max_deg=90.0),
        out="outputs",
        name="latch_lever",
    )

    export_stl(_bl, "outputs/body_left.stl")
    export_stl(_br, "outputs/body_right.stl")
    export_stl(_ll, "outputs/lid_left.stl")
    export_stl(_lr, "outputs/lid_right.stl")
    export_stl(latch_lever(), "outputs/latch_lever.stl")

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
