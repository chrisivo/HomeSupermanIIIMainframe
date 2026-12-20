# Qualstar 9-Track Tape Revival

Getting an old Qualstar half-inch 9-track tape drive working again, reading tapes into modern image files, and making the whole setup remotely controllable (including by an AI agent such as Claude).

> **Status (2026-12-03):** No tape has been read or written successfully yet, but everything around the drive now works, and the remaining suspects are the tape and the drive's internal connectors.
>
> **Working:**
> - The host PC (a Wincor Nixdorf BEETLE) has a new CMOS battery and is reachable over SSH.
> - The Pertec card answers at 0x220, and tape positioning commands (rewind, skip) work.
> - Real DOS can be booted once from Linux, driven over **COM1 from the Raspberry Pi**, and rebooted back to Ubuntu without anyone at the machine.
>
> **Not working yet:** every data transfer fails with "DMA Overflow" or "Zero Length Record", under DOSEMU and under real DOS alike. The only test tape is **write-protected** (no write ring) and probably **blank, or written at 800 bpi**, which this drive likely can't read. That alone could explain the failures.
>
> **Next:** test with a suitable tape, and check the J1/J2 connectors inside the drive. See [Next steps](#next-steps).

---

## Contents

1. [Next steps](#next-steps)
2. [Hardware inventory](#hardware-inventory)
3. [Background: how the pieces fit together](#background-how-the-pieces-fit-together)
4. [Known issues & diagnosis](#known-issues--diagnosis)
5. [Roadmap](#roadmap)
6. [Phase 1 – Restore power](#phase-1--restore-power)
7. [Phase 2 – Test under bare DOS](#phase-2--test-under-bare-dos)
8. [Phase 3 – Remote control over serial](#phase-3--remote-control-over-serial)
9. [Phase 4 – File transfer](#phase-4--file-transfer)
10. [Phase 5 (optional) – Networking with mTCP](#phase-5-optional--networking-with-mtcp)
11. [Phase 6 (alternative) – Replace the PC with a microcontroller Pertec controller](#phase-6-alternative--replace-the-pc-with-a-microcontroller-pertec-controller)
12. [Tape media notes](#tape-media-notes)
13. [Getting help / repairs (UK)](#getting-help--repairs-uk)
14. [Reference links](#reference-links)
15. [Open questions / TODO](#open-questions--todo)

---

## Next steps

1. **Check the drive's interface connectors.** With the drive off, remove the small cover on the Qualstar's rear where the cable enters. Check that **J1 and J2** are both plugged in, fully seated, and the right way round (pin 1). A loose J2 (the data lines) would give exactly these symptoms: commands work, data doesn't.
2. ~~Photograph the Qualstar's model plate~~ Done 2026-12-16: **Model 1052**. Still to find: a 1052 manual (supported densities, diagnostics).
3. **Get a suitable tape.** Either one works:
   - a **scratch tape rated for 1600 bpi or higher, with a write ring fitted** (the FPT light must go out), for a write/read round trip; or
   - a **known 1600 bpi data tape**, such as the CDC "IBM format, EBCDIC, 1600 BPI" reel, which is a candidate to buy. Keep it *without* a ring so it can't be overwritten.
4. **Run the tape tests under real DOS over COM1** (see [Phase 3](#phase-3--remote-control-over-serial)), with someone standing by at the drive.
5. ~~Buy an active VGA-to-HDMI converter~~: fitted 2026-12-05. GRUB, the Linux console and DOS (via `VGA480.COM`) all show on it.
6. Test the DOS network stack (onboard NIC + mTCP) for moving tape images off the machine.

---

## Hardware inventory

| Item | Details | Notes |
|---|---|---|
| Tape drive | **Qualstar MiniStreamer Model 1052**, P/N 900003, S/N 607021, **120 V** 50/60 Hz 1.2 A (run from a 230→120 V step-down transformer), fuse 2 A slow-blow 250 V. Front badge: **Catamount Corporation PCT-9** (sold by Catamount as a system with the ATC card). Half-inch 9-track, ex-University of Minnesota, property no. 8608457. [Model plate](docs/photos/2026-12-16-drive-model-plate.png), [PCT-9 badge](docs/photos/2026-12-16-drive-front-catamount-pct9-badge.png) | Front panel: LOAD, FPT (file protect), 3200 (density; unlit presumably 1600). SwitchBot pushers fitted on LOAD and FPT. Interface cable is hard-wired into a rear compartment with internal **J1 + J2** Pertec connectors. [Front](docs/photos/2026-11-29-drive-front.jpg), [rear](docs/photos/2026-12-02-drive-rear.jpg) |
| Interface card | **Catamount / IDB ATC-8**, 8-bit ISA Pertec card (originally misremembered as "Petamac") | Utilities: Catamount TPOS v3.2f etc. in `C:\PERTEC\ATC-16-1`. Chip labelled "R8242J". Jumpers: address **0x220**, IRQ 2, DACK 1, DRQ 1 (probably). `TCONFIG.SYS` `TAPE0`: type 0, DMA 4 (Pumping PIO), IRQ 0 (polled), BURST. Answers at 0x220 (port probe, 2026-12-03). [Photo](docs/photos/2026-12-02-pertec-card.jpg), [jumpers](docs/photos/2026-12-02-pertec-card-jumpers.jpg) |
| Host PC | **Wincor Nixdorf BEETLE** point-of-sale PC (Intel 815 / ICH2, IT8888F PCI-to-ISA bridge, ISA/PCI riser) | `ubuntu-mainframe`, 192.168.2.146. Ubuntu 18.04 + MS-DOS 6.22 (dual boot via GRUB). CMOS battery (**CR1/3N**) replaced 2026-12-03 and holding time. Onboard Intel PRO/100 VE NIC, MAC 00:03:56:05:83:5E. COM1 = ttyS0 (0x3F8, IRQ 4). Onboard VGA (82815). [Board](docs/photos/2026-12-02-pc-mainboard-full.jpg), [battery](docs/photos/2026-12-02-cmos-battery.jpg) |
| Cabling | **One** cable: 50-pin D-sub at the card, hard-wired into the drive, where it splits to J1 and J2 | No visible damage. J1/J2 seating inside the drive not yet checked |
| Serial console | Raspberry Pi (`dj-rig`, 192.168.2.232, also the Mixxx DJ rig) → UGREEN USB-RS232 (PL2303) → StarTech NM9FF null-modem → BEETLE COM1 | Working both ways at 9600 8N1 (2026-12-03) |
| Display | VGA monitor, or HDMI via an active VGA-to-HDMI converter (fitted 2026-12-05) | The converter can't show 720×400 text mode, so GRUB runs at 640×480 and Linux loads `vga16fb` (640×480 console). Real DOS is made visible by `C:\VGA480.COM` in `AUTOEXEC.BAT`, which switches text mode to 640×480/60 Hz timing. The converter crops ~16 columns on the left |

### Still to acquire

- **Tape:** a 1600+ bpi scratch tape with a **write ring**, and/or a known 1600 bpi data tape (CDC EBCDIC reel is a candidate).
- ~~Active VGA-to-HDMI converter~~: fitted 2026-12-05 (doesn't do 720×400 text; worked around for Linux).
- Optional: STM32F4VE board + PCB for the microcontroller Pertec controller (Phase 6).
- ~~USB-to-serial adapter~~: UGREEN PL2303 cable, received and working. ~~Null-modem~~: StarTech NM9FF, received and working.
- ~~CMOS battery~~: CR1/3N fitted 2026-12-03 (type confirmed by Wincor Nixdorf BEETLE manuals; *not* the 6 V 2CR1/3N).
- ~~Replacement PSU~~: not needed. ~~ISA NIC~~: not needed (onboard NIC has DOS drivers; see [docs/dos-networking.md](docs/dos-networking.md)).

---

## Background: how the pieces fit together

- **9-track tape** is the half-inch reel format introduced with the IBM System/360 (1964): 8 data tracks + 1 parity track. Common densities are **800 bpi (NRZI)**, **1600 bpi (PE)**, **3200 bpi** and **6250 bpi (GCR)**.
- **Pertec** is the de facto standard interface between tape drives and controllers. A *formatted* Pertec drive (which the Qualstar is) contains its own formatter, so the host only has to send commands and move bytes.
- The **ISA Pertec card** has two separate jobs:
  - **Commands** (rewind, space forward, read block, status) go through **I/O ports**.
  - **Data** either goes into the PC's RAM by **ISA DMA** (the card writes tape blocks straight into a physical memory buffer that the software set up in the PC's 8237 DMA controller), or is copied through I/O ports by the CPU (programmed I/O).
- The vendor software (here, Catamount's TPOS/TDUMP/TBACKUP utilities) is **DOS** software that expects to own the hardware directly.
- In this setup the card is configured for **programmed I/O** (DMA 4 = "pumping" mode, IRQ 0 = polled), so data moves through I/O ports rather than ISA DMA.

---

## Known issues & diagnosis

### Current understanding (2026-12-03)
- **Commands work, data doesn't.** Rewind and skip (`TPOS`) behave correctly. Every data transfer fails:
  - `TBACKUP` gives **"Interface Error - DMA Overflow"** under DOSEMU and under real DOS, with DMA 0 (concurrent PIO), DMA 4 (pumping PIO) and `/ALT`.
  - `TINSTALL`'s controller test (real DOS) gives **"8 - Interface Error - Zero Length Record"**, and the tape runs on forwards.
  - `TDUMP` finds a file mark at BOT and no data blocks.
- **The only test tape is unsuitable.** It's an ORWO Typ 410 reel:
  - **no write ring**, so the FPT light is on and the tape is write-protected;
  - rated only for 32 flux changes/mm (≈ **800 bpi NRZI**), so it's most likely blank or 800 bpi data that a 1600/3200 drive can't read.
  
  This alone explains the write failures, the empty reads and the run-on searches.
- **Ruled out or confirmed OK:**
  - The card answers at 0x220.
  - The controller type is right: type 0 works, type 1 gives "Device not present".
  - The jumpers are consistent.
  - The cable has no visible damage.
  - The PC's power is fine.
  - The DOSEMU Sound Blaster port clash is fixed.
  - DMA isn't involved: the configuration uses programmed I/O, so the old "DMA through the emulator" theory doesn't apply to the current settings.
- **Still open:**
  - Are J1/J2 seated inside the drive?
  - What densities does the drive support?
  - Does a proper tape work?

### History
- **Original symptom (before 2026-11):** under Linux + DOSEMU, tape motion worked, but data "read" from tape looked like PC memory contents. The theory was that DOSEMU passes I/O ports through but not ISA DMA, so the card's DMA writes never reached the program's buffer.
- **DOSEMU Sound Blaster port conflict (fixed 2026-11-29).** DOSEMU's emulated Sound Blaster sat on **0x220**, the Pertec card's address. Sound emulation is now off and moved to 0x280.
- **2026-11-29:** the "DMA Overflow" error was reproduced under DOSEMU and then under real DOS, so it isn't an emulator problem.
- **2026-11-29:** the FPT light was found to be on and the tape identified as an 800 bpi-rated ORWO reel.

Full details and command outputs are in [docs/host-and-dosemu.md](docs/host-and-dosemu.md).

---

## Roadmap

```
Phase 1  Restore power to the host PC                          ✅ done (flat CMOS battery, replaced)
Phase 2  Boot bare DOS, run the vendor utility natively        🟡 DOS works; needs a proper tape
Phase 3  Serial console (CTTY) to a Raspberry Pi               ✅ working (2026-12-03)
Phase 4  File transfer with Kermit (serial)                    ⏸ probably superseded by Phase 5
Phase 5  Onboard NIC + mTCP FTP for fast image transfer        🟡 drivers staged in C:\NET, untested
Phase 6  (alternative) STM32-based Pertec controller over USB  ⏸ not started
Phase 7  Replace the DOS tape software (Python + C library)     ⏸ deferred until DOS read/write works
```

Phases 1–2 answer the key question: *does the drive actually read?* Everything after that is about convenience and remote access.

**Phase 7** is a later project: replacing Catamount's DOS utilities with maintainable Python plus a small C library, run from Linux. Notes from an earlier reverse-engineering investigation, covering the `TBACKUP` tape format, the card registers, `TCONFIG.SYS` and a phased plan, are in [docs/future/atc-software/](docs/future/atc-software/README.md). They're parked until the existing DOS software can write and read a tape.

---

## Phase 1 – Restore power

- [x] ~~PSU failure~~: not a PSU fault (2026-11-29). The **CMOS battery** had died, so the BIOS forgot its settings, including power-on after mains is restored.
- [x] Replace the CMOS battery. It's a **CR1/3N** in a clip-in cradle beside the riser slot, *not* a CR2032 (see [photo](docs/photos/2026-12-02-cmos-battery.jpg)). Replaced 2026-12-03, BIOS reconfigured, and the clock held across a power-off.
- [ ] Optional: check the **tape drive's own PSU** and old electrolytic capacitors if problems persist.

---

## Phase 2 – Test under bare DOS

Goal: run the vendor tape utility **natively**, without Linux or an emulator.

### Setup (done)
- MS-DOS 6.22 (German) is on `/dev/sda2`, which is also DOSEMU's C: under Linux. Files can be copied into `/dos` from Linux before booting DOS.
- GRUB defaults to Ubuntu. To boot DOS **once**: `sudo grub-reboot 'MS-DOS 5.x/6.x/Win3.1 (on /dev/sda2)' && sudo reboot`. The next reboot returns to Ubuntu automatically.

### Checklist
- [x] Record the card's jumper settings: I/O base 0x220, IRQ 2, DACK 1 / DRQ 1 (2026-12-02).
- [x] Vendor utilities installed and configured (`TCONFIG.SYS`: `TAPE0` = 0x220, type 0, DMA 4, IRQ 0).
- [x] Run under real DOS: positioning works; the data tests fail on the unsuitable test tape (see [Known issues](#known-issues--diagnosis)).
- [ ] Check J1/J2 inside the drive.
- [ ] Load a **suitable** tape and repeat: write/read round trip ([`dos/TAPETEST.BAT`](dos/TAPETEST.BAT)) or read a known 1600 bpi tape (`TDUMP TAPE0:/BOT/EBCDIC/FILES:1 C:\OUT.TXT`).
- [ ] Interpret the result:
  - Real data, or a clean error (parity, blank tape) → **drive and card are talking properly**.
  - The same Interface Errors on a good tape → suspect cabling (J1/J2), the card or the drive.

---

## Phase 3 – Remote control over serial

✅ **Working (2026-12-03).** Real DOS on the BEETLE is driven from the Pi over COM1. Linux on the BEETLE boots DOS once, and `REBOOT` from DOS returns it to Ubuntu, so the whole cycle needs nobody at the machine.

### Wiring
```
[BEETLE COM1] ──StarTech NM9FF null-modem── UGREEN USB-RS232 (PL2303) ──USB──> [Pi dj-rig]  ──LAN──> everything else
```
- On the Pi the adapter is `/dev/ttyUSB0`. The Pi is also the Mixxx DJ rig, so keep serial work light and don't disturb playback.
- The UGREEN cable is straight-through, so the null-modem adapter is required.

### DOS side (end of `AUTOEXEC.BAT`, gated by a flag file)
```bat
IF EXIST C:\SERIAL.ON MODE COM1:9600,N,8,1
IF EXIST C:\SERIAL.ON ECHO DOS ready on COM1 - type REBOOT to return to Ubuntu >COM1
IF EXIST C:\SERIAL.ON CTTY COM1
```
- Delete `C:\SERIAL.ON` (from Linux: `/dos/SERIAL.ON`) to get the local keyboard and screen console back. While CTTY is active the PC's own keyboard does nothing at the DOS prompt; power-cycling always returns to Ubuntu.
- `C:\REBOOT.COM` ([`dos/REBOOT.COM`](dos/REBOOT.COM), 26 bytes) resets the PC (ICH2 port 0xCF9, with keyboard-controller and warm-boot fallbacks).

### One-command automation (2026-12-05)
From the Pi, or from any machine via `ssh chris@192.168.2.232 ...`:
```bash
dos-session 'VER' 'DIR C:\PERTEC\ATC-16-1' 'MEM'
```
This boots the BEETLE into DOS, runs each command over COM1 (waiting for the `C:\>` prompt), prints the output, sends `REBOOT` and waits for Ubuntu. It takes about 2¼ minutes and the exit code is 0 on success. Logs go to `~/dos-sessions/` on the Pi. See [`tools/dos-session`](tools/dos-session). The Pi triggers the DOS boot with a restricted SSH key that can only run [`tools/dos-cycle-ssh`](tools/dos-cycle-ssh) (`ping` / `boot-dos`).

### Manual cycle (as first tested)
```bash
# On the Pi: log everything DOS sends
stty -F /dev/ttyUSB0 9600 cs8 -cstopb -parenb raw -echo -crtscts clocal
nohup sh -c "exec cat /dev/ttyUSB0 >> /tmp/dos-serial.log" &
# On the BEETLE: boot DOS once
sudo grub-reboot 'MS-DOS 5.x/6.x/Win3.1 (on /dev/sda2)' && sudo reboot
# ~40 s later "DOS ready on COM1" appears in the log. Then, on the Pi:
printf 'VER\r' > /dev/ttyUSB0          # read the reply from /tmp/dos-serial.log
printf 'REBOOT\r' > /dev/ttyUSB0       # back to Ubuntu, SSH up ~60 s later
```

> ℹ️ Under real DOS with `CTTY COM1`, the Catamount command-line utilities' messages **do** come back over serial (confirmed 2026-12-14). Full-screen programs like `TINSTALL` will still only show on the monitor. Use output files (`TDUMP ... C:\OUT.TXT`, read later from Linux as `/dos/OUT.TXT`) and `IF ERRORLEVEL` for results.

### Possible improvements on the Pi side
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

🟡 **Staged, untested.** No ISA NIC is needed: the BEETLE's onboard **Intel PRO/100 VE** has a DOS ODI driver.
- Stack in `C:\NET`: `LSL` → `E100BODI` → `ODIPKT 0 0x60` (packet driver shim) → **mTCP** (`NETSTART.BAT` runs DHCP). Details: [docs/dos-networking.md](docs/dos-networking.md).
- mTCP includes an **FTP server**, the easy way to pull tape images onto the LAN.
- mTCP does **not** give you a remote shell, so keep the serial console (Phase 3) for control and use FTP for bulk data.
- The NIC's MAC is `00:03:56:05:83:5E`, for a DHCP reservation.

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

- [x] Exact model: **Qualstar 1052** (rear plate, 2026-12-16), sold as the Catamount PCT-9.
- [ ] Supported densities on the 1052 (1600 PE; what does the 3200 button do?). Can it read 800 NRZI? Needs the 1052 manual.
- [ ] J1/J2 seated correctly inside the drive's rear compartment?
- [ ] A suitable tape: 1600+ bpi scratch tape with a write ring, and/or a known 1600 bpi data tape
- [ ] Repeat the write/read and read tests under real DOS over COM1
- [ ] Densities and origin of the tapes to be read. The test reel ("3") is **ORWO Typ 410**, rated *bis 32 FW/mm* (≈ 800 bpi NRZI only), probably from an East German system
- [ ] Test the DOS network stack (onboard NIC + mTCP FTP)
- [ ] Decide: DOS PC route (Phases 2–5) vs microcontroller route (Phase 6), or both
- [x] Card identified: Catamount/IDB ATC-8, 8-bit, 0x220, IRQ 2, DACK/DRQ 1 (2026-12-02)
- [x] Vendor utilities over `CTTY`: command-line tools' messages come back over serial under real DOS (2026-12-14)
- [x] ~~PSU fault~~: flat CMOS battery. Replaced with a CR1/3N, BIOS restored (2026-12-03)
- [x] Serial console from the Pi to real DOS, with automatic return to Ubuntu (2026-12-03)

---

## Further docs

- [CLAUDE.md](CLAUDE.md): working rules for Claude on this project (record findings, tape safety, host access).
- [docs/host-and-dosemu.md](docs/host-and-dosemu.md): remote access to the host PC, DOSEMU setup, the `dosrun` helper, tape safety, and a dated **findings log** with every test result.
- [docs/dos-networking.md](docs/dos-networking.md): onboard LAN (Intel PRO/100 VE) under real DOS, using the ODI driver + ODIPKT + mTCP. Staged in `C:\NET`, untested.
- [docs/future/atc-software/](docs/future/atc-software/README.md): deferred Phase 7. Reverse-engineering notes on the Catamount DOS tape software (TBACKUP format, card registers, replacement plan).
- [docs/qualstar-1260-manual-notes.md](docs/qualstar-1260-manual-notes.md): notes from the Qualstar 1260 service manual: cleaning, built-in diagnostics (motor test without tape, drive-only write/read test), roller bearing replacement.
- [docs/photos/](docs/photos/): drive, card, jumpers, cabling, BEETLE mainboard and CMOS battery.

## Repo layout

```
.
├── README.md            ← this file
├── CLAUDE.md            ← working rules for Claude
├── docs/                ← findings log, networking notes, photos
├── dos/                 ← files copied to the DOS drive: AUTOEXEC.BAT, REBOOT.COM, SERIAL.ON,
│                          TAPETEST.BAT, NET\ configs (kept CRLF via .gitattributes)
├── tools/dosrun         ← run DOS commands headless under DOSEMU (installed on the host)
├── pi/                  ← (future) serial control scripts for the Pi
└── images/              ← (future) tape images (.tap); consider .gitignore / Git LFS
```
