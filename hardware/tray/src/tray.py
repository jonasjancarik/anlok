"""Mounting tray for the door controller box.

One flat plate that carries every part inside the box: the Raspberry Pi, the
5V step-down, the relay module, the lock's radio module, the 12V buffer
capacitor, the Wago connectors for +12V and GND, and a spare pocket for the
Wiegand converter or a level shifter. Cable-tie slots hold the parts and the wiring in place.

All sizes are millimetres. The origin is the plate's bottom-left corner as
seen from the front, with the cables entering along the bottom edge.

Layout, bottom to top:

- bottom left: the capacitor and two facing rows of Wago lever connectors
  (GND below, +12V above) with a wiring channel between them that opens to
  the right
- bottom middle: where the three cables come in and fan out
- bottom right: the lock's radio module, its terminal strip facing up
- middle: the relay (left) and the step-down (right)
- top: the Pi, turned so its pin header faces the relay and the step-down,
  and the spare pocket to its left

Sizes marked PLACEHOLDER are guesses until the real parts are measured.
"""

from __future__ import annotations

from cadgen import build123d as bd
from cadgen import step, stl

# --- Plate -----------------------------------------------------------------
PLATE_W = 176.0  # PLACEHOLDER: depends on the box
PLATE_H = 174.0  # PLACEHOLDER: depends on the box
PLATE_T = 3.0
CORNER_R = 4.0
MOUNT_HOLE_D = 4.5  # PLACEHOLDER: depends on how the box takes screws
MOUNT_INSET = 5.0

POST_H = 5.0  # clearance under the Pi and the step-down for solder joints

# --- Raspberry Pi 3/4/5 (official mechanical drawing), turned 180 degrees ----
# USB and Ethernet face left, the pin header runs along the bottom edge with
# pin 1 at its right end.
PI_X, PI_Y = 75.0, 112.0
PI_BOARD = (85.0, 56.0)
PI_HOLES = ((23.5, 3.5), (81.5, 3.5), (23.5, 52.5), (81.5, 52.5))
PI_POST_D = 6.0
PI_PILOT_D = 2.2  # M2.5 screw cutting its own thread

# --- Step-down, LM2596 with display (shop listing: 65 x 35, holes 61 x 31) ---
# Input terminals at the left end, output terminals at the right end.
BUCK_X, BUCK_Y = 101.0, 68.0
BUCK_BOARD = (65.0, 35.0)
BUCK_HOLE_SPACING = (61.0, 31.0)
BUCK_POST_D = 6.0
BUCK_PILOT_D = 2.6  # PLACEHOLDER: assumes 3 mm holes and M3 screws

# --- Relay module, 1-channel 5V low-level (shop listing: 43 x 18 x 18) -------
# The board has no mounting holes, so it rests on two ledges inside a walled
# pocket and a cable tie over the relay body holds it down. The screw
# terminals are at the left end and the pin header at the right end.
RELAY_X, RELAY_Y = 41.0, 77.0  # bottom-left inner corner of the pocket
RELAY_BOARD = (43.0, 18.0)
RELAY_BOARD_T = 1.6
RELAY_FIT = 0.4
RELAY_WALL_T = 1.6
RELAY_LEDGE_W = 1.2
RELAY_LEDGE_H = 2.5  # clearance under the board for solder joints
RELAY_WALL_ABOVE_BOARD = 0.9  # low enough to stay under the terminals' wire entries
RELAY_TIE_FROM_LEFT = 20.0  # over the middle of the relay body

# --- Lock radio module, SUEDMETALL UeLock I/O module (46 x 46 x 20) ----------
# It sits in a walled pocket, turned so its terminal strip runs along the top
# edge. Turned that way the terminals read OUT, IN 2, IN 1, DC from left to
# right. A cable tie across its lower half holds it down.
MODULE_X, MODULE_Y = 123.0, 10.6  # bottom-left inner corner of the pocket
MODULE_BODY = (46.0, 46.0, 20.0)
MODULE_FIT = 0.4
MODULE_WALL_T = 1.6
MODULE_WALL_H = 5.0
MODULE_TIE_FROM_BOTTOM = 9.4

