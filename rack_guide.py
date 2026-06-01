"""
Squat Rack Magnetic Guide — Multicolor 3D Print
================================================
Arrow-shaped label that clips magnetically to a steel squat rack upright.

Shape:  rectangle + triangular point on one end (points at the lift position)
Back:   two blind magnet holes, one at each end of the rectangular body
Front:  white embossed inset outline + white embossed lift-name text
Colors: body filament + white filament (2-color AMS print)

Two mirror-image versions are generated per lift:
  - right guide → tip points RIGHT  (for right upright)
  - left  guide → tip points LEFT   (for left  upright)
  Text is NEVER mirrored — always readable.

Usage:
  Edit LIFTS and the dimension parameters below, then run:
    mise run python rack_guide.py
  Import the .3mf files into Bambu Studio, assign:
    Slot 1 → body color   (e.g. black PETG/PLA)
    Slot 2 → white        (outline + text)
"""

import cadquery as cq
import numpy as np
import trimesh
import tempfile
import os
import zipfile
import re
import io
from cadquery import exporters
from pathlib import Path

# ── Lift names to generate ──────────────────────────────────────────────────
LIFTS = [
    # "SQUAT",
    # "BENCH",
    "SAFETY",
    # "DEADLIFT",
    # "OHP",
]

# ── Body color (RGB 0–1, or a CadQuery named color string) ──────────────────
BODY_COLOR = (0.0, 0.0, 0.0)      # black

# ── Dimensions (mm) — adjust to taste ───────────────────────────────────────
# Box is 35 mm long; width is derived from FONT_SIZE so 8 chars fit snugly.
# At cap-height 6 mm a typical CadQuery font is ~0.6× wide per character,
# giving 8 × 3.6 mm = 28.8 mm of text plus outline margins ≈ 35 mm total.
ARROW_W      = 35.0   # rectangular body length
ARROW_H      = 12.5   # overall height — snug for 8-char text at FONT_SIZE
TIP_LEN      =  5.0   # how far the point extends beyond the rectangle
BODY_THICK   =  3.3   # total thickness (slightly thicker than magnets)

EMBOSS_H     =  0.5   # how far white features rise above body top surface

OUTLINE_INSET  = 1.0  # gap from arrow edge to outer edge of outline strip
OUTLINE_WIDTH  = 1.2  # width of the white outline strip

FONT_SIZE    =  6.0   # text cap-height — sized so 8 chars fit in ARROW_W

MAGNET_D     = 10.05  # magnet hole diameter  — match your magnets!
MAGNET_DEPTH =  3.0   # magnet hole depth     — must be < BODY_THICK (3.1)

# ── Output dir ───────────────────────────────────────────────────────────────
OUT = Path("parts")
OUT.mkdir(exist_ok=True)


# ════════════════════════════════════════════════════════════════════════════
# Geometry helpers
# ════════════════════════════════════════════════════════════════════════════

def arrow_pts(tip_right: bool) -> list[tuple[float, float]]:
    """
    Convex arrow polygon, rectangle centered at origin, tip on right or left.
    Vertices wound CW (as viewed from +Z).
    """
    hw, hh = ARROW_W / 2, ARROW_H / 2
    tip_x  = hw + TIP_LEN
    if tip_right:
        # blunt left end → body → point on right
        return [(-hw, -hh), (-hw, hh), (hw, hh), (tip_x, 0), (hw, -hh)]
    else:
        # blunt right end → body → point on left
        return [(hw, hh), (hw, -hh), (-hw, -hh), (-tip_x, 0), (-hw, hh)]


def inset_polygon(pts: list, d: float) -> list[tuple[float, float]]:
    """
    Shrink a convex CW polygon inward by distance d using miter joints.
    Works for any convex polygon including the arrow tip.
    """
    n   = len(pts)
    arr = np.array(pts, dtype=float)

    # Right-hand unit normal for each edge → inward for CW winding
    norms = []
    for i in range(n):
        D = arr[(i + 1) % n] - arr[i]
        L = np.hypot(*D)
        norms.append(np.array([D[1], -D[0]]) / L)

    new_pts = []
    for i in range(n):
        # At vertex i, two offset edges share the same base point (arr[i])
        # Offset edge k equation:  n_k · P  =  n_k · arr[i]  +  d
        n1, n2 = norms[(i - 1) % n], norms[i]
        A = np.array([[n1[0], n1[1]],
                      [n2[0], n2[1]]])
        b = np.array([n1 @ arr[i] + d,
                      n2 @ arr[i] + d])
        try:
            p = np.linalg.solve(A, b)
        except np.linalg.LinAlgError:
            # Parallel edges (shouldn't happen for convex polygon)
            p = arr[i] + d * (n1 + n2) / 2
        new_pts.append((float(p[0]), float(p[1])))

    return new_pts


