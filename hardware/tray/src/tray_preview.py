"""The tray fully fitted out, to check the layout and the wiring routes.

Every part is a simple stand-in block, and every wire from the wiring diagram
is drawn along the route it would take on the tray. The blocks and routes show
where things go and how much room they need. They are not accurate models.

Each wire and cable is its own item, named after what it connects, so that
selecting one in a CAD viewer shows where it goes.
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
Z_A = t.PLATE_T + 3.4  # level with the Wago wire entries
Z_B = t.PLATE_T + 5.1
Z_D = t.PLATE_T + 6.9  # crossing over the wires below
Z_CABLE = t.PLATE_T + 3.2

LOWER_FACE, UPPER_FACE = t.wago_faces()

# The wiring channel between the Wago rows has three lanes on each side (Y
# positions). Lane 1 is the one nearest its row. A wire that starts further
# left uses a lane further from its row, so no wire has to cross another to
# reach its lane, and in each lane the wire that leaves first lies on top.
LOW_1, LOW_2, LOW_3 = LOWER_FACE + 5.4, LOWER_FACE + 7.1, LOWER_FACE + 8.8
UP_1, UP_2, UP_3 = UPPER_FACE - 5.4, UPPER_FACE - 7.1, UPPER_FACE - 8.8

# Three lanes in the gap between the Wago block and the relay
GAP_1 = t.wago_block_top() + 1.2
GAP_2 = GAP_1 + 1.7
GAP_3 = GAP_2 + 1.7

CABLE_READER_X = t.WIRE_TIES["cable_reader"][0]
CABLE_SUPPLY_X = t.WIRE_TIES["cable_supply"][0]
CABLE_INTERCOM_X = t.WIRE_TIES["cable_intercom"][0]
CABLE_END_Y = 14.0
CABLE_OUTSIDE = 36.0  # how much of each cable is drawn beyond the tray's edge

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

# Lock module, sitting in its pocket with the terminal strip along its top edge
MODULE_BX = t.MODULE_X + t.MODULE_FIT / 2
MODULE_BY = t.MODULE_Y + t.MODULE_FIT / 2
MODULE_TOP_Y = MODULE_BY + t.MODULE_BODY[1]
MODULE_TERMINAL_Z = t.PLATE_T + 13.0
MODULE_TERMINAL_PITCH = 2.5
# Left to right with the module turned so its terminal strip is at the top.
# The module itself is printed DC + -, IN 1, IN 2, OUT 1, OUT 2, two terminals each.
MODULE_TERMINALS = ("OUT2", "OUT2", "OUT1", "OUT1", "IN2", "IN2", "IN1", "IN1", "DC-", "DC+")
# Four lanes above the module, where its wires line up before dropping in.
# The further right a terminal is, the further from the module its lane.
MOD_1 = t.MODULE_Y + t.module_pocket_inner()[1] + t.MODULE_WALL_T + 1.6
MOD_2 = MOD_1 + 1.7
MOD_3 = MOD_2 + 1.7
MOD_4 = MOD_3 + 1.7

# USB power module, standing upright with its USB port at the plate's top edge
USB_BX = t.USB_X + t.USB_FIT / 2
USB_BY = t.USB_Y + t.USB_FIT / 2
USB_TOP = t.PLATE_T + t.USB_LEDGE_H + t.USB_BOARD_T
USB_TERMINAL_Z = USB_TOP + 3.5
USB_IN_PLUS_X, USB_IN_MINUS_X = USB_BX + 3.5, USB_BX + 8.5
# Two lanes between the relay and the Pi for the module's 12V feed
FEED_1, FEED_2 = t.PI_Y - 7.6, t.PI_Y - 5.9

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
    if len(parts) == 1:
        return parts[0]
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


def _label(text, x, y, z, size, colour, turn=0.0, name=None) -> bd.Shape:
    """Flat lettering lying on top of a part, to name it in the preview."""
    sketch = bd.Text(text, font_size=size, align=(bd.Align.CENTER, bd.Align.CENTER))
    solid = bd.Pos(x, y, z) * bd.Rot(0, 0, turn) * bd.extrude(sketch, 0.3)
    solid.label = name or ("label " + text)
    solid.color = colour
    return solid


def _pi_pin(number: int) -> tuple[float, float]:
    """Position of a header pin on the Pi as it sits on the tray (turned 180 degrees)."""
    column = (number - 1) // 2
    x = t.PI_X + t.PI_BOARD[0] - 8.37 - 2.54 * column
    y = t.PI_Y + (2.23 if number % 2 == 0 else 4.77)
    return (x, y)


def _from_lower(index, pole, lane_y, lane_z):
    """Start of a wire in the lower Wago row, out to its lane in the channel."""
    x = t.wago_pole_x(0, index, pole)
    return [(x, LOWER_FACE - 9.0, Z_A), (x, LOWER_FACE + 1.5, Z_A), (x, lane_y, lane_z)]


def _from_upper(index, pole, lane_y, lane_z):
    """Start of a wire in the upper Wago row, out to its lane in the channel."""
    x = t.wago_pole_x(1, index, pole)
    return [(x, UPPER_FACE + 9.0, Z_A), (x, UPPER_FACE - 1.5, Z_A), (x, lane_y, lane_z)]


def _to_cable(core_x, lane_y, lane_z, cable_x, offset):
    """End of a wire: along its lane, up and over the other lanes, into a cable."""
    return [
        (core_x - 4.0, lane_y, lane_z),
        (core_x, lane_y, Z_D),
        (core_x, 19.0, Z_D),
        (cable_x + offset, CABLE_END_Y - 2.5, Z_CABLE),
    ]


def _to_step_down(x, lane_y, terminal_y):
    """End of a wire: straight up out of its lane, then over to a step-down input."""
    return [
        (x, lane_y, Z_A),
        (x, lane_y, 12.5),
        (x, terminal_y, BUCK_TERMINAL_Z),
        (t.BUCK_X + 5.0, terminal_y, BUCK_TERMINAL_Z),
    ]


def _module_terminal_x(number: int) -> float:
    return MODULE_BX + 10.75 + MODULE_TERMINAL_PITCH * number


def _to_module(number, lane_y, lane_z):
    """End of a wire: along a lane above the lock module, then over its low shelf into a terminal."""
    x = _module_terminal_x(number)
    return [
        (x, lane_y, lane_z),
        (x, MODULE_TOP_Y - 2.0, MODULE_TERMINAL_Z),
        (x, MODULE_BY + 31.0, MODULE_TERMINAL_Z),
    ]


def _lock_module(colours) -> bd.Shape:
    """The lock's radio module, drawn from the manufacturer's photo.

    A clear housing with cut-off corners: a tall half that carries the label, a
    low shelf, and a ten-way terminal block set back from the shelf's edge with
    its wire entries facing that edge. A fixing ear sits at one corner and a
    short wire antenna leaves from the tall half. It is built the way the
    manufacturer shows it, terminals at the bottom, then turned 180 degrees.
    """
    clear, dark, white, ink, antenna_blue = colours
    size = t.MODULE_BODY[0]
    low, high = 6.0, 9.0  # corner cut-offs at the terminal end and at the label end
    shelf_h, body_h = 9.0, t.MODULE_BODY[2]

    def turned(shape, label, colour):
        placed = (
            bd.Pos(MODULE_BX + size, MODULE_BY + size, t.PLATE_T) * bd.Rot(0, 0, 180) * shape
        )
        placed.label = label
        placed.color = colour
        return placed

    def box(x, y, z, dx, dy, dz):
        return bd.Pos(x, y, z) * bd.Box(dx, dy, dz, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))

    shelf = bd.extrude(
        bd.Polygon(
            (low, 0), (size - low, 0), (size, low), (size, size - high),
            (size - high, size), (high, size), (0, size - high), (0, low),
            align=None,
        ),
        shelf_h,
    )
    tall = bd.Pos(0, 0, shelf_h) * bd.extrude(
        bd.Polygon(
            (0, 22), (size, 22), (size, size - high), (size - high, size),
            (high, size), (0, size - high),
            align=None,
        ),
        body_h - shelf_h,
    )
    ear = bd.Pos(size - 3.0, 3.0, 0) * bd.Cylinder(
        4.0, 3.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    ) - bd.Pos(size - 3.0, 3.0, -1) * bd.Cylinder(
        1.6, 5.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    name = bd.Pos(size / 2, 34.5, body_h + 0.2) * bd.extrude(
        bd.Text("SM-UBOX-00", font_size=3.0, align=(bd.Align.CENTER, bd.Align.CENTER)), 0.25
    )
    marks = bd.Pos(size / 2, 28.5, body_h + 0.2) * bd.extrude(
        bd.Text("DC   IN   OUT", font_size=2.6, align=(bd.Align.CENTER, bd.Align.CENTER)), 0.25
    )
    parts = [
        turned(shelf, "lock_module_shelf", clear),
        turned(tall, "lock_module_housing", clear),
        turned(ear, "lock_module_fixing_ear", clear),
        turned(box(11.5, 12.0, shelf_h, 26.0, 10.0, 8.0), "lock_module_terminal_block", dark),
        turned(box(12.0, 18.5, shelf_h + 8.0, 25.0, 2.5, 0.8), "lock_module_terminal_tabs", white),
        turned(box(3.0, 25.0, body_h, 40.0, 14.0, 0.2), "lock_module_label", white),
        turned(name, "lock_module_label_name", ink),
        turned(marks, "lock_module_label_marks", ink),
    ]

    def at(x, y, z):
        return (MODULE_BX + size - x, MODULE_BY + size - y, t.PLATE_T + z)

    parts.append(_wire("lock_module_antenna", antenna_blue, 1.2, [
        at(7.0, 40.0, body_h - 2.0),
        at(7.0, 42.0, body_h + 2.5),
        at(30.0, 45.0, body_h + 2.5),
        at(51.0, 38.0, body_h + 1.0),
    ], radius=3.0))
    tip = bd.Pos(*at(51.0, 38.0, body_h + 1.0)) * bd.Sphere(1.4)
    tip.label = "lock_module_antenna_tip"
    tip.color = ink
    parts.append(tip)
    return _group("lock_module", parts)


def _to_usb_module(turn_x, lane_y, terminal_x):
    """End of a wire: north past the relay, west under the Pi's edge, up into the USB module."""
    return [
        (turn_x, UPPER_FACE + 3.0, Z_C),
        (turn_x, UPPER_FACE + 13.0, Z_A),
        (turn_x, lane_y, Z_A),
        (terminal_x, lane_y, Z_A),
        (terminal_x, t.USB_Y - 7.0, Z_A),
        (terminal_x, t.USB_Y - 2.2, USB_TERMINAL_Z),
        (terminal_x, t.USB_Y + 4.0, USB_TERMINAL_Z),
    ]