# --- Spare pocket: Wiegand converter or level shifter ------------------------
SPARE_X, SPARE_Y = 6.0, 102.0
SPARE_INNER = (30.0, 50.0)  # PLACEHOLDER
SPARE_WALL_T = 1.6
SPARE_WALL_H = 5.0

# --- Wago 221 lever connectors (data sheets: 221-415 and 221-413) -------------
# Two rows face each other across a wiring channel. The lower row has its
# wire entries facing up, the upper row facing down. A row with more wires
# than one connector takes is a 5-way and a 3-way joined by one short link.
# The levers open upwards, so nothing may cross over the connectors: they are
# held by the fit of their pockets alone.
WAGO_WIDTH = {3: 18.8, 5: 30.0}  # body width by number of entries
WAGO_DEPTH = 18.8
WAGO_HEIGHT = 8.4
WAGO_POLE_PITCH = 5.6
WAGO_FIT = 0.3
WAGO_X = 33.0  # left face of both rows
WAGO_Y = 1.6  # bottom face of the lower row's back wall
# (label, entries of each connector from left to right) for lower and upper row
WAGO_ROWS = (("GND", (5, 3)), ("+12V", (5,)))
WAGO_CHANNEL = 16.0  # between the two rows' wire entries
WAGO_WALL_T = 1.6
WAGO_WALL_H = 6.0
WAGO_BACK_T = 6.0  # thick enough to carry the engraved label on top
WAGO_LIP_T = 0.8
WAGO_LIP_H = 1.0

# --- Buffer capacitor, lying along X at the closed end of the channel --------
# Its two legs reach straight into the first entry of each row.
CAP_D = 16.0  # PLACEHOLDER
CAP_L = 26.0  # PLACEHOLDER
CAP_X = 6.0  # left end of the capacitor body
CAP_Y = 34.7  # capacitor axis: the middle of the wiring channel
CAP_LIFT = 1.5
CAP_FIT = 0.3
SADDLE_T = 3.0
SADDLE_W = 22.0
SADDLE_H = 7.0

# --- Cable-tie slots ---------------------------------------------------------
TIE_SLOT_L = 3.5
TIE_SLOT_W = 1.6
TIE_GROOVE_DEPTH = 1.4
# name: (x, y, direction the wires run, distance between the two slots)
WIRE_TIES = {
    "bundle_west": (20.0, 70.7, "x", 7.0),
    "bundle_left": (8.2, 84.0, "y", 8.0),
    "fan_out": (109.5, 34.7, "x", 9.4),
    "cable_reader": (93.0, 8.0, "y", 8.0),
    "cable_supply": (104.0, 8.0, "y", 8.0),
    "cable_intercom": (115.0, 8.0, "y", 8.0),
}

LABEL_SIZE = 4.0
LABEL_DEPTH = 0.6


def centred_holes(x0: float, y0: float, board, spacing) -> list[tuple[float, float]]:
    """Four hole centres, centred on a board whose corner is at (x0, y0)."""
    cx = x0 + board[0] / 2
    cy = y0 + board[1] / 2
    dx = spacing[0] / 2
    dy = spacing[1] / 2
    return [(cx - dx, cy - dy), (cx + dx, cy - dy), (cx - dx, cy + dy), (cx + dx, cy + dy)]


def pi_hole_centres() -> list[tuple[float, float]]:
    return [(PI_X + hx, PI_Y + hy) for hx, hy in PI_HOLES]


def buck_hole_centres() -> list[tuple[float, float]]:
    return centred_holes(BUCK_X, BUCK_Y, BUCK_BOARD, BUCK_HOLE_SPACING)


def mount_hole_centres() -> list[tuple[float, float]]:
    xs = (MOUNT_INSET, PLATE_W - MOUNT_INSET)
    ys = (MOUNT_INSET, PLATE_H - MOUNT_INSET)
    return [(x, y) for x in xs for y in ys]


def relay_pocket_inner() -> tuple[float, float]:
    return (RELAY_BOARD[0] + RELAY_FIT, RELAY_BOARD[1] + RELAY_FIT)


def module_pocket_inner() -> tuple[float, float]:
    return (MODULE_BODY[0] + MODULE_FIT, MODULE_BODY[1] + MODULE_FIT)


