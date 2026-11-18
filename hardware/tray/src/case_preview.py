"""The printed case fitted out: the base with every part and wire inside, and the lid.

The lid is drawn lifted clear of the case, so the inside stays visible and
its wires can still be selected.
"""

from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step

from case_base import case_base
from case_lid import case_lid
from case_shapes import LID_HOLE_D, LID_T, post_centres, wall_top
from tray_preview import fitted_parts

LID_LIFT = 45.0  # how far above its seat the lid is drawn


@step(out="../STEP/case_preview.step")
def case_preview():
    base = case_base()
    base.label = "case_base"
    base.color = srgb("#F4F4F1")

    lid_z = wall_top() + LID_LIFT
    lid = case_lid().moved(bd.Location((0, 0, lid_z)))
    lid.label = "case_lid (drawn lifted)"
    lid.color = srgb("#F4F4F1", 0.55)

    steel = srgb("#8D9299")
    lid_screws = []
    for i, (x, y) in enumerate(post_centres()):
        screw = bd.Pos(x, y, lid_z + LID_T) * bd.Cylinder(
            LID_HOLE_D / 2 + 1.2, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
        )
        screw.label = f"screw_lid_{i + 1}"
        screw.color = steel
        lid_screws.append(screw)

    return bd.Compound(
        children=[base, lid, bd.Compound(children=lid_screws, label="lid_screws"), *fitted_parts()],
        label="case_preview",
    )


if __name__ == "__main__":
    case_preview()
