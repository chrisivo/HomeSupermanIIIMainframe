# Qualstar 9-Track Tape Revival

Getting an old Qualstar half-inch 9-track tape drive working again, reading tapes into modern image files, and making the whole setup remotely controllable (including by an AI agent such as Claude).

> **Status (2026-12-20):** No tape has been written and read back successfully yet. Everything on the PC side that can be tested without the drive works, including the card's buffer, so the fault is most likely on the **drive side**. The drive needs a service before more tape tests.
>
> **Working:**
> - The **host PC** (a Wincor Nixdorf BEETLE) has a new CMOS battery and a stable power supply (heavy-duty 4-way block on a Tapo smart plug). It's reachable over SSH.
> - **Real DOS** can be booted from Linux, driven over **COM1 from the Raspberry Pi**, and rebooted back to Ubuntu without anyone at the machine.
> - The **Pertec card** (Catamount ATC-8) passes its own self-test, and an extended loopback test of its whole **64 KB buffer** (2026-12-20).
> - With a new tape (2026-12-14), **commands work**: load, rewind, positioning and status.
>
> **Not working:** the write/read round trip on the new tape fails. `TBACKUP` gives "Interface Error - DMA Overflow" and `TRESTORE` gives "Block Length Error". During both, the tape shuttles back and forth, which looks like the drive retrying failed reads.
>
> **Suspects, drive side:**
> - ~~a dirty head and tape path~~: **cleaned 2026-12-20** (it was heavily coated in oxide; no visible head wear);
> - **worn bearings** in both black roller guides (rough, noisy, coast only about 0.5 s);
> - the drive's internal **J1/J2** connectors. They look seated (photos 2026-12-20).
>
> The drive's fan is also noisy.
>
> **Latest (2026-12-20, evening):** the write/read test still fails after head cleaning, card-setting changes and a full check of the drive's own configuration (DIP switches and jumpers at factory defaults, internal parity).
> - **At 1600 bpi (50 ips)** the drive reads back *something*, but always with the wrong length (Errors 2, 45 and 46; Block Length Error).
> - **At 3200 bpi (25 ips)** it flashed its own **Read After Write Fault** (no signal back at all), then **ran away during a rewind**. Don't repeat 3200 tests.
> - Only file marks have ever been read back.
> - A signal at full speed but none at half speed points to a **weak signal path in the drive**: head contact or tension (rough roller bearings), write current, or the read circuits.
> - The mid-evening `TPOS` "hangs" were a **loose COM1 serial cable**, now fixed and checked with `tools/serial-link-test.py`.
> - **New lead (web search):** another Qualstar 1052 owner had the same kind of data errors, fixed by **cleaning corroded contacts inside the Pertec edge connectors**. Cheap to try first: clean the J1/J2 connector contacts and board edge fingers, and reseat the internal ribbons.
> - **Next:** contact cleaning, then roller bearings (Oxton, mechanical only), then retest. The drive's DIP-switch self-test (Test 5) is deferred. See [Next steps](#next-steps).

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

1. ~~Clean the head and tape path~~ **Done 2026-12-20**, in two passes with 99% IPA ([before](docs/photos/2026-12-20-head-cover-off-before-cleaning.png), [after](docs/photos/2026-12-20-head-after-cleaning.png)). Still to wipe: white flecks on the roller guide, dust on the black BOT/EOT sensor block, and grime along the deck's front edge.
2. ~~No-motion drive-status test~~ **Passed 2026-12-20:** port +3 read `50` with the tape loaded, and bit `04` followed FPT (`54` when on). So the status lines reach the card through J1/J2.
   Previously planned as: **No-motion drive-status test.** Load a tape, then read the card's live drive-status port (+3) from Linux while toggling FPT. That proves the drive's status lines reach the card. Details are in the [findings log](docs/host-and-dosemu.md) (2026-12-20).
