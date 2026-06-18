"""Generate a fit-test pair for the legacy Multiboard wall holders.

The wall coupon is built as a full-height old-style holder wall, then cropped
to one normal clip row. The Multiboard coupon is cropped from the current
thinned retrofit left divider STL, so the pair tests the actual retrofit edge
against the already-printed stiff holder geometry.
"""

from pathlib import Path

from manifold3d import Error, Manifold, Mesh
import numpy as np
import trimesh

import generate_multiboard_divider as divider


ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "outputs"

FLOOR_T = 8.0
WALL_T = 5.5

GRID = 25.0
ROWS = 6
PANEL_H = ROWS * GRID
PANEL_T = 6.4
PANEL_CLR = 0.35
TRACK_BOSS_H = 2.0
PANEL_Z0 = FLOOR_T + TRACK_BOSS_H - 0.45

TEST_EDGE_BORDER = 2.0
TEST_DETENT_ARM_W = 3.5
TEST_DETENT_H = 14.0
TEST_DETENT_LEAD_IN_D = 3.0
TEST_DETENT_OVERLAP = 0.5
TEST_DETENT_ANCHOR = 0.6

SIDE_CLIP_H = 8.0
SIDE_CLIP_ZS = tuple(row * GRID + GRID / 2 for row in range(ROWS))
SLICE_ROW = 2
SLICE_Z_LOCAL = SIDE_CLIP_ZS[SLICE_ROW]
SLICE_Z_C = PANEL_Z0 + SLICE_Z_LOCAL

WALL_W = 24.0
WALL_H = PANEL_Z0 + PANEL_H + 8.0
FLOOR_D = 40.0
SLICE_H = 28.0

MULTIBOARD_SLICE_X = 42.0
MULTIBOARD_SLICE_Y = 28.0


def box_mesh(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> trimesh.Trimesh:
    mesh = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    mesh.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return mesh


def prism_from_xy(
    points: list[tuple[float, float]],
    triangles: list[tuple[int, int, int]],
    height: float,
) -> trimesh.Trimesh:
    """Extrude a simple triangulated XY polygon upward by height."""
    area = 0.0
    for i, point in enumerate(points):
        following = points[(i + 1) % len(points)]
        area += point[0] * following[1] - following[0] * point[1]

    n = len(points)
    vertices = [(x, y, 0.0) for x, y in points] + [
        (x, y, height) for x, y in points
    ]
    faces: list[tuple[int, int, int]] = []
    for tri in triangles:
        bottom = tuple(reversed(tri)) if area > 0 else tri
        top = tuple(index + n for index in tri)
        if area < 0:
            top = tuple(reversed(top))
        faces.append(bottom)
        faces.append(top)

    for i in range(n):
        j = (i + 1) % n
        if area > 0:
            faces.extend([(i, j, j + n), (i, j + n, i + n)])
        else:
            faces.extend([(i, j + n, j), (i, i + n, j + n)])

    mesh = trimesh.Trimesh(
        vertices=np.asarray(vertices, dtype=float),
        faces=np.asarray(faces, dtype=np.int64),
        process=True,
    )
    if not mesh.is_watertight:
        raise RuntimeError("XY prism is not watertight")
    return mesh


def prism_from_yz(
    points: list[tuple[float, float]],
    x0: float,
    x1: float,
) -> trimesh.Trimesh:
    """Extrude a YZ polygon along X."""
    xy_points = [(y, z) for y, z in points]
    triangles = [(0, 1, 2), (0, 2, 3)]
    mesh = prism_from_xy(xy_points, triangles, x1 - x0)
    # prism_from_xy produced axes Y, Z, X-height. Remap to X, Y, Z.
    remapped = mesh.vertices.copy()
    mesh.vertices[:, 0] = remapped[:, 2] + x0
    mesh.vertices[:, 1] = remapped[:, 0]
    mesh.vertices[:, 2] = remapped[:, 1]
    return mesh


def legacy_edge_detent(
    x_dir: int,
    z_c: float,
    wall_face_y: float = 0.0,
    height: float = TEST_DETENT_H,
    engagement_height: "float | None" = None,
) -> trimesh.Trimesh:
    """Old stiff holder profile, matching the original test-snap dimensions."""
    shoulder_y = wall_face_y - TEST_EDGE_BORDER - PANEL_CLR
    tip_y = shoulder_y - TEST_DETENT_LEAD_IN_D
    panel_half = PANEL_T / 2
    arm_inner_x = panel_half + PANEL_CLR
    arm_outer_x = arm_inner_x + TEST_DETENT_ARM_W
    hook_inner_x = panel_half - TEST_DETENT_OVERLAP
    root_y = wall_face_y + TEST_DETENT_ANCHOR
    support_rise = root_y - tip_y
    total_height = (
        support_rise + engagement_height
        if engagement_height is not None
        else height
    )

    def sx(x: float) -> float:
        return x_dir * x

    profile_xy = [
        (sx(arm_inner_x), root_y),
        (sx(arm_outer_x), root_y),
        (sx(arm_outer_x), tip_y),
        (sx(arm_inner_x), tip_y),
        (sx(hook_inner_x), shoulder_y),
        (sx(arm_inner_x), shoulder_y),
    ]
    # Arm plus triangular inward barb. Point 5 lies on the arm's inner edge, so
    # split the arm triangles there instead of leaving a T-junction.
    profile_tris = [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5)]
    detent = prism_from_xy(profile_xy, profile_tris, height)

    x_span = 2 * (arm_outer_x + 1.0)
    placement_z = z_c
    if engagement_height is not None:
        height = total_height
        placement_z = z_c - support_rise / 2
    support = prism_from_yz(
        [
            (root_y, 0.0),
            (root_y, height),
            (tip_y, height),
            (tip_y, support_rise),
        ],
        -x_span / 2,
        x_span / 2,
    )
    detent = trimesh.boolean.intersection([detent, support], engine="manifold")
    detent.apply_translation([0.0, 0.0, placement_z - height / 2])
    return detent


