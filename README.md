# Qualstar 9-Track Tape Revival

Getting an old Qualstar half-inch 9-track tape drive working again, reading tapes into modern image files, and making the whole setup remotely controllable (including by an AI agent such as Claude).

> **Status:** Not working yet. The host PC is powered and reachable over SSH again (2026-11-29). The last attempt to read a tape produced data that looked like PC memory rather than tape contents (see [Known issues](#known-issues--diagnosis)). A DOSEMU port conflict has since been found and fixed, and tape commands run cleanly; a read hasn't been retried yet.

---

## Contents

1. [Hardware inventory](#hardware-inventory)
2. [Background: how the pieces fit together](#background-how-the-pieces-fit-together)
3. [Known issues & diagnosis](#known-issues--diagnosis)
4. [Roadmap](#roadmap)
5. [Phase 1 – Restore power](#phase-1--restore-power)
6. [Phase 2 – Test under bare DOS](#phase-2--test-under-bare-dos)
7. [Phase 3 – Remote control over serial](#phase-3--remote-control-over-serial)
8. [Phase 4 – File transfer](#phase-4--file-transfer)
9. [Phase 5 (optional) – Networking with mTCP](#phase-5-optional--networking-with-mtcp)
10. [Phase 6 (alternative) – Replace the PC with a microcontroller Pertec controller](#phase-6-alternative--replace-the-pc-with-a-microcontroller-pertec-controller)
11. [Tape media notes](#tape-media-notes)
12. [Getting help / repairs (UK)](#getting-help--repairs-uk)
13. [Reference links](#reference-links)
14. [Open questions / TODO](#open-questions--todo)

---

## Hardware inventory

| Item | Details | Notes |
|---|---|---|
| Tape drive | **Qualstar MiniStreamer** half-inch 9-track (ex-University of Minnesota, property no. 8608457; exact model number TBC from the rear plate) | Interface cable is hard-wired into a rear compartment with internal **J1 + J2** Pertec connectors, so check both are seated. See [docs/host-and-dosemu.md](docs/host-and-dosemu.md), 2026-12-02 |
| Interface card | ISA **Pertec** interface card (originally misremembered as "Petamac") | Utilities on the PC are **Catamount Corporation / IDB Corp** ("ATC-16", TPOS v3.2f, 1990), so probably a Catamount card rather than Overland. I/O ports 0x220–0x240. **8-bit ATC-8** (photo: [docs/photos/2026-12-02-pertec-card.jpg](docs/photos/2026-12-02-pertec-card.jpg); chip labelled "R8242J"). Jumpers: address 0x220, **IRQ 2, DACK 1, DRQ 1 (probably)**; see [docs/host-and-dosemu.md](docs/host-and-dosemu.md) findings 2026-12-02 |
| Host PC | Old PC with ISA slots | Power is OK. The PSU wasn't dead: the **CMOS battery** is flat, so BIOS settings were lost (see Phase 1) |
| Cabling | Two 50-way Pertec ribbon cables (drive ↔ card) | Easy to swap or reverse — label them |
| Host OS (previous attempt) | Linux + DOS emulator (DOSEMU) with direct port access to the card | Turned out to be the likely cause of bad reads — see below |

### Still to acquire (depending on chosen route)

- ATX/AT replacement PSU (or parts to repair the existing one)
- USB-to-serial adapter: **ordered 2026-11-29**, UGREEN USB to RS232 DB9 (PL2303, 1 m, male DB9). It's wired straight-through. Its "null modem via software" claim is wrong: software can't swap the TX/RX wires.
- **Null-modem**: StarTech **NM9FF** (DB9 female–female null-modem adapter) chosen 2026-11-29. It goes between the UGREEN cable and the PC's COM1. The total reach is then the UGREEN's 1 m; add a straight-through DB9 M–F extension if more is needed. Check that the PC's COM1 is a male DB9 (usual) rather than DB25.
- **CMOS battery**: **CR1/3N** 3 V lithium (e.g. Eunicell), chosen 2026-12-02 for the Wincor Nixdorf board. Type confirmed by Wincor Nixdorf BEETLE manuals. Don't buy **2CR1/3N / 2L76**, which is a 6 V double-height cell.
- ~~Optional: ISA NIC with a DOS packet driver~~: not needed. The onboard Intel PRO/100 VE has DOS drivers (see [docs/dos-networking.md](docs/dos-networking.md))
- Optional: STM32F4VE board + PCB for the microcontroller Pertec controller (Phase 6)

---

## Background: how the pieces fit together

- **9-track tape** is the half-inch reel format introduced with the IBM System/360 (1964): 8 data tracks + 1 parity track. Common densities are **800 bpi (NRZI)**, **1600 bpi (PE)**, **3200 bpi** and **6250 bpi (GCR)**.
- **Pertec** is the de facto standard interface between tape drives and controllers. A *formatted* Pertec drive (which the Qualstar is) contains its own formatter, so the host only has to send commands and move bytes.
- The **ISA Pertec card** has two separate jobs:
  - **Commands** (rewind, space forward, read block, status) go through **I/O ports**.
  - **Data** goes into the PC's RAM by **ISA DMA**: the card writes tape blocks straight into a physical memory buffer that the software set up in the PC's 8237 DMA controller.
- The vendor software (Overland/Qualstar utilities) is **DOS** software that expects to own the hardware directly.

---

## Known issues & diagnosis

### Symptom
Under Linux + DOSEMU, with the card's details given in the emulator's config:
- Tape motion commands worked (the tape spun forwards and backwards).
- Data "read" from the tape and saved to disk **looked like PC memory contents** rather than tape data.

### Most likely cause: DMA doesn't work through the emulator
DOSEMU passes **I/O port** access through to the hardware (so commands work), but **ISA DMA is not passed through faithfully**:
- The DOS program sets up the DMA controller with a buffer address that is only valid *inside* the emulator, not a real physical address.
- DOSEMU also traps or emulates the DMA controller's ports instead of programming the real one.
- So the card's DMA writes go nowhere useful (or into unrelated memory), and the program saves its own buffer, which never received anything. Result: whatever was already in RAM.

**Conclusion:** the drive and card may well be fine. Test under **real DOS** before assuming a hardware fault.

### Update 2026-11-29 (later): the test tape is write-protected and probably blank
The drive's **FPT (File Protect)** light is on, so the loaded reel has no write ring. The reel also appears blank after a file mark at BOT. All the read/write errors below (DMA Overflow, Zero Length Record, run-on searches) are consistent with that, and the `TAPE0` configuration turned out to be non-DMA already. So the hardware may be fine. Retest with a write ring fitted or a tape known to hold data. Details: [docs/host-and-dosemu.md](docs/host-and-dosemu.md).

### Confirmed 2026-11-29: DMA fails under DOSEMU
With DOSEMU set up correctly, the card's own backup utility reported **`TBACKUP Error 2 - Interface Error - DMA Overflow`** on its initial tape test. Positioning commands (rewind, skip) work, but data transfers don't. This confirms the diagnosis above. **Phase 2 (real DOS) is now the required next step.** Details: [docs/host-and-dosemu.md](docs/host-and-dosemu.md).

### DOSEMU Sound Blaster port conflict (found 2026-11-29)
DOSEMU's emulated Sound Blaster defaulted to port **0x220** (IRQ 5, DMA 1), the same ports passed through to the Pertec card, and every boot logged `conflicting devices: SB Emulation & std port io for port 0x220`. This may have contributed to the bad reads. Sound emulation is now off and moved to 0x280; after the change, `TPOS TAPE0: /BOT` ran cleanly under DOSEMU. Details: [docs/host-and-dosemu.md](docs/host-and-dosemu.md).

### Other things to rule out
- DMA/IRQ **jumper settings** on the card don't match what the software is told.
- A **DMA channel conflict** with another device (sound card, ECP parallel port). Check the BIOS.
- **Pertec cables** swapped or reversed.
- **Power quality:** the PSU was thought to have failed afterwards, but that turned out to be a flat CMOS battery (2026-11-29). Checking the rails and old electrolytic capacitors is still worthwhile.
- **Density mismatch:** many small Qualstars (e.g. the 1052) only read **1600 bpi PE**. Tapes written at 800 or 6250 bpi can't be read on such a drive (you'd see errors, not memory dumps).

---

## Roadmap

```
Phase 1  Restore power to the host PC
Phase 2  Boot bare DOS, run the vendor utility natively → confirm drive + card work
Phase 3  Serial console (CTTY) to a Raspberry Pi → remote/agent control
Phase 4  File transfer with Kermit (serial)
Phase 5  (optional) ISA NIC + mTCP FTP server for fast image transfer
Phase 6  (alternative) Replace the PC with an STM32-based Pertec controller over USB
```

Phases 1–2 answer the key question: *does the drive actually read?* Everything after that is about convenience and remote access.

---

## Phase 1 – Restore power

- [x] ~~PSU failure~~: not a PSU fault (2026-11-29). The **CMOS battery** had died, so the BIOS forgot its settings, including power-on after mains is restored. The PC just needs its **power button pressed** after the mains is switched on.
- [ ] Replace the CMOS battery (typically a CR2032), then re-enter the BIOS settings: power-on after AC loss, plus any IRQ/DMA reservations for the Pertec card and parallel-port mode (see Phase 2 checklist). The lost settings may differ from those in place during the earlier bad-read attempts.
- [ ] Identify the PSU type (AT vs ATX, connectors used, any extra supply to the card).
- [ ] Either repair it (fuse, capacitors, standby circuit) or fit a replacement.
- [ ] Before connecting the motherboard, check the rails with a multimeter: +5V, +12V, −12V (and −5V on older boards; some ISA cards use it).
- [ ] Separately check the **tape drive's own PSU**, if it has one. Drives often have an internal linear or switch-mode supply.

---

## Phase 2 – Test under bare DOS

Goal: run the vendor tape utility **natively**, without Linux or an emulator.

### Setup options
- **Dual-boot:** add a small FAT partition and install **FreeDOS** (or MS-DOS) alongside the existing Linux. Copy utilities onto it from Linux before booting DOS. This is also the easiest way to bootstrap files for later phases.
- Boot DOS from a floppy or a USB stick (if the BIOS supports it).

### Checklist
- [x] Record the card's jumper settings: I/O base 0x220, IRQ 2, DACK 1 / DRQ 1 (2026-12-02).
- [ ] Check the BIOS for conflicts on that IRQ/DMA (disable unused sound/parallel-port DMA).
- [ ] Install the vendor utility and configure it with the matching settings.
- [ ] Load a known-good tape and **read one block**.
- [ ] Interpret the result:
  - Real data, or a clean error (parity, blank tape, no data) → **drive and card are talking properly**.
  - Garbage with **no** error → DMA still isn't working (recheck jumpers/conflicts).

---

## Phase 3 – Remote control over serial

MS-DOS has no built-in network shell, but it **can** redirect its console to a serial port.

### Wiring
```
[Old PC COM1] ──null-modem──> [USB-serial adapter] ──USB──> [Raspberry Pi]  ──LAN──> everything else
```
- The USB-serial adapter appears on the Pi as `/dev/ttyUSB0`.
- It **must** be a null-modem connection, not a straight-through cable.

### DOS side (end of `AUTOEXEC.BAT`)
```bat
MODE COM1:9600,N,8,1
CTTY COM1
```
- `CTTY COM1` moves the DOS console (input and output) to the serial port.
- `CTTY CON` gives it back to the local keyboard and screen.
- Start at **9600 baud**. Once stable, try 19200 or 38400.

> ⚠️ **Limitation:** `CTTY` only captures programs that use normal DOS text input and output. **Full-screen programs** that write directly to video memory or read the keyboard through the BIOS will still appear only on the PC's own monitor. Prefer command-line tape utilities (Overland shipped a programming toolkit and simple utilities), or see Phase 6.

### Pi side: interactive
```bash
sudo apt install picocom
picocom -b 9600 /dev/ttyUSB0      # exit with Ctrl-A Ctrl-X
```
Alternatives: `minicom`, or `screen /dev/ttyUSB0 9600`.

### Pi side: agent / scripted control
Pick one:

1. **ser2net**: makes the serial port available over TCP.
   ```bash
   sudo apt install ser2net
   ```
   Example `/etc/ser2net.yaml`:
   ```yaml
   connection: &dos
     accepter: tcp,3000
     connector: serialdev,/dev/ttyUSB0,9600n81,local
   ```
   Then from anywhere on the LAN: `telnet <pi-host> 3000`.

2. **picocom inside tmux**: crude but very agent-friendly, and you can attach to watch or take over.
   ```bash
   tmux new -d -s dos 'picocom -b 9600 /dev/ttyUSB0'
   tmux send-keys -t dos 'DIR' Enter
   tmux capture-pane -t dos -p
   ```

3. **Python + pyserial**: gives full control, e.g. waiting for the `C:\>` prompt before sending the next command.
   ```python
   import serial, time

   PROMPT = b">"

   def run(port, cmd, timeout=10):
       port.write(cmd.encode("ascii") + b"\r")
       buf, end = b"", time.time() + timeout
       while time.time() < end:
           buf += port.read(port.in_waiting or 1)
           if buf.rstrip().endswith(PROMPT):
               break
       return buf.decode("ascii", "replace")

   with serial.Serial("/dev/ttyUSB0", 9600, timeout=0.2) as s:
       print(run(s, "VER"))
   ```

> Only **one** program can hold `/dev/ttyUSB0` at a time. Close or detach picocom/ser2net before running Kermit (Phase 4).

---

## Phase 4 – File transfer

### Tools
- **Pi:** C-Kermit (`sudo apt install ckermit`)
- **PC:** MS-DOS Kermit (free from Columbia University's Kermit archive)
- Alternative: ZMODEM, with `lrzsz` on the Pi plus a DOS ZMODEM client.

### Bootstrapping (getting Kermit onto the PC the first time)
In order of ease:
1. **From Linux on the same disk:** copy files to the DOS/FreeDOS partition, then boot DOS. *(Recommended.)*
2. Floppy or USB stick.
3. **Serial only:** `COPY COM1 FILE.TXT` receives text until a Ctrl-Z. Binaries must be sent text-encoded and rebuilt on the PC (e.g. a `DEBUG` script). Kermit's documentation has a bootstrap procedure for this. Fiddly, but it works.

### Everyday workflow (Kermit server mode)
The Pi drives everything:

1. Over the serial console, on the PC:
   ```
   KERMIT
   SERVER
   ```
2. On the Pi (release the port from picocom/ser2net first):
   ```bash
   # Send a file to the PC
   kermit -l /dev/ttyUSB0 -b 9600 -s myfile.exe
   # Get a file from the PC
   kermit -l /dev/ttyUSB0 -b 9600 -g TAPE001.DAT
   # Tell the PC's Kermit to exit → back to the DOS prompt over serial
   kermit -l /dev/ttyUSB0 -b 9600 -f
   ```
3. Reconnect picocom/ser2net.

### Throughput reality check
| Link | Approx. speed | Full 2400 ft reel @ 1600 bpi (~40 MB) |
|---|---|---|
| Serial @ 9600 baud | ~1 KB/s | most of a day |
| Serial @ 38400 baud | ~3.5 KB/s | several hours |
| Ethernet + mTCP FTP | far faster | minutes |

Serial is fine for utilities, scripts and small files. **Use the network for tape images.**

---

## Phase 5 (optional) – Networking with mTCP

- Fit an ISA NIC with a DOS **packet driver** (3Com 3C509 or NE2000 clone are the classic choices).
- Install **mTCP** (TCP/IP tools for DOS by Michael Brutman). It includes an **FTP server**, which is the easy way to pull tape images onto the LAN.
- mTCP does **not** give you a remote shell, so keep the serial console (Phase 3) for control and use FTP for bulk data.

### Other remote-control option: hardware KVM
A Pi running **PiKVM**, with a VGA-to-HDMI converter and a USB-to-PS/2 keyboard adapter, shows the real screen and keyboard in a browser and works with full-screen software. It's less agent-friendly, because control is through screenshots rather than text.

---

## Phase 6 (alternative) – Replace the PC with a microcontroller Pertec controller

Drop the old PC, ISA card, DOS and DMA entirely. A small board talks to the drive's Pertec connectors directly, stores data on microSD, and connects to a modern host over USB.

### Chuck Guzis's Pertec Interface Tape Controller
- Repo: <https://github.com/Tubatstuff/Pertec-Interface-Tape-Controller>
- Layout: `doc/` (documentation), `firmware/`, `kicad/` (schematics and board layout)
- MCU: **STM32F4VE** dev board (cheap "black board"). Some of these boards have a USB D+ pull-up and some don't; check the docs.
- Host connection: **USB**. In USB mode the host can mount the SD card as **FAT32** for file transfer (tested on Linux).
- Storage: microSD (the author runs a 32 GB card).
- Licence: **GPL v3** (uses libopencm3).
- Availability: no ready-made board found for sale. Order the PCB from the KiCad files (JLCPCB, PCBWay, etc.) and assemble it, or ask on cctalk whether anyone has spare boards.
- Compatibility: aimed at **formatted** Pertec drives. The Qualstar has worked with an ISA Pertec card, so it should be compatible.

### Alternative project
- **The Pertec Whisperer** (STM32-based Pertec ↔ microSD; can also emulate a drive towards a host): <https://hackaday.io/project/133859-the-pertec-whisperer-mainframe-tape-drive-emulator>. It discusses the **SIMH `.tap`** image format.

### Why this is the best fit for agent control
USB to a Pi or desktop means commands go in and image files come out, with no CTTY limitations, no full-screen UI problem and no serial transfer bottleneck.

---

## Tape media notes

- **Identify the density** before reading: check reel labels and boxes, and compare with the drive's supported densities.
- **Image format:** prefer the **SIMH `.tap`** format (records keep their lengths and tape marks), which is widely supported by emulators and tools, over a flat dump.
- **Old media:** some tape formulations suffer "sticky-shed" binder breakdown. If a tape squeals, sheds or sticks, stop; the drive's heads and the tape are both at risk. Look into proper treatment (e.g. controlled baking) before trying again.
- Clean the head and tape path before each session (isopropyl alcohol, lint-free swabs).
- Run a few **scratch tapes** first, never the only copy of anything important.

---

## Getting help / repairs (UK)

Commercial repair of 9-track drives is close to nonexistent now. Realistic routes:

- **cctalk / classiccmp mailing list:** the best source of expertise on these drives; has helped UK owners before. <https://classiccmp.org>
- **VCFed forums:** Pertec cards, drivers and repair help. <https://www.vcfed.org/forum/>
- **The National Museum of Computing** (Bletchley Park) and **Centre for Computing History** (Cambridge): volunteers restore this kind of equipment. Not a repair service, but a good source of contacts.
- **If the goal is just the data:** UK data recovery firms that list 9-track include Ontrack (<https://www.ontrack.com/en-gb/services/tape>), Data Clinic (<https://www.dataclinic.co.uk>) and The Data Recovery Specialists (<https://www.datarecoveryspecialists.co.uk>).
- Historical note: M4 Data Ltd (Camberley, Surrey) was a UK 9-track drive maker with a service centre. It's probably long gone.

---

## Reference links

- Bitsavers (manuals, Overland Data docs, Pertec docs): <https://bitsavers.org>
  - Overland Data Installation & Tape Utilities User Manual (1991): `bitsavers.org/pdf/overland/`
- Overland Data TX-8 product sheet: <https://www.thecomputerarchive.com/archivemain/Storage/Controllers/>
- UvA Computer Museum, Qualstar 1052 with an Overland AT-bus controller: <https://ub.fnwi.uva.nl/computermuseum/qualstar.html>
- Cipher F880 repair write-up (useful debugging approach): <https://microvax2.org/wp/?p=351>
- Reading 9-track data tapes (Bern University of Applied Sciences): <https://digitalforensics.ch/enter/Reading_9-Track_Data_Tapes.pdf>
- Pertec Interface Tape Controller: <https://github.com/Tubatstuff/Pertec-Interface-Tape-Controller>
- Pertec Whisperer: <https://hackaday.io/project/133859-the-pertec-whisperer-mainframe-tape-drive-emulator>
- mTCP (DOS TCP/IP): search "mTCP Brutman"
- Kermit Project (C-Kermit, MS-DOS Kermit): Columbia University Kermit archive

---

## Open questions / TODO

- [ ] Exact Qualstar model and supported densities
- [ ] Exact ISA card make/model and jumper settings (utilities identified: Catamount TPOS v3.2f, `C:\PERTEC\ATC-16-1`)
- [x] Retry a tape read under DOSEMU after the SB fix (2026-11-29): clean result, no garbage, but no data blocks before the first file mark. See docs/host-and-dosemu.md
- [ ] Find out why no blocks were read: tape density vs drive, known-good tape
- [ ] Do the vendor utilities have command-line (non-full-screen) tools usable over `CTTY`?
- [ ] Densities and origin of the tapes to be read. The test reel ("3") is **ORWO Typ 410**, rated *bis 32 FW/mm* (≈ 800 bpi NRZI only), so it's probably 800 bpi data from an East German system. Can this drive read 800 NRZI? The front panel only offers 3200 (vs presumably 1600)
- [ ] Get write-enable rings (FPT light on = no ring) and a 1600/3200-rated scratch tape for a proper write/read test
- [x] ~~PSU type and failure cause~~: not a PSU fault, flat CMOS battery (2026-11-29)
- [ ] Replace CMOS battery and restore BIOS settings
- [ ] Decide: DOS PC route (Phases 2–5) vs microcontroller route (Phase 6), or both

---

## Further docs

- [docs/host-and-dosemu.md](docs/host-and-dosemu.md): remote access to the host PC, DOSEMU setup, the `dosrun` helper, and a dated findings log.
- [docs/dos-networking.md](docs/dos-networking.md): onboard LAN (Intel PRO/100 VE) under real DOS, using the ODI driver + ODIPKT + mTCP. Staged in `C:\NET`, untested.

## Suggested repo layout

```
.
├── README.md            ← this file
├── docs/                ← manuals, photos of the drive/card/jumpers, wiring notes
├── dos/                 ← AUTOEXEC.BAT, CONFIG.SYS, Kermit init files, utility configs
├── pi/                  ← ser2net config, tmux/pyserial control scripts, Kermit scripts
├── tools/               ← image conversion / .tap inspection scripts
└── images/              ← tape images (.tap) — consider .gitignore / Git LFS
```