3. **Roller guide bearings and fan.** Both rollers' bearings are rough, and the manual says to replace them when guides "feel rough" or "whirr". This needs a dial indicator, because runout must be under 0.0005". Plan: a local specialist ([Oxton Hi-Fi & Audio Service](https://maps.app.goo.gl/veXQkje9NBoqJ1Kf7), Wirral) with the step-by-step guide [docs/roller-bearing-replacement.html](docs/roller-bearing-replacement.html). Replace the noisy fan (Qualstar 604-0010-8, 21 CFM DC) at the same time. **Send the 120 V step-down transformer with the drive.** Scope for Oxton is **mechanical only** (bearings, runout, fan). They're a hi-fi and reel-to-reel audio specialist, so data and electronics diagnostics stay with us (2026-12-20 decision).
4. **J1/J2:** inspected and reseated 2026-12-20 (J2 was briefly flipped, then restored to its original orientation, checked against photos). Both connectors look fully seated. The cable's ground lug fixes under one of the cover-plate screws, so make sure it's refitted when the plate goes back. Confirm with the drive-status test (step 2) that commands and status behave as before. See [docs/drive-interface-j1-j2.md](docs/drive-interface-j1-j2.md) and the [findings log](docs/host-and-dosemu.md).
5. **Drive-only write/read diagnostic** (new, 2026-12-20). **Now documented for our exact model:** the [1052 service manual notes](docs/qualstar-1052-manual-notes.md) give **Test 5** (S1+S2+S4: write file marks to EOT, read back) and **Test 6** (write/erase power at W8/W7, no motion). Also **check whether the 3200 light flashes** during a failed write: that's the drive's own "Read After Write Fault". The front-panel **tape motion exercise** (hold FPT+3200, press LOAD) tests motion without opening the drive. These take the PC, card and cable out of the picture. To get at the DIP switch: stand the drive on end, remove the 5 screws on the chassis bottom and swing it open. The switch is at the top right of the Write/Controller board. **Never touch S5–S8.**
6. **Rerun the write/read round trip** under real DOS over COM1 (`TBACKUP` → `TRESTORE` → `FC /B`), with someone standing by at the drive and FPT off.
7. ~~Find a Qualstar 1052 manual~~ **Found 2026-12-20** on bitsavers (service manual with diagnostics and pinout): [notes](docs/qualstar-1052-manual-notes.md). Later: test the DOS network stack (onboard NIC + mTCP).

---

## Hardware inventory

| Item | Details | Notes |
|---|---|---|
| Tape drive | **Qualstar MiniStreamer Model 1052**, P/N 900003, S/N 607021, **120 V** 50/60 Hz 1.2 A (run from a 230→120 V step-down transformer), fuse 2 A slow-blow 250 V. Front badge: **Catamount Corporation PCT-9** (sold by Catamount as a system with the ATC card). Half-inch 9-track, ex-University of Minnesota, property no. 8608457. [Model plate](docs/photos/2026-12-16-drive-model-plate.png), [PCT-9 badge](docs/photos/2026-12-16-drive-front-catamount-pct9-badge.png) | Front panel: LOAD, FPT (file protect), 3200 (density; unlit presumably 1600). SwitchBot pushers fitted on LOAD and FPT. Interface cable is hard-wired into a rear compartment with internal **J1 + J2** Pertec connectors. **Needs service:** both black roller guides have rough bearings, and the fan is noisy. The head was cleaned 2026-12-20. [Front](docs/photos/2026-11-29-drive-front.jpg), [rear](docs/photos/2026-12-02-drive-rear.jpg), [head area](docs/photos/2026-12-14-head-area.png), [rollers](docs/photos/2026-12-15-roller-side.png) |
| Interface card | **Catamount / IDB ATC-8**, 8-bit ISA Pertec card (originally misremembered as "Petamac") | Utilities: Catamount TPOS v3.2f etc. in `C:\PERTEC\ATC-16-1`. Chip labelled "R8242J". Jumpers: address **0x220**, IRQ 2, DACK 1, DRQ 1 (probably). `TCONFIG.SYS` `TAPE0`: type 0, DMA 4 (Pumping PIO), IRQ 0 (polled), BURST. Answers at 0x220. **64 KB on-board buffer**, which passes the driver's self-test and a full loopback ([`tools/atc8-loopback.py`](tools/atc8-loopback.py), 2026-12-20). Software kept locally in [`vendor/catamount-3.2f/`](vendor/catamount-3.2f/README.md) (git-ignored). [Photo](docs/photos/2026-12-02-pertec-card.jpg), [jumpers](docs/photos/2026-12-02-pertec-card-jumpers.jpg) |
| Host PC | **Wincor Nixdorf BEETLE** point-of-sale PC (Intel 815 / ICH2, IT8888F PCI-to-ISA bridge, ISA/PCI riser) | `ubuntu-mainframe`, 192.168.2.146. Ubuntu 18.04 (i386) + MS-DOS 6.22 (dual boot via GRUB). **32-bit only** Celeron 1.2 GHz with 234 MB RAM, so 18.04 is the last Ubuntu it can run. Powered from a heavy-duty 4-way block on a Tapo smart plug. CMOS battery (**CR1/3N**) replaced 2026-12-03 and holding time. Onboard Intel PRO/100 VE NIC, MAC 00:03:56:05:83:5E. COM1 = ttyS0 (0x3F8, IRQ 4). Onboard VGA (82815). [Board](docs/photos/2026-12-02-pc-mainboard-full.jpg), [battery](docs/photos/2026-12-02-cmos-battery.jpg) |
| Cabling | **One** cable: 50-pin D-sub at the card, hard-wired into the drive, where it splits to J1 and J2 | No visible damage. Inside the drive the cable fans out into individual wires on two card-edge connectors (J1/J2), which look fully seated (photos 2026-12-20). The cable's ground lug (yellow ring terminal) fixes under one of the cover-plate screws. See [docs/drive-interface-j1-j2.md](docs/drive-interface-j1-j2.md) |
| Serial console | Raspberry Pi (`dj-rig`, 192.168.2.232, also the Mixxx DJ rig) → UGREEN USB-RS232 (PL2303) → StarTech NM9FF null-modem → BEETLE COM1 | Working both ways at 9600 8N1 (2026-12-03) |
| Display | VGA monitor, or HDMI via an active VGA-to-HDMI converter (fitted 2026-12-05) | The converter can't show 720×400 text mode, so GRUB runs at 640×480 and Linux loads `vga16fb` (640×480 console). Real DOS is made visible by `C:\VGA480.COM` in `AUTOEXEC.BAT`, which switches text mode to 640×480/60 Hz timing. The converter crops ~16 columns on the left |

