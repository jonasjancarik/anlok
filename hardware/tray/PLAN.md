# Plan for the door controller case

Last updated 18 November 2026. The design itself is described in [README.md](README.md).

## Where things stand

The case is fully drawn and nothing has been printed yet, so no fit has been confirmed against a real part.

Ready in this folder:

- The case's base, whose floor is the tray that holds every part
- The sliding lid
- A small test piece for checking the fits before printing the whole base
- The tray on its own, in case it ever goes into a bought box
- A preview of the fitted-out case with every wire, which serves as the wiring guide
- Names engraved in the tray: each part's name where it sits, and behind every Wago entry the wire that goes into it
- Printable files in `STL/` (generated, not committed; the build command is in the README)

## Decisions made

- **Printed case with a tray for a floor**, rather than a circuit board. No soldering anywhere.
- **WAGO 221 lever connectors** in two rows, one for `+12V` and one for `GND`.
- **Both converters stay.** The adjustable step-down feeds the Pi and the USB power module feeds the camera, so nothing the camera does can disturb the Pi's supply.
- **The Wiegand to USB converter stays.** Reading the reader directly on the Pi's pins is a possible software project for later.
- **The lock's radio module sits inside the case.** The relay's contacts go to its `IN 1` terminals and the intercom's door button to `IN 2`.
- **Sliding lid that opens to the left**, with no screws to wear out.
- **Indoor mounting** on the secure side of the door.
- **Relay settings:** the relay is the 5V low-level module, which matches `RELAY_PIN=18` and `RELAY_ACTIVE_STATE=LOW` in the access service's settings.

## Steps

### 1. Measure the parts

- [ ] Capacitor: diameter, length, and that its legs are at least 24 mm long (drawn as 16 × 26 mm, a guess)
- [ ] Wiegand converter: length, width, height, and which ends the reader wires and the USB cable come out of (pocket drawn as 30 × 50 mm, a guess)
- [ ] Relay module: the board's length and width (drawn as 43 × 18 mm)
- [ ] 5V step-down: board size (65 × 35 mm), distance between hole centres (61 × 31 mm), hole diameter (3 mm assumed), and that IN is on the left with the display facing you
- [ ] USB power module: length and width (43 × 21 mm), and which side of its input end has the screw terminals
- [ ] The three cables: each 7 mm thick or less, to pass the 8 mm entry holes
- [ ] The USB plug: fits a window of 20 × 11.5 mm

### 2. Update the model

- [ ] Enter the measurements and rebuild the files

### 3. Print and try the test piece

- [ ] Print `STL/fit_test.stl`
- [ ] Try the capacitor, the Wago connectors, the relay and the USB power module in their pockets
- [ ] Check that the names engraved behind the Wago entries came out readable. Their letters are about 2.7 mm tall, close to the smallest a 0.4 mm nozzle prints cleanly.
- [ ] Note anything too tight or too loose, adjust the model, and reprint the test piece if needed

### 4. Print the case

- [ ] Print `STL/case_base.stl` flat, floor down, without supports
- [ ] Print `STL/case_lid.stl` with its wider face on the bed
- [ ] Check that the lid slides on and clicks shut

### 5. Get the remaining bits

- [ ] WAGO 221-415 (5-way) × 3 and 221-413 (3-way) × 1
- [ ] Self-tapping screws: M2.5 × 4 for the Pi and M3 × 4 for the step-down, 6 to 8 mm long
- [ ] Cable ties about 2.5 mm wide
- [ ] Wire in three colours: red for 12V, black for ground, a third colour for 5V
- [ ] A short USB cable (15 to 20 cm) between the converter and the Pi
- [ ] Optional: ferrules and a crimping tool for stranded wire in screw terminals
- [ ] Four wall screws, up to 4.5 mm thick with heads up to 8.5 mm
- [ ] PETG or ASA filament

### 6. Assemble on the bench

- [ ] Thread the three cables through the wall holes before connecting anything
- [ ] Wire it up following the preview, lowest wires first
- [ ] Power up once with the Pi's two power wires disconnected and check the step-down reads about 5.1 V
- [ ] Leave the bundle ties loose until testing is done

### 7. Test

- [ ] Unlock from the app: the relay clicks and the lock opens
- [ ] The intercom's door button opens the lock
- [ ] A card and a PIN are read
- [ ] The camera runs from the USB power module. Unplug and replug it, and force night mode, then run `vcgencmd get_throttled` on the Pi. `throttled=0x0` means the supply is fine.
- [ ] Tighten the cable ties and take a photo of the finished wiring

### 8. Mount

- [ ] Leave free space to the left of the case as wide as the case itself (about 19 cm), so the lid can slide off
- [ ] Hang the case on two screws through the upper keyholes, then fix it with the two lower screws

### 9. Bring the documentation up to date

- [ ] Update the wiring diagrams in [services/access-api/README.md](../../services/access-api/README.md) to match the box: the USB power module, the two Wago rows, and `IN 1` without plus and minus

## Open questions

- Is the USB power module good enough? Its shop page has a few poor reviews, one about low voltage. The camera test in step 7 answers this.
- Which camera is it, and how much current does it draw?
- Where do the reader's own capacitors (1000 µF and 100 nF) go? The wiring diagram puts them at the reader, which depends on how the reader is connected there.

## Ideas for later

- Read the reader directly on the Pi's pins through a level shifter, and drop the converter. The level shifter fits the converter's pocket.
- A rib under the lid that presses on the Wago connectors, so they can't lift out.
- A screw-terminal board on the Pi's pin header in place of loose jumper wires.
- A switch that tells the Pi when the lid is opened.
- A magnetic door in place of the sliding lid, if the case ever goes into the wall.
- Rename this folder, since it now holds a whole case and not only a tray.
