# Qualstar 1052 service manual: notes

Source: **Qualstar 1052 Service Manual, 500150 Rev B (5/14/90)**, found on bitsavers on 2026-12-20. Links to it and the other 1052 documents are in [vendor/qualstar-manuals/README.md](../vendor/qualstar-manuals/README.md). Page references are to that manual. This is our exact model, so it replaces the 1260 manual ([notes](qualstar-1260-manual-notes.md)) wherever the two differ.

## Front panel and densities
- Three buttons: **LOAD**, **FPT** and **3200**. There's no ONLINE button: the host puts the drive online.
- **1600 bpi runs at 50 ips. 3200 bpi runs at 25 ips**, so the 3200 setting is also the **slower tape speed**. The 3200 light shows which density is selected. The controller can also select density.
- **Forcing offline:** hold 3200 until tape motion stops. **Aborting a runaway program:** hold FPT and 3200 together until the tape stops.

## Error indications (§7.5)
All errors show as **flashing** lights:

| Lights flashing | Meaning | What to do |
|---|---|---|
| LOAD | Load error: slack, threading or reel not clamped | Fix it, then hold LOAD for 1 s |
| FPT | File protect: the host tried to write a protected tape | Hold FPT for 1 s |
| **3200** | **Read After Write Fault**: the drive couldn't read back the data it was writing. Possible causes are incorrect threading or an internal drive fault | Press 3200 to resume. The last data written is lost |
| LOAD + FPT | Start/Position fault: didn't reach speed in time, or couldn't position the tape. Possible causes are threading, very low line voltage or an internal fault | Press LOAD, then reload. If it persists, check the line voltage |

## Diagnostics you can run without opening the drive (§7.1–7.2)
1. **BOT/EOT sensor check.** In standby (just powered up or unloaded, with only the FPT light on), **LOAD flashes rapidly** while the BOT sensor sees a marker, and **3200 flashes** for the EOT marker. Thread a tape and move the markers past the sensor by hand.
2. **Tape motion exercise.** Thread a tape, **hold FPT and 3200, then press LOAD**.
   - The drive loads, then shoe-shines forward to the EOT marker, rewinds to BOT, and repeats indefinitely.
   - **LOAD lights** if the forward start distance was ever exceeded; **3200 lights** if the reverse start distance was ever exceeded. A healthy drive runs with neither lit; FPT stays lit throughout.
   - To stop: **hold LOAD until it starts rewinding**.
   - It **doesn't write**, and doesn't check the data electronics. It's a motion test, useful for the roller bearings.

## Built-in service diagnostics: need the drive opened (§7.3–7.4)
- **Opening the drive (§2.5):** power off and stand the drive on end, switches up. Remove the **five #8 Phillips screws** around the edge of the chassis bottom, then swing the chassis open. The **Write/Controller PCBA** is on the right: the top board on the power supply chassis.
- **Full opening procedure (§6.1.1):**
  1. Unplug the power cord.
  2. Stand the drive **on end with the push buttons at the top**.
  3. Remove the **cable entry cover** (two Phillips screws) and **unplug the interface cables J1/J2**.
  4. Remove the **five screws holding the bottom chassis to the frame**, located about **1/4" (6 mm) from the edges** of the bottom chassis.
  5. Swing the chassis open: the Read/Formatter PCBA is on the left, the Write/Controller and Power PCBAs on the right.
  - Leave the many screws further in alone; they hold parts to the chassis. [Photo of our drive's bottom chassis](photos/2026-12-20-drive-bottom-chassis.png), with a "Configuration history" label reading Level 7, 7-16-86.
- **Closing (§6.1.2):**
  - Return the DIP switches to their correct positions.
  - Pull the big ribbon cable between the two boards towards you as you close, and make sure no wires are trapped in the hinge.
  - Refit the screws, then **reconnect J2 to the Read PCBA and J1 to the Write PCBA, with pin 1 towards the bottom of the drive**. Refit the cable entry cover.
- **DIP switch:** 8 positions, S1–S8, in the **upper right corner** of that board. A switch is **on when the slider is up**.
  - **S5–S8 control the reel motors and are factory set. Never change them.**
  - S2 has no effect on current production. S3/S4 set the write inter-block gap (both off = 0.6 in, the default).
- **Entering diagnostics:** set S1 on, thread a tape and press LOAD. The tape starts reading forward, and reverses at the EOT marker.
  - Buttons in diagnostic mode: **LOAD** starts forward reading or writing. **FPT** stops all motion, and toggles density/speed while stopped. **3200** starts reverse reading.
  - Flashing lights mean an error.
- **Exiting:** set S1–S4 off and press LOAD to rewind. Press LOAD again to unload.

| Test | S1 | S2 | S3 | S4 | Function |
|---|---|---|---|---|---|
| 0 | ON | off | off | off | Read forward, stop or reverse, at 1600 or 3200 |
| 1 | ON | off | off | ON | Same as 0 |
| 2 | ON | off | ON | off | Motor calibration: 1 A into a reel motor. **No tape** |
| 3 | ON | off | ON | ON | Motor amplifier ramp, viewed on a scope. **No tape** |
| 4 | ON | ON | off | off | **Write ~2K records** (data taken from the interface's IWDn lines). Used to calibrate the read amplifiers. Stop reading with FPT first, then press LOAD to write; it writes forward only |
| 5 | ON | ON | off | ON | **Write file marks** to EOT, then read back in reverse to BOT. "Can be used to verify write and read channel operation" |
| 6/7 | ON | ON | ON | off/ON | Write/erase power cycling, with **no tape motion**. Write voltage on jumper **W8**, erase power on **W7** |

**For our fault, Test 5 is the key check:** the drive writes and then reads back on its own, with no PC involved. **Test 6** lets a multimeter or scope confirm the write and erase power is actually reaching the head circuits.

## Jumpers worth knowing (§2.5)
- **Parity:** **W2 = parity generated inside the drive** (the default), W3 = parity from the host. With host parity, faults in the write-data drivers, cable or receivers are caught during writing.
- **Formatter address:** jumper W9 = address 0 (the default); W10–W16 = addresses 1–7.
- **Status signals:** with W6 (the default), IRWD, IFPT and IONL only show while a tape is loaded and not rewinding. Moving it to W5 shows them whenever the drive is selected.

## J1/J2 interface (§3, Tables 3-1/3-2)
- Two 50-pin card-edge connectors (3M 3415-0001 or equivalent). Odd pins are ground, even pins signal (partly; see the table). Maximum cable length 15 ft.
- **J2 carries most drive → host signals:**
  - read data IR0, IR1, IR4–IR7 and IRP;
  - status: ILDP (load point), IRDY, IONL, IFPT, IRWD, IEOT, IHER (hard error), ICER, IFMK (file mark), IDENT, ISPEED, IHIDEN (3200 selected);
  - strobes and busy: **IRSTR** (read strobe), **IWSTR** (write strobe), IDBY.
- **J1 carries the host → drive commands and write data**, plus IFBY and read data IR2/IR3.
- This confirms the orientation analysis: today's live status bits (ready, FPT, load point) arrive on **J2**, and working commands go over **J1**, so both connectors are passing signals.
