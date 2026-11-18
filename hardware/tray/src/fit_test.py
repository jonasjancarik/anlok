"""A small test print for checking the fits before printing the whole case.

Two pieces cut from the tray: the corner with the capacitor saddles, the Wago
pockets and the relay pocket, and the USB power module's pocket. They show
whether the real parts drop into their pockets, in a fraction of the time and
plastic the case base takes.
"""

from __future__ import annotations

from cadgen import build123d as bd
from cadgen import step, stl

import tray as t

# (x, y, width, height) of each piece, in tray coordinates
PIECES = (
    (-1.0, -1.0, 102.0, 106.0),  # capacitor, Wago rows, relay
    (38.0, 126.0, 31.0, 49.0),  # USB power module
)


@step(out="../STEP/fit_test.step")
@stl(out="../STL/fit_test.stl", mesh_tolerance=4e-4)
def fit_test():
    whole = t.tray_shape()
    pieces = []
    for x, y, w, h in PIECES:
        block = bd.Pos(x, y, -1) * bd.Box(w, h, 40, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        pieces.append(whole & block)
    return bd.Compound(children=pieces, label="fit_test")


if __name__ == "__main__":
    fit_test()