### Still to acquire

- **Cleaning kit:** 99% isopropyl alcohol and foam-tipped swabs.
- **Roller guide bearings:** 4 × 1/4"-bore miniature ball bearings (Qualstar 716-2501-6). Measure an old one first; the shop may source them. **Fan:** a quiet equivalent of Qualstar 604-0010-8 (check its size and voltage from its label).
- ~~Qualstar 1052 manual~~: found on bitsavers 2026-12-20 ([notes](docs/qualstar-1052-manual-notes.md), [download links](vendor/qualstar-manuals/README.md)).
- ~~Tape~~: a new write-enabled tape was loaded 2026-12-14 (blank, double tape mark).
- Optional: STM32F4VE board + PCB for the microcontroller Pertec controller (Phase 6).
- ~~Active VGA-to-HDMI converter~~, ~~USB-to-serial adapter~~, ~~null-modem~~, ~~CMOS battery (CR1/3N)~~: all fitted and working. ~~Replacement PSU~~ and ~~ISA NIC~~: not needed.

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

### Current understanding (2026-12-20)
- **Commands work, data doesn't.** With a good, write-enabled new tape (2026-12-14), load, rewind, positioning and status all work, but:
  - `TBACKUP` gives **"Interface Error - DMA Overflow"**;
  - `TRESTORE` gives **"Block Length Error"**, then Error 40;
  - the tape **shuttles back and forth**, which looks like read retries. Slowing transfers (high-speed inhibit) made no difference.
- **The PC side is cleared:**
  - The card answers at 0x220.
  - The controller type is right (type 0 = ATC-8).
  - The ATC-8 driver's own buffer self-test (`55 AA 12 34`) passes on every `TPOS` start.
  - A Linux loopback of the card's full **64 KB buffer** passes byte for byte.
  - Real DOS shows the same failure as DOSEMU, so it isn't the emulator.
  - The tape theory is ruled out: the new tape loads, is write-enabled and was blank.
- **Remaining suspects, all between the card's buffer and the tape:**
  1. ~~Dirty head and tape path~~: **cleaned 2026-12-20**. It was heavily coated, with oxide along the gaps. No visible wear. Retest needed.
  2. **Roller guide bearings.** Both are rough and noisy, with short coast. Uneven tape speed and tension can cause read errors.
  3. The **J1/J2** connectors inside the drive.
  4. The card's drive-side line drivers or receivers, or the drive's formatter.