def wago_pocket_depth() -> float:
    return WAGO_DEPTH + WAGO_FIT


def wago_pocket_width(entries: int) -> float:
    return WAGO_WIDTH[entries] + WAGO_FIT


def wago_row_width(row: int) -> float:
    sizes = WAGO_ROWS[row][1]
    return WAGO_WALL_T + sum(wago_pocket_width(n) + WAGO_WALL_T for n in sizes)


def wago_faces() -> tuple[float, float]:
    """Y of the wire-entry faces of the lower and the upper row."""
    lower = WAGO_Y + WAGO_BACK_T + wago_pocket_depth()
    return (lower, lower + WAGO_CHANNEL)


def wago_block_top() -> float:
    """Y of the top of the upper row's back wall."""
    return wago_faces()[1] + wago_pocket_depth() + WAGO_BACK_T


def wago_pocket_x(row: int, index: int) -> float:
    """X of the left inner side of pocket number `index` in a row."""
    sizes = WAGO_ROWS[row][1]
    return (
        WAGO_X
        + WAGO_WALL_T
        + sum(wago_pocket_width(n) + WAGO_WALL_T for n in sizes[:index])
    )


def wago_centre_x(row: int, index: int) -> float:
    """X of the middle of connector number `index` in a row."""
    return wago_pocket_x(row, index) + wago_pocket_width(WAGO_ROWS[row][1][index]) / 2


def wago_pole_x(row: int, index: int, pole: int) -> float:
    """X of wire entry `pole` (counted from the left) of a connector."""
    entries = WAGO_ROWS[row][1][index]
    return wago_centre_x(row, index) + (pole - (entries - 1) / 2) * WAGO_POLE_PITCH


def tie_positions() -> dict[str, tuple[float, float, str, float]]:
    """Every cable tie on the tray: the ones that hold parts and the wire ties."""
    _, relay_d = relay_pocket_inner()
    ties = dict(WIRE_TIES)
    ties["capacitor"] = (CAP_X + CAP_L / 2, CAP_Y, "x", CAP_D + 4.4)
    ties["relay"] = (
        RELAY_X + RELAY_TIE_FROM_LEFT,
        RELAY_Y + relay_d / 2,
        "x",
        relay_d + 2 * RELAY_WALL_T + TIE_SLOT_W + 0.8,
    )
    module_w, _ = module_pocket_inner()
    ties["module"] = (
        MODULE_X + module_w / 2,
        MODULE_Y + MODULE_TIE_FROM_BOTTOM,
        "y",
        module_w + 2 * MODULE_WALL_T + 2.4,
    )
    ties["spare"] = (
        SPARE_X + SPARE_INNER[0] / 2,
        SPARE_Y + SPARE_INNER[1] / 2,
        "y",
        SPARE_INNER[0] + SPARE_WALL_T,
    )
    return ties


def plate_labels() -> list[tuple[str, float, float, float, float]]:
    """Names engraved in the plate under each part: (text, x, y, size, rotation)."""
    labels = [
        ("RASPBERRY PI", PI_X + PI_BOARD[0] / 2, PI_Y + PI_BOARD[1] / 2, 6.0, 0.0),
        ("5V STEP-DOWN", BUCK_X + BUCK_BOARD[0] / 2, BUCK_Y + BUCK_BOARD[1] / 2, 5.0, 0.0),
        # right of the cable-tie groove that runs under the relay pocket
        ("RELAY", RELAY_X + 32.0, RELAY_Y + relay_pocket_inner()[1] / 2, 5.0, 0.0),
        # above the cable-tie groove that runs under the spare pocket
        ("CONVERTER", SPARE_X + SPARE_INNER[0] / 2, SPARE_Y + SPARE_INNER[1] - 11.5, 3.5, 90.0),
        ("CAPACITOR", CAP_X + CAP_L / 2, CAP_Y - SADDLE_W / 2 - 8.0, 3.5, 0.0),
        # above the cable-tie groove that runs under the module's pocket
        (
            "LOCK MODULE",
            MODULE_X + module_pocket_inner()[0] / 2,
            MODULE_Y + module_pocket_inner()[1] / 2 + 4.0,
            4.5,
            0.0,
        ),
    ]
    return labels


