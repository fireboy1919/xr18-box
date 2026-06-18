"""Add captive pivot heads to the assembled 12 mm toggle latch STL."""

from __future__ import annotations

from pathlib import Path
import warnings

import numpy as np
import trimesh


SOURCE = Path("Latch 12mm_together.stl")
OUTPUT_DIR = Path("outputs")
ASSEMBLY_OUTPUT = OUTPUT_DIR / "Latch 12mm_print_in_place.stl"
INNER_OUTPUT = OUTPUT_DIR / "Latch 12mm_inner_captive.stl"

# Dimensions measured from Latch 12mm_together.stl.
PIVOT_X = 98.818
PIVOT_Z = 5.706
LEFT_RING_OUTER_Y = 180.221
LEFT_RING_INNER_Y = 182.221
RIGHT_RING_INNER_Y = 195.621
RIGHT_RING_OUTER_Y = 197.623
LEFT_STUB_TIP_Y = 179.195
RIGHT_STUB_TIP_Y = 197.595
LEFT_INNER_ARM_FACE_Y = 181.895
RIGHT_INNER_ARM_FACE_Y = 194.895
STUB_SHOULDER_RADIUS = 2.325

# Print-in-place retention parameters.
INNER_Y_SHIFT = 0.526
AXIAL_CLEARANCE = 0.30
RADIAL_CLEARANCE = 0.30
PIVOT_BORE_RADIUS = STUB_SHOULDER_RADIUS + RADIAL_CLEARANCE
HEAD_RADIUS = 4.00
HEAD_THICKNESS = 1.20
NECK_RADIUS = 1.75
NECK_OVERLAP = 0.12
CYLINDER_SECTIONS = 96
TEARDROP_ARC_SECTIONS = 64


def split_connected_shells(mesh: trimesh.Trimesh) -> list[trimesh.Trimesh]:
    """Split a mesh by faces connected through shared vertices."""
    face_count = len(mesh.faces)
    parent = np.arange(face_count)
    rank = np.zeros(face_count, dtype=np.int8)

    def find(face: int) -> int:
        while parent[face] != face:
            parent[face] = parent[parent[face]]
            face = int(parent[face])
        return face

    def union(left: int, right: int) -> None:
        left_root = find(left)
        right_root = find(right)
        if left_root == right_root:
            return
        if rank[left_root] < rank[right_root]:
            left_root, right_root = right_root, left_root
        parent[right_root] = left_root
        if rank[left_root] == rank[right_root]:
            rank[left_root] += 1

    faces_by_vertex: list[list[int]] = [[] for _ in range(len(mesh.vertices))]
    for face_index, face in enumerate(mesh.faces):
        for vertex_index in face:
            faces_by_vertex[int(vertex_index)].append(face_index)

    for touching_faces in faces_by_vertex:
        if len(touching_faces) < 2:
            continue
        first = touching_faces[0]
        for other in touching_faces[1:]:
            union(first, other)

    groups: dict[int, list[int]] = {}
    for face_index in range(face_count):
        groups.setdefault(find(face_index), []).append(face_index)

    shells = [
        mesh.submesh([np.asarray(face_indices)], append=True, repair=False)
        for face_indices in groups.values()
    ]
    return sorted(shells, key=lambda shell: shell.volume, reverse=True)


def y_cylinder(radius: float, y_min: float, y_max: float) -> trimesh.Trimesh:
    """Create a cylinder along the pivot's Y axis."""
    height = y_max - y_min
    cylinder = trimesh.creation.cylinder(
        radius=radius,
        height=height,
        sections=CYLINDER_SECTIONS,
    )
    cylinder.apply_transform(
        trimesh.geometry.align_vectors([0.0, 0.0, 1.0], [0.0, 1.0, 0.0])
    )
    cylinder.apply_translation([PIVOT_X, (y_min + y_max) / 2.0, PIVOT_Z])
    return cylinder


def retaining_head(side: str) -> list[trimesh.Trimesh]:
    """Build one head and the neck that joins it to the existing stub."""
    if side == "left":
        inner_face = LEFT_RING_OUTER_Y - AXIAL_CLEARANCE
        outer_face = inner_face - HEAD_THICKNESS
        neck_min = LEFT_STUB_TIP_Y + INNER_Y_SHIFT - NECK_OVERLAP
        neck_max = inner_face + NECK_OVERLAP
    elif side == "right":
        inner_face = RIGHT_RING_OUTER_Y + AXIAL_CLEARANCE
        outer_face = inner_face + HEAD_THICKNESS
        neck_min = RIGHT_STUB_TIP_Y + INNER_Y_SHIFT - NECK_OVERLAP
        neck_max = inner_face + NECK_OVERLAP
    else:
        raise ValueError(f"Unknown side: {side}")

    neck = y_cylinder(NECK_RADIUS, neck_min, neck_max)
    head = teardrop_head(min(inner_face, outer_face), max(inner_face, outer_face))
    return [neck, head]


