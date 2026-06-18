"""Generate Multiboard inserts for the XR18 case divider wall.

The inserts use the official Multiboard remixing component STLs in
vendor/multiboard/ and are split into left/right panels so they fit the print
bed. Partial outer cells are trimmed to the exact cavity width using boolean
operations (manifold3d). The original 350 mm floor runners and wall-tab
engagement locations are retained, while the Multiboard field and its finished
outer borders extend to the 371.1 mm cavity width. The right panel subtracts
the cable passthrough.
"""

from pathlib import Path

from manifold3d import Error, Manifold, Mesh
import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor" / "multiboard"
OUT_DIR = ROOT / "outputs"

GRID = 25.0
BASE_COLS = 14
SOURCE_COLS = BASE_COLS + 2
ROWS = 6

XR18_W = 333.0
FOAM_T = 19.05
END_WALL_T = 6.0
FLOOR_T = 8.0
CABLE_PASS_W = 50.8
CABLE_PASS_H = 50.8
CABLE_PASS_Z0 = FLOOR_T

XR18_CAV_X = XR18_W + 2 * FOAM_T
BODY_X = XR18_CAV_X + 2 * END_WALL_T
CABLE_PASS_X = BODY_X / 2 - END_WALL_T - CABLE_PASS_W / 2

SOURCE_FIELD_W = SOURCE_COLS * GRID
TRACK_PANEL_W = BASE_COLS * GRID
PANEL_W = XR18_CAV_X
EDGE_EXTENSION = (PANEL_W - TRACK_PANEL_W) / 2
PANEL_H = ROWS * GRID
PANEL_T = 6.4
BORDER_W = 2.0
LEFT_RETROFIT_RELIEF_W = BORDER_W + 0.4
LEFT_RETROFIT_RELIEF_D = 0.5
TEST_BRIDGE_W = 4.0
Y_SLOT_D = 6.4
Y_SLOT_NECK_W = 3.6
Y_SLOT_CLR = 0.35
TRACK_BOSS_H = 2.0
RUNNER_END_MARGIN = 2.0
PANEL_Z0 = FLOOR_T + TRACK_BOSS_H - 0.45
PANEL_CLR = 0.35
TAB_LEAD_IN_D = 3.0
TAB_ANCHOR = 0.6
TAB_ENGAGEMENT_H = 8.0
TAB_SOURCE_H = 14.0
TAB_PRELOAD = 0.3
PAD_OVERLAP = 0.1  # top pads embed into their bridge to ensure mesh connectivity
TAB_PRELOAD_H = 1.0
CORRECTED_GRIP_H = 4.0
SIDE_CLIP_ZS = tuple(row * GRID + GRID / 2 for row in range(ROWS))
TOP_CLIP_Z = PANEL_H - 1.4

assert BASE_COLS % 2 == 0, "Divider split must remain between grid columns"
assert SOURCE_FIELD_W > PANEL_W
assert 0.0 < EDGE_EXTENSION < GRID


def component_instances(
    cols: int = SOURCE_COLS,
    rows: int = ROWS,
) -> list[trimesh.Trimesh]:
    multihole = trimesh.load(VENDOR / "Tile Multihole Component.stl", force="mesh")
    peg = trimesh.load(VENDOR / "Tile Pegboard Hole Component.stl", force="mesh")

    meshes: list[trimesh.Trimesh] = []
    for x in range(1, cols + 1):
        for y in range(1, rows + 1):
            mesh = multihole.copy()
            mesh.apply_translation([GRID * x, GRID * y, 0])
            meshes.append(mesh)

    for x in range(1, cols):
        for y in range(1, rows):
            mesh = peg.copy()
            mesh.apply_translation([GRID * x, GRID * y, 0])
            meshes.append(mesh)

    field = trimesh.util.concatenate(meshes)
    shift = np.array([-field.bounding_box.centroid[0], -field.bounds[0, 1], 0])
    for mesh in meshes:
        mesh.apply_translation(shift)
    return meshes


