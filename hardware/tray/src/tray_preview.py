"""The tray with simple stand-in blocks for every part, to check the layout.

The blocks only show where things sit and how much room they take. They are
not accurate models of the parts.
"""

from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step

import tray as t
from tray import tray

BOARD_T = 1.6


def _box(x, y, z, dx, dy, dz, label, colour) -> bd.Shape:
    solid = bd.Pos(x, y, z) * bd.Box(dx, dy, dz, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
    solid.label = label
    solid.color = colour
    return solid


def _group(label, children) -> bd.Shape:
    return bd.Compound(children=children, label=label)


@step(out="../STEP/tray_preview.step")
def tray_preview():
    board_z = t.PLATE_T + t.POST_H
    top_z = board_z + BOARD_T

    green = srgb("#1F7A3A")
    blue = srgb("#1F4FA8")
    black = srgb("#1B1B1B")
    silver = srgb("#B9BDC2")
    orange = srgb("#F28C28")
    clear = srgb("#D8DCE0", 0.55)
    grey = srgb("#8A8F96")

    base = tray()
    base.label = "tray"
    base.color = srgb("#F4F4F1")

    px, py = t.PI_X, t.PI_Y
    pi = _group(
        "raspberry_pi",
        [
            _box(px, py, board_z, *t.PI_BOARD, BOARD_T, "pi_board", green),
            _box(px + 67.5, py + 2.0, top_z, 20.0, 15.0, 16.0, "pi_usb_a", silver),
            _box(px + 67.5, py + 20.0, top_z, 20.0, 15.0, 16.0, "pi_usb_b", silver),
            _box(px + 66.0, py + 38.0, top_z, 21.5, 16.0, 13.5, "pi_ethernet", silver),
            _box(px + 7.0, py + 50.0, top_z, 51.0, 5.0, 8.5, "pi_gpio_header", black),
            _box(px + 24.0, py + 19.0, top_z, 15.0, 15.0, 2.4, "pi_processor", silver),
        ],
    )

    bx, by = t.BUCK_X, t.BUCK_Y
    buck = _group(
        "step_down",
        [
            _box(bx, by, board_z, *t.BUCK_BOARD, BOARD_T, "step_down_board", blue),
            _box(bx + 1.0, by + 12.0, top_z, 8.0, 11.0, 10.0, "step_down_input", blue),
            _box(bx + 56.0, by + 12.0, top_z, 8.0, 11.0, 10.0, "step_down_output", blue),
            _box(bx + 21.0, by + 20.0, top_z, 23.0, 10.0, 7.0, "step_down_display", black),
            _box(bx + 26.0, by + 4.0, top_z, 12.0, 12.0, 7.0, "step_down_coil", black),
        ],
    )

    rx = t.RELAY_X + t.RELAY_FIT / 2
    ry = t.RELAY_Y + t.RELAY_FIT / 2
    relay_z = t.PLATE_T + t.RELAY_LEDGE_H
    relay_top = relay_z + t.RELAY_BOARD_T
    relay = _group(
        "relay_module",
        [
            _box(rx, ry, relay_z, *t.RELAY_BOARD, t.RELAY_BOARD_T, "relay_board", blue),
            _box(rx + 13.0, ry + 1.25, relay_top, 19.0, 15.5, 15.7, "relay_body", blue),
            _box(rx + 34.5, ry + 1.5, relay_top, 8.0, 15.0, 10.0, "relay_contacts", blue),
            _box(rx + 1.5, ry + 5.0, relay_top, 2.5, 8.0, 9.0, "relay_control", black),
        ],
    )

    sw, sh = t.SPARE_INNER
    spare = _box(
        t.SPARE_X + 2.0,
        t.SPARE_Y + 4.0,
        t.PLATE_T,
        sw - 4.0,
        sh - 8.0,
        8.0,
        "wiegand_converter",
        grey,
    )

    capacitor = (
        bd.Pos(t.CAP_X, t.CAP_Y, t.PLATE_T + t.CAP_LIFT + t.CAP_D / 2 + t.CAP_FIT)
        * bd.Rot(0, 90, 0)
        * bd.Cylinder(
            t.CAP_D / 2, t.CAP_L, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
        )
    )
    capacitor.label = "capacitor"
    capacitor.color = black

    wagos = []
    body_w, body_d, body_h = t.WAGO_BODY
    lever_w = body_w / 5 - 1.6
    for i in range(t.WAGO_COUNT):
        wx, wy = t.wago_pocket_origin(i)
        wx += t.WAGO_FIT / 2
        wy += t.WAGO_FIT / 2
        parts = [_box(wx, wy, t.PLATE_T, body_w, body_d, body_h, f"wago_{i + 1}_body", clear)]
        for n in range(5):
            parts.append(
                _box(
                    wx + 0.8 + n * (body_w / 5),
                    wy + 4.0,
                    t.PLATE_T + body_h,
                    lever_w,
                    12.0,
                    1.4,
                    f"wago_{i + 1}_lever_{n + 1}",
                    orange,
                )
            )
        wagos.append(_group(f"wago_{i + 1}", parts))

    return bd.Compound(
        children=[base, pi, buck, relay, spare, capacitor, *wagos], label="tray_preview"
    )


if __name__ == "__main__":
    tray_preview()
