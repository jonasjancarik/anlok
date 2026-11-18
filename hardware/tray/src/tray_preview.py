"""The tray fully fitted out, to check the layout and the wiring routes.

Every part is a simple stand-in block, and every wire from the wiring diagram
is drawn along the route it would take on the tray. The blocks and routes show
where things go and how much room they need. They are not accurate models.
"""

from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step

import tray as t
from tray import tray

BOARD_T = 1.6

# Heights that wires run at, above the underside of the plate
Z_LOW = t.PLATE_T + 0.9  # lying on the plate
Z_C = t.PLATE_T + 1.1
Z_A = t.PLATE_T + 2.9  # level with the Wago wire entries
Z_B = t.PLATE_T + 4.7
Z_D = t.PLATE_T + 6.6  # crossing over the wires below
Z_CABLE = t.PLATE_T + 3.2

# The four lanes of the wiring channel between the Wago rows (Y positions)
LANE_1, LANE_2, LANE_3, LANE_4 = 30.0, 31.7, 33.5, 35.2

CABLE_READER_X = t.WIRE_TIES["cable_reader"][0]
CABLE_IO_X = t.WIRE_TIES["cable_io"][0]
CABLE_SUPPLY_X = t.WIRE_TIES["cable_supply"][0]
CABLE_END_Y = 14.0

# Step-down screw terminals
BUCK_TERMINAL_Z = t.PLATE_T + t.POST_H + BOARD_T + 4.5
BUCK_MINUS_Y = t.BUCK_Y + t.BUCK_BOARD[1] / 2 - 2.5
BUCK_PLUS_Y = t.BUCK_Y + t.BUCK_BOARD[1] / 2 + 2.5

# Relay board, sitting in its pocket
RELAY_BX = t.RELAY_X + t.RELAY_FIT / 2
RELAY_BY = t.RELAY_Y + t.RELAY_FIT / 2
RELAY_TOP = t.PLATE_T + t.RELAY_LEDGE_H + t.RELAY_BOARD_T
RELAY_HEADER_X = RELAY_BX + 41.4
RELAY_TERMINAL_Z = RELAY_TOP + 4.5

PI_TOP = t.PLATE_T + t.POST_H + BOARD_T
HOUSING_H = 14.0  # push-on jumper housing
PIN_BASE_H = 2.5