def box(x0: float, x1: float, y0: float, y1: float) -> trimesh.Trimesh:
    mesh = trimesh.creation.box(extents=(x1 - x0, y1 - y0, PANEL_T))
    mesh.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, PANEL_T / 2))
    return mesh


def upright(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Rotate flat Multiboard geometry into installed divider orientation.

    Source component axes are X=width, Y=panel height, Z=thickness. Installed
    axes are X=width, Y=thickness/depth, Z=height.
    """
    result = mesh.copy()
    result.apply_transform(
        np.array(
            [
                [1, 0, 0, 0],
                [0, 0, 1, 0],
                [0, 1, 0, 0],
                [0, 0, 0, 1],
            ],
            dtype=float,
        )
    )
    return result


def upright_test(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Rotate flat Multiboard geometry for the L-shaped slot test.

    The test coupon shows the panel end-on: source X becomes slide depth Y,
    source Y becomes height Z, and source Z becomes panel thickness X.
    """
    result = mesh.copy()
    result.apply_transform(
        np.array(
            [
                [0, 0, 1, 0],
                [1, 0, 0, 0],
                [0, 1, 0, 0],
                [0, 0, 0, 1],
            ],
            dtype=float,
        )
    )
    return result


def upright_box(x0: float, x1: float, z0: float, z1: float) -> trimesh.Trimesh:
    return upright(box(x0, x1, z0, z1))


def upright_test_box(y0: float, y1: float, z0: float, z1: float) -> trimesh.Trimesh:
    return upright_test(box(y0, y1, z0, z1))


def test_border_connectors(x_min: float, x_max: float, y_min: float) -> list[trimesh.Trimesh]:
    """Small tabs connecting the thin test frame to adjacent Multiboard cells."""
    connectors: list[trimesh.Trimesh] = []
    for y_c in (18.5, 43.5):
        connectors.append(
            box(x_min + BORDER_W, -25.0, y_c - TEST_BRIDGE_W / 2, y_c + TEST_BRIDGE_W / 2)
        )
        connectors.append(
            box(25.0, x_max - BORDER_W, y_c - TEST_BRIDGE_W / 2, y_c + TEST_BRIDGE_W / 2)
        )
    for x_c in (-12.5, 12.5):
        connectors.append(
            box(x_c - TEST_BRIDGE_W / 2, x_c + TEST_BRIDGE_W / 2, y_min + BORDER_W, 6.0)
        )
    return connectors


def runner_profile() -> tuple[np.ndarray, np.ndarray]:
    """Triangulated captured-runner profile matching the Build123d floor slot."""
    bulb_r = (Y_SLOT_D - 2 * Y_SLOT_CLR) / 2
    stem_w = Y_SLOT_NECK_W - 2 * Y_SLOT_CLR
    center_z = -3.2
    top_z = 0.8
    half_stem = stem_w / 2
    theta = float(np.arccos(half_stem / bulb_r))

    profile: list[tuple[float, float]] = [
        (-half_stem, top_z),
        (half_stem, top_z),
        (half_stem, center_z + bulb_r * np.sin(theta)),
    ]
    for angle in np.linspace(theta, -np.pi - theta, 30)[1:]:
        profile.append((bulb_r * np.cos(angle), center_z + bulb_r * np.sin(angle)))

    # The profile is star-shaped around the bulb center, including the narrow
    # stem, so a center fan triangulates it without an external polygon library.
    verts = np.array([(0.0, center_z), *profile])
    boundary_area = sum(
        profile[i][0] * profile[(i + 1) % len(profile)][1]
        - profile[(i + 1) % len(profile)][0] * profile[i][1]
        for i in range(len(profile))
    )
    faces: list[list[int]] = []
    for index in range(len(profile)):
        current = index + 1
        following = (index + 1) % len(profile) + 1
        face = [0, current, following]
        faces.append(face if boundary_area > 0 else list(reversed(face)))

    return verts, np.array(faces)


def runner_mesh(length: float, y0: float = 0.0) -> trimesh.Trimesh:
    """Positive bulb runner along the bottom of the upright test panel."""
    verts, faces = runner_profile()
    transform = np.array(
        [
            [1, 0, 0, 0],
            [0, 0, 1, y0],
            [0, 1, 0, 0],
            [0, 0, 0, 1],
        ],
        dtype=float,
    )
    mesh = trimesh.creation.extrude_triangulation(
        verts,
        faces,
        height=length,
        transform=transform,
    )
    if not mesh.is_watertight:
        raise RuntimeError("runner mesh is not watertight")
    return mesh


def flat_panel_runner(x0: float, x1: float) -> trimesh.Trimesh:
    """Runner along a flat panel's bottom edge, ready for installed rotation."""
    verts, faces = runner_profile()
    transform = np.array(
        [
            [0, 0, 1, x0],
            [0, 1, 0, 0],
            [1, 0, 0, PANEL_T / 2],
            [0, 0, 0, 1],
        ],
        dtype=float,
    )
    mesh = trimesh.creation.extrude_triangulation(
        verts,
        faces,
        height=x1 - x0,
        transform=transform,
    )
    if not mesh.is_watertight:
        raise RuntimeError("flat panel runner mesh is not watertight")
    return mesh


def border_instances() -> list[trimesh.Trimesh]:
    x_min = -PANEL_W / 2
    x_mid = 0.0
    x_max = PANEL_W / 2
    y_min = 0.0
    y_max = PANEL_H
    pass_x0 = CABLE_PASS_X - CABLE_PASS_W / 2
    pass_x1 = CABLE_PASS_X + CABLE_PASS_W / 2
    pass_y1 = min(PANEL_H, max(0.0, CABLE_PASS_Z0 + CABLE_PASS_H - PANEL_Z0))

    borders = [
        # Finished outer side borders are at the cavity walls, not at the old
        # 350 mm track endpoints. The center split remains unbordered so the two
        # Multiboard panels retain their normal mating geometry.
        box(x_min, x_min + BORDER_W, y_min, y_max),
        box(x_max - BORDER_W, x_max, y_min, y_max),
        box(x_min, x_mid, y_min, y_min + BORDER_W),
        box(x_min, x_mid, y_max - BORDER_W, y_max),
        box(x_mid, x_max, y_max - BORDER_W, y_max),
    ]

    # The right bottom border is interrupted by the cable passthrough.
    if pass_x0 > x_mid:
        borders.append(box(x_mid, pass_x0, y_min, y_min + BORDER_W))
    if pass_x1 < x_max:
        borders.append(box(pass_x1, x_max, y_min, y_min + BORDER_W))

    return borders


def _tab_support_rise() -> float:
    return (
        EDGE_EXTENSION
        + BORDER_W
        + PANEL_CLR
        + TAB_LEAD_IN_D
        + TAB_ANCHOR
    )


def _tab_barb_band(z_local: float, end_dir: int) -> tuple[float, float]:
    """Panel-local Z band engaged by the tab barb on one box half."""
    if end_dir < 0:
        grip_height = (
            2.0
            if z_local == TOP_CLIP_Z
            else CORRECTED_GRIP_H
        )
        return z_local - grip_height / 2, z_local + grip_height / 2

    support_rise = _tab_support_rise()
    support_height = support_rise + TAB_ENGAGEMENT_H
    barb_top = z_local - support_rise / 2 - support_height / 2 + TAB_SOURCE_H
    return barb_top - TAB_PRELOAD_H, barb_top


def _tab_station_enabled(z_local: float, end_dir: int) -> bool:
    """Whether the corresponding wall tab exists above the cable pass."""
    if end_dir < 0:
        return True

    support_rise = _tab_support_rise()
    support_height = support_rise + TAB_ENGAGEMENT_H
    tab_bottom = z_local - support_rise / 2 - support_height / 2
    pass_top = CABLE_PASS_Z0 + CABLE_PASS_H
    return PANEL_Z0 + max(0.0, tab_bottom) >= pass_top


def tab_capture_bridges(end_dir: int) -> list[trimesh.Trimesh]:
    """Connected local grip surfaces at the original wall-tab engagement line.

    The wall tabs were generated for the original 350 mm panel, so their barbs
    still land at X=+/-175 mm. A full-height rail there looked like the old
    border had never moved. Instead, each tab gets a short crossbar that joins
    the true outer border to a local 2 mm-wide capture surface. The crossbar
    fits between the two face-mounted tab arms.
    """
    old_edge = end_dir * TRACK_PANEL_W / 2
    if end_dir < 0:
        rail_x0, rail_x1 = old_edge, old_edge + BORDER_W
        bridge_x0, bridge_x1 = -PANEL_W / 2, rail_x1
    else:
        rail_x0, rail_x1 = old_edge - BORDER_W, old_edge
        bridge_x0, bridge_x1 = rail_x0, PANEL_W / 2

    pass_y1 = min(
        PANEL_H,
        max(0.0, CABLE_PASS_Z0 + CABLE_PASS_H - PANEL_Z0),
    )
    rail_y0 = pass_y1 if end_dir > 0 else 0.0
    meshes: list[trimesh.Trimesh] = []

    for z_local in (*SIDE_CLIP_ZS, TOP_CLIP_Z):
        if not _tab_station_enabled(z_local, end_dir):
            continue
        pad_y0, pad_y1 = _tab_barb_band(z_local, end_dir)
        pad_y0 = max(rail_y0, pad_y0)
        pad_y1 = min(PANEL_H, pad_y1)
        if pad_y1 <= pad_y0:
            continue

        # This full-thickness bridge both supports the localized capture area
        # and positively connects it to the new outer border.
        meshes.append(box(bridge_x0, bridge_x1, pad_y0, pad_y1))

        # Keep preload on only the upward print face. Pads on both faces lifted
        # the entire panel off the build plate by 0.2 mm when printed flat.
        pad = trimesh.creation.box(
            extents=(
                rail_x1 - rail_x0,
                pad_y1 - pad_y0,
                TAB_PRELOAD,
            )
        )
        pad.apply_translation(
            (
                (rail_x0 + rail_x1) / 2,
                (pad_y0 + pad_y1) / 2,
                PANEL_T + TAB_PRELOAD / 2 - PAD_OVERLAP,
            )
        )
        meshes.append(pad)

    return meshes


def _manifold_box(x0: float, x1: float, y0: float, y1: float,
                   z0: float, z1: float) -> trimesh.Trimesh:
    """Axis-aligned box as a trimesh for boolean operations."""
    b = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return b


def shave_left_outer_border_for_legacy_tabs(panel: trimesh.Trimesh) -> trimesh.Trimesh:
    """Thin the unprinted left divider edge for the already-too-stiff box tabs.

    This is a retrofit for the current physical box, not the ideal future
    interface. It removes material only from the upward print face of the left
    outer side strip, preserving a flat print base and the full panel outline.
    """
    x0 = -PANEL_W / 2
    margin = 1.0
    relief = _manifold_box(
        x0 - margin,
        x0 + LEFT_RETROFIT_RELIEF_W,
        -margin,
        PANEL_H + margin,
        PANEL_T - LEFT_RETROFIT_RELIEF_D,
        PANEL_T + margin,
    )
    return trimesh.boolean.difference([panel, relief], engine="manifold")


def fuse_and_trim(
    meshes: list[trimesh.Trimesh],
    *,
    x_min: "float | None" = None,
    x_max: "float | None" = None,
    cut_boxes: tuple[tuple[float, float, float, float], ...] = (),
) -> trimesh.Trimesh:
    """Boolean-union all meshes, trim to bounds, and subtract cut boxes.

    Uses the manifold engine for fast boolean operations.
    """
    # Filter out meshes entirely outside the keep region.
    kept = []
    for m in meshes:
        if x_min is not None and m.bounds[1, 0] <= x_min:
            continue
        if x_max is not None and m.bounds[0, 0] >= x_max:
            continue
        kept.append(m)

    # Union all tiles into one connected solid.
    panel = trimesh.boolean.union(kept, engine="manifold")

    # Intersect with the keep region to trim partial edge cells.
    y0, z0 = float(panel.bounds[0, 1]), float(panel.bounds[0, 2])
    y1, z1 = float(panel.bounds[1, 1]), float(panel.bounds[1, 2])
    margin = 1.0
    clip_x0 = x_min if x_min is not None else float(panel.bounds[0, 0]) - margin
    clip_x1 = x_max if x_max is not None else float(panel.bounds[1, 0]) + margin
    clip_box = _manifold_box(clip_x0, clip_x1, y0 - margin, y1 + margin,
                             z0 - margin, z1 + margin)
    panel = trimesh.boolean.intersection([panel, clip_box], engine="manifold")

    # Subtract cut boxes (tab clearance windows, cable passthrough).
    for cut_x0, cut_x1, cut_y0, cut_y1 in cut_boxes:
        cut = _manifold_box(cut_x0, cut_x1, cut_y0, cut_y1,
                            z0 - margin, z1 + margin)
        panel = trimesh.boolean.difference([panel, cut], engine="manifold")

    return panel


def _check_z_connectivity(label: str, meshes: list[trimesh.Trimesh]) -> None:
    """Raise if any mesh has no Z overlap with the panel body [0, PANEL_T].

    A feature entirely below Z=0 or entirely above Z=PANEL_T will become a
    disconnected floating body in the exported STL. Any such feature is a bug.
    """
    for i, mesh in enumerate(meshes):
        lo = float(mesh.bounds[0, 2])
        hi = float(mesh.bounds[1, 2])
        if hi <= 1e-3 or lo >= PANEL_T - 1e-3:
            raise RuntimeError(
                f"{label} feature[{i}]: Z [{lo:.3f}, {hi:.3f}] does not overlap "
                f"panel body Z [0, {PANEL_T}] — this is a floating region"
            )


def _check_single_printable_solid(
    label: str,
    panel: trimesh.Trimesh,
) -> None:
    """Require one positive-volume solid after all booleans are complete."""
    manifold = Manifold(
        mesh=Mesh(
            vert_properties=np.asarray(panel.vertices, dtype=np.float32),
            tri_verts=np.asarray(panel.faces, dtype=np.uint32),
        )
    )
    if manifold.status() != Error.NoError:
        raise RuntimeError(
            f"{label} is not a valid manifold: {manifold.status()}"
        )

    positive_solids = [
        component
        for component in manifold.decompose()
        if component.volume() > 0.01
    ]
    if len(positive_solids) != 1:
        volumes = [round(component.volume(), 3) for component in positive_solids]
        raise RuntimeError(
            f"{label} has {len(positive_solids)} positive printable solids "
            f"instead of one: {volumes}"
        )


def export_panel(name: str, meshes: list[trimesh.Trimesh]) -> None:
    panel = trimesh.util.concatenate(meshes)
    panel.merge_vertices()
    # Center each exported STL on its own footprint for easier slicer placement.
    panel.apply_translation([-panel.bounding_box.centroid[0], -panel.bounding_box.centroid[1], 0])
    if panel.bounds[0, 2] < 0:
        panel.apply_translation([0, 0, -panel.bounds[0, 2]])
    out = OUT_DIR / name
    panel.export(out)
    print(f"wrote {out}")
    print("  extents", [round(float(v), 2) for v in panel.extents])
    print("  bounds ", [[round(float(v), 2) for v in row] for row in panel.bounds])
    print("  faces", len(panel.faces))


def export_insert_test() -> None:
    width = 64.0
    height = 62.0
    x_min = -width / 2
    x_max = width / 2
    y_min = 0.0
    y_max = height
    meshes = component_instances(cols=2, rows=2)
    field = trimesh.util.concatenate(meshes)
    shift = np.array([-field.bounding_box.centroid[0], 6.0 - field.bounds[0, 1], 0])
    for mesh in meshes:
        mesh.apply_translation(shift)
    meshes = [upright_test(mesh) for mesh in meshes]
    meshes.extend(
        [
            upright_test_box(x_min, x_min + BORDER_W, y_min, y_max),
            upright_test_box(x_max - BORDER_W, x_max, y_min, y_max),
            upright_test_box(x_min, x_max, y_min, y_min + BORDER_W),
        ]
        + [upright_test(mesh) for mesh in test_border_connectors(x_min, x_max, y_min)]
    )
    panel = trimesh.util.concatenate(meshes)
    x_mid = (panel.bounds[0, 0] + panel.bounds[1, 0]) / 2
    for mesh in meshes:
        mesh.apply_translation([-x_mid, 0, 0])
    meshes.append(runner_mesh(width - 4.0, y0=x_min + 2.0))
    export_panel("divider_multiboard_insert_test.stl", meshes)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    left: list[trimesh.Trimesh] = []
    right: list[trimesh.Trimesh] = []

    for mesh in component_instances() + border_instances():
        if mesh.bounding_box.centroid[0] < 0.0:
            left.append(mesh)
        else:
            right.append(mesh)

    x_min = -PANEL_W / 2
    x_max = PANEL_W / 2
    pass_x0 = CABLE_PASS_X - CABLE_PASS_W / 2

    # Cable passthrough cut box in panel-local coordinates.
    pass_cut = (
        CABLE_PASS_X - CABLE_PASS_W / 2,
        CABLE_PASS_X + CABLE_PASS_W / 2,
        max(0.0, CABLE_PASS_Z0 - PANEL_Z0),
        min(PANEL_H, CABLE_PASS_Z0 + CABLE_PASS_H - PANEL_Z0),
    )

    # Boolean-union all tiles and borders, then trim edges and subtract cuts.
    left_panel = fuse_and_trim(
        left,
        x_min=x_min,
    )
    right_panel = fuse_and_trim(
        right,
        x_max=x_max,
        cut_boxes=(pass_cut,),
    )

    # Attach features that are not part of the multiboard field:
    # runners and localized tab-capture bridges. These are unioned with the
    # trimmed panel.
    left_extras = [
        flat_panel_runner(-PANEL_W / 2 + RUNNER_END_MARGIN, 0.0),
    ]
    right_extras = [
        flat_panel_runner(0.0, pass_x0 - RUNNER_END_MARGIN),
        *tab_capture_bridges(+1),
    ]
    _check_z_connectivity("left extras", left_extras)
    _check_z_connectivity("right extras", right_extras)

    left_all = trimesh.boolean.union(
        [left_panel] + left_extras, engine="manifold",
    )
    left_all = shave_left_outer_border_for_legacy_tabs(left_all)
    right_all = trimesh.boolean.union(
        [right_panel] + right_extras, engine="manifold",
    )
    _check_single_printable_solid("left divider", left_all)
    _check_single_printable_solid("right divider", right_all)
    for label, panel in (("left divider", left_all), ("right divider", right_all)):
        if abs(float(panel.bounds[0, 2])) > 1e-4:
            raise RuntimeError(
                f"{label} does not have a flat Z=0 print base: "
                f"minimum Z is {panel.bounds[0, 2]:.3f}"
            )

    export_panel("multiboard_divider_left.stl", [left_all])
    export_panel("multiboard_divider_right.stl", [right_all])
    export_insert_test()


if __name__ == "__main__":
    main()
