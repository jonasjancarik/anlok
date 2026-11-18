# Mounting tray for the door controller box

A 3D-printable plate that holds every part inside the box and keeps the wiring in fixed routes. It goes with the wiring described in [services/access-api/README.md](../../services/access-api/README.md#wiring).

The tray carries:

- the Raspberry Pi (3, 4 or 5) on four posts
- the 5V step-down on four posts
- the relay module, which has no mounting holes, in a walled pocket with a cable tie over the relay
- the 12V buffer capacitor in two saddles
- two Wago 221 connectors, labelled `+12V` and `GND`, with their wire entries facing the wiring channel
- a spare pocket for the Wiegand to USB converter or a level shifter
- cable-tie slots along the wiring routes and at the three cable entries

## Status

First draft. The Pi dimensions come from the official drawing, and the step-down and relay dimensions from their shop listings. Everything marked `PLACEHOLDER` in [src/tray.py](src/tray.py) is a guess and needs a real measurement before printing: the plate size, the capacitor, the Wago type, the spare pocket and the mounting holes.

## Build

The models are Python scripts for [cadgen](https://github.com/earthtojake/text-to-cad), run through `uv`:

```bash
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 python src/tray_preview.py
```

| Script | Output | Purpose |
| --- | --- | --- |
| `src/tray.py` | `STEP/tray.step`, `STL/tray.stl` | The part to print |
| `src/tray_preview.py` | `STEP/tray_preview.step` | The tray with stand-in blocks for the parts, to check the layout |

Running the preview builds the tray as well. The outputs are not committed; rebuild them after changing a dimension.

## Printing

Print flat, plate side down, with no supports. PETG or ASA is a better choice than PLA for a box that stays powered. The posts take M2.5 (Pi) and M3 (step-down) screws that cut their own thread into the pilot holes.
