# Mounting tray for the door controller box

A 3D-printable plate that holds every part inside the box and keeps the wiring in fixed routes. It goes with the wiring described in [services/access-api/README.md](../../services/access-api/README.md#wiring).

## Layout

Seen from the front, with the three cables coming in along the bottom edge:

- **Bottom left:** the 12V buffer capacitor and two rows of Wago lever connectors that face each other across a wiring channel. The lower row is `GND` and the upper row is `+12V`; both labels are engraved on the tray. The capacitor lies at the closed end of the channel, so each of its legs reaches straight into the first entry of a row.
- **Bottom right:** the supply, lock-module and reader cables come in here, each held by a cable tie, and their wires fan out into the channel.
- **Middle:** the relay module in a walled pocket (it has no mounting holes, so a cable tie over the relay holds it down) and the 5V step-down on four posts.
- **Top:** the Raspberry Pi (3, 4 or 5) on four posts, turned so its pin header faces the relay and the step-down. That keeps the jumper wires to the relay about 10 cm long. To its left is a spare pocket for the Wiegand to USB converter or a level shifter.

Cable-tie slots hold the capacitor, the relay and the converter, and tie down the wire bundles along their routes.

The name of each part is engraved in the plate where the part sits, and `READER`, `LOCK` and `SUPPLY` are engraved beside the three cable entries, so the bare tray shows what goes where.

## Wago connectors

The tray is drawn for the WAGO 221 lever connectors, which take both solid and stranded wire:

| Row | Wires that meet there | Connectors |
| --- | --- | --- |
| `+12V` | supply, step-down, lock module, reader, capacitor | one 221-415 (5-way) |
| `GND` | supply, step-down, lock module, reader, capacitor, converter | one 221-415 and one 221-413 (3-way), joined by a short link |

The levers open upwards, so nothing crosses over the connectors. They are held by the fit of their pockets and a low lip under the wire entries. The connector sizes and the make-up of each row are set by `WAGO_WIDTH` and `WAGO_ROWS` in [src/tray.py](src/tray.py).

## Status

First draft. The Pi dimensions come from the official drawing, the Wago dimensions from their data sheets, and the step-down and relay dimensions from their shop listings. Everything marked `PLACEHOLDER` in [src/tray.py](src/tray.py) is a guess and needs a real measurement before printing: the plate size, the capacitor, the spare pocket and the mounting holes.

## Build

The models are Python scripts for [cadgen](https://github.com/earthtojake/text-to-cad), run through `uv`:

```bash
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 python src/tray_preview.py
```

| Script | Output | Purpose |
| --- | --- | --- |
| `src/tray.py` | `STEP/tray.step`, `STL/tray.stl` | The part to print |
| `src/tray_preview.py` | `STEP/tray_preview.step` | The tray fitted out with stand-in parts, every wire from the wiring diagram, screws, cable ties and name labels |

Running the preview builds the tray as well. The outputs are not committed; rebuild them after changing a dimension.

The preview shows where things go and how the wires can be routed without crossing at the same height. Each wire is its own item named after what it connects, for example `Wire - 12V - Wago to step-down IN+`, so selecting a wire in a CAD viewer tells you where it goes. Every Wago lever carries the name of the wire that belongs in its entry. The parts are simple blocks, not accurate models.

## Printing

Print flat, plate side down, with no supports. PETG or ASA is a better choice than PLA for a box that stays powered. The posts take M2.5 (Pi) and M3 (step-down) screws that cut their own thread into the pilot holes.