def _centre_align():
    return (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def _box(x, y, z, dx, dy, dz, label, colour) -> bd.Shape:
    solid = bd.Pos(x, y, z) * bd.Box(dx, dy, dz, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
    solid.label = label
    solid.color = colour
    return solid


def _cyl(x, y, z, d, h, label, colour) -> bd.Shape:
    solid = bd.Pos(x, y, z) * bd.Cylinder(d / 2, h, align=_centre_align())
    solid.label = label
    solid.color = colour
    return solid


def _group(label, children) -> bd.Shape:
    return bd.Compound(children=children, label=label)


def _segments(points, d) -> bd.Shape:
    """A wire as straight cylinders with ball joints. Used when a sweep fails."""
    parts = []
    for a, b in zip(points, points[1:]):
        parts.append(
            bd.Plane(origin=a, z_dir=(b - a).normalized())
            * bd.Cylinder(d / 2, (b - a).length, align=_centre_align())
        )
    for p in points[1:-1]:
        parts.append(bd.Pos(p.X, p.Y, p.Z) * bd.Sphere(d / 2))
    return parts[0] + parts[1:]


def _wire(label, colour, d, points, radius=2.2) -> bd.Shape:
    """A round wire along a path with rounded bends."""
    pts = [bd.Vector(*p) for p in points]
    solid = None
    shortest = min((b - a).length for a, b in zip(pts, pts[1:]))
    bend = min(radius, shortest * 0.45)
    if len(pts) > 2 and bend >= d * 0.75:
        try:
            path = bd.FilletPolyline(*pts, radius=bend)
            profile = bd.Plane(origin=pts[0], z_dir=(pts[1] - pts[0]).normalized()) * bd.Circle(
                d / 2
            )
            swept = bd.sweep(profile, path=path)
            if swept.is_valid and swept.volume > 0:
                solid = swept
        except Exception:
            solid = None
    if solid is None:
        solid = _segments(pts, d)
    solid.label = label
    solid.color = colour
    return solid


def _tie(name, top_z, colour) -> bd.Shape:
    """A cable tie: two legs up through the slots, a strap across and its head."""
    x, y, along, spacing = t.tie_positions()[name]
    strap_w, strap_t = 2.6, 1.0
    half = spacing / 2
    if along == "x":
        legs = [(x - strap_w / 2, y - half - strap_t / 2), (x - strap_w / 2, y + half - strap_t / 2)]
        leg = (strap_w, strap_t)
        bar = (x - strap_w / 2, y - half - strap_t / 2, strap_w, spacing + strap_t)
        head = (x - 2.3, y + half - 2.0, 4.6, 4.2)
    else:
        legs = [(x - half - strap_t / 2, y - strap_w / 2), (x + half - strap_t / 2, y - strap_w / 2)]
        leg = (strap_t, strap_w)
        bar = (x - half - strap_t / 2, y - strap_w / 2, spacing + strap_t, strap_w)
        head = (x + half - 2.0, y - 2.3, 4.2, 4.6)
    parts = [
        _box(lx, ly, 0.0, leg[0], leg[1], top_z, f"tie_{name}_leg_{i + 1}", colour)
        for i, (lx, ly) in enumerate(legs)
    ]
    parts.append(_box(bar[0], bar[1], top_z, bar[2], bar[3], strap_t, f"tie_{name}_strap", colour))
    parts.append(
        _box(head[0], head[1], top_z - 2.4, head[2], head[3], 3.4, f"tie_{name}_head", colour)
    )
    return _group(f"tie_{name}", parts)


def _pi_pin(number: int) -> tuple[float, float]:
    """Position of a header pin on the Pi as it sits on the tray (turned 180 degrees)."""
    column = (number - 1) // 2
    x = t.PI_X + t.PI_BOARD[0] - 8.37 - 2.54 * column
    y = t.PI_Y + (2.23 if number % 2 == 0 else 4.77)
    return (x, y)


def _from_lower(index, pole, lane_y, lane_z):
    """Start of a wire in the lower Wago row, out to its lane in the channel."""
    x = t.wago_pole_x(index, pole)
    face, _ = t.wago_faces()
    return [(x, face - 9.0, Z_A), (x, face + 1.5, Z_A), (x, lane_y, lane_z)]


def _from_upper(index, pole, lane_y, lane_z):
    """Start of a wire in the upper Wago row, out to its lane in the channel."""
    x = t.wago_pole_x(index, pole)
    _, face = t.wago_faces()
    return [(x, face + 9.0, Z_A), (x, face - 1.5, Z_A), (x, lane_y, lane_z)]


def _to_cable(core_x, lane_y, lane_z, cable_x, offset):
    """End of a wire: along its lane, up and over the other lanes, into a cable."""
    return [
        (core_x - 4.0, lane_y, lane_z),
        (core_x, lane_y, Z_D),
        (core_x, 19.0, Z_D),
        (cable_x + offset, CABLE_END_Y - 2.5, Z_CABLE),
    ]


def _link(row, index, colour) -> bd.Shape:
    """The short U-shaped link between two neighbouring connectors of a row."""
    lower_face, upper_face = t.wago_faces()
    xa = t.wago_pole_x(index, 2)
    xb = t.wago_pole_x(index + 1, 0)
    if row == "lower":
        inside, outside = lower_face - 9.0, lower_face + 3.0
    else:
        inside, outside = upper_face + 9.0, upper_face - 3.0
    points = [(xa, inside, Z_A), (xa, outside, Z_A), (xb, outside, Z_A), (xb, inside, Z_A)]
    return _wire(f"link_{row}_{index + 1}", colour, 1.6, points)


def _jumper_end(px, py, lane_y, run_z, over_z):
    """Last stretch of a jumper wire: up beside the Pi, over and down onto its pin."""
    housing_top = PI_TOP + PIN_BASE_H + HOUSING_H
    return [(px, lane_y, run_z), (px, lane_y, over_z), (px, py, over_z), (px, py, housing_top + 0.4)]


@step(out="../STEP/tray_preview.step")
def tray_preview():
    plate_top = t.PLATE_T
    board_z = plate_top + t.POST_H
    lower_face, upper_face = t.wago_faces()

    green = srgb("#1F7A3A")
    blue = srgb("#1F4FA8")
    black = srgb("#1B1B1B")
    silver = srgb("#B9BDC2")
    steel = srgb("#8D9299")
    orange = srgb("#F28C28")
    clear = srgb("#D8DCE0", 0.6)
    grey = srgb("#8A8F96")
    sheath = srgb("#6E7379")
    red = srgb("#C62828")
    dark = srgb("#262626")
    brown = srgb("#7A4B2A")
    yellow = srgb("#E9B800")
    relay_blue = srgb("#2E7DD1")
    relay_violet = srgb("#7E3FB5")
    data_green = srgb("#2E9E4F")
    data_teal = srgb("#12A5A5")

    base = tray()
    base.label = "tray"
    base.color = srgb("#F4F4F1")

    # --- Parts ---------------------------------------------------------------
    px, py = t.PI_X, t.PI_Y
    pi = _group(
        "raspberry_pi",
        [
            _box(px, py, board_z, *t.PI_BOARD, BOARD_T, "pi_board", green),
            _box(px - 2.5, py + 39.0, PI_TOP, 20.0, 15.0, 16.0, "pi_usb_a", silver),
            _box(px - 2.5, py + 21.0, PI_TOP, 20.0, 15.0, 16.0, "pi_usb_b", silver),
            _box(px - 2.5, py + 2.0, PI_TOP, 21.5, 16.0, 13.5, "pi_ethernet", silver),
            _box(px + 27.0, py + 1.0, PI_TOP, 51.0, 5.0, PIN_BASE_H, "pi_header_base", black),
            _box(px + 27.6, py + 1.8, PI_TOP + PIN_BASE_H, 49.8, 3.4, 6.0, "pi_header_pins", steel),
            _box(px + 46.0, py + 22.0, PI_TOP, 15.0, 15.0, 2.4, "pi_processor", silver),
        ],
    )

    bx, by = t.BUCK_X, t.BUCK_Y
    buck = _group(
        "step_down",
        [
            _box(bx, by, board_z, *t.BUCK_BOARD, BOARD_T, "step_down_board", blue),
            _box(bx + 1.0, by + 12.0, PI_TOP, 8.0, 11.0, 10.0, "step_down_input", blue),
            _box(bx + 56.0, by + 12.0, PI_TOP, 8.0, 11.0, 10.0, "step_down_output", blue),
            _box(bx + 21.0, by + 20.0, PI_TOP, 23.0, 10.0, 7.0, "step_down_display", black),
            _box(bx + 26.0, by + 4.0, PI_TOP, 12.0, 12.0, 7.0, "step_down_coil", black),
        ],
    )

    relay_z = plate_top + t.RELAY_LEDGE_H
    relay = _group(
        "relay_module",
        [
            _box(RELAY_BX, RELAY_BY, relay_z, *t.RELAY_BOARD, t.RELAY_BOARD_T, "relay_board", blue),
            _box(RELAY_BX + 0.7, RELAY_BY + 1.5, RELAY_TOP, 8.0, 15.0, 10.0, "relay_contacts", blue),
            _box(RELAY_BX + 10.5, RELAY_BY + 1.25, RELAY_TOP, 19.0, 15.5, 15.7, "relay_body", blue),
            _box(
                RELAY_HEADER_X - 1.3, RELAY_BY + 5.0, RELAY_TOP, 2.6, 8.0, PIN_BASE_H,
                "relay_header_base", black,
            ),
        ],
    )

    sw, sh = t.SPARE_INNER
    converter = _box(
        t.SPARE_X + 2.0, t.SPARE_Y + 4.0, plate_top, sw - 4.0, sh - 8.0, 8.0,
        "wiegand_converter", grey,
    )

    cap_z = plate_top + t.CAP_LIFT + t.CAP_D / 2 + t.CAP_FIT
    cap_body = (
        bd.Pos(t.CAP_X, t.CAP_Y, cap_z)
        * bd.Rot(0, 90, 0)
        * bd.Cylinder(t.CAP_D / 2, t.CAP_L, align=_centre_align())
    )
    cap_body.label = "capacitor_body"
    cap_body.color = black
    cap_end = t.CAP_X + t.CAP_L
    first_pole = t.wago_pole_x(0, 0)
    cap_legs = [
        _wire(
            "capacitor_leg_minus", silver, 0.8,
            [
                (cap_end, t.CAP_Y - 3.75, cap_z),
                (cap_end + 3.0, t.CAP_Y - 3.75, cap_z),
                (first_pole, lower_face + 2.4, Z_A),
                (first_pole, lower_face - 9.0, Z_A),
            ],
            radius=1.4,
        ),
        _wire(
            "capacitor_leg_plus", silver, 0.8,
            [
                (cap_end, t.CAP_Y + 3.75, cap_z),
                (cap_end + 3.0, t.CAP_Y + 3.75, cap_z),
                (first_pole, upper_face - 2.4, Z_A),
                (first_pole, upper_face + 9.0, Z_A),
            ],
            radius=1.4,
        ),
    ]
    capacitor = _group("capacitor", [cap_body, *cap_legs])

    wagos = []
    body_w, body_d, body_h = t.WAGO_BODY
    for row, (_, count), front_y, direction in (
        ("lower", t.WAGO_ROWS[0], lower_face - 0.15, -1),
        ("upper", t.WAGO_ROWS[1], upper_face + 0.15, 1),
    ):
        for i in range(count):
            wx = t.wago_centre_x(i) - body_w / 2
            y_min = front_y - body_d if direction < 0 else front_y
            cover_y = y_min if direction < 0 else y_min + body_d - 3.5
            clear_y = y_min + 3.5 if direction < 0 else y_min
            wagos.append(
                _group(
                    f"wago_{row}_{i + 1}",
                    [
                        _box(wx, clear_y, plate_top, body_w, body_d - 3.5, body_h,
                             f"wago_{row}_{i + 1}_body", clear),
                        _box(wx, cover_y, plate_top, body_w, 3.5, body_h,
                             f"wago_{row}_{i + 1}_cover", orange),
                    ],
                )
            )

    # --- Incoming cables -------------------------------------------------------
    cables = []
    for name, cx in (("reader", CABLE_READER_X), ("io", CABLE_IO_X), ("supply", CABLE_SUPPLY_X)):
        outer = (
            bd.Pos(cx, -16.0, plate_top + 3.25)
            * bd.Rot(-90, 0, 0)
            * bd.Cylinder(3.25, CABLE_END_Y + 16.0, align=_centre_align())
        )
        outer.label = f"cable_{name}"
        outer.color = sheath
        cables.append(outer)

    # --- Wires -----------------------------------------------------------------
    w = []
    in_plus_x, in_minus_x = t.BUCK_X - 3.2, t.BUCK_X - 1.5
    no_x, com_x = t.BUCK_X - 6.6, t.BUCK_X - 4.9
    buck_in_x = t.BUCK_X + 5.0
    riser_z = 12.5

    # GND row
    w.append(_wire("gnd_to_step_down", dark, 1.6, _from_lower(0, 1, LANE_2, Z_B) + [
        (in_minus_x, LANE_2, Z_B),
        (in_minus_x, LANE_2 + 4.8, riser_z),
        (in_minus_x, BUCK_MINUS_Y, BUCK_TERMINAL_Z),
        (buck_in_x, BUCK_MINUS_Y, BUCK_TERMINAL_Z),
    ]))
    w.append(_wire("gnd_to_converter", dark, 1.4, _from_lower(1, 1, LANE_2, Z_C) + [
        (88.0, LANE_2, Z_C),
        (88.0, 65.0, Z_LOW),
        (6.4, 65.0, Z_LOW),
        (6.4, 95.4, Z_LOW),
        (19.2, 95.4, Z_LOW),
        (19.2, t.SPARE_Y + 5.0, plate_top + 4.5),
    ]))
    w.append(_wire("gnd_to_reader", dark, 1.6,
                   _from_lower(2, 1, LANE_2, Z_A)
                   + _to_cable(CABLE_READER_X - 2.7, LANE_2, Z_A, CABLE_READER_X, -1.2)))
    w.append(_wire("gnd_to_lock_module", dark, 1.6,
                   _from_lower(3, 1, LANE_1, Z_B)
                   + _to_cable(CABLE_IO_X - 2.7, LANE_1, Z_B, CABLE_IO_X, -1.2)))
    w.append(_wire("gnd_from_supply", dark, 1.6,
                   _from_lower(3, 2, LANE_1, Z_A)
                   + _to_cable(CABLE_SUPPLY_X - 0.9, LANE_1, Z_A, CABLE_SUPPLY_X, -0.6)))
    for i in range(t.WAGO_ROWS[0][1] - 1):
        w.append(_link("lower", i, dark))

    # +12V row
    w.append(_wire("12v_to_step_down", red, 1.6, _from_upper(0, 1, LANE_3, Z_B) + [
        (in_plus_x, LANE_3, Z_B),
        (in_plus_x, LANE_3 + 4.8, riser_z),
        (in_plus_x, BUCK_PLUS_Y, BUCK_TERMINAL_Z),
        (buck_in_x, BUCK_PLUS_Y, BUCK_TERMINAL_Z),
    ]))
    w.append(_wire("12v_to_reader", red, 1.6,
                   _from_upper(1, 1, LANE_3, Z_A)
                   + _to_cable(CABLE_READER_X - 0.9, LANE_3, Z_A, CABLE_READER_X, -0.4)))
    w.append(_wire("12v_to_lock_module", red, 1.6,
                   _from_upper(2, 1, LANE_4, Z_B)
                   + _to_cable(CABLE_IO_X - 0.9, LANE_4, Z_B, CABLE_IO_X, -0.4)))
    w.append(_wire("12v_from_supply", red, 1.6,
                   _from_upper(2, 2, LANE_4, Z_A)
                   + _to_cable(CABLE_SUPPLY_X + 0.9, LANE_4, Z_A, CABLE_SUPPLY_X, 0.6)))
    for i in range(t.WAGO_ROWS[1][1] - 1):
        w.append(_link("upper", i, red))

    # Relay contacts to the lock module's cable
    com_y, no_y = RELAY_BY + 9.0, RELAY_BY + 14.0
    w.append(_wire("relay_com_to_lock_module", relay_blue, 1.4, [
        (RELAY_BX + 5.0, com_y, RELAY_TERMINAL_Z),
        (46.0, com_y, RELAY_TERMINAL_Z),
        (46.0, 74.0, Z_A),
        (46.0, 68.4, Z_A),
        (com_x, 68.4, Z_A),
        (com_x, 63.5, Z_D),
        (com_x, 29.0, Z_D),
        (com_x, 26.7, Z_LOW),
        (CABLE_IO_X + 2.7, 26.7, Z_LOW),
        (CABLE_IO_X + 2.7, 17.0, Z_LOW),
        (CABLE_IO_X + 0.9, CABLE_END_Y - 2.5, Z_CABLE),
    ]))
    w.append(_wire("relay_no_to_lock_module", relay_violet, 1.4, [
        (RELAY_BX + 5.0, no_y, RELAY_TERMINAL_Z),
        (44.3, no_y, RELAY_TERMINAL_Z),
        (44.3, 79.0, Z_A),
        (44.3, 66.7, Z_A),
        (no_x, 66.7, Z_A),
        (no_x, 61.8, Z_D),
        (no_x, 29.0, Z_D),
        (no_x, 25.0, Z_LOW),
        (CABLE_IO_X + 0.9, 25.0, Z_LOW),
        (CABLE_IO_X + 0.9, 17.0, Z_LOW),
        (CABLE_IO_X + 0.3, CABLE_END_Y - 2.5, Z_CABLE),
    ]))

    # Reader data lines to the converter
    w.append(_wire("reader_d0_to_converter", data_green, 1.2, [
        (CABLE_READER_X + 0.4, CABLE_END_Y - 2.5, Z_CABLE),
        (CABLE_READER_X + 0.9, 19.0, Z_D),
        (CABLE_READER_X + 0.9, 37.5, Z_D),
        (CABLE_READER_X - 4.0, 37.5, Z_LOW),
        (90.0, 37.5, Z_LOW),
        (90.0, 66.7, Z_LOW),
        (8.2, 66.7, Z_LOW),
        (8.2, 93.7, Z_LOW),
        (21.0, 93.7, Z_LOW),
        (21.0, t.SPARE_Y + 5.0, plate_top + 4.5),
    ]))
    w.append(_wire("reader_d1_to_converter", data_teal, 1.2, [
        (CABLE_READER_X + 1.2, CABLE_END_Y - 2.5, Z_CABLE),
        (CABLE_READER_X + 2.7, 19.0, Z_D),
        (CABLE_READER_X + 2.7, 39.2, Z_D),
        (CABLE_READER_X - 2.0, 39.2, Z_LOW),
        (92.0, 39.2, Z_LOW),
        (92.0, 68.4, Z_LOW),
        (10.0, 68.4, Z_LOW),
        (10.0, 92.0, Z_LOW),
        (22.8, 92.0, Z_LOW),
        (22.8, t.SPARE_Y + 5.0, plate_top + 4.5),
    ]))

    # Step-down output to the Pi
    out_x = t.BUCK_X + t.BUCK_BOARD[0] - 5.0
    run_z = BUCK_TERMINAL_Z
    pin2, pin9 = _pi_pin(2), _pi_pin(9)
    w.append(_wire("5v_to_pi_pin_2", red, 1.4, [
        (out_x, BUCK_PLUS_Y, run_z),
        (t.BUCK_X + t.BUCK_BOARD[0] + 3.9, BUCK_PLUS_Y, run_z),
        (t.BUCK_X + t.BUCK_BOARD[0] + 3.9, 96.0, run_z),
    ] + _jumper_end(*pin2, 96.0, run_z, 30.0)))
    w.append(_wire("gnd_to_pi_pin_9", dark, 1.4, [
        (out_x, BUCK_MINUS_Y, run_z),
        (t.BUCK_X + t.BUCK_BOARD[0] + 2.2, BUCK_MINUS_Y, run_z),
        (t.BUCK_X + t.BUCK_BOARD[0] + 2.2, 90.6, run_z),
    ] + _jumper_end(*pin9, 90.6, run_z, 32.0)))

    # Pi to the relay's control pins
    relay_housing_top = RELAY_TOP + PIN_BASE_H + HOUSING_H
    jumper_z, relay_over_z = 18.0, relay_housing_top + 3.4
    for name, colour, pin, lane_y, turn_x, header_dy in (
        ("pi_pin_4_to_relay_vcc", red, 4, 96.0, 99.0, 11.54),
        ("pi_pin_6_to_relay_gnd", brown, 6, 94.2, 100.8, 9.0),
        ("pi_pin_12_to_relay_in", yellow, 12, 92.4, 102.6, 6.46),
    ):
        pin_x, pin_y = _pi_pin(pin)
        header_y = RELAY_BY + header_dy
        w.append(_wire(name, colour, 1.4, list(reversed(_jumper_end(pin_x, pin_y, lane_y, jumper_z, 30.0))) + [
            (turn_x, lane_y, jumper_z),
            (turn_x, header_y, relay_over_z),
            (RELAY_HEADER_X, header_y, relay_over_z),
            (RELAY_HEADER_X, header_y, relay_housing_top + 0.4),
        ]))

    # Jumper housings on the pins that are in use
    housings = []
    for pin in (2, 4, 6, 9, 12):
        hx, hy = _pi_pin(pin)
        housings.append(_box(hx - 1.25, hy - 1.25, PI_TOP + PIN_BASE_H, 2.5, 2.5, HOUSING_H,
                             f"housing_pi_pin_{pin}", black))
    for name, header_dy in (("vcc", 11.54), ("gnd", 9.0), ("in", 6.46)):
        housings.append(_box(RELAY_HEADER_X - 1.25, RELAY_BY + header_dy - 1.25,
                             RELAY_TOP + PIN_BASE_H, 2.5, 2.5, HOUSING_H,
                             f"housing_relay_{name}", black))

    # Converter's USB lead into the Pi
    usb_y = t.PI_Y + 28.5
    usb_z = PI_TOP + 4.5
    usb = _group("usb_lead", [
        _box(t.PI_X - 19.0, usb_y - 6.0, usb_z - 2.25, 16.5, 12.0, 4.5, "usb_plug", black),
        _wire("usb_cable", black, 3.5, [
            (t.PI_X - 18.0, usb_y, usb_z),
            (50.0, usb_y, usb_z),
            (41.0, usb_y, plate_top + 7.4),
            (t.SPARE_X + sw - 3.0, usb_y, plate_top + 7.4),
        ], radius=4.0),
    ])

    # --- Screws ----------------------------------------------------------------
    screws = []
    for i, (hx, hy) in enumerate(t.pi_hole_centres()):
        screws.append(_cyl(hx, hy, PI_TOP, 4.5, 1.8, f"screw_pi_{i + 1}", steel))
    for i, (hx, hy) in enumerate(t.buck_hole_centres()):
        screws.append(_cyl(hx, hy, PI_TOP, 5.5, 2.0, f"screw_step_down_{i + 1}", steel))
    for i, (hx, hy) in enumerate(t.mount_hole_centres()):
        screws.append(_cyl(hx, hy, plate_top, 7.5, 2.6, f"screw_mount_{i + 1}", steel))

    # --- Cable ties --------------------------------------------------------------
    tie_tops = {
        "wago_lower": plate_top + body_h + 0.2,
        "wago_upper": plate_top + body_h + 0.2,
        "capacitor": cap_z + t.CAP_D / 2 + 0.3,
        "relay": RELAY_TOP + 15.7 + 0.2,
        "spare": plate_top + 8.2,
        "bundle_west": plate_top + 2.2,
        "bundle_left": plate_top + 2.2,
        "fan_out": plate_top + 6.0,
        "cable_reader": plate_top + 6.8,
        "cable_io": plate_top + 6.8,
        "cable_supply": plate_top + 6.8,
    }
    ties = [_tie(name, top, black) for name, top in tie_tops.items()]

    return bd.Compound(
        children=[
            base, pi, buck, relay, converter, capacitor,
            _group("wago_connectors", wagos),
            _group("cables", cables),
            _group("wires", w),
            _group("jumper_housings", housings),
            usb,
            _group("screws", screws),
            _group("cable_ties", ties),
        ],
        label="tray_preview",
    )


if __name__ == "__main__":
    tray_preview()