# ════════════════════════════════════════════════════════════════════════════
# Part builders
# ════════════════════════════════════════════════════════════════════════════

def build_body(pts: list) -> cq.Workplane:
    return (cq.Workplane("XY")
            .polyline(pts).close()
            .extrude(BODY_THICK))


def add_magnets(body: cq.Workplane) -> cq.Workplane:
    """
    Two blind cylindrical holes on the back face (z=0),
    centred in Y, one at each end of the rectangular section.
    """
    margin = MAGNET_D / 2 + 2.5   # clearance from edge to hole centre
    hw = ARROW_W / 2
    return (body
            .faces("<Z").workplane()
            .pushPoints([(-hw + margin, 0),
                         ( hw - margin, 0)])
            .hole(MAGNET_D, MAGNET_DEPTH))


def build_outline(pts: list) -> cq.Workplane:
    """
    White outline band sitting on the body top face.
    Inset OUTLINE_INSET from edge, OUTLINE_WIDTH wide, EMBOSS_H tall.
    """
    outer_pts = inset_polygon(pts, OUTLINE_INSET)
    inner_pts = inset_polygon(pts, OUTLINE_INSET + OUTLINE_WIDTH)
    z0 = BODY_THICK

    outer = (cq.Workplane("XY", origin=(0, 0, z0))
             .polyline(outer_pts).close()
             .extrude(EMBOSS_H))
    inner = (cq.Workplane("XY", origin=(0, 0, z0))
             .polyline(inner_pts).close()
             .extrude(EMBOSS_H))

    return outer.cut(inner)


def build_text(label: str) -> cq.Workplane:
    """
    White embossed text, centered in the rectangular body area.
    Text is always in the standard (non-mirrored) orientation.
    Reduce FONT_SIZE for longer lift names.
    """
    return (cq.Workplane("XY", origin=(0, 0, BODY_THICK))
            .text(label, FONT_SIZE, EMBOSS_H,
                  combine=False, halign="center", valign="center"))


# ════════════════════════════════════════════════════════════════════════════
# Assembly & export
# ════════════════════════════════════════════════════════════════════════════

def _cq_to_trimesh(shape: cq.Workplane, rgba: tuple) -> trimesh.Trimesh:
    """Export a CadQuery shape via temp STL, load into trimesh, apply color."""
    tmp = tempfile.mktemp(suffix=".stl")
    try:
        exporters.export(shape, tmp)
        mesh = trimesh.load(tmp, force="mesh")
    finally:
        os.unlink(tmp)
    r, g, b, a = (int(c * 255) for c in rgba)
    mesh.visual.face_colors = np.tile([r, g, b, a], (len(mesh.faces), 1))
    return mesh


_CORE_NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
_PROD_NS = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
_BST_NS  = "http://schemas.bambulab.com/package/2021"
_REL_NS  = "http://schemas.openxmlformats.org/package/2006/relationships"
_CT_NS   = "http://schemas.openxmlformats.org/package/2006/content-types"


def _mesh_xml(mesh: trimesh.Trimesh, obj_id: int, name: str) -> str:
    verts = "\n".join(
        f'     <vertex x="{v[0]:.6f}" y="{v[1]:.6f}" z="{v[2]:.6f}"/>'
        for v in mesh.vertices
    )
    tris = "\n".join(
        f'     <triangle v1="{t[0]}" v2="{t[1]}" v3="{t[2]}"/>'
        for t in mesh.faces
    )
    return (
        f'  <object id="{obj_id}" name="{name}" type="model">\n'
        f'   <mesh>\n'
        f'    <vertices>\n{verts}\n    </vertices>\n'
        f'    <triangles>\n{tris}\n    </triangles>\n'
        f'   </mesh>\n'
        f'  </object>'
    )