- **Corrections to earlier notes:**
  - Card bytes 9 and 14 are the **read-data** register, not drive status.
  - The **live drive status is at +3** (it read `50` with a tape loaded, `00` without).

### History
- **Original symptom (before 2026-11):** under Linux + DOSEMU, tape motion worked, but data "read" from tape looked like PC memory contents. The theory was that DOSEMU passes I/O ports through but not ISA DMA, so the card's DMA writes never reached the program's buffer.
- **DOSEMU Sound Blaster port conflict (fixed 2026-11-29).** DOSEMU's emulated Sound Blaster sat on **0x220**, the Pertec card's address. Sound emulation is now off and moved to 0x280.
- **2026-11-29:** the "DMA Overflow" error was reproduced under DOSEMU and then under real DOS, so it isn't an emulator problem.
- **2026-11-29:** the FPT light was found to be on and the tape identified as an 800 bpi-rated ORWO reel.
- **2026-12-14:** a new, write-enabled tape gave the same data errors, so the tape theory was ruled out. The tape shuttled during retries and the drive made a grinding noise.
- **2026-12-15/16:** the noise was traced to the two roller guides' bearings, and the fan is noisy too. The drive was identified as a Qualstar 1052 / Catamount PCT-9.
- **2026-12-20:** the card self-test and 64 KB loopback passed, so the card's buffer is cleared.
- **2026-12-20 (evening):**
  - `TPOS` hangs traced to a loose COM1 cable.
  - 1600 retest: Error 45.
  - 3200 retest: the drive's own Read After Write Fault, then a runaway during rewind (drive switched off).
  - Conclusion: weak signal path in the drive.
- **2026-12-20:** the drive was opened. DIP S1–S8 are all off and the jumpers are W2 (internal parity, the default) and W5. **No drive configuration explains the fault.** The internal mains transformer's outer wrap is torn.
- **2026-12-20:** the 1052 service manual was found. The 3200 light never flashed during the failed writes, so the drive *is* recording and reading something back; the failures are data errors (dead tracks or parity). The cable is less likely, and the drive's data path, head contact or read calibration more likely. The write ring is ignored by Qualstar drives.
- **2026-12-20 (17:17):** slowest settings (high-speed inhibit, ASYNCH) made no difference: DMA Overflow again, with about 17 back-and-forths at BOT. Error codes vary run to run.
- **2026-12-20 (17:08):** retest after cleaning: reading an existing file mark is fine, but TBACKUP now fails with **Error 46 - File Mark Error on Test** (was DMA Overflow), with shuttling over BOT. TRESTORE: Block Length Error. Data written still doesn't read back.
- **2026-12-20:** the no-motion status test passed: +3 = `50` loaded, and bit `04` follows FPT.
- **2026-12-20:** the head and tape path were cleaned (heavy oxide deposits; no visible head wear). The block beside the head was identified as the BOT/EOT sensor.

Full details and command outputs are in [docs/host-and-dosemu.md](docs/host-and-dosemu.md).

---

## Roadmap