def _box(x, y, z, dx, dy, dz) -> bd.Shape:
    return bd.Pos(x, y, z) * bd.Box(dx, dy, dz, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))


def _post(x, y, d) -> bd.Shape:
    return bd.Pos(x, y, PLATE_T) * bd.Cylinder(
        d / 2, POST_H, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def _hole(x, y, d, top) -> bd.Shape:
    return bd.Pos(x, y, -1) * bd.Cylinder(
        d / 2, top + 2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def _tie(x, y, along, spacing) -> list[bd.Shape]:
    """Two slots through the plate, joined by a groove underneath for the tie."""
    half = spacing / 2
    if along == "x":
        slot = (TIE_SLOT_L, TIE_SLOT_W)
        centres = ((x, y - half), (x, y + half))
        groove = (TIE_SLOT_L, spacing + TIE_SLOT_W)
    else:
        slot = (TIE_SLOT_W, TIE_SLOT_L)
        centres = ((x - half, y), (x + half, y))
        groove = (spacing + TIE_SLOT_W, TIE_SLOT_L)
    cuts = [
        _box(cx - slot[0] / 2, cy - slot[1] / 2, -1, slot[0], slot[1], PLATE_T + 2)
        for cx, cy in centres
    ]
    cuts.append(
        _box(x - groove[0] / 2, y - groove[1] / 2, -1, groove[0], groove[1], 1 + TIE_GROOVE_DEPTH)
    )
    return cuts


def _wago_row(row, face_y, entries_up) -> tuple[list[bd.Shape], list[bd.Shape]]:
    """Pockets for one row: a labelled back wall, dividers and a low front lip."""
    label, sizes = WAGO_ROWS[row]
    depth = wago_pocket_depth()
    width = wago_row_width(row)
    if entries_up:
        pocket_y = face_y - depth
        back_y = pocket_y - WAGO_BACK_T
        lip_y = face_y
    else:
        pocket_y = face_y
        back_y = face_y + depth
        lip_y = face_y - WAGO_LIP_T
    adds = [
        _box(WAGO_X, back_y, PLATE_T, width, WAGO_BACK_T, WAGO_WALL_H),
        _box(WAGO_X, lip_y, PLATE_T, width, WAGO_LIP_T, WAGO_LIP_H),
        _box(WAGO_X, pocket_y, PLATE_T, WAGO_WALL_T, depth, WAGO_WALL_H),
    ]
    for index, entries in enumerate(sizes):
        divider_x = wago_pocket_x(row, index) + wago_pocket_width(entries)
        adds.append(_box(divider_x, pocket_y, PLATE_T, WAGO_WALL_T, depth, WAGO_WALL_H))
    sketch = bd.Text(label, font_size=LABEL_SIZE, align=(bd.Align.CENTER, bd.Align.CENTER))
    wall_top = PLATE_T + WAGO_WALL_H
    cuts = [
        bd.Pos(WAGO_X + width / 2, back_y + WAGO_BACK_T / 2, wall_top - LABEL_DEPTH)
        * bd.extrude(sketch, LABEL_DEPTH + 1)
    ]
    return adds, cuts


def tray_shape() -> bd.Shape:
    plate = bd.extrude(
        bd.RectangleRounded(PLATE_W, PLATE_H, CORNER_R, align=(bd.Align.MIN, bd.Align.MIN)),
        PLATE_T,
    )
    adds: list[bd.Shape] = []
    cuts: list[bd.Shape] = []
    post_top = PLATE_T + POST_H

    # Box mounting holes
    for mx, my in mount_hole_centres():
        cuts.append(_hole(mx, my, MOUNT_HOLE_D, PLATE_T))

    # Board posts
    boards = (
        (pi_hole_centres(), PI_POST_D, PI_PILOT_D),
        (buck_hole_centres(), BUCK_POST_D, BUCK_PILOT_D),
    )
    for centres, post_d, pilot_d in boards:
        for hx, hy in centres:
            adds.append(_post(hx, hy, post_d))
            cuts.append(_hole(hx, hy, pilot_d, post_top))

    # Relay pocket: walls all round and two ledges for the board
    rx, ry = RELAY_X, RELAY_Y
    rw, rd = relay_pocket_inner()
    rt = RELAY_WALL_T
    rh = RELAY_LEDGE_H + RELAY_BOARD_T + RELAY_WALL_ABOVE_BOARD
    adds += [
        _box(rx - rt, ry - rt, PLATE_T, rw + 2 * rt, rt, rh),
        _box(rx - rt, ry + rd, PLATE_T, rw + 2 * rt, rt, rh),
        _box(rx - rt, ry, PLATE_T, rt, rd, rh),
        _box(rx + rw, ry, PLATE_T, rt, rd, rh),
        _box(rx, ry, PLATE_T, rw, RELAY_LEDGE_W, RELAY_LEDGE_H),
        _box(rx, ry + rd - RELAY_LEDGE_W, PLATE_T, rw, RELAY_LEDGE_W, RELAY_LEDGE_H),
    ]

    # Lock module pocket: walls all round
    mx, my = MODULE_X, MODULE_Y
    mw, md = module_pocket_inner()
    mt, mh = MODULE_WALL_T, MODULE_WALL_H
    adds += [
        _box(mx - mt, my - mt, PLATE_T, mw + 2 * mt, mt, mh),
        _box(mx - mt, my + md, PLATE_T, mw + 2 * mt, mt, mh),
        _box(mx - mt, my, PLATE_T, mt, md, mh),
        _box(mx + mw, my, PLATE_T, mt, md, mh),
    ]

    # Spare pocket: low walls with openings for wires and one cable tie
    sx, sy = SPARE_X, SPARE_Y
    sw, sh = SPARE_INNER
    t, h = SPARE_WALL_T, SPARE_WALL_H
    wire_gap = 12.0
    tie_gap = 6.0
    side_len = (sh - tie_gap) / 2
    bottom_len = (sw + 2 * t - wire_gap) / 2
    adds += [
        # top wall
        _box(sx - t, sy + sh, PLATE_T, sw + 2 * t, t, h),
        # bottom wall, open in the middle for wires
        _box(sx - t, sy - t, PLATE_T, bottom_len, t, h),
        _box(sx + sw + t - bottom_len, sy - t, PLATE_T, bottom_len, t, h),
        # side walls, open in the middle for the cable tie
        _box(sx - t, sy, PLATE_T, t, side_len, h),
        _box(sx - t, sy + sh - side_len, PLATE_T, t, side_len, h),
        _box(sx + sw, sy, PLATE_T, t, side_len, h),
        _box(sx + sw, sy + sh - side_len, PLATE_T, t, side_len, h),
    ]

    # Capacitor: two saddles
    cap_r = CAP_D / 2 + CAP_FIT
    for saddle_x in (CAP_X + 3.0, CAP_X + CAP_L - 3.0 - SADDLE_T):
        adds.append(_box(saddle_x, CAP_Y - SADDLE_W / 2, PLATE_T, SADDLE_T, SADDLE_W, SADDLE_H))
    cuts.append(
        bd.Pos(CAP_X - 2, CAP_Y, PLATE_T + CAP_LIFT + cap_r)
        * bd.Rot(0, 90, 0)
        * bd.Cylinder(cap_r, CAP_L + 4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    )

    # Wago rows
    lower_face, upper_face = wago_faces()
    for row, face_y, entries_up in ((0, lower_face, True), (1, upper_face, False)):
        row_adds, row_cuts = _wago_row(row, face_y, entries_up)
        adds += row_adds
        cuts += row_cuts

    # Cable-tie slots
    for x, y, along, spacing in tie_positions().values():
        cuts += _tie(x, y, along, spacing)

    # Names engraved in the plate under each part
    for text, x, y, size, turn in plate_labels():
        sketch = bd.Text(text, font_size=size, align=(bd.Align.CENTER, bd.Align.CENTER))
        cuts.append(
            bd.Pos(x, y, PLATE_T - LABEL_DEPTH)
            * bd.Rot(0, 0, turn)
            * bd.extrude(sketch, LABEL_DEPTH + 1)
        )

    body = plate + adds
    body = body - cuts
    body.label = "tray"
    return body


@step(out="../STEP/tray.step")
@stl(out="../STL/tray.stl", mesh_tolerance=4e-4)
def tray():
    return tray_shape()


if __name__ == "__main__":
    tray()