def _build_bambu_3mf(parts: list) -> bytes:
    """
    Generate a Bambu Studio / Orca Slicer compatible 3MF.
    parts: list of (trimesh.Trimesh, name_str, extruder_str)
    """
    model_attr = (
        f'unit="millimeter" xml:lang="en-US" '
        f'xmlns="{_CORE_NS}" '
        f'xmlns:BambuStudio="{_BST_NS}" '
        f'xmlns:p="{_PROD_NS}" '
        f'requiredextensions="p"'
    )
    bbl_meta   = ' <metadata name="BambuStudio:3mfVersion">1</metadata>'
    id_shift   = 1
    parent_id  = len(parts) + id_shift

    # ── 3D/Objects/guide_1.model ────────────────────────────────────────────
    objects_xml = "\n".join(
        _mesh_xml(mesh, i + id_shift, name)
        for i, (mesh, name, _) in enumerate(parts)
    )
    objects_model = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<model {model_attr}>\n'
        f'{bbl_meta}\n'
        f' <resources>\n{objects_xml}\n </resources>\n'
        f'</model>'
    )

    # ── 3D/3dmodel.model ────────────────────────────────────────────────────
    components = "\n".join(
        f'    <component p:path="/3D/Objects/guide_1.model" '
        f'objectid="{i + id_shift}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
        for i in range(len(parts))
    )
    main_model = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<model {model_attr}>\n'
        f'{bbl_meta}\n'
        f' <resources>\n'
        f'  <object id="{parent_id}" type="model">\n'
        f'   <components>\n{components}\n   </components>\n'
        f'  </object>\n'
        f' </resources>\n'
        f' <build>\n'
        f'  <item objectid="{parent_id}" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/>\n'
        f' </build>\n'
        f'</model>'
    )

    # ── 3D/_rels/3dmodel.model.rels ─────────────────────────────────────────
    model_rels = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<Relationships xmlns="{_REL_NS}">\n'
        f' <Relationship Target="/3D/Objects/guide_1.model" Id="rel-1" '
        f'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        f'</Relationships>'
    )

    # ── Metadata/model_settings.config ──────────────────────────────────────
    parts_cfg = "\n".join(
        f'    <part id="{i + id_shift}" subtype="normal_part">\n'
        f'      <metadata key="name" value="{name}"/>\n'
        f'      <metadata key="extruder" value="{extruder}"/>\n'
        f'      <mesh_stat edges_fixed="0" degenerate_facets="0" '
        f'facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
        f'    </part>'
        for i, (_, name, extruder) in enumerate(parts)
    )
    model_settings = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<config>\n'
        f'  <object id="{parent_id}">\n'
        f'    <metadata key="name" value="guide"/>\n'
        f'    <metadata key="extruder" value="1"/>\n'
        f'{parts_cfg}\n'
        f'  </object>\n'
        f'</config>'
    )

    # ── Metadata/slice_info.config ───────────────────────────────────────────
    slice_info = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        '    <header_item key="X-BBL-Client-Version" value=""/>\n'
        '  </header>\n'
        '</config>'
    )

    # ── [Content_Types].xml ──────────────────────────────────────────────────
    content_types = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<Types xmlns="{_CT_NS}">\n'
        f' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        f' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        f' <Default Extension="png" ContentType="image/png"/>\n'
        f' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        f'</Types>'
    )

    # ── _rels/.rels ──────────────────────────────────────────────────────────
    rels = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<Relationships xmlns="{_REL_NS}">\n'
        f' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        f'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        f'</Relationships>'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("[Content_Types].xml",             content_types)
        zout.writestr("_rels/.rels",                     rels)
        zout.writestr("3D/3dmodel.model",                main_model)
        zout.writestr("3D/_rels/3dmodel.model.rels",     model_rels)
        zout.writestr("3D/Objects/guide_1.model",        objects_model)
        zout.writestr("Metadata/model_settings.config",  model_settings)
        zout.writestr("Metadata/slice_info.config",      slice_info)
    return buf.getvalue()


def make_guide(label: str, tip_right: bool) -> None:
    side = "right" if tip_right else "left"
    slug = label.lower().replace(" ", "_")
    pts  = arrow_pts(tip_right)

    r, g, b    = BODY_COLOR
    body_mesh    = _cq_to_trimesh(add_magnets(build_body(pts)), (r, g, b, 1.0))
    outline_mesh = _cq_to_trimesh(build_outline(pts),           (1.0, 1.0, 1.0, 1.0))
    text_mesh    = _cq_to_trimesh(build_text(label),            (1.0, 1.0, 1.0, 1.0))

    parts = [
        (body_mesh,    "body",    "1"),
        (outline_mesh, "outline", "2"),
        (text_mesh,    "text",    "2"),
    ]

    out_path = OUT / f"guide_{slug}_{side}.3mf"
    out_path.write_bytes(_build_bambu_3mf(parts))
    print(f"  ✓  {out_path}")


if __name__ == "__main__":
    for lift in LIFTS:
        print(f"Building: {lift!r}")
        make_guide(lift, tip_right=True)
        make_guide(lift, tip_right=False)

    print()
    print("Import the .3mf files into Bambu Studio.")
    print("Assign:  slot 1 → body color   |   slot 2 → white (outline + text)")