def _jumper_end(px, py, lane_y, run_z, over_z):
    """Last stretch of a jumper wire: up beside the Pi, over and down onto its pin."""
    housing_top = PI_TOP + PIN_BASE_H + HOUSING_H
    return [(px, lane_y, run_z), (px, lane_y, over_z), (px, py, over_z), (px, py, housing_top + 0.4)]


def _wago(row, index, colours) -> bd.Shape:
    """One lever connector: a clear body with an orange lever over each entry."""
    clear, orange = colours
    entries = t.WAGO_ROWS[row][1][index]
    width = t.WAGO_WIDTH[entries]
    x0 = t.wago_centre_x(row, index) - width / 2
    y0 = LOWER_FACE - t.WAGO_DEPTH if row == 0 else UPPER_FACE
    lever_y = y0 + 2.0 if row == 0 else y0 + t.WAGO_DEPTH - 15.0
    name = f"wago_{t.WAGO_ROWS[row][0].lower().replace('+', '')}_{index + 1}"
    parts = [_box(x0, y0, t.PLATE_T, width, t.WAGO_DEPTH, t.WAGO_HEIGHT, f"{name}_body", clear)]
    for pole in range(entries):
        parts.append(
            _box(
                t.wago_pole_x(row, index, pole) - 2.1, lever_y, t.PLATE_T + t.WAGO_HEIGHT,
                4.2, 13.0, 1.2, f"{name}_lever_{pole + 1}", orange,
            )
        )
    return _group(name, parts)


