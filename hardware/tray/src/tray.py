"""Mounting tray for the door controller box.

One flat plate that carries every part inside the box: the Raspberry Pi, the
5V step-down, the relay module, the 12V buffer capacitor, two Wago connectors
for +12V and GND, and a spare pocket for the Wiegand converter or a level
shifter. Cable-tie slots hold the wiring in place.

All sizes are millimetres. The origin is the plate's bottom-left corner as
seen from the front, with the cables entering along the bottom edge.

Sizes marked PLACEHOLDER are guesses until the real parts are measured.
"""

from __future__ import annotations

from cadgen import build123d as bd
from cadgen import step, stl

# --- Plate -----------------------------------------------------------------
PLATE_W = 176.0  # PLACEHOLDER: depends on the box
PLATE_H = 154.0  # PLACEHOLDER: depends on the box
PLATE_T = 3.0
CORNER_R = 4.0
MOUNT_HOLE_D = 4.5  # PLACEHOLDER: depends on how the box takes screws
MOUNT_INSET = 5.0

POST_H = 5.0  # clearance under every board for solder joints

# --- Raspberry Pi 3/4/5 (official mechanical drawing) ------------------------
PI_X, PI_Y = 6.0, 88.0
PI_BOARD = (85.0, 56.0)
PI_HOLES = ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))
PI_POST_D = 6.0
PI_PILOT_D = 2.2  # M2.5 screw cutting its own thread

# --- Step-down, LM2596 with display (shop listing: 65 x 35, holes 61 x 31) ---
BUCK_X, BUCK_Y = 6.0, 42.0
BUCK_BOARD = (65.0, 35.0)
BUCK_HOLE_SPACING = (61.0, 31.0)
BUCK_POST_D = 6.0
BUCK_PILOT_D = 2.6  # PLACEHOLDER: assumes 3 mm holes and M3 screws

# --- Relay module, 1-channel 5V low-level (shop listing: 43 x 18 x 18) -------
# The board has no mounting holes, so it rests on two ledges inside a walled
# pocket and a cable tie over the relay body holds it down. The screw
# terminals are at the +X end.
RELAY_X, RELAY_Y = 90.0, 50.0  # bottom-left inner corner of the pocket
RELAY_BOARD = (43.0, 18.0)
RELAY_BOARD_T = 1.6
RELAY_FIT = 0.4
RELAY_WALL_T = 1.6
RELAY_LEDGE_W = 1.2
RELAY_LEDGE_H = 2.5  # clearance under the board for solder joints
RELAY_WALL_ABOVE_BOARD = 0.9  # low enough to stay under the terminals' wire entries
RELAY_TIE_FROM_LEFT = 22.5  # over the middle of the relay body

# --- Spare pocket: Wiegand converter or level shifter ------------------------
SPARE_X, SPARE_Y = 142.0, 88.0
SPARE_INNER = (30.0, 56.0)  # PLACEHOLDER
SPARE_WALL_T = 1.6
SPARE_WALL_H = 5.0

# --- Buffer capacitor, lying along X -----------------------------------------
CAP_D = 16.0  # PLACEHOLDER
CAP_L = 26.0  # PLACEHOLDER
CAP_X = 8.0  # left end of the capacitor body
CAP_Y = 19.0  # capacitor axis
CAP_LIFT = 1.5
CAP_FIT = 0.3
SADDLE_T = 3.0
SADDLE_W = 22.0
SADDLE_H = 7.0

# --- Wago 221 lever connectors, wire entries facing +Y -----------------------
WAGO_X, WAGO_Y = 58.0, 8.0
WAGO_BODY = (29.9, 18.6, 8.3)  # PLACEHOLDER: 5-way 221-415, from memory
WAGO_COUNT = 2
WAGO_LABELS = ("+12V", "GND")
WAGO_FIT = 0.3
WAGO_WALL_T = 2.0
WAGO_WALL_H = 5.5
WAGO_LIP_T = 1.2
WAGO_LIP_H = 1.0

# --- Cable-tie slots ---------------------------------------------------------
TIE_SLOT_L = 3.5
TIE_SLOT_W = 1.6
TIE_GROOVE_DEPTH = 1.4
# (x, y, direction the wires run, distance between the two slots)
TIE_ANCHORS = (
    # wiring channel above the Wago connectors
    (25.0, 35.0, "x", 8.0),
    (50.0, 35.0, "x", 8.0),
    (135.0, 35.0, "x", 8.0),
    (160.0, 35.0, "x", 8.0),
    # between the step-down and the relay
    (77.5, 60.0, "y", 7.0),
    # right-hand channel, up to the spare pocket
    (166.0, 62.0, "y", 8.0),
    # free area beside the Pi's USB ports
    (116.0, 112.0, "x", 8.0),
    # strain relief for the three incoming cables
    (49.0, 16.0, "y", 10.0),
    (136.0, 16.0, "y", 10.0),
    (160.0, 16.0, "y", 10.0),
)

