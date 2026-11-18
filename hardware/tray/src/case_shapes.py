"""Shapes for the printed case: a base that has the tray as its floor, and a sliding lid.

The base uses the same coordinates as the tray, so the walls stand just
outside the plate. Seen from the front the three cables enter through the
bottom wall, the USB cable leaves through the top wall, and the lid slides
off to the left.
"""

from __future__ import annotations

from cadgen import build123d as bd

import tray as t

WALL_T = 3.2
INNER_H = 34.0  # clear height above the plate: the Pi's jumper wires need about 30

# Sliding lid. Its long edges and its right edge are bevelled at 45 degrees and
# run under matching rails on top of three walls. The left wall stops at the
# lid's underside, so the lid slides out over it. Both parts print without
# supports: the rails overhang at 45 degrees and the lid's wide face is its base.
LID_T = 2.6
LID_SEAT = 1.0  # how far the lid's underside reaches onto the walls
LID_GAP = 0.2  # clearance between the lid and the rails

# A small bump on the left wall clicks into a dimple under the lid when it is
# shut. A channel under the lid lets the bump pass until just before it closes.
CATCH_D = 3.0
CATCH_H = 0.5
CATCH_CHANNEL_W = 3.6
CATCH_DEPTH = 0.7
CATCH_LAND = 8.0  # the last stretch, where the lid rides up over the bump

# Two shallow slots on top of the lid, near its left edge, to push it by
GRIP = (4.0, 22.0, 1.2)  # along the slide, across it, depth
GRIP_FROM_LEFT = 10.0
GRIP_OFFSETS = (-40.0, 40.0)  # from the middle of the lid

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


def seat_z() -> float:
    """Height of the lid's underside: the top of the walls it rests on."""
    return t.PLATE_T + INNER_H


def catch_centre() -> tuple[float, float]:
    return (-WALL_T / 2, t.PLATE_H / 2)


def _outer_outline() -> bd.Shape:
    return bd.Pos(-WALL_T, -WALL_T) * bd.RectangleRounded(
        t.PLATE_W + 2 * WALL_T,
        t.PLATE_H + 2 * WALL_T,
        t.CORNER_R + WALL_T,
        align=(bd.Align.MIN, bd.Align.MIN),
    )


def _lid_outline(gap: float, extra_left: float) -> bd.Shape:
    """The lid's underside. `gap` widens it on the three railed sides."""
    x0 = -WALL_T - extra_left
    x1 = t.PLATE_W + LID_SEAT + gap
    y0 = -LID_SEAT - gap
    y1 = t.PLATE_H + LID_SEAT + gap
    return bd.Pos(x0, y0) * bd.Rectangle(x1 - x0, y1 - y0, align=(bd.Align.MIN, bd.Align.MIN))


def _box(x, y, z, dx, dy, dz) -> bd.Shape:
    return bd.Pos(x, y, z) * bd.Box(dx, dy, dz, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))


def _cyl(x, y, z, d, h) -> bd.Shape:
    return bd.Pos(x, y, z) * bd.Cylinder(
        d / 2, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def case_base_shape() -> bd.Shape:
    seat = seat_z()
    floor = bd.extrude(_outer_outline(), t.PLATE_T)
    walls = bd.extrude(_outer_outline(), seat) - bd.Pos(0, 0, -1) * bd.extrude(
        t.plate_outline(), seat + 2
    )
    # Rails: the walls carry on up beside the lid, undercut at 45 degrees
    lid_space = bd.Pos(0, 0, seat) * bd.extrude(
        _lid_outline(LID_GAP, extra_left=10.0), LID_T + 1.0, taper=45
    )
    rails = bd.Pos(0, 0, seat) * bd.extrude(_outer_outline(), LID_T) - lid_space
    cx, cy = catch_centre()
    adds = [walls, rails, _cyl(cx, cy, seat, CATCH_D, CATCH_H)]
    cuts = []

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
    """The lid as it prints: its underside at Z = 0, shown in its closed position."""
    lid = bd.extrude(_lid_outline(0.0, extra_left=0.0), LID_T, taper=45)
    cx, cy = catch_centre()
    channel_x0 = cx + CATCH_LAND
    cuts = [
        # dimple that the bump clicks into when the lid is shut
        _cyl(cx, cy, -1, CATCH_CHANNEL_W, 1 + CATCH_DEPTH),
        # channel that lets the bump pass while the lid slides
        _box(
            channel_x0,
            cy - CATCH_CHANNEL_W / 2,
            -1,
            t.PLATE_W + LID_SEAT + 1 - channel_x0,
            CATCH_CHANNEL_W,
            1 + CATCH_DEPTH,
        ),
    ]
    grip_l, grip_w, grip_d = GRIP
    for offset in GRIP_OFFSETS:
        cuts.append(
            _box(GRIP_FROM_LEFT, cy + offset - grip_w / 2, LID_T - grip_d, grip_l, grip_w, grip_d + 1)
        )
    lid = lid - cuts
    lid.label = "case_lid"
    return lid