def fitted_parts() -> list[bd.Shape]:
    """Everything that goes on the tray: parts, cables, wires, labels, screws, ties."""
    plate_top = t.PLATE_T
    board_z = plate_top + t.POST_H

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
    white = srgb("#FFFFFF")
    ink = srgb("#1B1B1B")

    # --- Parts ---------------------------------------------------------------
    # Raspberry Pi 3B, turned 180 degrees: Ethernet at the top, USB below it
    px, py = t.PI_X, t.PI_Y
    pi = _group(
        "raspberry_pi",
        [
            _box(px, py, board_z, *t.PI_BOARD, BOARD_T, "pi_board", green),
            _box(px - 2.5, py + 38.0, PI_TOP, 21.5, 16.0, 13.5, "pi_ethernet", silver),
            _box(px - 2.5, py + 19.5, PI_TOP, 20.0, 15.0, 16.0, "pi_usb_a", silver),
            _box(px - 2.5, py + 1.5, PI_TOP, 20.0, 15.0, 16.0, "pi_usb_b", silver),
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

    mod_w, mod_d, mod_h = t.MODULE_BODY
    module = _lock_module(
        (srgb("#DCE6EE", 0.5), srgb("#3A3F45"), white, ink, srgb("#2456B8"))
    )

    usb_w, usb_l = t.USB_BOARD
    usb_port_x = USB_BX + 13.5
    usb_port_z = USB_TOP + 3.5
    usb_module = _group(
        "usb_power_module",
        [
            _box(USB_BX, USB_BY, plate_top + t.USB_LEDGE_H, usb_w, usb_l, t.USB_BOARD_T,
                 "usb_power_board", blue),
            _box(USB_BX + 0.8, USB_BY + 0.5, USB_TOP, 10.0, 7.5, 10.0, "usb_power_input", blue),
            _box(USB_BX + 11.5, USB_BY, USB_TOP, 9.0, 13.0, 11.0, "usb_power_jack", black),
            _box(USB_BX + 5.0, USB_BY + 17.0, USB_TOP, 12.0, 12.0, 7.0, "usb_power_coil", silver),
            _box(USB_BX + 0.8, USB_BY + usb_l - 8.0, USB_TOP, 5.5, 7.5, 10.0,
                 "usb_power_output_terminals", blue),
            _box(usb_port_x - 6.5, USB_BY + usb_l - 14.0, USB_TOP, 13.0, 14.0, 7.0,
                 "usb_power_port", silver),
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
    first_pole = t.wago_pole_x(0, 0, 0)
    cap_legs = [
        _wire(
            "capacitor_leg_minus", silver, 0.8,
            [
                (cap_end, t.CAP_Y - 3.75, cap_z),
                (cap_end + 3.0, t.CAP_Y - 3.75, cap_z),
                (first_pole, LOWER_FACE + 2.4, Z_A),
                (first_pole, LOWER_FACE - 9.0, Z_A),
            ],
            radius=1.4,
        ),
        _wire(
            "capacitor_leg_plus", silver, 0.8,
            [
                (cap_end, t.CAP_Y + 3.75, cap_z),
                (cap_end + 3.0, t.CAP_Y + 3.75, cap_z),
                (first_pole, UPPER_FACE - 2.4, Z_A),
                (first_pole, UPPER_FACE + 9.0, Z_A),
            ],
            radius=1.4,
        ),
    ]
    capacitor = _group("capacitor", [cap_body, *cap_legs])

    wagos = [
        _wago(row, index, (clear, orange))
        for row in (0, 1)
        for index in range(len(t.WAGO_ROWS[row][1]))
    ]

    # --- Incoming cables -------------------------------------------------------
    cables = []
    for name, cx in (
        ("Cable - reader", CABLE_READER_X),
        ("Cable - 12V supply", CABLE_SUPPLY_X),
        ("Cable - intercom door button", CABLE_INTERCOM_X),
    ):
        outer = (
            bd.Pos(cx, -CABLE_OUTSIDE, plate_top + 3.25)
            * bd.Rot(-90, 0, 0)
            * bd.Cylinder(3.25, CABLE_END_Y + CABLE_OUTSIDE, align=_centre_align())
        )
        outer.label = name
        outer.color = sheath
        cables.append(outer)

    # --- Wires -----------------------------------------------------------------
    w = []
    in_plus_x, in_minus_x = t.BUCK_X - 3.2, t.BUCK_X - 1.5
    pocket_in = (t.SPARE_Y + 5.0, plate_top + 4.5)
    dc_plus_x, dc_minus_x = t.MODULE_X - 4.7, t.MODULE_X - 3.0
    # Where the five wires that leave the channel northwards turn, west to east
    d0_x, d1_x, usb_plus_x, usb_minus_x, conv_x = 89.0, 90.7, 92.6, 94.3, 96.0

    # GND row: two 5-ways joined by one link
    w.append(_wire("Wire - GND - Wago to step-down IN-", dark, 1.6,
                   _from_lower(0, 1, LOW_3, Z_A)
                   + _to_step_down(in_minus_x, LOW_3, BUCK_MINUS_Y)))
    w.append(_wire("Wire - GND - Wago to USB power module IN-", dark, 1.6,
                   _from_lower(0, 2, LOW_3, Z_C)
                   + [(usb_minus_x, LOW_3, Z_C)]
                   + _to_usb_module(usb_minus_x, FEED_2, USB_IN_MINUS_X)))
    w.append(_wire("Wire - GND - Wago to converter GND", dark, 1.4, _from_lower(0, 3, LOW_2, Z_C) + [
        (conv_x, LOW_2, Z_C),
        (conv_x, GAP_3, Z_LOW),
        (10.0, GAP_3, Z_LOW),
        (10.0, t.SPARE_Y - 8.0, Z_LOW),
        (22.8, t.SPARE_Y - 8.0, Z_LOW),
        (22.8, *pocket_in),
    ]))
    w.append(_wire("Wire - GND - Wago to reader cable", dark, 1.6,
                   _from_lower(1, 1, LOW_2, Z_B)
                   + _to_cable(CABLE_READER_X - 2.7, LOW_2, Z_B, CABLE_READER_X, -1.2)))
    w.append(_wire("Wire - GND - supply cable to Wago", dark, 1.6,
                   _from_lower(1, 2, LOW_1, Z_B)
                   + _to_cable(CABLE_SUPPLY_X - 0.9, LOW_1, Z_B, CABLE_SUPPLY_X, -0.6)))
    w.append(_wire("Wire - GND - Wago to lock module DC-", dark, 1.6,
                   _from_lower(1, 3, LOW_1, Z_A)
                   + [
                       (dc_minus_x, LOW_1, Z_A),
                       (dc_minus_x, UP_1 + 4.0, Z_LOW),
                       (dc_minus_x, MOD_3, Z_LOW),
                   ]
                   + _to_module(8, MOD_3, Z_LOW)))

    # +12V row: a 5-way and a 3-way joined by one link
    w.append(_wire("Wire - 12V - Wago to step-down IN+", red, 1.6,
                   _from_upper(0, 1, UP_3, Z_A)
                   + _to_step_down(in_plus_x, UP_3, BUCK_PLUS_Y)))
    w.append(_wire("Wire - 12V - Wago to USB power module IN+", red, 1.6,
                   _from_upper(0, 2, UP_2, Z_C)
                   + [(usb_plus_x, UP_2, Z_C)]
                   + _to_usb_module(usb_plus_x, FEED_1, USB_IN_PLUS_X)))
    w.append(_wire("Wire - 12V - Wago to reader cable", red, 1.6,
                   _from_upper(0, 3, UP_2, Z_B)
                   + _to_cable(CABLE_READER_X - 0.9, UP_2, Z_B, CABLE_READER_X, -0.4)))
    w.append(_wire("Wire - 12V - supply cable to Wago", red, 1.6,
                   _from_upper(1, 1, UP_1, Z_B)
                   + _to_cable(CABLE_SUPPLY_X + 0.9, UP_1, Z_B, CABLE_SUPPLY_X, 0.6)))
    w.append(_wire("Wire - 12V - Wago to lock module DC+", red, 1.6,
                   _from_upper(1, 2, UP_1, Z_A)
                   + [
                       (dc_plus_x, UP_1, Z_A),
                       (dc_plus_x, UP_1 + 4.0, Z_LOW),
                       (dc_plus_x, MOD_4, Z_LOW),
                   ]
                   + _to_module(9, MOD_4, Z_LOW)))

    for row, name, colour, face, out in (
        (0, "Wire - GND - link between the two Wagos", dark, LOWER_FACE, 1),
        (1, "Wire - 12V - link between the two Wagos", red, UPPER_FACE, -1),
    ):
        xa = t.wago_pole_x(row, 0, t.WAGO_ROWS[row][1][0] - 1)
        xb = t.wago_pole_x(row, 1, 0)
        w.append(_wire(name, colour, 1.6, [
            (xa, face - 9.0 * out, Z_A),
            (xa, face + 3.0 * out, Z_A),
            (xb, face + 3.0 * out, Z_A),
            (xb, face - 9.0 * out, Z_A),
        ]))

    # Relay contacts to the lock module's first input
    com_y, no_y = RELAY_BY + 9.0, RELAY_BY + 14.0
    com_west, no_west = t.RELAY_X - 6.0, t.RELAY_X - 7.7
    com_turn, no_turn = t.BUCK_X - 6.6, t.BUCK_X - 8.3
    w.append(_wire("Wire - relay COM to lock module IN 1 (right terminal)", relay_blue, 1.4, [
        (RELAY_BX + 5.0, com_y, RELAY_TERMINAL_Z),
        (com_west, com_y, RELAY_TERMINAL_Z),
        (com_west, com_y - 8.0, Z_B),
        (com_west, GAP_3, Z_B),
        (com_turn, GAP_3, Z_B),
        (com_turn, MOD_2, Z_B),
    ] + _to_module(7, MOD_2, Z_B)))
    w.append(_wire("Wire - relay NO to lock module IN 1 (left terminal)", relay_violet, 1.4, [
        (RELAY_BX + 5.0, no_y, RELAY_TERMINAL_Z),
        (no_west, no_y, RELAY_TERMINAL_Z),
        (no_west, no_y - 8.0, Z_B),
        (no_west, GAP_2, Z_B),
        (no_turn, GAP_2, Z_B),
        (no_turn, MOD_2, Z_A),
    ] + _to_module(6, MOD_2, Z_A)))

    # Intercom door button to the lock module's second input
    w.append(_wire("Wire - intercom door button to lock module IN 2 (left terminal)", brown, 1.4, [
        (CABLE_INTERCOM_X - 0.5, CABLE_END_Y - 2.5, Z_CABLE),
        (CABLE_INTERCOM_X - 0.9, 19.0, Z_D),
        (CABLE_INTERCOM_X - 0.9, MOD_1, Z_D),
    ] + _to_module(4, MOD_1, Z_D)))
    w.append(_wire("Wire - intercom door button to lock module IN 2 (right terminal)", yellow, 1.4, [
        (CABLE_INTERCOM_X + 0.5, CABLE_END_Y - 2.5, Z_CABLE),
        (CABLE_INTERCOM_X + 0.9, 19.0, Z_D),
        (CABLE_INTERCOM_X + 0.9, MOD_1 - 2.6, Z_D),
        (CABLE_INTERCOM_X + 0.9, MOD_1, Z_D + 1.7),
    ] + _to_module(5, MOD_1, Z_D + 1.7)))

    # Reader data lines to the converter
    d0_y, d1_y = UPPER_FACE - 3.3, UPPER_FACE - 1.6
    w.append(_wire("Wire - reader Data 0 to converter", data_green, 1.2, [
        (CABLE_READER_X + 0.4, CABLE_END_Y - 2.5, Z_CABLE),
        (CABLE_READER_X + 0.9, 19.0, Z_D),
        (CABLE_READER_X + 0.9, d0_y, Z_D),
        (d0_x, d0_y, Z_D),
        (d0_x, d0_y + 8.0, Z_LOW),
        (d0_x, GAP_1, Z_LOW),
        (6.4, GAP_1, Z_LOW),
        (6.4, t.SPARE_Y - 4.6, Z_LOW),
        (19.2, t.SPARE_Y - 4.6, Z_LOW),
        (19.2, *pocket_in),
    ]))
    w.append(_wire("Wire - reader Data 1 to converter", data_teal, 1.2, [
        (CABLE_READER_X + 1.2, CABLE_END_Y - 2.5, Z_CABLE),
        (CABLE_READER_X + 2.7, 19.0, Z_D),
        (CABLE_READER_X + 2.7, d1_y, Z_D),
        (d1_x, d1_y, Z_D),
        (d1_x, d1_y + 8.0, Z_LOW),
        (d1_x, GAP_2, Z_LOW),
        (8.2, GAP_2, Z_LOW),
        (8.2, t.SPARE_Y - 6.3, Z_LOW),
        (21.0, t.SPARE_Y - 6.3, Z_LOW),
        (21.0, *pocket_in),
    ]))

    # Step-down output to the Pi
    buck_right = t.BUCK_X + t.BUCK_BOARD[0]
    run_z = BUCK_TERMINAL_Z
    plus_lane, minus_lane = t.PI_Y - 4.0, t.PI_Y - 9.4
    w.append(_wire("Wire - 5V - step-down OUT+ to Pi pin 2", red, 1.4, [
        (buck_right - 5.0, BUCK_PLUS_Y, run_z),
        (buck_right + 3.9, BUCK_PLUS_Y, run_z),
        (buck_right + 3.9, plus_lane, run_z),
    ] + _jumper_end(*_pi_pin(2), plus_lane, run_z, 30.0)))
    w.append(_wire("Wire - GND - step-down OUT- to Pi pin 9", dark, 1.4, [
        (buck_right - 5.0, BUCK_MINUS_Y, run_z),
        (buck_right + 2.2, BUCK_MINUS_Y, run_z),
        (buck_right + 2.2, minus_lane, run_z),
    ] + _jumper_end(*_pi_pin(9), minus_lane, run_z, 32.0)))

    # Pi to the relay's control pins
    relay_housing_top = RELAY_TOP + PIN_BASE_H + HOUSING_H
    jumper_z, relay_over_z = 18.0, relay_housing_top + 3.4
    for name, colour, pin, lane_y, turn_x, header_dy in (
        ("Wire - 5V - Pi pin 4 to relay VCC", red, 4, t.PI_Y - 4.0, t.BUCK_X - 13.0, 11.54),
        ("Wire - GND - Pi pin 6 to relay GND", brown, 6, t.PI_Y - 5.8, t.BUCK_X - 11.2, 9.0),
        ("Wire - signal - Pi pin 12 (GPIO 18) to relay IN", yellow, 12, t.PI_Y - 7.6, t.BUCK_X - 9.4, 6.46),
    ):
        pin_x, pin_y = _pi_pin(pin)
        header_y = RELAY_BY + header_dy
        start = list(reversed(_jumper_end(pin_x, pin_y, lane_y, jumper_z, 30.0)))
        w.append(_wire(name, colour, 1.4, start + [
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

    # Converter's USB lead into the Pi's lower USB port
    lead_y = t.PI_Y + 9.0
    lead_z = PI_TOP + 4.5
    converter_lead = _group("USB lead - converter to Pi", [
        _box(t.PI_X - 19.0, lead_y - 6.0, lead_z - 2.25, 16.5, 12.0, 4.5, "converter_usb_plug", black),
        _wire("converter_usb_cable", black, 3.5, [
            (t.PI_X - 18.0, lead_y, lead_z),
            (t.PI_X - 29.0, lead_y, lead_z),
            (t.SPARE_X + sw + 12.0, lead_y, plate_top + 7.4),
            (t.SPARE_X + sw - 3.0, lead_y, plate_top + 7.4),
        ], radius=4.0),
    ])

    # USB power module's lead, out past the top edge to the hole in the box
    plug_y = USB_BY + usb_l
    power_lead = _group("USB lead - USB power module, out through the top of the box", [
        _box(usb_port_x - 6.0, plug_y - 2.0, usb_port_z - 2.25, 12.0, 20.0, 4.5, "power_usb_plug", black),
        _wire("power_usb_cable", black, 3.5, [
            (usb_port_x, plug_y + 17.0, usb_port_z),
            (usb_port_x, plug_y + 50.0, usb_port_z),
        ]),
    ])

    # --- Names on top of the parts ----------------------------------------------
    lever_top = plate_top + t.WAGO_HEIGHT + 1.2
    labels = [
        _label("RASPBERRY PI", px + 62.0, py + 46.0, PI_TOP, 4.5, white),
        _label("STEP-DOWN", bx + 32.5, by + 25.0, PI_TOP + 7.0, 3.0, white),
        _label("IN", bx + 5.0, by + 17.5, PI_TOP + 10.0, 3.2, white, 90.0, "label step-down IN"),
        _label("OUT", bx + 60.0, by + 17.5, PI_TOP + 10.0, 3.2, white, 90.0, "label step-down OUT"),
        _label("RELAY", RELAY_BX + 20.0, RELAY_BY + 12.5, RELAY_TOP + 15.7, 3.6, white),
        _label("NC", RELAY_BX + 4.7, RELAY_BY + 4.0, RELAY_TOP + 10.0, 2.2, white),
        _label("COM", RELAY_BX + 4.7, RELAY_BY + 9.0, RELAY_TOP + 10.0, 2.2, white),
        _label("NO", RELAY_BX + 4.7, RELAY_BY + 14.0, RELAY_TOP + 10.0, 2.2, white),
        _label("WIEGAND TO USB", t.SPARE_X + sw / 2, t.SPARE_Y + 13.0, plate_top + 8.0, 3.0, white, 90.0),
        _label("READER", CABLE_READER_X, -20.0, plate_top + 6.5, 3.4, white, 90.0),
        _label("12V SUPPLY", CABLE_SUPPLY_X, -20.0, plate_top + 6.5, 3.4, white, 90.0),
        _label("INTERCOM", CABLE_INTERCOM_X, -20.0, plate_top + 6.5, 3.4, white, 90.0),
        _label("LOCK MODULE", MODULE_BX + mod_w / 2, MODULE_BY + 4.0, plate_top + mod_h, 3.4, ink),
        _label("USB POWER", USB_BX + 16.0, USB_BY + 6.5, USB_TOP + 11.0, 1.9, white, 90.0),
        _label("12V IN", USB_BX + 5.8, USB_BY + 4.2, USB_TOP + 10.0, 1.9, white, 0.0),
        _label("USB OUT", usb_port_x, USB_BY + usb_l - 7.0, USB_TOP + 7.0, 2.0, ink, 90.0),
    ]
    for number, text in enumerate(MODULE_TERMINALS):
        labels.append(_label(
            text, _module_terminal_x(number), MODULE_BY + 28.5, plate_top + 17.0, 1.5, white, 90.0,
            f"label lock module terminal {number + 1} {text}",
        ))
    # What goes into each Wago entry, written on its lever
    entry_names = {
        (0, 0): ("capacitor", "step-down", "usb power", "converter", "link"),
        (0, 1): ("link", "reader", "supply", "lock", "spare"),
        (1, 0): ("capacitor", "step-down", "usb power", "reader", "link"),
        (1, 1): ("link", "supply", "lock"),
    }
    for (row, index), texts in entry_names.items():
        lever_y = (LOWER_FACE - t.WAGO_DEPTH + 8.5) if row == 0 else (UPPER_FACE + t.WAGO_DEPTH - 8.5)
        for pole, text in enumerate(texts):
            labels.append(_label(
                text, t.wago_pole_x(row, index, pole), lever_y, lever_top, 2.1, ink, 90.0,
                f"label {t.WAGO_ROWS[row][0]} entry {index + 1}.{pole + 1} {text}",
            ))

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
        "capacitor": cap_z + t.CAP_D / 2 + 0.3,
        "relay": RELAY_TOP + 15.7 + 0.2,
        "spare": plate_top + 8.2,
        "module": plate_top + mod_h + 0.2,
        "usb": USB_TOP + 7.2,
        "bundle_west": plate_top + 2.2,
        "bundle_left": plate_top + 2.2,
        "fan_out": plate_top + 6.4,
        "cable_reader": plate_top + 6.8,
        "cable_supply": plate_top + 6.8,
        "cable_intercom": plate_top + 6.8,
    }
    ties = [_tie(name, top, black) for name, top in tie_tops.items()]

    return [
        pi, buck, relay, module, usb_module, converter, capacitor,
        _group("wago_connectors", wagos),
        *cables,
        *w,
        _group("labels", labels),
        _group("jumper_housings", housings),
        converter_lead,
        power_lead,
        _group("screws", screws),
        _group("cable_ties", ties),
    ]


@step(out="../STEP/tray_preview.step")
def tray_preview():
    base = tray()
    base.label = "tray"
    base.color = srgb("#F4F4F1")
    return bd.Compound(children=[base, *fitted_parts()], label="tray_preview")


if __name__ == "__main__":
    tray_preview()
