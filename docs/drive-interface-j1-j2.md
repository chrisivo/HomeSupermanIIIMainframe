# Drive interface connectors J1 and J2

## What they are
**J1 and J2 are the two connectors on the tape drive's circuit board where the interface cable from the Pertec card plugs in.** "J" is the usual circuit-board label for a connector socket, and J1/J2 are the names used in the drive's documentation.

## Why there are two
The **Pertec interface**, the de facto standard between 9-track drives and their controllers, needs more wires than one connector holds. It uses **two 50-way ribbon cables**, which between them carry:

- **Commands**, card → drive: go, reverse, rewind, write file mark, erase, and drive/formatter select.
- **Write data**, card → drive: 8 data bits plus parity.
- **Read data**, drive → card: 8 data bits plus parity.
- **Status**, drive → card: ready, online, load point (BOT), end of tape (EOT), file protect, rewinding, hard/corrected error, file mark, and the formatter/data busy and read/write strobe timing signals.

Exactly which signal is on which connector is in the drive's interface manual (not yet found for the 1052; see the README's open questions). The data and status lines are spread across both.

## On our setup
- The ATC-8 card has a **single 50-pin D connector**.
- The cable from it enters the drive through the **small rectangular cover plate with a rubber grommet** on the rear panel. See the [photo](photos/2026-12-16-drive-rear-cable-cover.png).
- Behind that plate the round cable fans out into **individual coloured wires** (not ribbon cable). Each wire is terminated in its own contact in one of **two black 50-way card-edge connectors**, which push onto the edge of the drive's interface board.
- **Inspected from photos on 2026-12-20** ([A](photos/2026-12-20-j1-j2-connectors-a.png), [B](photos/2026-12-20-j1-j2-connectors-b.png)). Both connectors look fully and evenly seated, with no visible damage. Orientation couldn't be confirmed from the photos. The cable's **ground lug** (yellow ring terminal) fixes under one of the cover plate's screws. It was only loose because the plate was open, so **refit it when the plate goes back on**.

## Why they're a suspect
The symptom is **commands work, data doesn't**: load, rewind, positioning and status are fine, but writing and reading back fail with "DMA Overflow" and "Block Length Error" (see the [findings log](host-and-dosemu.md), 2026-12-14).

Any of these can cut **some** lines while others still work, so commands get through while data bits or their timing strobes are lost or garbled:
- a connector that has worked partly loose (the drive has been moved several times);
- a corroded or bent pin;
- a damaged wire, or a contact that has backed out of its housing;
- a connector fitted the wrong way round.

The card itself has been cleared: its self-test and a full 64 KB buffer loopback pass (2026-12-20).

## How to check them
Do this when convenient, ideally while the drive is open for the roller bearing service.

1. Switch the drive off and **unplug it**, including the 120 V step-down transformer.
2. Remove the **cable-entry cover plate** on the rear: the two screws on the plate.
3. **Photograph everything before touching anything.**
4. Check both connectors are **pushed fully home and evenly**. Look for bent pins, green or white corrosion, and nicked or crushed wires.
5. Check **orientation**: the connector's pin-1 end (a small "1", a triangle, or a polarising key) should line up with the pin-1 mark on the board, which may be a small "1", a triangle, or a square solder pad.
6. Check that **every wire's contact sits flush** in its housing; one that has backed out sits higher than its neighbours. Make sure the **ground lug** (yellow ring terminal) goes back under its cover-plate screw.
7. If everything looks fine, unplug each connector **straight off**, without rocking it sideways hard. Inspect it and push it firmly back on. Reseating alone often cleans the contacts enough.
8. Refit the cover plate. Record what you found, with photos, in the [findings log](host-and-dosemu.md).

## From the 1052 service manual (found 2026-12-20)
- **J2 goes to the Read/Formatter PCBA, and J1 to the Write/Controller PCBA, with pin 1 towards the bottom of the drive** (§6.1.2). That's the definitive orientation check next time the plate is open.
- J2 carries status, read data and strobes; J1 carries commands and write data. Full pinout notes are in [qualstar-1052-manual-notes.md](qualstar-1052-manual-notes.md#j1j2-interface-3-tables-3-13-2).
