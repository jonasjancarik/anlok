# Printed case and mounting tray for the door controller

A 3D-printable case for the door controller. Its floor is a tray that holds every part and keeps the wiring in fixed routes. The tray can also be printed on its own, to go inside a bought box. It goes with the wiring described in [services/access-api/README.md](../../services/access-api/README.md#wiring).

## Layout

Seen from the front, with the three cables coming in along the bottom edge:

- **Bottom left:** the 12V buffer capacitor and two rows of Wago lever connectors that face each other across a wiring channel. The lower row is `GND` and the upper row is `+12V`. The wall behind each row is engraved with the row's name and with the name of the wire that belongs in each entry. The capacitor lies at the closed end of the channel, so each of its legs reaches straight into the first entry of a row.
- **Bottom middle:** the reader, supply and intercom cables come in here, each held by a cable tie, and their wires fan out into the channel.
- **Bottom right:** the lock's radio module (SÜDMETALL ÜLock I/O module, 46 × 46 × 20 mm) in a walled pocket, turned so its terminals face the top edge, which puts the DC terminals at the right-hand end. Its terminals are printed DC + −, IN 1, IN 2, OUT 1 and OUT 2, two terminals each. A cable tie across its lower half holds it down. It sends the unlock command to the lock by radio, so no cable runs from the box to the lock.
- **Middle:** the relay module in a walled pocket (it has no mounting holes, so a cable tie over the relay holds it down) and the 5V step-down on four posts.
- **Top:** the Raspberry Pi (3, 4 or 5) on four posts, turned so its pin header faces the relay and the step-down. That keeps the jumper wires to the relay about 12 cm long.
- **Top left:** the USB power module (12V to 5V with a USB-A port, 43 × 21 × 14 mm) standing upright in a pocket that is open at the plate's top edge. Its USB port sits at that edge, so the USB cable leaves straight through the hole in the top of the box. Beside it is a spare pocket for the Wiegand to USB converter or a level shifter.

Cable-tie slots hold the capacitor, the relay, the lock module, the USB power module and the converter, and tie down the wire bundles along their routes.

The name of each part is engraved in the plate where the part sits, so the bare tray shows what goes where.

## Wago connectors

The tray is drawn for the WAGO 221 lever connectors, which take both solid and stranded wire:

| Row | Wires that meet there | Connectors |
| --- | --- | --- |
| `+12V` | supply, step-down, USB power module, lock module, reader, capacitor | one 221-415 (5-way) and one 221-413 (3-way), joined by a short link |
| `GND` | supply, step-down, USB power module, lock module, reader, capacitor, converter | two 221-415 (5-way), joined by a short link, with one entry spare |

The levers open upwards, so nothing crosses over the connectors. They are held by the fit of their pockets and a low lip under the wire entries.

Behind every entry, the wall carries a short name for the wire that goes into it. The entries are only 5.6 mm apart, so the names are short and read upwards:

| Engraved | Wire that goes there |
| --- | --- |
| `CAP` | a leg of the buffer capacitor |
| `STEP` | the 5V step-down |
| `USB` | the USB power module |
| `CONV` | the Wiegand to USB converter (ground only) |
| `READ` | the reader's cable |
| `PSU` | the 12V supply cable |
| `LOCK` | the lock's radio module |
| `FREE` | nothing; a spare entry |
| `LINK`, under the row's name | the short wire that joins the row's two connectors |

The connector sizes, the make-up of each row and the engraved names are set by `WAGO_WIDTH`, `WAGO_ROWS` and `WAGO_ENTRY_NAMES` in [src/tray.py](src/tray.py).

## The case

The base is the tray with walls around it, and a lid slides on to close it. Outside it measures 193.4 × 180.4 mm and 39.6 mm deep, with 34 mm of clear height above the tray for the Pi's jumper wires.

- **Sliding lid:** the lid slides off to the left, so the case needs free space on that side as wide as itself. Its long edges and its right edge are bevelled and run under matching rails on three walls; the left wall stops at the lid's underside. A small bump on the left wall clicks into a dimple under the lid when it is shut, and two slots on top give a grip. There are no screws to wear out.
- **Cable entries:** three 8 mm holes in the bottom wall, in line with the cable ties, for the reader, supply and intercom cables. Thread each cable through before connecting its wires.
- **USB exit:** a window in the top wall in front of the USB power module's port, large enough for a plug's moulded grip. The wall also keeps the module from sliding out of its pocket.
- **Ventilation:** rows of slots in the bottom and top walls, so warm air rises through. The parts give off about 5 W, so the slots are a margin rather than a need.
- **Fixing to the wall:** four holes through the floor. The two upper ones are keyholes: drive two screws into the wall, hang the case on them, then fix it with the two lower screws.

The case is meant for indoor use on the secure side of the door. Whoever can open it can bridge the relay contacts and unlock the door.

## Test piece

`src/fit_test.py` cuts two small pieces out of the tray: the corner with the capacitor saddles, the Wago pockets and the relay pocket, and the USB power module's pocket. Print it first to check that the real parts drop into their pockets. It uses about a quarter of the plastic of the case base.

## Status

First draft. The Pi dimensions come from the official drawing, the Wago and lock module dimensions from their manufacturers' data, and the step-down, USB power module and relay dimensions from their shop listings. Everything marked `PLACEHOLDER` in [src/tray.py](src/tray.py) is a guess and needs a real measurement before printing: the capacitor and the spare pocket. The plate size and mounting holes only matter if the tray goes into a bought box. One detail only affects how wires are drawn in the preview: on the USB power module, which side of its input end carries the screw terminals.

## Build

The models are Python scripts for [cadgen](https://github.com/earthtojake/text-to-cad), run through `uv`:

```bash
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 python src/case_preview.py
```

| Script | Output | Purpose |
| --- | --- | --- |
| `src/case_base.py` | `STEP/case_base.step`, `STL/case_base.stl` | The case's base: print this |
| `src/case_lid.py` | `STEP/case_lid.step`, `STL/case_lid.stl` | The case's sliding lid: print this |
| `src/fit_test.py` | `STEP/fit_test.step`, `STL/fit_test.stl` | Two small pieces for checking the fits first |
| `src/case_preview.py` | `STEP/case_preview.step` | The case fitted out, with the lid drawn part-way open |
| `src/tray.py` | `STEP/tray.step`, `STL/tray.stl` | The tray alone, for use inside a bought box |
| `src/tray_preview.py` | `STEP/tray_preview.step` | The tray fitted out with stand-in parts, every wire from the wiring diagram, screws, cable ties and name labels |

`src/case_shapes.py` holds the case's dimensions and openings. Running a preview builds the parts it shows as well. The outputs are not committed; rebuild them after changing a dimension.

The preview shows where things go and how the wires can be routed without crossing at the same height. Each wire is its own item named after what it connects, for example `Wire - 12V - Wago to step-down IN+`, so selecting a wire in a CAD viewer tells you where it goes. Every Wago lever carries the name of the wire that belongs in its entry. The parts are simple blocks, not accurate models.

## Printing

Print the base flat, floor down, and the lid as modelled, with its wider face on the bed. Neither needs supports: the rails overhang at 45°. Both fit a 220 × 220 mm bed. PETG or ASA is a better choice than PLA for a box that stays powered. The capacitor needs legs of about 24 mm to reach the first Wago entries. The posts take M2.5 (Pi) and M3 (step-down) screws that cut their own thread into the pilot holes.