def full_legacy_wall() -> trimesh.Trimesh:
    wall = box_mesh(-WALL_W / 2, WALL_W / 2, 0.0, WALL_T, 0.0, WALL_H)
    floor = box_mesh(-WALL_W / 2, WALL_W / 2, -FLOOR_D, 0.0, 0.0, FLOOR_T)
    parts = [wall, floor]
    for z_local in SIDE_CLIP_ZS:
        for x_dir in (-1, 1):
            parts.append(
                legacy_edge_detent(
                    x_dir,
                    PANEL_Z0 + z_local,
                    engagement_height=SIDE_CLIP_H,
                )
            )
    full = trimesh.boolean.union(parts, engine="manifold")
    _check_single_solid("full legacy wall", full)
    return full


def _check_single_solid(label: str, mesh: trimesh.Trimesh) -> None:
    manifold = Manifold(
        mesh=Mesh(
            vert_properties=np.asarray(mesh.vertices, dtype=np.float32),
            tri_verts=np.asarray(mesh.faces, dtype=np.uint32),
        )
    )
    if manifold.status() != Error.NoError:
        raise RuntimeError(f"{label} is not a valid manifold: {manifold.status()}")
    solids = [part for part in manifold.decompose() if part.volume() > 0.01]
    if len(solids) != 1:
        raise RuntimeError(f"{label} has {len(solids)} positive solids")


def centered_for_print(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    result = mesh.copy()
    result.apply_translation(
        [
            -result.bounding_box.centroid[0],
            -result.bounding_box.centroid[1],
            -float(result.bounds[0, 2]),
        ]
    )
    return result


def wall_slice() -> trimesh.Trimesh:
    z0 = SLICE_Z_C - SLICE_H / 2
    z1 = SLICE_Z_C + SLICE_H / 2
    keep = box_mesh(
        -WALL_W / 2,
        WALL_W / 2,
        -FLOOR_D,
        WALL_T + 1.0,
        z0,
        z1,
    )
    sliced = trimesh.boolean.intersection([full_legacy_wall(), keep], engine="manifold")
    _check_single_solid("legacy wall slice", sliced)
    return centered_for_print(sliced)


def multiboard_slice() -> trimesh.Trimesh:
    left: list[trimesh.Trimesh] = []
    for mesh in divider.component_instances() + divider.border_instances():
        if mesh.bounding_box.centroid[0] < 0.0:
            left.append(mesh)

    x_min = -divider.PANEL_W / 2
    left_panel = divider.fuse_and_trim(left, x_min=x_min)
    left_all = trimesh.boolean.union(
        [
            left_panel,
            divider.flat_panel_runner(
                -divider.PANEL_W / 2 + divider.RUNNER_END_MARGIN,
                0.0,
            ),
        ],
        engine="manifold",
    )
    left_all = divider.shave_left_outer_border_for_legacy_tabs(left_all)

    cutter = box_mesh(
        x_min - 1.0,
        x_min + MULTIBOARD_SLICE_X,
        SLICE_Z_LOCAL - MULTIBOARD_SLICE_Y / 2,
        SLICE_Z_LOCAL + MULTIBOARD_SLICE_Y / 2,
        float(left_all.bounds[0, 2]) - 1.0,
        float(left_all.bounds[1, 2]) + 1.0,
    )
    sliced = trimesh.boolean.intersection([left_all, cutter], engine="manifold")
    _check_single_solid("multiboard slice", sliced)
    return centered_for_print(sliced)


def export_mesh(name: str, mesh: trimesh.Trimesh) -> None:
    out = OUT_DIR / name
    mesh.export(out)
    print(f"wrote {out}")
    print("  extents", [round(float(v), 2) for v in mesh.extents])
    print("  bounds ", [[round(float(v), 2) for v in row] for row in mesh.bounds])
    print("  faces", len(mesh.faces))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    export_mesh("legacy_wall_holder_slice.stl", wall_slice())
    export_mesh("multiboard_divider_left_slice.stl", multiboard_slice())


if __name__ == "__main__":
    main()