def teardrop_head(y_min: float, y_max: float) -> trimesh.Trimesh:
    """Extrude a supportless teardrop flange along Y."""
    # Intersect the 45-degree lower side with the circular upper profile.
    intersection_x = (
        NECK_RADIUS
        + np.sqrt(2.0 * HEAD_RADIUS**2 - NECK_RADIUS**2)
    ) / 2.0
    intersection_z = intersection_x - NECK_RADIUS
    right_angle = np.arctan2(intersection_z, intersection_x)
    arc_angles = np.linspace(
        right_angle,
        np.pi - right_angle,
        TEARDROP_ARC_SECTIONS,
    )
    contour = np.vstack(
        [
            [[0.0, PIVOT_Z - NECK_RADIUS]],
            np.column_stack(
                [
                    PIVOT_X + HEAD_RADIUS * np.cos(arc_angles),
                    PIVOT_Z + HEAD_RADIUS * np.sin(arc_angles),
                ]
            ),
        ]
    )
    contour[0, 0] = PIVOT_X
    point_count = len(contour)
    low = np.column_stack(
        [contour[:, 0], np.full(point_count, y_min), contour[:, 1]]
    )
    high = np.column_stack(
        [contour[:, 0], np.full(point_count, y_max), contour[:, 1]]
    )
    center_xz = contour.mean(axis=0)
    vertices = np.vstack(
        [
            low,
            high,
            [[center_xz[0], y_min, center_xz[1]]],
            [[center_xz[0], y_max, center_xz[1]]],
        ]
    )
    low_center = 2 * point_count
    high_center = low_center + 1
    faces: list[list[int]] = []
    for index in range(point_count):
        next_index = (index + 1) % point_count
        faces.append([index, point_count + index, point_count + next_index])
        faces.append([index, point_count + next_index, next_index])
        faces.append([low_center, index, next_index])
        faces.append([high_center, point_count + next_index, point_count + index])
    return trimesh.Trimesh(
        vertices=vertices,
        faces=np.asarray(faces),
        process=False,
        validate=False,
    )


def boolean_union(meshes: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    result = trimesh.boolean.union(meshes, engine="manifold")
    if not isinstance(result, trimesh.Trimesh):
        raise RuntimeError("Boolean union did not return a mesh")
    result.remove_unreferenced_vertices()
    return result


def corrected_outer(outer: trimesh.Trimesh) -> trimesh.Trimesh:
    """Recenter both ring bores around the actual stub axis."""
    cutter_margin = 0.15
    left_bore = y_cylinder(
        PIVOT_BORE_RADIUS,
        LEFT_RING_OUTER_Y - cutter_margin,
        LEFT_RING_INNER_Y + cutter_margin,
    )
    right_bore = y_cylinder(
        PIVOT_BORE_RADIUS,
        RIGHT_RING_INNER_Y - cutter_margin,
        RIGHT_RING_OUTER_Y + cutter_margin,
    )
    result = trimesh.boolean.difference(
        [outer, left_bore, right_bore],
        engine="manifold",
    )
    if not isinstance(result, trimesh.Trimesh):
        raise RuntimeError("Ring-bore correction did not return a mesh")
    result.remove_unreferenced_vertices()
    return result


def interference_volume(
    first: trimesh.Trimesh, second: trimesh.Trimesh
) -> float:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        intersection = trimesh.boolean.intersection(
            [first, second],
            engine="manifold",
        )
    if intersection is None:
        return 0.0
    if isinstance(intersection, trimesh.Scene):
        return float(sum(mesh.volume for mesh in intersection.geometry.values()))
    if len(intersection.faces) == 0:
        return 0.0
    return float(intersection.volume)


def main() -> None:
    assembly = trimesh.load_mesh(SOURCE, process=True)
    if not isinstance(assembly, trimesh.Trimesh):
        raise RuntimeError(f"{SOURCE} did not load as a single mesh")

    shells = split_connected_shells(assembly)
    if len(shells) != 2:
        raise RuntimeError(f"Expected 2 connected shells, found {len(shells)}")

    inner = max(shells, key=lambda shell: shell.bounds[1, 2])
    outer = min(shells, key=lambda shell: shell.bounds[1, 2])

    source_interference = interference_volume(inner, outer)
    inner.apply_translation([0.0, INNER_Y_SHIFT, 0.0])
    outer = corrected_outer(outer)
    corrected_interference = interference_volume(inner, outer)
    if corrected_interference > 0.001:
        raise RuntimeError(
            "Corrected source shells still interfere by "
            f"{corrected_interference:.4f} mm^3"
        )

    head_parts = retaining_head("left") + retaining_head("right")
    captive_inner = boolean_union([inner, *head_parts])
    final_interference = interference_volume(captive_inner, outer)
    added_interference = max(0.0, final_interference - corrected_interference)

    if added_interference > 0.001:
        raise RuntimeError(
            "Retaining heads add "
            f"{added_interference:.4f} mm^3 interference with the outer latch"
        )
    radial_capture = HEAD_RADIUS - PIVOT_BORE_RADIUS
    if radial_capture < 0.40:
        raise RuntimeError(
            f"Only {radial_capture:.3f} mm radial capture; at least 0.40 mm required"
        )
    left_side_clearance = (
        LEFT_INNER_ARM_FACE_Y + INNER_Y_SHIFT - LEFT_RING_INNER_Y
    )
    right_side_clearance = (
        RIGHT_RING_INNER_Y - RIGHT_INNER_ARM_FACE_Y - INNER_Y_SHIFT
    )
    if min(left_side_clearance, right_side_clearance) < 0.18:
        raise RuntimeError("Less than 0.18 mm side clearance after centering")

    output = trimesh.util.concatenate([outer, captive_inner])
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    captive_inner.export(INNER_OUTPUT)
    output.export(ASSEMBLY_OUTPUT)

    print(f"Wrote {ASSEMBLY_OUTPUT}")
    print(f"Wrote {INNER_OUTPUT}")
    print(f"Source assembly intersection: {source_interference:.4f} mm^3")
    print(f"Corrected assembly intersection: {corrected_interference:.4f} mm^3")
    print(f"Head-induced intersection: {added_interference:.4f} mm^3")
    print(f"Radial capture per head: {radial_capture:.2f} mm")
    print(f"Axial ring-to-head clearance: {AXIAL_CLEARANCE:.2f} mm")
    print(
        "Side-arm clearance: "
        f"{left_side_clearance:.2f} / {right_side_clearance:.2f} mm"
    )


if __name__ == "__main__":
    main()