```
Phase 1  Restore power to the host PC                          ✅ done (flat CMOS battery, replaced)
Phase 2  Boot bare DOS, run the vendor utility natively        🟡 commands work; data fails, drive needs service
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
- [x] Run under real DOS: positioning works; the data tests fail (see [Known issues](#known-issues--diagnosis)).
- [x] Load a suitable tape (new, write-enabled, 2026-12-14): commands work, write/read round trip still fails.
- [x] Card self-test and 64 KB buffer loopback (2026-12-20): pass.
- [x] Clean the head and tape path (2026-12-20).
- [x] Check J1/J2 inside the drive (2026-12-20; confirm with the status test).
- [ ] Replace the roller guide bearings.
- [ ] Repeat: write/read round trip ([`dos/TAPETEST.BAT`](dos/TAPETEST.BAT)) or read a known 1600 bpi tape (`TDUMP TAPE0:/BOT/EBCDIC/FILES:1 C:\OUT.TXT`).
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
- [x] Densities: 1600 bpi PE at 50 ips and 3200 bpi at 25 ips (3200 button). PE only, so no 800 NRZI (1052 service manual).
- [x] J1/J2: inspected and reseated, original orientation restored (2026-12-20); confirm functionally with the status test
- [x] A suitable tape: new write-enabled tape (2026-12-14)
- [x] Clean the head (2026-12-20)
- [ ] Replace the roller guide bearings and fan (specialist)
- [ ] No-motion drive-status test (+3) with a tape loaded
- [ ] Repeat the write/read round trip under real DOS over COM1 after the service
- [ ] OS: stay on Ubuntu 18.04 (last i386 Ubuntu), or later move to Debian 12 i386?
- [ ] Densities and origin of the tapes to be read. The test reel ("3") is **ORWO Typ 410**, rated *bis 32 FW/mm* (≈ 800 bpi NRZI only), probably from an East German system
- [ ] Test the DOS network stack (onboard NIC + mTCP FTP)
- [ ] Decide: DOS PC route (Phases 2–5) vs microcontroller route (Phase 6), or both
- [x] Card identified: Catamount/IDB ATC-8, 8-bit, 0x220, IRQ 2, DACK/DRQ 1 (2026-12-02)
- [x] Card health: self-test and 64 KB buffer loopback pass (2026-12-20)
- [x] Vendor utilities over `CTTY`: command-line tools' messages come back over serial under real DOS (2026-12-14)
- [x] ~~PSU fault~~: flat CMOS battery. Replaced with a CR1/3N, BIOS restored (2026-12-03)
- [x] Serial console from the Pi to real DOS, with automatic return to Ubuntu (2026-12-03)

---

## Further docs

- [CLAUDE.md](CLAUDE.md): working rules for Claude on this project (record findings, tape safety, host access).
- [docs/host-and-dosemu.md](docs/host-and-dosemu.md): remote access to the host PC, DOSEMU setup, the `dosrun` helper, tape safety, and a dated **findings log** with every test result.
- [docs/dos-networking.md](docs/dos-networking.md): onboard LAN (Intel PRO/100 VE) under real DOS, using the ODI driver + ODIPKT + mTCP. Staged in `C:\NET`, untested.
- [docs/future/atc-software/](docs/future/atc-software/README.md): deferred Phase 7. Reverse-engineering notes on the Catamount DOS tape software (TBACKUP format, card registers, replacement plan).
- [docs/qualstar-1052-manual-notes.md](docs/qualstar-1052-manual-notes.md): notes from the **Qualstar 1052 service manual** (our exact model): front panel, error lights, front-panel and DIP-switch diagnostics, jumpers, J1/J2 pinout.
- [docs/qualstar-1260-manual-notes.md](docs/qualstar-1260-manual-notes.md): notes from the Qualstar 1260 service manual: cleaning, built-in diagnostics (motor test without tape, drive-only write/read test), roller bearing replacement.
- [docs/drive-interface-j1-j2.md](docs/drive-interface-j1-j2.md): what the drive's J1/J2 interface connectors are, why they're a suspect, and how to check them.
- [docs/roller-bearing-replacement.html](docs/roller-bearing-replacement.html): printable step-by-step guide to replacing the roller guide bearings and setting runout.
- [vendor/catamount-3.2f/](vendor/catamount-3.2f/README.md): where to download the original Catamount software (local copy git-ignored).
- [vendor/qualstar-manuals/](vendor/qualstar-manuals/README.md): where to download the Qualstar 1052 manuals (local copies git-ignored).
- [docs/photos/](docs/photos/): drive, model plate, head area, rollers, card, jumpers, cabling, BEETLE mainboard and CMOS battery.

## Repo layout

```
.
├── README.md            ← this file
├── CLAUDE.md            ← working rules for Claude
├── docs/                ← findings log, networking notes, photos
├── dos/                 ← files copied to the DOS drive: AUTOEXEC.BAT, REBOOT.COM, SERIAL.ON,
│                          TAPETEST.BAT, NET\ configs (kept CRLF via .gitattributes)
├── tools/               ← dosrun (DOSEMU runner; currently broken by the serial AUTOEXEC), dos-session and
│                          dos-cycle-ssh (Pi → real DOS automation), atc8-loopback.py (card buffer test)
├── vendor/              ← original Catamount software and Qualstar manuals, local only (git-ignored; READMEs have download links)
├── pi/                  ← (future) serial control scripts for the Pi
└── images/              ← (future) tape images (.tap); consider .gitignore / Git LFS
```
