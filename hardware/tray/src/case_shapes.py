"""Shapes for the printed case: a base that has the tray as its floor, and a lid.

The base uses the same coordinates as the tray, so the walls stand just
outside the plate. Seen from the front the three cables enter through the
bottom wall and the USB cable leaves through the top wall.
"""

from __future__ import annotations

from cadgen import build123d as bd

import tray as t

WALL_T = 2.4
INNER_H = 34.0  # clear height above the plate: the Pi's jumper wires need about 30
LID_T = 2.4

# Lid: a rim that drops inside the walls, and four screws into corner posts
RIM_T = 1.6
RIM_H = 2.5
RIM_GAP = 0.3
POST_R = 4.2
POST_INSET = 2.0
POST_PILOT_D = 2.6  # M3 screw cutting its own thread
POST_PILOT_DEPTH = 14.0
LID_HOLE_D = 3.4

# Openings
CABLE_HOLE_D = 8.0
USB_WINDOW = (20.0, 11.5)  # wide and tall enough for a USB plug's moulded grip
VENT = (2.4, 12.0)
VENT_Z = 16.0
VENTS_BOTTOM = (10.0, 16.0, 22.0, 28.0, 140.0, 146.0, 152.0, 158.0, 164.0, 170.0, 176.0)
VENTS_TOP = (
    10.0, 16.0, 22.0, 28.0, 34.0,
    96.0, 102.0, 108.0, 114.0, 120.0, 126.0, 132.0, 138.0, 144.0, 150.0, 156.0, 162.0, 168.0,
)


def wall_top() -> float:
    return t.PLATE_T + INNER_H


def post_centres() -> list[tuple[float, float]]:
    xs = (POST_INSET, t.PLATE_W - POST_INSET)
    ys = (POST_INSET, t.PLATE_H - POST_INSET)
    return [(x, y) for x in xs for y in ys]


def _outer_outline() -> bd.Shape:
    return bd.Pos(-WALL_T, -WALL_T) * bd.RectangleRounded(
        t.PLATE_W + 2 * WALL_T,
        t.PLATE_H + 2 * WALL_T,
        t.CORNER_R + WALL_T,
        align=(bd.Align.MIN, bd.Align.MIN),
    )


def _box(x, y, z, dx, dy, dz) -> bd.Shape:
    return bd.Pos(x, y, z) * bd.Box(dx, dy, dz, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))


def _cyl(x, y, z, d, h) -> bd.Shape:
    return bd.Pos(x, y, z) * bd.Cylinder(
        d / 2, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def case_base_shape() -> bd.Shape:
    top = wall_top()
    floor = bd.extrude(_outer_outline(), t.PLATE_T)
    walls = bd.extrude(_outer_outline(), top) - bd.Pos(0, 0, -1) * bd.extrude(
        t.plate_outline(), top + 2
    )
    adds = [walls]
    cuts = []

    # Corner posts for the lid screws
    for x, y in post_centres():
        adds.append(_cyl(x, y, t.PLATE_T, 2 * POST_R, top - t.PLATE_T))
        cuts.append(_cyl(x, y, top - POST_PILOT_DEPTH, POST_PILOT_D, POST_PILOT_DEPTH + 1))

    # Cable entries through the bottom wall, level with the cable ties
    for name in ("cable_reader", "cable_supply", "cable_intercom"):
        x = t.WIRE_TIES[name][0]
        cuts.append(
            bd.Pos(x, -WALL_T - 1, t.PLATE_T + CABLE_HOLE_D / 2)
            * bd.Rot(-90, 0, 0)
            * bd.Cylinder(
                CABLE_HOLE_D / 2,
                WALL_T + 2,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )

    # Window in the top wall for the USB plug
    win_w, win_h = USB_WINDOW
    cuts.append(
        _box(
            t.usb_port_x() - win_w / 2,
            t.PLATE_H,
            t.usb_port_z() - win_h / 2,
            win_w,
            WALL_T + 1,
            win_h,
        )
    )

    # Ventilation slots: air comes in through the bottom wall and leaves at the top
    vent_w, vent_h = VENT
    for x in VENTS_BOTTOM:
        cuts.append(_box(x - vent_w / 2, -WALL_T - 1, VENT_Z, vent_w, WALL_T + 1, vent_h))
    for x in VENTS_TOP:
        cuts.append(_box(x - vent_w / 2, t.PLATE_H, VENT_Z, vent_w, WALL_T + 1, vent_h))

    return t.tray_shape(plate=floor, extra_adds=adds, extra_cuts=cuts, label="case_base")


def case_lid_shape() -> bd.Shape:
    """The lid as it sits on the case: its underside at Z = 0, the rim below it."""
    plate = bd.extrude(_outer_outline(), LID_T)
    rim = bd.offset(t.plate_outline(), amount=-RIM_GAP) - bd.offset(
        t.plate_outline(), amount=-(RIM_GAP + RIM_T)
    )
    rim_solid = bd.Pos(0, 0, -RIM_H) * bd.extrude(rim, RIM_H)
    cuts = []
    clear = POST_INSET + POST_R + 1.5
    for x, y in post_centres():
        cuts.append(_box(x - clear, y - clear, -RIM_H - 1, 2 * clear, 2 * clear, RIM_H + 1))
        cuts.append(_cyl(x, y, -1, LID_HOLE_D, LID_T + 2))
    lid = plate + rim_solid
    lid = lid - cuts
    lid.label = "case_lid"
    return lid