LABEL_SIZE = 5.0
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


def relay_pocket_inner() -> tuple[float, float]:
    return (RELAY_BOARD[0] + RELAY_FIT, RELAY_BOARD[1] + RELAY_FIT)


def wago_pocket_inner() -> tuple[float, float]:
    return (WAGO_BODY[0] + WAGO_FIT, WAGO_BODY[1] + WAGO_FIT)


def wago_pocket_origin(index: int) -> tuple[float, float]:
    """Bottom-left inner corner of pocket number `index`."""
    inner_w, _ = wago_pocket_inner()
    return (WAGO_X + WAGO_WALL_T + index * (inner_w + WAGO_WALL_T), WAGO_Y + WAGO_WALL_T)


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


def tray_shape() -> bd.Shape:
    plate = bd.extrude(
        bd.RectangleRounded(PLATE_W, PLATE_H, CORNER_R, align=(bd.Align.MIN, bd.Align.MIN)),
        PLATE_T,
    )
    adds: list[bd.Shape] = []
    cuts: list[bd.Shape] = []
    post_top = PLATE_T + POST_H

    # Box mounting holes
    for mx in (MOUNT_INSET, PLATE_W - MOUNT_INSET):
        for my in (MOUNT_INSET, PLATE_H - MOUNT_INSET):
            cuts.append(_hole(mx, my, MOUNT_HOLE_D, PLATE_T))

    # Board posts
    boards = (
        (pi_hole_centres(), PI_POST_D, PI_PILOT_D),
        (centred_holes(BUCK_X, BUCK_Y, BUCK_BOARD, BUCK_HOLE_SPACING), BUCK_POST_D, BUCK_PILOT_D),
    )
    for centres, post_d, pilot_d in boards:
        for hx, hy in centres:
            adds.append(_post(hx, hy, post_d))
            cuts.append(_hole(hx, hy, pilot_d, post_top))

    # Relay pocket: walls all round, two ledges for the board, one cable tie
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
    cuts += _tie(
        rx + RELAY_TIE_FROM_LEFT, ry + rd / 2, "x", rd + 2 * rt + TIE_SLOT_W + 0.8
    )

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
    cuts += _tie(sx + sw / 2, sy + sh / 2, "y", sw + t)

    # Capacitor: two saddles and a cable tie between them
    cap_r = CAP_D / 2 + CAP_FIT
    for saddle_x in (CAP_X + 3.0, CAP_X + CAP_L - 3.0 - SADDLE_T):
        adds.append(_box(saddle_x, CAP_Y - SADDLE_W / 2, PLATE_T, SADDLE_T, SADDLE_W, SADDLE_H))
    cuts.append(
        bd.Pos(CAP_X - 2, CAP_Y, PLATE_T + CAP_LIFT + cap_r)
        * bd.Rot(0, 90, 0)
        * bd.Cylinder(cap_r, CAP_L + 4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    )
    cuts += _tie(CAP_X + CAP_L / 2, CAP_Y, "x", CAP_D + 4.4)

    # Wago pockets: back wall, dividers and a low front lip under the wire entries
    inner_w, inner_d = wago_pocket_inner()
    block_w = WAGO_WALL_T + WAGO_COUNT * (inner_w + WAGO_WALL_T)
    adds.append(_box(WAGO_X, WAGO_Y, PLATE_T, block_w, WAGO_WALL_T, WAGO_WALL_H))
    for i in range(WAGO_COUNT + 1):
        adds.append(
            _box(
                WAGO_X + i * (inner_w + WAGO_WALL_T),
                WAGO_Y,
                PLATE_T,
                WAGO_WALL_T,
                WAGO_WALL_T + inner_d,
                WAGO_WALL_H,
            )
        )
    adds.append(
        _box(WAGO_X, WAGO_Y + WAGO_WALL_T + inner_d, PLATE_T, block_w, WAGO_LIP_T, WAGO_LIP_H)
    )
    for i, text in enumerate(WAGO_LABELS[:WAGO_COUNT]):
        px, _ = wago_pocket_origin(i)
        sketch = bd.Text(text, font_size=LABEL_SIZE, align=(bd.Align.CENTER, bd.Align.CENTER))
        cuts.append(
            bd.Pos(px + inner_w / 2, WAGO_Y / 2, PLATE_T - LABEL_DEPTH)
            * bd.extrude(sketch, LABEL_DEPTH + 1)
        )

    # Cable-tie slots along the wiring routes
    for x, y, along, spacing in TIE_ANCHORS:
        cuts += _tie(x, y, along, spacing)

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
