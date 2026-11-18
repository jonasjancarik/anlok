"""The printed case fitted out: the base with every part and wire inside, and the lid.

The lid is drawn part-way open, slid to the left the way it comes off, so the
inside stays visible and its wires can still be selected.
"""

from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step

from case_base import case_base
from case_lid import case_lid
from case_shapes import seat_z
from tray_preview import fitted_parts

LID_OPEN = 120.0  # how far to the left the lid is drawn slid open


@step(out="../STEP/case_preview.step")
def case_preview():
    base = case_base()
    base.label = "case_base"
    base.color = srgb("#F4F4F1")

    lid = case_lid().moved(bd.Location((-LID_OPEN, 0, seat_z())))
    lid.label = "case_lid (drawn part-way open)"
    lid.color = srgb("#F4F4F1", 0.6)

    return bd.Compound(children=[base, lid, *fitted_parts()], label="case_preview")


if __name__ == "__main__":
    case_preview()
