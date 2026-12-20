# Host PC: remote access and DOSEMU

Working notes and findings for the Linux host PC that drives the ISA Pertec card. Newest findings are added to the [findings log](#findings-log) at the bottom.

## Host

| | |
|---|---|
| Hostname | `ubuntu-mainframe` |
| Address | `192.168.2.146` (LAN) |
| OS | Ubuntu 18.04 (OpenSSH 7.6p1 Ubuntu-4ubuntu0.7) |
| Login | `ssh chris@192.168.2.146` (key auth with the Mac's `~/.ssh/id_rsa`) |
| Root | `chris` has passwordless sudo (`chris ALL=(ALL) NOPASSWD: ALL`) → `ssh chris@192.168.2.146 'sudo -n <cmd>'` |

- `root@192.168.2.146` over SSH does **not** work: Ubuntu's sshd allows root by key only (`PermitRootLogin prohibit-password`), and root has no authorised key. Use `chris` + sudo instead.
- The root password works at the local console only.

## DOSEMU

- Version: **DOSEMU 1.4.0.8** (`/usr/bin/dosemu`).
- System config: `/etc/dosemu/dosemu.conf`. The settings that matter (non-default):
  ```
  $_hdimage = "/dos"              # C: drive is the /dos directory
  $_sound = (off)                 # added 2026-11-29
  $_sb_base = (0x280)             # added 2026-11-29, moves emulated SB off the card's ports
  $_ports = "range 0x220,0x240"   # passes the Pertec card's I/O ports through to the hardware
  ```
  Backup of the config before the 2026-11-29 changes: `/etc/dosemu/dosemu.conf.bak-2026-11-29`.
- Must run as root (`sudo dosemu -s ...`) for direct port access ("full feature mode").
- Boot log: `sudo` keeps `HOME=/home/chris`, so runs via sudo log to **`/home/chris/.dosemu/boot.log`**. `/root/.dosemu/boot.log` is only written when logged in as root at the console.
- DOSEMU needs a terminal. Over a non-interactive SSH session it fails with `Your terminal lacks the ability to clear the screen or position the cursor`. Run it under `script` to provide a pseudo-terminal (as `dosrun` does).

### The DOS drive (C: = `/dos`)

- MS-DOS 6.22, **German** locale (messages are in German).
- `/dos` is a FAT partition, so its files can be read/edited directly from Linux.
- Tape utilities: `C:\PERTEC\ATC-16-1` (also `ATC-16-2`, `B38`). Files include `TPOS.COM`, `TDUMP.COM`, `TDIR.COM`, `TBACKUP.COM`, `TRESTORE.COM`, `TINSTALL.COM`, `SCRATCH.COM`, `TDS.DEV`, `TCONFIG.SYS`.
- `CONFIG.SYS` does **not** load `TDS.DEV`; the utilities still talk to the card directly.
- `C:\RUNTAPE.BAT` (used in previous attempts) — **moves the tape**:
  ```bat
  C:\PERTEC\ATC-16-1\TPOS.COM TAPE0: /BOT
  C:\PERTEC\ATC-16-1\TDUMP.COM TAPE0: /ASCII
  C:\PERTEC\ATC-16-1\TPOS.COM TAPE0: /BOT
  ```
  Previous invocation from shell history: `sudo dosemu -s dumb -input '          c:\\RUNTAPE.BAT\r'`.
- `C:\EXITEMU.COM`: copy of `/usr/lib/dosemu/drive_z/dosemu/exitemu.com`, added so DOS can shut DOSEMU down (the D: drive isn't mapped inside DOS).

### `dosrun` helper

Source: [`tools/dosrun`](../tools/dosrun). Installed on the host at `/usr/local/bin/dosrun`.

```bash
ssh chris@192.168.2.146 'sudo -n dosrun "VER" "DIR C:\PERTEC\ATC-16-1 /W"'
```

- Each argument is one DOS command line. They're written to `C:\_DOSRUN.BAT`, run, then followed by a 2-second pause (`CHOICE`) so the screen output is flushed, and `C:\EXITEMU.COM`.
- `DOSRUN_TIMEOUT` (seconds, default 120) kills DOSEMU if it hangs.
- Only suitable for command-line programs; full-screen programs won't render.

## ⚠️ Tape safety

The tape can **spin out of control** if the wrong commands are issued. Before running any command that touches the drive (`TPOS`, `TDUMP`, `RUNTAPE.BAT`, etc.), make sure someone is standing by at the drive, ready to switch it off.

## Findings log

### 2026-11-29

- **"Dead PSU" was actually a flat CMOS battery.** The BIOS lost its settings, including power-on after mains is restored, so the PC stayed off when the mains was switched on. Pressing the power button starts it. To do: replace the battery and re-enter BIOS settings (power-on after AC loss, IRQ/DMA reservations for the card, parallel-port mode). BIOS settings now differ from whatever was set during the earlier bad-read attempts.
- SSH access established as `chris` (see [Host](#host)); `root@` SSH is blocked by default Ubuntu config.
- **Port conflict found in DOSEMU:** every boot logged `ERROR: PORT: conflicting devices: SB Emulation & std port io for port 0x220`. The card's passed-through ports (0x220–0x240) overlapped DOSEMU's emulated Sound Blaster (default base 0x220, IRQ 5, DMA 1). Possibly related to the bad-read symptom (see README "Known issues"). Fixed by `$_sound = (off)` and `$_sb_base = (0x280)`; the boot log now shows `range of I/O ports 0x0220-0x0240` with no conflict. (Not yet tested which of the two settings alone is enough.)
- **Card software identified:** `TPOS Tape Positioning Utility, Catamount Corporation Version 3.2f, (C) 1990 IDB Corp.` So the card/software is Catamount (IDB), "ATC-16", not necessarily Overland as the README guessed.
- **First remote tape command succeeded:** `TPOS TAPE0: /BOT` → `Tape Already at BOT - Continuing . . . Normal End of Positioning`. The card and drive respond to commands under DOSEMU after the SB fix. The tape didn't move.
- **First tape read under DOSEMU (after the SB fix):** `TDUMP TAPE0:/BOT/FILES:1 C:\TDUMP1.TXT`, started 16:33:01, ended 16:34:03 (~60 s). The tape spun during the read and **stopped by itself** afterwards (no power-off needed). Output:
  ```
  **** Beginning of Tape ****
  ***  File Mark ***
  **** End of Dump ****
  ```
  No error and **no memory-like garbage** (the old symptom), but also **no data blocks** before the first file mark. Possible causes: blank start of tape, density mismatch, or the drive taking about a minute to give up and report a file mark. Still to check: tape density (label), the drive's density indicator, and whether the tape is known to hold data.
- `TDUMP` has no "first N blocks" option; `/FILES:n` limits by file count. The full option list comes from `TDUMP /?`, which doesn't touch the tape.
- `dosrun` timeout for tape commands is now **60 s** (`DOSRUN_TIMEOUT=60`), at the user's request. Killing DOSEMU doesn't necessarily stop the drive: a command it has already accepted keeps running, so a person at the power switch is still needed.
- **Read past the first file mark:** `TDUMP TAPE0:/BOT/SF:1/FILES:1 C:\TDUMP2.TXT` (16:35:59). The drive rewound fast, then read slowly forward in `Skipping File(s) Forward . . .`. Nothing was found within the 60 s timeout and no dump file was written. **After DOSEMU was killed, the drive kept reading forward on its own** (still executing the skip-file command) and then stopped by itself. So a timeout doesn't stop motion already started; a skip command on blank tape may run on.
- `TPOS TAPE0: /BOT` afterwards rewound to BOT cleanly in ~24 s (`Normal End of Positioning`). Use this to recover the tape position.
- The drive has **no front-panel indicators** (no density or status lights).
- Current conclusion: commands work reliably. The loaded tape appears **blank** after an initial file mark, or unreadable at this drive's density. Contents and density are unknown. Next: write + read-back test (`TBACKUP` / `TRESTORE`) on an expendable tape with a write ring. `TBACKUP` prompts `Reply "y<cr>" to Relabel` on unlabelled tapes.
- **Write test failed with a DMA error (confirms the README's main hypothesis):** made a 32 KB random file `C:\TAPETEST\TEST.BIN` (reference copy `~/tapetest/TEST.BIN.orig` on the host, sha256 `5fb275bd…07e0`) and ran `ECHO Y| TBACKUP C:\TAPETEST\TEST.BIN TAPE0:` (16:38:59). Output: `Beginning Tape Test . . .` then **`TBACKUP Error 2 - Interface Error - DMA Overflow`**. DOSEMU exited at 16:39:50, after which the drive **shuttled constantly backwards and forwards on its own** and had to be stopped at the drive.
  - Conclusion: **ISA DMA doesn't work under DOSEMU**, as suspected. I/O-port commands (rewind, skip) work, but data transfers never complete. The earlier "no data blocks" read was probably the same failure, so **the tape may not be blank**.
  - DOSEMU can't be used for data transfer. Next: Phase 2, boot real DOS. `/dos` already holds MS-DOS 6.22 system files (`IO.SYS`, `MSDOS.SYS`, `COMMAND.COM`); check whether it's bootable or can be chain-loaded from GRUB.
- **DOS networking staged:** host motherboard is a Wincor Nixdorf D2-CPU with an onboard Intel 82801BA/ICH2 PRO/100 VE NIC (`8086:2449`). Intel ODI driver + ODIPKT + mTCP 2026-10-10 copied to `C:\NET` for use under real DOS (untested). See [dos-networking.md](dos-networking.md).
- Disk layout: `sda2` = FAT, label `MS-DOS_6`, mounted at `/dos` (C:); `sda4` = ext4 Linux root; `sda3`, `sda5` = further FAT volumes labelled `VOLUME`; `sda1` has no recognised filesystem.
- **Serial ports:** Linux sees three 16550A UARTs: `ttyS0` = COM1 (0x3F8, IRQ 4), `ttyS1` = COM2 (0x2F8, IRQ 3), `ttyS2` = COM3 (0x3E8, IRQ 4). COM1 is available for the DOS `CTTY` console.
- **GRUB already has a DOS entry:** `MS-DOS 5.x/6.x/Win3.1 (on /dev/sda2)` (os-prober, chainloads `sda2`, id `osprober-chain-462D-5678`). `GRUB_DEFAULT=0` (Ubuntu). A one-off DOS boot can be done with `sudo grub-reboot 'MS-DOS 5.x/6.x/Win3.1 (on /dev/sda2)' && sudo reboot` (needs `GRUB_DEFAULT=saved` for grub-reboot to work; not changed yet), so the next reboot returns to Linux.
- **Remote-control plan (agreed in principle):** the DOS console goes to COM1 via `CTTY COM1`, connected with a USB-to-RS232 adapter plus null-modem to a Raspberry Pi (the HomeMixxx `dj-rig` Pi, 192.168.2.232) or the Mac. File transfer goes over the onboard LAN with mTCP (see [dos-networking.md](dos-networking.md)).
- **Why DOSEMU, not the hardware, is the prime suspect:** only the card's own ports (0x220–0x240) are passed through. The motherboard's 8237 DMA controller ports (0x00–0x0F, page registers 0x81–0x8F, 0xC0–0xDF) are not; DOSEMU emulates its own. `$_irqpassing` is also commented out, so the card's completion interrupt doesn't reach DOS. Port-only operations work; every data transfer fails. This doesn't prove the card and drive are healthy. If real DOS also fails, check the card's DMA/IRQ jumpers against `TCONFIG.SYS`/`TINSTALL`. `TBACKUP` also has an `/ALT` option ("Alternate (No Overlap) DMA Access") worth trying then.
- **One-off DOS boot set up:** `/etc/default/grub` backed up to `/etc/default/grub.bak-2026-11-29`; `GRUB_DEFAULT=0` → `GRUB_DEFAULT=saved`, `update-grub` run, saved default = `Ubuntu`. To boot DOS once: `sudo grub-reboot 'MS-DOS 5.x/6.x/Win3.1 (on /dev/sda2)' && sudo reboot`. The following boot returns to Ubuntu.
- **`TAPETEST.BAT`** (repo [`dos/TAPETEST.BAT`](../dos/TAPETEST.BAT), on the host at `C:\TAPETEST\TAPETEST.BAT`): real-DOS test run at the PC's keyboard. Steps: rewind → read first file (DMA read) → optional write of `TEST.BIN` with TBACKUP (asks first) → TDIR → TRESTORE + `FC /B` compare → raw dump → rewind. Output goes to `C:\TAPETEST\S0..S7*.TXT`, which are read from Linux afterwards.
- **Real DOS test run (18:31–18:35):** booted DOS once via `grub-reboot`, ran `TAPETEST.BAT` at the console. Step 2 (read first file) finished quickly (brief forward, then back) with the same 312-byte dump: BOT + file mark, no blocks. Step 3 `TBACKUP` gave **`Interface Error - DMA Overflow` under real DOS too**, after about a minute of the tape shuttling. `TBACKUP ... TAPE0:/ALT` gave the same. **So DOSEMU isn't the (only) cause.** Note: the Catamount utilities write directly to the screen, so `> file` redirection captures nothing; only `TDUMP`'s own output file and errorlevels were saved.
- **The utilities' configuration (`TCONFIG.SYS`, edited with `TINSTALL` option 4) was already non-DMA.** `TINSTALL` table as found (backup: `C:\PERTEC\TCONFIG.SYS.bak-2026-11-29`):
  ```
  Logical Base  Unit Ctrl DMA  Int  HiSpd  BusEn TDS  Buffering
  TAPE0:  0220   0    0    0    0    00     00   00   BURST
  TAPE1:  0240   0    1    5    B    00     00   00   ASYNCH
  TAPE2:  0280   0    1    5    B    00     00   00   ASYNCH
  TAPE3:  02A0   0    1    5    B    00     00   00   ASYNCH
  TAPE4:  02C0   0    1    5    B    00     00   00   BURST
  TAPE5:  0220   0    0    0    0    00     00   00   BURST
  TAPE6:  0220   4    0    0    0    00     00   00   BURST
  TAPE7:  0220   4    0    0    0    00     00   00   BURST
  Append mode (J): 00
  ```
  `TAPE0` uses DMA channel **0 = "Concurrent Program I/O"** (non-DMA) with interrupt 0 (polled). So the "DMA Overflow" error isn't a DMA failure. `TINSTALL`'s tutorial lists "DMA Overflow Errors or Zero Length Record Errors" as symptoms of conflicts or of data arriving faster than it's collected.
- **`TCONFIG.SYS` layout** (decoded by matching bytes to `TINSTALL`'s table): 8 entries × 8 bytes, then 9 bytes. Entry: `base_lo base_hi unit IRQ (type<<4 | DMA) hispeed_inhibit bus_enable_override tds_select`. Then 1 byte append mode (J), then 8 bytes buffering method per drive (`0x89` = BURST, `0x81` = ASYNCH). `TCONFIG.SYS` is found in the current directory or via `PATH` (`C:\PERTEC\ATC-16-1` is on the PATH in `AUTOEXEC.BAT`).
- **Settings worth knowing (from `TINSTALL.OVL` tutorial):** DMA 0 = concurrent programmed I/O; DMA **4 = "Pumping" programmed I/O** (non-concurrent, "maximum transfer rate possible with a buffered controller"); 16-bit ATC-16 uses DMA 5–7 and IRQ 3/4/5/7/A/B/C/F, chosen in software (no jumpers). 8-bit ATC-8 uses DMA 1–3 and IRQ 2–7 set by jumpers **and** software. Interrupt level must be 0 for non-DMA. High Speed Inhibit `FF` stops the software requesting the drive's high speed (suggested where the transfer rate is too high). Controller type field: `0`/`1` = ATC-16/ATC-8 (order not yet confirmed; check the card: one edge connector = 8-bit ATC-8, two = 16-bit ATC-16). `TINSTALL` option 2 is a built-in **Tape Drive/Controller Test**.
- **Change 1:** `TAPE0` DMA channel 0 → **4 (Pumping mode)**, byte 4 of `TCONFIG.SYS` `00`→`04`. Verified in `TINSTALL`.
- **Pumping mode (DMA 4) write test under DOSEMU (19:34:36):** `TBACKUP` → `Rewinding . . .`, `Beginning Tape Test . . .`, then the same **`TBACKUP Error 2 - Interface Error - DMA Overflow`** (errorlevel ≥ 1). DOSEMU hit the 60 s timeout afterwards. So the error happens in concurrent PIO (DMA 0, real DOS), `/ALT` (real DOS) and pumping PIO (DMA 4, DOSEMU) alike. That points away from the PC's DMA and transfer timing and towards something between the card and the drive (Pertec data cable or connector, controller type setting, or the card's data path). `TAPE0` left at DMA 4 for now.
- **The card is 8-bit** (one edge connector), so it's an **ATC-8**. DMA (1–3) and IRQ (2–7) must be set by jumpers **and** in `TCONFIG.SYS`; I/O base by jumpers 2^5–2^8 (factory 0x220 = jumpers on 2^6, 2^7, 2^8). Cables were inspected: no visible damage. Unresolved: whether `TAPE0`'s controller type `0` means ATC-8 or ATC-16. `TINSTALL`'s summary strings list ATC-16 before ATC-8 (suggesting 0 = ATC-16, which would be **wrong** for this card), but the factory-looking entries TAPE1–4 pair type 1 with 16-bit-only DMA 5 (suggesting 1 = ATC-16). Confirm from `TINSTALL`'s own summary display.
- Next boot set to DOS once (`grub-reboot`) for running `TINSTALL` option 2 (Tape Drive/Controller Test) at the console.
- **`TINSTALL` option 2 (Tape Drive/Controller Test), Brief, real DOS, `TAPE0` = type 0 / DMA 4:** `8 - Interface Error - Zero Length Record`. The tape **kept moving forward** and the drive had to be switched off and reloaded.
- **Drive front panel:** buttons **LOAD**, **FPT** and **3200**. **FPT (File Protect) is lit whenever a tape is loaded, so the loaded reel has no write-enable ring and is write-protected.** 3200 probably selects 3200 bpi density (unlit = 1600 bpi), so the drive likely supports 1600/3200.
- **Re-interpretation:** the loaded tape appears to be **blank** (file mark at BOT, then nothing) **and write-protected**. That alone explains the write failures, the "no blocks" reads, the run-on searches forward, and the Zero Length Record / DMA Overflow errors. **The card, cables and drive may be fine.** Next: retest with a write ring fitted (FPT unlit) or with a tape known to hold data.
- **Controller type confirmed:** setting `TAPE0` to controller type **1** gives `Device not present`, so **type 0 is correct** for this 8-bit card (it's recognised at 0x220 as type 0). Reverted to 0.
- **Drive photo** ([photos/2026-11-29-drive-front.jpg](photos/2026-11-29-drive-front.jpg)): vertical Qualstar, supply reel at the bottom, take-up reel at the top. Front panel: **LOAD** (lit), **FPT** (lit), **3200** (unlit, so presumably 1600 bpi selected). The user has fitted **SwitchBot** button pushers on LOAD and FPT for remote button presses.
- **The test tape:** clear plastic reel, **ORWO** (East German) tape, handwritten "3" and a "1" sticker. Red label: *"ORWO … zu verwenden bis 32 FW/mm, Typ 410"*, i.e. "use up to **32 flux changes per mm**". 32 FW/mm ≈ 813 per inch, so the tape is **only rated for 800 bpi NRZI**, not 1600 PE (3200 fci) or 3200 bpi. If it holds data, it was most likely written at **800 bpi NRZI**. A drive that only does 1600/3200 can't read that and would see it as blank or noise, which matches every read result so far. Still to check: does this Qualstar model support 800 NRZI at all (model plate / manual)?
- **Candidate tape to buy (not owned yet; seen in a listing)** ([photos/2026-11-29-tape-cdc-1600-ebcdic.png](photos/2026-11-29-tape-cdc-1600-ebcdic.png)): **Control Data "Total Service Tape", 6250 Alpha Phi** (certified up to 6250 bpi, so fine at 1600/3200), in a tape-seal belt case. Handwritten label: **"IBM format, EBCDIC, EPD801 + EPD850, 1600 B.P.I"**. A Western, IBM-format tape at **1600 bpi**, the drive's native density with 3200 unlit. Would make an ideal read test. If bought, keep it **without a write ring** (FPT lit) so it can't be overwritten. Read with `TDUMP ... /EBCDIC`.
- **State after the TINSTALL session (back in Ubuntu, 21:06):** `TCONFIG.SYS` differs from the original backup only in byte 4 (`00`→`04`). So `TAPE0` = type 0, **DMA 4 (Pumping)**, IRQ 0, BURST. Saving in TINSTALL with `U` also rewrote `TDS.DEV` (20:52), which is harmless because `CONFIG.SYS` doesn't load it. GRUB is back to booting Ubuntu by default.

### 2026-12-02

- **Card photo** ([photos/2026-12-02-pertec-card.jpg](photos/2026-12-02-pertec-card.jpg)): an 8-bit ISA card (single edge connector, so ATC-8). It's all through-hole TTL, mostly TI `SN74ALS…`, with several `TIBPAL16L8-25CN` PALs and a crystal oscillator near the top right. There's one large chip with a green label **"R8242J"**, probably the firmware/PAL revision. On the bracket edge is a **50-pin Pertec-side connector** (blue, with screw locks) and three red SIP resistor packs (RP1–RP3) for termination. On the **left edge are two jumper header blocks**, which are presumably the I/O base, DMA (DRQ/DACK) and IRQ jumpers. The photo is too far away to read their positions, so a close-up is needed. There's no visible damage, burn marks or lifted chips.
- **Card jumpers** ([photos/2026-12-02-pertec-card-jumpers.jpg](photos/2026-12-02-pertec-card-jumpers.jpg)), read from the photo. The silkscreen labels the blocks ADDRESS (2^5–2^8), INTERRUPT (2–7), DACK (1–3) and DRQ (1–3).
  - **Address:** three jumpers fitted. This is consistent with the factory **0x220**, which the software already detects, since controller type 0 is found and type 1 gives "Device not present". One loose jumper is parked on a separate header above the block.
  - **INTERRUPT = 2**: the only jumper in that block. On an AT, IRQ2 is wired through to IRQ9.
  - **DACK = 1.**
  - **DRQ = probably 1**: the jumper sits at the top of the DRQ block, so it needs confirming.
  - **Implication:** `TAPE0` is set to DMA 4 (Pumping PIO) and IRQ 0 (polled), so the card's DMA and IRQ jumpers aren't used at the moment and can't explain the errors. To try real DMA under real DOS later, set `TAPE0` to DMA **1** and IRQ **2**, and make sure DACK and DRQ are both on 1. Under DOSEMU, real DMA won't work regardless.
- **Interface cable** ([photos/2026-12-02-drive-cable-connector.jpg](photos/2026-12-02-drive-cable-connector.jpg)): there is **one cable** between the card and the drive. One end is a 50-pin **D-sub at the card**. The other is a **high-density 50-pin male (SCSI-2 style, with latch clips)** in a grey moulded shell, marked roughly "…2535-001D" (read upside down from the photo, so not certain). There's no second Pertec cable. That's probably by design: the card has only one connector, and `TPOS` rewinds and positions the tape correctly, so the command/status path works over this cable. Still to check: the drive's rear panel (does it have only this one socket, and is it labelled Pertec or SCSI?) and the model plate.
- **Drive rear** ([photos/2026-12-02-drive-rear.jpg](photos/2026-12-02-drive-rear.jpg), [photos/2026-12-02-drive-rear-connector-label.jpg](photos/2026-12-02-drive-rear-connector-label.jpg)):
  - **Identity.** The drive is a **Qualstar "MiniStreamer" Magnetic Tape Transport**, made in Canoga Park, California. The model, P/N and S/N on the plate are too small to read from the photo, so a close-up is needed. It's ex-**University of Minnesota**, property number 8608457. It has a power switch, a fuse holder, an IEC inlet (the plate gives 120 V or 230 V and 50/60 Hz) and a fan.
  - **Interface connection.** The interface cable is **hard-wired**. It goes through a rubber grommet into a covered compartment held by two screws. A label on the cover shows two internal connectors, **J1 and J2** ("PIN 1 END 2 PLACES"), which are the standard two 50-pin Pertec connectors. So this single cable carries **both** Pertec connectors and splits inside the cover. The plug photographed earlier must be the **card (PC) end**, so it's probably a DD-50 rather than SCSI-style. That corrects the previous entry.
  - **To check:** with the drive powered off, remove the cover and confirm that **both J1 and J2 are plugged in**, fully seated, with pin 1 the right way round. If J2 (data lines) were loose, commands like rewind would still work while data transfers fail. That fits the symptoms just as well as the write-protected tape does.
- **PC mainboard** ([photos/2026-12-02-pc-mainboard.jpg](photos/2026-12-02-pc-mainboard.jpg)): the PC is a **Wincor Nixdorf** (label "Wincor Nixdorf 1750038771"; other module labels 1750041400, 1750034825, 1750038990). It's probably a BEETLE-family point-of-sale PC.
  - It has an ITE Super I/O chip and an ISA/PCI riser cage on the left.
  - The LAN module is labelled **"NETWORK ADDRESS 00 03 56 05 83 5E"** (the onboard NIC's MAC; 00:03:56 is Wincor Nixdorf's prefix). That's useful for a DHCP reservation.
  - A small module at the bottom is wired by ribbon to a serial port.
  - **The CMOS battery isn't visible** in this view (found later: see the CMOS battery entry below). It's probably under the riser cage, under the drive bay, or on the underside of a module. Nixdorf boards sometimes use a soldered or wire-lead lithium cell rather than a CR2032 in a holder.
- **Full mainboard, riser removed** ([photos/2026-12-02-pc-mainboard-full.jpg](photos/2026-12-02-pc-mainboard-full.jpg)):
  - Chips: Intel chipset, ITE IT8888F (PCI-to-ISA bridge, which is what drives the ISA slot) and an ITE IT87xx Super I/O. There's also a Xilinx CPLD and a Samsung SRAM labelled **NV-RAM**, the POS non-volatile RAM, which is normally battery-backed.
  - **No CR2032 holder is visible.** Candidates for the CMOS battery: the small metal cylinder lying beside the riser slot, a twisted two-wire lead running from the board towards the left side of the chassis (it may go to a cell mounted on the chassis), or something under the drive bay or power supply.
- **CMOS battery found** ([photos/2026-12-02-cmos-battery.jpg](photos/2026-12-02-cmos-battery.jpg)): a small **cylindrical lithium cell in a clip-in cradle**, lying horizontally between the riser slot and the Intel **FW82801BA (ICH2)** southbridge. The board's silkscreen marks **"+" at the left end**.
  - From its proportions (about 12 mm diameter × 11 mm long) it is a **CR1/3N (3 V lithium, non-rechargeable)**. This is **confirmed by Wincor Nixdorf BEETLE manuals** ("small battery type CR 1/3N (size: length 10.5mm, diameter 11.5mm)"; manualslib.com BEETLE user manual, "Changing the CPU battery"). The manuals say to replace it every ~5 years, observe polarity, and reset the setup parameters afterwards. A forum report says some new cells arrive weak (~2.4 V), so measure a new cell before fitting it.
  - It's replaceable with no soldering. Fit the new cell with the same polarity (+ to the left).
  - Riser label: Wincor Nixdorf 1750082366.

### 2026-12-03

- **CMOS battery replaced** with a CR1/3N, and the BIOS reconfigured by the user. Checked over SSH from Linux, booted 16:04:
  - `/proc/driver/rtc` reports `batt_status: okay`, which is the CMOS "valid RAM and time" bit.
  - At boot, though, the RTC read **1998-01-01 00:06** (the kernel logged "Persistent clock returned invalid value! Check your CMOS/BIOS settings"). So the date and time **weren't set** in the BIOS. The clock had just been counting from the reset default, which is consistent with a fresh battery plus about 6 minutes in BIOS setup.
  - `systemd-timesyncd` then synced the time over NTP, and the kernel wrote it back to the RTC. The RTC now reads the correct time (UTC; `RTC in local TZ: no`).
  - **To prove the battery holds:** switch off at the mains for a while, boot, and check that `dmesg | grep "RTC time"` shows the real date rather than 1998.
- **Pertec card presence check** (card reinserted, drive cable unplugged). Read ISA I/O ports 0x200–0x25F from Linux via `/dev/port` (reads only):
  ```
  200: FF FF FF FF FF FF FF FF FF FF FF FF FF FF FF FF
  210: FF FF FF FF FF FF FF FF FF FF FF FF FF FF FF FF
  220: FF FF FF 00 FF FF 02 FF 22 F0 FF FF FF FF F0 22
  230: FF FF FF 00 FF FF 02 FF 22 F0 FF FF FF FF F0 22
  240: FF FF FF FF FF FF FF FF FF FF FF FF FF FF FF FF
  ```
  Empty ISA space reads `FF`. The card **answers at 0x220**, and its 16 registers are mirrored at 0x230 because address bit 4 isn't decoded. Nothing else responds nearby. So the card is seated, powered and decoding its jumpered address of 0x220. Nothing in Linux claims these ports (`/proc/ioports` has no entries there).
- **Battery confirmed holding (16:27):** after being shut down, moved and powered back on, the kernel read `RTC time: 16:27:03, date: 12/03/26` at boot. That's the correct time, not the 1998 default, so the new CR1/3N is keeping the clock running while the PC is off.
- **GRUB forced to 1024×768 for a VGA-to-HDMI adapter** (the adapter showed no picture). The onboard graphics is an Intel 82815. GRUB had `GRUB_TERMINAL=console`, which is 720×400 VGA text mode, and many cheap VGA-to-HDMI adapters can't lock onto that. Changes to `/etc/default/grub` (backup at `/etc/default/grub.bak-2026-12-03`), followed by `update-grub`:
  - `GRUB_TERMINAL=console` commented out, so GRUB uses `gfxterm`
  - `GRUB_GFXMODE=1024x768x16,1024x768,auto`
  - `GRUB_GFXPAYLOAD_LINUX=keep`, so the Linux console stays at 1024×768 (VESA framebuffer)
  - This doesn't affect BIOS POST or real DOS, which still use 720×400 text mode, so the adapter may show nothing there.
  - To undo: `sudo cp /etc/default/grub.bak-2026-12-03 /etc/default/grub && sudo update-grub`.
  - **Result after reboot (16:32):** the host booted fine. Linux reports framebuffer `EFI VGA` at **640×480×1** (`efifb: framebuffer at 0xa0000 … mode is 640x480x1`). So GRUB did **not** get 1024×768 from the 82815's VESA BIOS; `auto` fell back to standard VGA mode 0x12 (640×480, 16 colours). That's still a graphics mode rather than 720×400 text, which may be enough for the adapter. Waiting on what the screen shows. If a VESA mode is needed, try `GRUB_GFXMODE=1024x768x8` or `800x600`, or check `videoinfo` at the GRUB command line (press `c`).
  - **Still no picture, so the change was reverted.** No BIOS POST screen, no GRUB menu, and no response to filling `/dev/fb0` with white. The display shows "no signal" and then stays blank, with the VGA-to-HDMI adapter and also with it plugged into the Mixxx touchscreen. Since even POST doesn't show, the GRUB mode isn't the cause. `/etc/default/grub` was restored from `.bak-2026-12-03` and `update-grub` run; the tried version is kept as `/etc/default/grub.1024x768-tried`. Suspects: the adapter (USB power, can't handle 720×400@70 Hz text mode) or the PC's VGA path. On this board the VGA socket hangs off a **ribbon cable from the "VGA/CRT" header** to a small bracket module, which could have been disturbed when the riser was removed. A real DOS console worked on an earlier monitor on 2026-11-29, so the output itself did work then.
  - **Cause identified:** the cable. The BEETLE's VGA output works on a dedicated VGA monitor, and the touchscreen works with the Pi. The Amazon Basics cable has no USB power, so it's very likely a passive **HDMI-source → VGA-display** cable, which can't work the other way round. An analogue VGA signal needs an **active, USB-powered VGA-to-HDMI converter** to drive an HDMI screen. Ideally pick one that handles 720×400@70 Hz so the BIOS and DOS text screens show. Until then, use the VGA monitor.
- **Serial link tested end to end, Linux to Linux (16:42).** The UGREEN PL2303 cable runs from the Pi (`dj-rig`, 192.168.2.232, `ssh chris@`) through the StarTech NM9FF null-modem to the BEETLE's COM1.
  - **On the Pi:** the adapter is `/dev/ttyUSB0`, also `/dev/serial/by-id/usb-Prolific_Technology_Inc._USB-Serial_Controller_CJBGb2A8J14-if00-port0`. `chris` is in `dialout`.
  - **On the BEETLE:** COM1 is `/dev/ttyS0` (0x3F8, IRQ 4, 16550A). Linux also lists ttyS1 at 0x2F8 IRQ 3 and ttyS2 at 0x3E8. No getty runs on ttyS0.
  - **Test:** both ends set with `stty -F <dev> 9600 cs8 -cstopb -parenb raw -echo -crtscts clocal`.
    - Pi → BEETLE: `HELLO FROM PI 16:42:46\r\n` received intact.
    - BEETLE → Pi: `HELLO FROM BEETLE 16:42:57\r\n` received intact.
    - **TX/RX are crossed correctly in both directions.** Mixxx wasn't running during the test.
- **Real DOS driven over COM1 from the Pi, round trip working (16:44–16:47).** Changes on the DOS drive (`/dos`):
  - **`AUTOEXEC.BAT`** (backup `/dos/AUTOEXEC.BAT.bak-2026-12-03`; copy in repo `dos/AUTOEXEC.BAT`): three lines appended. Each is gated on the flag file **`C:\SERIAL.ON`**:
    ```
    IF EXIST C:\SERIAL.ON MODE COM1:9600,N,8,1
    IF EXIST C:\SERIAL.ON ECHO DOS ready on COM1 - type REBOOT to return to Ubuntu >COM1
    IF EXIST C:\SERIAL.ON CTTY COM1
    ```
    To get the local keyboard and screen console back, delete `/dos/SERIAL.ON` from Linux. While `CTTY COM1` is active, the PC's own keyboard doesn't work in DOS, but power-cycling always returns to Ubuntu.
  - **`C:\REBOOT.COM`** (26 bytes, also in repo `dos/REBOOT.COM`): an ICH2 hard reset via port `0xCF9` (value 6). If that fails it falls back to a keyboard-controller reset (`0xFE` → port `0x64`), then a warm-boot jump to `FFFF:0000`. The CF9 reset worked.
  - **Procedure:**
    1. On the Pi, start a logger: `stty -F /dev/ttyUSB0 9600 cs8 -cstopb -parenb raw -echo -crtscts clocal; nohup sh -c "exec cat /dev/ttyUSB0 >> /tmp/dos-serial.log" &`.
    2. On the BEETLE: `sudo grub-reboot 'MS-DOS 5.x/6.x/Win3.1 (on /dev/sda2)' && sudo reboot`.
    3. About 40 s later the banner arrives in the log. Send commands with `printf 'CMD\r' > /dev/ttyUSB0` and read them back from the log.
    4. `REBOOT` resets the PC. GRUB's one-shot entry has been used up, so it boots Ubuntu, with SSH back in about 60 s.
  - **Tested:** `VER` returned `MS-DOS Version 6.22`, and `DIR C:\PERTEC\ATC-16-1 /W` listed 26 files. Then `REBOOT` brought Ubuntu back up (`next_entry` empty, `saved_entry=Ubuntu`). The output is CP850 German, so umlauts arrive as single high bytes.
  - **Limitation:** the Catamount utilities write straight to video memory, so their screen output **won't appear over serial**. Use their output files and errorlevels instead (e.g. `TDUMP ... C:\OUT.TXT`, then `TYPE C:\OUT.TXT`, or `IF ERRORLEVEL`).

### 2026-12-05

- **New VGA-to-HDMI converter fitted.** The BIOS POST screen now shows, but after POST the screen stayed blank, even though Linux booted fine (SSH up). Two causes:
  - GRUB was set to `GRUB_TIMEOUT_STYLE=hidden` (blank 10 s wait).
  - Linux booted with `quiet splash` (Plymouth plus `vt.handoff=1`). No display manager runs: `lightdm` is installed but static and inactive, there's no `display-manager.service`, and the default target is `graphical.target`. So the splash never handed over, and the tty1 text login wasn't visible.
- **Fix:** `/etc/default/grub` (backup `/etc/default/grub.bak-2026-12-05`) changed to `GRUB_TIMEOUT_STYLE=menu`, `GRUB_TIMEOUT=5` and `GRUB_CMDLINE_LINUX_DEFAULT=""`, then `update-grub` run. GRUB stays in text mode (`GRUB_TERMINAL=console`), the same 720×400 mode as POST, which the converter displays.
- **The new converter can't display 720×400 text mode.** That mode (VGA text, 70 Hz) is used by GRUB's console, the Linux text console and DOS.
  - Evidence: after POST the converter kept its signal but showed black. Meanwhile VGA registers were normal (MISC `0x67`, SEQ1 `0x00`, attribute PAS set, CRTC sync on), the palette was normal, and the text was present in `0xB8000`.
  - The BIOS POST screen does show, so it's presumably in a graphics mode.
  - Loading **`vga16fb`** (640×480 at 60 Hz, 16 colours, 80×30 console) made the console appear immediately.
- **Made permanent:**
  - `/etc/modules-load.d/vga16fb.conf` contains `vga16fb`. It isn't blacklisted; `blacklist-framebuffer.conf` doesn't list it.
  - `/etc/default/grub` (backup `/etc/default/grub.bak-2026-12-05b`): `GRUB_TERMINAL=console` commented out (so gfxterm is used), `GRUB_GFXMODE=640x480`, `GRUB_GFXPAYLOAD_LINUX=text`. Then `update-grub`.
  - **Result, confirmed by the user:** BIOS screen, then the GRUB menu (640×480), then about 15–20 s of blank while the kernel is in text mode, then the login prompt once `vga16fb` loads (~19 s).
  - **Limitation:** real DOS uses 720×400 text, so it won't show on this converter. Drive DOS over COM1, or use the VGA monitor for DOS-screen work (e.g. `TINSTALL`).
  - **To undo:** restore `/etc/default/grub.bak-2026-12-05` (menu and no-splash only) or `.bak-2026-12-05b`, run `update-grub`, and delete `/etc/modules-load.d/vga16fb.conf`.
- **Fully automated DOS session, triggered from Linux on the Pi (13:04–13:06).** One command: `ssh chris@192.168.2.232 'dos-session "VER" "DIR C:\PERTEC\ATC-16-1\T*.COM" "MEM"'`. Exit code 0.
  - Timeline: DOS ready **46 s** after the trigger; all three commands returned within a second; `REBOOT` brought Ubuntu back on SSH after **78 s**. Total about 2¼ minutes.
  - **[`tools/dos-session`](../tools/dos-session)** is installed on the Pi at `/usr/local/bin/dos-session`. It's Python 3, standard library only, with raw termios at 9600 8N1 on `/dev/ttyUSB0`. Steps:
    1. Check the BEETLE is up.
    2. Run `boot-dos` over SSH.
    3. Wait for the `DOS ready on COM1` banner and the `C:\>` prompt.
    4. Send each command and wait for the prompt again (`DOS_CMD_TIMEOUT`, default 60 s).
    5. Send `REBOOT` and wait for Ubuntu.
    
    The transcript is printed and also saved to `~/dos-sessions/<timestamp>.log` on the Pi. Output is decoded as CP850.
  - **Restricted key:** the Pi has `~/.ssh/id_ed25519_beetle`, added to the BEETLE's `~chris/.ssh/authorized_keys` (backup `authorized_keys.bak-2026-12-05`) as `restrict,command="/usr/local/bin/dos-cycle-ssh"`. **[`tools/dos-cycle-ssh`](../tools/dos-cycle-ssh)** allows only `ping` and `boot-dos` (`grub-reboot` DOS + reboot, which also checks that `C:\SERIAL.ON` exists). Anything else is refused; verified with `id; ls /`.
  - **On screen during the cycle** (HDMI converter): BIOS, then nothing for DOS (720×400 text, and the console is on COM1 anyway), then BIOS again on the way back. The user didn't see the GRUB menu on the DOS-bound boot. Possibly the converter takes a few seconds to sync after the mode change, which uses up the 5 s menu. Not investigated; it doesn't affect the automation.
  - Mixxx was running on the Pi throughout. The script only uses the serial port and SSH.
- **GRUB menu only flashed for under a second** on the converter. The converter seems to need about 4 s to lock on to each new video mode, which used up most of the 5 s menu. `GRUB_TIMEOUT` raised to **10** (backup `/etc/default/grub.bak-2026-12-05c`) and `update-grub` run. After `vga16fb` loads (~12 s into this boot) the Linux boot messages are visible, in a wide font because the 4:3 640×480 picture is stretched to the 16:9 screen.
- **Why the BIOS shows but GRUB, Linux and DOS didn't: the converter needs 480-line / 60 Hz timing.** Live register tests from Linux, with `fbcon` unbound so the console returns to VGA text:
  - Standard text (720×400 @ 70 Hz, MISC `67`): black.
  - 8-dot text (640×400 @ 70 Hz, MISC `63`): black.
  - Text with a hand-made 480-line timing (MISC `E3`, standard text horizontal timing): black.
  - **Text with exactly `vga16fb`'s 640×480 timing: visible.** MISC `E3`; CRTC 00–07 = `5F 4F 4F 82 52 9E 0B 3E`; 10 = `E9`; 11 = `8B`; 12 = `DF`; 15 = `DF`; 16 = `0B`; 8-dot characters (SEQ1 bit 0); attribute pel panning 0.
  - So the BIOS screen almost certainly uses 640×480 / 60 Hz timing, and everything after it falls back to standard PC text timing, which the converter rejects. **The converter also crops about 16 characters off the left edge** in 640×480 modes; check the TV/converter for auto-adjust or picture position.
- **DOS made visible on the HDMI screen: `C:\VGA480.COM`** ([`dos/VGA480.COM`](../dos/VGA480.COM), 90 bytes) reprograms the current text mode to the timing above: 8-dot characters, 640×480 @ 60 Hz, still 80×25 in use with the bottom 5 rows unused. It's called on line 2 of `AUTOEXEC.BAT` (backup `/dos/AUTOEXEC.BAT.bak-2026-12-05`). Harmless on a real VGA monitor.
  - Confirmed by the user ("Am seeing DOS in all its German"). A `dos-session` run wrote `ECHO …>CON` text to the screen while the console was on COM1, then held DOS for 30 s with `CHOICE /T:J,30` before `REBOOT`. DOS was ready after 53 s and Ubuntu was back after 86 s.
  - Caveat: any program that sets a video mode through the BIOS (INT 10h AH=0) returns to 720×400, and the screen goes black again. Run `VGA480` again afterwards. Under CTTY, `>CON` still writes to the local screen.

### 2026-12-14

- **New 9-track tape loaded by the user; read requested.** Pre-check before any tape command: **the Pertec card no longer answers at 0x220.** Ports 0x220–0x23F all read `FF`. On 2026-12-03 they returned `FF FF FF 00 FF FF 02 FF 22 F0 FF FF FF FF F0 22`, with the drive cable unplugged. A scan of 0x200–0x3FF finds the card's pattern nowhere, so it hasn't just moved address. The other ports respond as normal (COM ports, VGA, etc.).
  - `lspci` doesn't list the ITE IT8888F PCI-to-ISA bridge, but no boot back to 2026-11 logs it (`[1283:8888]`), including 2026-12-03 when the card answered. So its absence from `lspci` tells us nothing.
  - **No tape command was run**, since the card isn't visible. Suspects: card or riser unseated when the PC was moved for the screen work, the drive cable now connected (and the drive powered) affecting the card, or a card fault.
- **Card reseated by the user; it answers again (17:54).** 0x220 reads `FF FF FF 00 FF FF 02 FF 22 80 FF FF FF FF 80 22`, mirrored at 0x230, with the drive switched off. Bytes 9 and 14 read `80` where they were `F0` on 2026-12-03 (drive cable unplugged then), so they're probably drive-status bits. **Cause of the dropout: the card or riser came unseated**, probably when the PC was moved.
- **Drive loading behaviour reported by the user.** With the earlier tapes, a plain **LOAD** made the drive try and then **unload again quickly**. The tape only "loaded" when **FPT was held down, then LOAD pressed, then both released**. FPT is lit permanently, even with no tape mounted (probably normal: no reel, no ring).
  - Interpretation, unconfirmed without the manual: a normal load threads the tape and searches for the **BOT reflective marker**, and unloads if it doesn't find one. Holding FPT may select a special mode, such as load write-protected, load without the BOT check, or a maintenance load.
  - If the earlier tapes only ever loaded in that mode, the drive may **never have found BOT**. That could explain the earlier results: the "file mark at BOT, no blocks" reads, the run-on searches, and the Zero Length Record / DMA Overflow errors.
  - Next: try a **plain LOAD (no FPT)** with the new tape and check that it has a BOT marker (small reflective foil strip near the start of the tape, a few metres in, close to one edge). If even a known-good tape won't load normally, suspect the BOT sensor (dirty or faulty).
- **New tape: a plain LOAD works** (no FPT held), so the drive found the BOT marker and the **BOT sensor works**. **FPT can now be switched off**, which makes the tape write-enabled. This supports the theory that the earlier tapes had no usable BOT marker or write ring and only loaded in the FPT+LOAD mode. The drive's load path and write-enable sensing look healthy.
- **Read test, new tape, real DOS over COM1 (18:43–18:46).** First attempt: the serial cable wasn't connected at boot, so `AUTOEXEC.BAT`'s `ECHO … >COM1` raised a DOS critical error (German "A/W/I/U" = Abort/Retry/Ignore/Fail) **before** `CTTY`, and DOS stopped there. Recovered by power-cycling, which booted Ubuntu as the one-shot DOS entry had been used. `tools/dos-session` gained `DOS_ATTACH=1`, which attaches to a DOS already running on COM1. Second run, with `DOS_CMD_TIMEOUT=90`, exit code 0:
  - `TPOS TAPE0: /BOT` → `Tape Already at BOT - Continuing . . . Normal End of Positioning`, errorlevel 0.
  - `TDUMP TAPE0:/BOT/FILES:1 C:\READ1.TXT` → `End of Dump`, errorlevel 0, within 1 s. `READ1.TXT` is 312 bytes ([copy](tape-reads-2026-12-14-READ1.TXT)): `**** Beginning of Tape ****`, `*** File Mark ***`, `**** End of Dump ****`. **No data blocks; a file mark straight after BOT.**
  - `TPOS TAPE0: /BOT` → `Rewinding . . . Normal End of Positioning` (~7 s), errorlevel 0. No run-on, no errors.
  - **Interpretation:** a clean read with no Interface Errors. The tape is most likely **blank apart from a tape mark** (or freshly initialised). It doesn't show the drive reads data yet. Next: if it's a scratch tape, run the write/read round trip ([`dos/TAPETEST.BAT`](../dos/TAPETEST.BAT) steps 3–6, or `TBACKUP`/`TRESTORE` of `C:\TAPETEST\TEST.BIN`). Otherwise try `TDUMP TAPE0:/BOT/SF:1/FILES:1` to look past the first file mark, watching for run-on.
  - **Correction:** under real DOS with `CTTY COM1`, the **Catamount utilities' messages do come back over serial** (banner, "Rewinding", "End of Dump"). The earlier "they write straight to video memory" conclusion came from DOSEMU output redirection and doesn't apply here.
- **Survey past the first file mark, new tape (19:38).** `TDUMP TAPE0:/BOT/SF:1/FILES:1 C:\READ2.TXT` → `Skipping File(s) Forward . . . End of Dump` in about 1 s, errorlevel 0. `READ2.TXT` ([copy](tape-reads-2026-12-14-READ2.TXT)) contains only `*** File Mark ***`. So the tape starts with **two consecutive file marks right at BOT**, the standard **logical end-of-tape** (double tape mark) convention. The tape is **blank or initialised, with no data**. Data written after a double tape mark is possible in theory but would break the convention every tape system uses. Rewind 7 s, no run-on, no errors. Good candidate for the write/read round trip.
- **Write/read round trip, new tape, FPT off, real DOS over COM1 (19:43–19:44). Failed: same error as before.** `TCONFIG.SYS` `TAPE0` = 0x220, type 0, DMA 4 (Pumping PIO), IRQ 0, high-speed inhibit 00, BURST.
  - `ECHO Y| TBACKUP C:\TAPETEST\TEST.BIN TAPE0:` → `Beginning Tape Test . . .` then, about 53 s later, **`TBACKUP Error 2 - Interface Error - DMA Overflow`**. The user saw the tape go **back and forth several times**.
  - `TDIR TAPE0:` → `Rewinding . . . TDIR Error 39 - Tape Label Record Not Valid`.
  - `ECHO Y| TRESTORE TAPE0: C:\TAPETEST\TEST.BIN` → `Rewinding . . . Block Length Error Detected While Reading Tape - Current File Will Contain Bad or Missing Data!!`, then (after `Y`) `TRESTORE Error 40 - Tape Label Record Not Valid`. Most back-and-forth motion happened here. No file was restored. The final `TPOS /BOT` was fine.
  - **Conclusion:** with a good, write-enabled, properly loading tape, the **data path still fails** while commands, positioning and status work. The tape theory is ruled out. The fault or misconfiguration is in data transfer: card configuration (PIO timing, high-speed streaming), the J1/J2 data lines in the drive, or card hardware. The tape now holds partial junk from TBACKUP's tape test (scratch, so it doesn't matter). The original test file is kept as `C:\TAPETEST\TEST.ORG` (sha256 matches the reference).
- **Same test with High Speed Inhibit on (`TAPE0` byte 5 `00`→`FF`; backup `/dos/PERTEC/TCONFIG.SYS.bak-2026-12-14`), 19:48–19:50. No change:** `TBACKUP` → `Beginning Tape Test . . . Error 2 - Interface Error - DMA Overflow` (44 s). `TDIR` → Error 39. `TRESTORE` → `Block Length Error … Error 40 - Tape Label Record Not Valid`; nothing restored. Rewind fine.
  - The user saw the tape go **back and forth repeatedly, for varying durations**, in both `TBACKUP`'s tape test and `TRESTORE`. That looks like the drive **retrying reads** (backspace and re-read after a read error) rather than streaming repositioning, since slowing the transfer made no difference. Data written and then read back doesn't come back correctly.
  - `TCONFIG.SYS` **reverted** to the pre-test state (`TAPE0`: DMA 4, high-speed inhibit 00).
  - **Remaining suspects, in order:** (1) **dirty or worn read/write head** on an old drive, which causes read errors and retries; clean the head and tape path. (2) **J1/J2 connectors** inside the drive (J2 carries read data and status). (3) Real DMA mode (DMA 1 / IRQ 2 to match the jumpers) instead of PIO. (4) Card fault.
- **Mechanical noise:** during the back-and-forth motion the motor(s) sound **loud and slightly grindy** (user report). Possible causes: tape rubbing a reel flange (reel not fully seated on the hub, or a warped flange), worn reel-motor bearings, a dry or sticky tape guide or roller, or oxide shedding. **Paused tape testing until the tape path has been inspected.** Look for brown oxide dust on the head and guides and for edge damage on the tape, check the reel is fully seated and the hub lock tight, and spin the reels by hand with power off to feel for roughness.
- **Head area photo** ([photos/2026-12-14-head-area.png](photos/2026-12-14-head-area.png)). Both reel hubs turn smoothly by hand, so the reel motors and bearings are less likely to be the noise source. The tape path, top to bottom: a stainless **tape guide post** with flanges, then the **head assembly** under a beige cover (the layered metal block in the window is the head face), then a **black block with a slot**, probably the BOT/EOT reflective-marker sensor or a tape cleaner, then a second **guide post**. The user reports the **metal either side of the head feels rough or "grindy"** to the touch. Most likely **oxide or binder deposits** caked on the head and guide surfaces (old tape shedding). That causes read errors and retries, extra drag and noise. Clean with isopropyl alcohol (90%+) on foam swabs, gently, never with anything abrasive or metal. If the roughness stays after cleaning, the head may be worn or scored. Shedding tapes also need to be kept out of the drive.
- **After moving the setup to its new home (21:21):** BEETLE still at 192.168.2.146. **The card answers at 0x220:** `FF FF FF 00 FF FF 02 FF 22 04 FF FF FF FF 04 22`, mirrored at 0x230. It stayed seated through the move. Status bytes 9 and 14 now read `04`; seen so far are `F0` (cable unplugged), `80` (drive off), `00`/`F0` (drive on and loaded). They track the drive's state.
- **DOS loop with the card read from DOS (21:28–21:30)**, no tape motion: `dos-session` booted DOS (53 s), ran `VER`, then `DEBUG < C:\P.TXT` with `I 220/223/226/228/229` → `FF 00 02 22 00`, the same as Linux read moments earlier. `REBOOT` brought Ubuntu back after 86 s; exit 0. Real DOS sees the card too. Port reads via DEBUG work over CTTY as a no-tape check.

### 2026-12-15

- **Noise source identified by the user: the two black rollers** in the tape path. Plan: find out whether they turn on sealed ball bearings (replace the bearings, as they can't really be regreased) or on plain bushings (a tiny drop of light machine oil on the shaft only). **No grease or oil on any tape-contact surface**, and no WD-40. Clean the roller surfaces with isopropyl alcohol. Photo/close-up of the rollers still needed.
- **Roller photos** ([side](photos/2026-12-15-roller-side.png), [front](photos/2026-12-15-roller-front.png)). The upper roller, near the take-up reel and front panel, is a **dark anodised metal flanged roller with a circumferentially grooved tape surface**, not rubber. The grooves are typical of a guide or tachometer roller; they stop an air film forming under the tape. One of the two rollers is probably the **tachometer roller**, which measures tape speed and position via an encoder. The front face has no visible screw, cap or clip, so it's most likely fixed from **behind the deck plate**. **No radial play** when wiggled (user). **Grey/brown deposits in the grooves**, so clean with isopropyl alcohol. Don't oil. Next checks: does it spin freely and smoothly by hand, and is the noise from its bearing or from the tape? A video with sound would help. Removal means access behind the deck; leave that until the service manual is found, because the tach roller's alignment matters.
- **Roller spin test (user's video, 9 s, drive off).** The upper grooved roller, flicked by hand, **coasts only about 0.5 s**. A spectrogram of the video's audio shows **five distinct noise bursts, one per flick**, each about 0.3–0.5 s long. They have broadband energy around 500 Hz–3 kHz with tonal bands near 0.8, 1.7 and 3.3 kHz: the roller itself makes a **rough, rasping sound when spun freely**, with no tape or motor involved. Together with the short coast, this points to a **dry or worn bearing** in the roller (mounted behind the deck plate). A tach roller can coast less than a plain guide because of encoder drag, so this isn't conclusive. Next: spin-test the second roller for comparison, get the service manual (model plate), and plan bearing replacement or relubrication. Cleaning materials (IPA, foam swabs) still to buy.
- **Second roller spin test:** it behaves **almost exactly the same** as the first (short coast, same sound). Two rollers behaving identically could mean both bearings are equally dry, or that this is normal for these rollers (e.g. encoder or seal drag). It's not conclusive without the manual.
- **Manuals located (not yet checked against the model plate):**
  - Bitsavers has a [Qualstar 1260 Series Technical Service Manual (500244H, 1994)](https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/qualstar/500244H_1260_Technical_Service_Manual_1994.pdf) and a [34XX Technical Service Manual](https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/qualstar/500450_34XX_Technical_Service_Manual_Rev_H.pdf).
  - ManualsLib lists [Qualstar 1052 and 1054 manuals](https://www.manualslib.com/brand/qualstar/storage.html).
  - The drive's exact model is still unconfirmed: "MiniStreamer" is on the plate, but the model number wasn't legible. The front-panel **3200** button suggests a 1600/3200 bpi model, which fits the **1260 series** (or possibly the 1054), rather than the 1600-only 1052.
- **Qualstar 1260 Technical Service Manual obtained** (Bitsavers, 500244H). Key points are in [qualstar-1260-manual-notes.md](qualstar-1260-manual-notes.md):
  - The manual lists **whirring or rough guides as grounds for bearing replacement**.
  - The black rollers are the **tachometer and fixed tape guides**, each with two 0.250" ball bearings; the tach guide needs runout under 0.0005".
  - The cleaning procedure uses 91% IPA only, and the rough area beside the head is the **tape cleaner blade and reference guides**.
  - **Diagnostics are set by DIP switches** (S1–S5 on the Write/Controller PCBA): motor run with no tape, and the drive writing and reading test blocks with no host.
  - Our panel (LOAD/FPT/3200) differs from the 1260's (LOAD/ON LINE/6250/REWIND/FPT), so it's probably an earlier MiniStreamer. Exact model still to be read from the plate.
- **Roller bearing repair plan.** The manual says the guide bearings shouldn't be replaced "in the field" because runout must be under 0.0005". So the plan is to use a local specialist with a dial indicator rather than do it ourselves. Candidate: **Oxton Hi-Fi & Audio Service** (Wirral; vintage tape decks and turntables; [map](https://maps.app.goo.gl/veXQkje9NBoqJ1Kf7)).
  - Questions to ask: have they done reel-to-reel guide or pinch roller bearings; do they have a dial test indicator reading to 0.0001" / 0.002 mm; are they comfortable removing and refitting bearings in an aluminium casting with Loctite 609; will they show the final runout reading.
  - Take them the whole drive, the step-by-step guide ([roller-bearing-replacement.html](roller-bearing-replacement.html)) and manual Chapter 8.

### 2026-12-16

- **Power:** the user replaced the old 4-way extension, which kept cutting out and may explain earlier unexplained drops. Everything now runs from a heavier-duty 4-way block on a **Tapo smart plug** (the user said "T100"; it's probably a P100/P110, since the T100 is a motion sensor). This allows a remote power-cycle of the whole rig (BEETLE + drive).
- **No-tape health check (19:29–19:35), all passed:**
  - **Linux:** booted cleanly with no failed units. The RTC was correct (battery is fine). `/dos` is mounted (2.0 GB, 39 MB used). `TCONFIG.SYS` `TAPE0` = `20 02 00 00 04 00 00 00` (the reverted, expected state). `SERIAL.ON` is present. `C:\TAPETEST\TEST.ORG` sha256 `5fb275bd…07e0` matches the reference. vga16fb is loaded.
  - **Card at 0x220** (and mirror 0x230): `FF FF FF 00 FF FF 02 FF 22 00 FF FF FF FF 00 22`. Status bytes 9/14 = `00` (see the power-toggle test below: these do NOT reflect drive presence live).
  - **Pi:** up 13 days, `/dev/ttyUSB0` present, and the restricted key returns `pong`.
  - **Full DOS loop** via `dos-session "VER" "MEM" "DIR C:\PERTEC\ATC-16-1\T*.COM" "DEBUG < C:\P.TXT"`, exit 0:
    - DOS was ready in **61 s** (slower than the usual 51–53 s; the reboot followed apt-daily, so that's not significant).
    - MS-DOS 6.22, 611K free conventional memory, 64 MB XMS. All 7 Catamount utilities are present.
    - DEBUG reads `I 220/223/226/228/229/22E` → `FF 00 02 22 00 00`, the same as Linux.
    - Ubuntu was back **85 s** after REBOOT, and the card read the same again afterwards.
  - **Gotcha:** `C:\P.TXT` (the DEBUG script from 2026-12-14) had gone missing and was recreated with CRLF line endings. Also, Ubuntu runs `apt-daily`/`unattended-upgrades` about 1 minute after boot, so **wait for `systemctl is-system-running` = `running` before triggering `boot-dos`**, to avoid rebooting mid-upgrade.
- **Drive power-toggle test (correction).** With the user's **drive switched off**, 0x220 still reads `FF FF FF 00 FF FF 02 FF 22 00 FF FF FF FF 00 22`, unchanged over 5 reads at 1 s intervals. So **bytes 9/14 don't follow drive power live.** The earlier reading "80 = drive off" (2026-12-14) came from a single observation and was an inference. These bytes are probably status **latched by the card when it last issued a command**, not a live view of the Pertec status lines. **Passive port reads therefore can't prove the drive is present.** The 12-16 health check's claim that "00 = drive powered and connected" is withdrawn. A real presence test needs the card to send the drive a command and get a response. A safe way: drive on, **no tape loaded**, then a Catamount status or positioning command should report "not ready/offline" from the drive, as opposed to a timeout or "no drive".
- **DOSEMU route is now broken.** `dosrun` boots DOSEMU with the same `AUTOEXEC.BAT`, which now ends with the `SERIAL.ON`-gated `MODE COM1` / `ECHO >COM1` / `CTTY COM1`. Under DOSEMU this gives `Illegal device name - COM1` and then `Session terminated`, so the batch never runs. Use real DOS via `dos-session` instead, or make the serial lines skip themselves under DOSEMU if `dosrun` is needed again. Also, `sudo` drops `DOSRUN_TIMEOUT`, so use `sudo -n env DOSRUN_TIMEOUT=60 dosrun …`; otherwise the 120 s default applies.
- **Drive presence test, step 1: drive OFF, no tape, real DOS (19:42–19:44).** `TPOS TAPE0: /BOT` → **`TPOS Error 3 - Tape Drive Not Ready`**, returned immediately. The card registers **changed after the command**: `I 220/223/226/228/229/22E` → `FF 00 0A 2A 34 34` (before: `FF 00 02 22 00 00`). This confirms the status bytes are latched when a command is issued. Ubuntu was back in 86 s.
- **Step 2: drive ON, no tape (19:46–19:48).** The result was **identical** to drive off: `TPOS Error 3 - Tape Drive Not Ready`, registers `FF 00 0A 2A 34 34`. **Inconclusive.** With no tape loaded, the drive doesn't assert READY (or apparently any other status line the card reports), so "on, no tape" looks the same as "off" from the PC. **Presence can't be proven without a loaded tape.** The cheapest conclusive test: the user loads a tape (the drive threads and finds BOT itself), then `TPOS TAPE0: /BOT` should answer `Tape Already at BOT … Normal End of Positioning` without moving the tape (as on 2026-11-29), with the user standing by. The user notes the drive is **noisy even with no tape loaded** (power on, idle), probably the fan, or the reel motors holding position.
- **Idle noise is the fan** (user, drive on, no tape). The 1260 FRU list has the fan as `604-0010-8 Fan, 21 CFM, DC`. Old DC fans get noisy as their sleeve bearings dry out. It's a cheap standard part: note the size (likely 80 or 92 mm), the voltage and connector from its label, and get a modern quiet equivalent (ball-bearing or fluid-bearing, the same or higher airflow). Worth having the repair shop swap it at the same time as the roller bearings.
- **Model plate read (user photos):** "MINISTREAMER™ Magnetic Tape Transport, **Model 1052**, P/N 900003, S/N 607021, **120 V 50/60 Hz, 1.2 A**, fuse 2 A SB 250 V, Qualstar, Canoga Park, California." The front of the drive has a **Catamount Corporation PCT-9** badge, so it was sold by Catamount as a complete system with the ATC card. Photos: [plate](photos/2026-12-16-drive-model-plate.png), [PCT-9 badge](photos/2026-12-16-drive-front-catamount-pct9-badge.png), [power inlet/fuse/switch](photos/2026-12-16-drive-rear-power-inlet.png), [fan grille](photos/2026-12-16-drive-rear-fan-grille.png), [cable cover](photos/2026-12-16-drive-rear-cable-cover.png).
  - **Rated 120 V.** In the UK it must run from a step-down transformer, or have had its transformer taps changed internally. **Confirmed (user):** it runs from a **step-down transformer** (230 V → 120 V).
  - **The fan is behind the large slotted grille** on the rear panel. The four screws around the grille are probably the fan's mounts, so it may come out from outside without opening the chassis. Measure the screw spacing (centre to centre) to get the fan size: 71.5 mm = 80 mm fan, 82.5 mm = 92 mm, 105 mm = 120 mm.
  - The 1260 manual's diagnostics and part numbers may not match; a **1052-specific manual** is needed (ManualsLib lists one).

### 2026-12-17

- **The head cover identified** in the [head-area photo](photos/2026-12-14-head-area.png). It's the **beige moulded wedge-shaped block** on the right of the tape path, between the two stainless posts, with a cut-out where the head's layered face shows through.
  - By the 1260 manual (§5.2, Fig. 5-1), the head cover is removed by pulling it **straight out from the deck**, towards the viewer. On the 1052 it may need a screw undone first, so don't force it.
  - Per Fig. 5-1, the stainless posts above and below are the **reference guides** (take-up above, supply below). The layered block is the **read/write/erase head**. The **black slotted block** just below the head is most likely the **tape cleaner** (blade).
  - Cleaning: remove the cover, then use IPA (99%) on foam swabs on the head face, the tape cleaner blade and the reference guides, including under the post caps.

### 2026-12-20

- **ATC-8 card self-test found in the original driver, and it already passes.** I disassembled `TBACKUP.COM` and `TPOS.COM` (v3.2f, checksums matching [01-inventory](future/atc-software/01-inventory.md)) with Capstone. Each program contains **two drivers**: an 8-bit **ATC-8** driver (dispatch table at `2548h` in `TBACKUP`) and the 16-bit ATC-16 driver (table at `384Ah`). Driver function **2Fh** is the presence check. In the ATC-8 driver (`TBACKUP` `378Fh`–`3807h`) it works like this:
  1. Setup (`3297h`): mask the card's IRQ and DMA channel, write the config byte to **base+2**, select the drive by writing `(unit<<4)|80` to **base+1**, and write to base+5.
  2. Write a dummy byte to **base+C**, then write to **base+7** (clear buffer).
  3. Write **`55 AA 12 34`** to **base+C** (write data), with port-84h delays.
  4. Write `09 | select` to **base+1**, which sets the gate and check-character bits, with **no go strobe**.
  5. Read **base+9** (read data) five times. The first read is discarded and the next four must be `55 AA 12 34`, otherwise it's **error 16 "Device Not Present"**.
  6. Restore base+1 to the select value.
  - **ATC-8 register layout, partial:** +1 select/control, +2 config, +3 status (bit 10 = ready, bit 04 checked for error 0Fh), +5 strobe/clear, +6 status 2, +7 clear buffer, +8 card status (bits 40/10 polled at setup), +9 read data, +C write data. So bytes 9 and 14 aren't "drive status" as guessed earlier: 9 is the read-data port.
  - **`TPOS` runs function 2Fh on every start** (`TPOS` `0503h`) and exits with that error if it fails (wrapper at `056Eh`). Both `TPOS` runs on 2026-12-16 (drive off, and drive on with no tape) got past it to **`Error 3 - Tape Drive Not Ready`**. So **the card's buffer loopback self-test passed both times.** The card's register decoding and its buffer's write→read path work, at least for 4 bytes.
  - That points the data-transfer fault (DMA Overflow / Block Length Error) away from the card's basic buffer and towards **larger transfers or timing, the cable/J1/J2 data lines, or the drive** (dirty head, worn guides). A possible next step, with the BEETLE on and no tape: an **extended loopback from Linux** via `/dev/port` (fill the buffer with a long pattern, read it back, and count how many bytes it holds), using the same sequence. That needs no tape and sends no go strobe.
- **Driver software stored locally** in [`vendor/catamount-3.2f/`](../vendor/catamount-3.2f/README.md). It's git-ignored because of copyright; the README gives the download sources (Internet Archive `Catamount_ATC-16`, `3.2Manual`, WinWorld).
- **Extended ATC-8 buffer loopback from Linux (07:25–07:35)**, BEETLE on, drive on, no tape. Script: [`tools/atc8-loopback.py`](../tools/atc8-loopback.py), run as `sudo python3 atc8-loopback.py [sizes…]`. It mirrors driver function 2Fh via `/dev/port` and **never writes base+0** (the command/go register).
  - **Driver test `55 AA 12 34` → `55 AA 12 34`: PASS.**
  - Incrementing and random patterns of **16 B up to 64 KB all PASS**, byte for byte.
  - At **65 536 bytes** the card status (+8) changes from `28` to `29`: **bit 01 = buffer full**. At **70 000 bytes** every byte past 65 536 reads `FF` and +8 = `09`: bit 20 clears, which probably means overrun / write lost.
  - So the **card has a 64 KB on-board buffer** (answering an open question in [05-atc16-hardware.md](future/atc-software/05-atc16-hardware.md)) and it **stores and returns data perfectly**. Python port I/O took about 6 minutes for all sizes; speed doesn't matter for this test.
  - Other notes: port +9 holds the last byte read (it showed `77`/`FF` afterwards), which confirms it's the read-data register. After setup, +6 = `0A` and +8 = `2A`/`28`. Ubuntu 18.04 has **Python 3.6** (no `bytes.hex(sep)`).
  - **Conclusion:** the card's ISA interface, register decoding and 64 KB buffer are all healthy. The write/read round-trip failure lies **between the card's buffer and the tape**: the card's Pertec line drivers/receivers, the cable and the drive's internal **J1/J2** connectors, the drive's formatter, or the head and tape path (dirty head, worn roller bearings). Cleaning the head and fixing the rollers stays first in line, and **reseating J1/J2** is the next cheap check.
- **OS upgrade feasibility (the user asked about moving to a newer LTS).** The BEETLE is **32-bit only**: `uname -m` = `i686`, a single-core Intel Celeron at 1.2 GHz (no `lm` flag, so no 64-bit), **234 MB RAM**, and Ubuntu 18.04.6 i386 with about 1 235 packages, including `lightdm` and `dosemu` (from the dosemu2 bionic PPA).
  - **Ubuntu 18.04 is the last Ubuntu release for i386.** 20.04 and later have no 32-bit install or upgrade path, so a newer Ubuntu LTS isn't possible on this hardware. Options:
    1. **Stay on 18.04.** It's a LAN-only appliance, reached via SSH and the Pi. Ubuntu Pro (free for personal use) gives 18.04 security updates via ESM; check i386 coverage before relying on it.
    2. **Debian 12 "bookworm" i386**, the last Debian with full 32-bit PC support, with LTS until about mid-2028. It's a clean reinstall, tight on 234 MB RAM (no desktop), and needs the GRUB/DOS chainload, vga16fb, sudoers and `dos-cycle-ssh` set up again. Note that newer GRUB disables os-prober by default (`GRUB_DISABLE_OS_PROBER=false`), so the DOS menu entry that `grub-reboot` relies on would vanish unless that's set.
    3. Trim 18.04 instead: remove `lightdm` and the desktop to free RAM.
  - Recommendation: don't change the OS while the tape fault is still being chased.
- **Next no-motion drive test (planned after head cleaning).** Port **+3 looks like live drive status**: the driver tests bit `10` there for ready (it's the source of `TPOS` Error 3) and bit `04` for error `0Fh`. It read `50` with a tape loaded on 2026-12-14 and `00` with no tape. Plan: the user loads a tape; read +3 from Linux (expect `50`); toggle **FPT** and watch for a bit (probably `04`) following it; unload and expect `00`. This uses reads only and no commands, and proves the drive's status lines reach the card through the cable. Note that the extended loopback exercised **only the card**; it never commanded the drive and the gate bit isolated the buffer from the drive's data lines.
- **Power automation via the Tapo plug: blocked for now.** The plan is for the Pi to switch the rig's Tapo plug (192.168.2.157, `SMART.TAPOPLUG`) through Home Assistant. Safety rules: a clean BEETLE shutdown first, power cut only once ping fails, never during a tape command. Adding the plug to HA's TP-Link integration fails with `Unsupported device … encrypt_type='TPAP'`.
  - Newer Tapo firmware uses the **TPAP** encryption scheme, which python-kasa (and so HA's TP-Link integration) doesn't support yet. See [python-kasa #1590](https://github.com/python-kasa/python-kasa/issues/1590) and [HA core #157038](https://github.com/home-assistant/core/issues/157038).
  - Options:
    1. In the Tapo app, enable **Third-Party Compatibility** and power-cycle the plug. Reported to fix it for some people ([HA community](https://community.home-assistant.io/t/fix-for-tapo-p115-and-other-tapo-devices-not-working-in-home-assistant-after-firmware-update/977578)).
    2. Wait for TPAP support in python-kasa.
    3. A community workaround (cloud integration, or a TPAP-capable MQTT bridge).
    4. Swap to a plug with a documented local API, e.g. a Shelly UK plug, which takes a plain HTTP call with no cloud.
- **The smart plug is a Tapo P100** (the user says "TP-100"; HA reports `SMART.TAPOPLUG`). TP-Link publishes **no official local API** for it. Every local library (python-kasa, plugp100, PyP100 and others) is reverse-engineered, and the TPAP firmware broke them. The Tapo app's **Third-Party Compatibility** toggle is TP-Link's own switch for letting those local integrations work again. The officially supported local alternatives are a **Matter** variant (e.g. Tapo P100M/P110M, controlled through HA's Matter integration) or a **Shelly** plug (documented local HTTP API).
- **J1/J2 visual inspection (user photos: [cover open](photos/2026-12-20-drive-rear-cover-open.png), [connectors A](photos/2026-12-20-j1-j2-connectors-a.png), [connectors B](photos/2026-12-20-j1-j2-connectors-b.png)).** The cable-entry plate swings open on two screws and shows the edge of the drive's interface board (ICs U50, U55, U60, U65 visible) with **two black 50-way card-edge connectors** pushed onto it, one above the other.
  - **Not ribbon cable:** the round interface cable fans out into **individual coloured wires**, each crimped or pressed into its own contact in the connector housings, and held with cable ties.
  - **Seating:** both housings look **fully on, level and evenly seated**. There's no visible tilt, gap or half-on end, and no obvious bent pins or corrosion. **Orientation** can't be confirmed from the photos (no pin-1 mark or key visible), but a reversed connector would break commands as well as data, and commands work.
  - **Wires present:** the visible row of each connector is mostly populated, with a few empty positions; the other row is hidden. Normal for Pertec, where one row is largely signal grounds and some signals are unused, but **not verified against a pinout**.
  - ~~⚠️ **Loose ground lug:** a **yellow ring terminal** on a heavy black (Raychem-sleeved) wire, probably the cable's **shield/drain or chassis ground**, is **lying loose on the hinge, not screwed to anything**. An unconnected cable ground can cause noise and data errors while commands still work. **To do:** find where it belongs (likely the cover-plate screw or a chassis stud by the entry) and screw it down; check with a meter that it then has continuity to the chassis and to the BEETLE's chassis via the cable.~~ **Not a fault (user):** the lug is normally fixed under one of the cable-entry plate's screws, and was only loose because the plate was open for the photos. The user will reattach it when screwing the plate back.
  - **To do while open:** reseat both connectors (pull straight off, inspect, push firmly home). Check no individual wire's contact has backed out of its housing, i.e. sits higher than its neighbours.
- **J2 flipped by the user, then advised to flip it back.** The user suspected J2 was reversed and turned it over so that the "J2" text on the housing matched the board's component orientation ([photo after flipping](photos/2026-12-20-j2-flipped-by-user.png); originals [A](photos/2026-12-20-j1-j2-connectors-a.png), [B](photos/2026-12-20-j1-j2-connectors-b.png)). **Advice: restore the original orientation before powering the drive.** The reasoning:
  - In the Pertec interface, one connector carries mainly controller→drive signals (GO, REW, REV, write data) and the other mainly drive→controller signals (RDY, ONL, LDP, FPT, FMK, strobes, read data). That's the general standard; the exact 1052 pinout isn't confirmed.
  - **Both kinds of signal were observed working**: rewind, skip and positioning, plus "Already at BOT", "Normal End of Positioning", Not Ready when empty, and tape marks seen by TDIR. A reversed connector would move every signal to the wrong pin, half of them onto grounds, so the original orientation must have been correct.
  - The text printed on a cable housing isn't a reliable pin-1 indicator. Earlier wording in this repo ("J2 carries read data and status") was an unconfirmed simplification.
- **J2 restored by the user** ([photo](photos/2026-12-20-j1-j2-restored.png)). Compared with the original [photo B](photos/2026-12-20-j1-j2-connectors-b.png), it matches:
  - **Same wire-colour order** along the connector (e.g. blue, white, yellow at the left end of the upper connector; pink/blue/brown at the left and orange/yellow at the right of the lower one). Each wire is fixed in its own contact, so the order only reads the same if the housing is the same way round.
  - **Same face showing** the moulded part number (AMP/TE **1-583717-1**, date code 9202).
  - Both connectors have their moulded **pin "25" end at the same side**.
  
  Final confirmation will be functional: after reassembly, commands and status (`TPOS` "Already at BOT", the +3 status test) should behave exactly as before. The connectors are TE 1-583717-1, 50-position (2×25) card-edge.
- **Head-area close-up before cleaning** ([photo](photos/2026-12-20-head-area-closeup-before-cleaning.png)), looking along the tape path at the lower end of the head cover. From left to right:
  1. **Head face**, partly visible at the left edge: layered metal with **brown streaks and deposits**.
  2. **Black block with two Phillips screws** between the head and the slot. Probably the **erase head** or a sensor mount. **Don't loosen its screws**, because they set alignment.
  3. A **slot in the beige cover holding a small bar/blade**. Most likely the **tape cleaner blade** (§5.2). Its edge carries **brown oxide build-up**.
  4. The **lower (supply) reference guide**: a stainless post with a **spring-loaded collar** (pushes the tape edge to the reference flange) and a cap screw.
  - **Surface rust on the screw heads** (black block, guide-post cap) suggests damp storage at some point. It's cosmetic, but rust flakes near the tape path should be wiped away.
  - The brown deposits fit **oxide shed from old tapes**. Clean with 99% IPA per §5.2.
  - Head **wear or scoring can't be judged from this angle**; a face-on close-up of the head with the cover off is still needed.
  - Note: pasting images into Claude Code repeatedly delivered a stale copy of an earlier photo (identical files). Dragging the image in, or saving it to `~/Downloads`, works around it.
- **Head with cover off, before cleaning** ([photo](photos/2026-12-20-head-cover-off-before-cleaning.png)).
  - **Head face:** vertical stripes alternate silver (shields/laminations), copper-orange (track pole pieces) and brown (spacers or deposits). They're crossed by **two horizontal lines**, which are the **write gap and read gap** of a read-after-write head. The tape runs **along the stripes** (vertically in the photo, perpendicular to the gaps), so **wipe in that direction**.
  - **Contour:** looks intact; no obvious chips or deep grooves at this resolution. A small irregular notch at the bottom edge of the face is outside the tape path and probably moulding. The gaps look dark and thick, possibly **oxide packed along them**.
  - **Deposits:** the housing top and sides are coated with **brown grime and oxide dust**. There's speckled brown material on the face and housing, and loose grit on the deck around the head.
  - **Other parts:**
    - A green **head connection PCB** behind the head, marked `C-41`, date code `0586`.
    - Two slotted **banana-style posts** in front: probably the **locating pins the head cover pushes onto**.
    - The stainless **reference guide** with its spring collar (left).
    - The black **erase-head/sensor block** and the **tape cleaner** (right).
  - **Verdict:** heavily dirty but not visibly damaged. Clean per §5.2 with 99% IPA and foam swabs, wiping along the tape direction and paying attention to the gap lines. Re-photograph afterwards with low-angle light to check for wear.
- **Head cleaned by the user** (99% IPA, foam-tipped swabs). [Photo](photos/2026-12-20-final-swab-after-cleaning.png) of the final swab: it shows **no visible residue**, so the last pass came away clean. An after-cleaning photo of the head face (same angle as before, low-angle light) is still to come, to compare with the [before photo](photos/2026-12-20-head-cover-off-before-cleaning.png) and judge wear.
- **Head after the first cleaning pass** ([photo](photos/2026-12-20-head-after-first-pass.png); compare [before](photos/2026-12-20-head-cover-off-before-cleaning.png)). **A big improvement.** The face stripes are now crisp silver, copper and brown, with the speckled grime gone.
  - **Still to do on a second pass:**
    - The **two gap lines** still show as brownish bands; some may be residue at the gap edges.
    - There are some **brown deposits at the lower end of the stripes**.
    - The **tape cleaner blade** (far right, in its slot) still has a **rust-brown edge**.
    - The **erase head**, the black block right of the head with a shiny metal face visible, should be cleaned too.
    - The **guide posts**, including the rusty cap screws and under the spring collar.
  - **Wear:** no obvious grooves or chips. There's a small dark mark on the left-hand silver stripe near the top, probably dirt, so recheck it after the second pass.
  - The housing's brown colour is largely the material itself, so it doesn't need to come up shiny.
- **After the second cleaning pass**, five photos: [head cover inside](photos/2026-12-20-head-cover-inside-cleaned.png), [head area front](photos/2026-12-20-head-area-after-cleaning-front.png), [tape path wide](photos/2026-12-20-tape-path-after-cleaning-wide.png), [head close-up](photos/2026-12-20-head-after-cleaning.png), [roller guide](photos/2026-12-20-roller-after-cleaning.png).
  - **Head:** clean, with no visible wear, chips or grooves. The two horizontal gap bands look the same copper-brown as the pole pieces, so they are most likely **the head's own material, not residue**.
  - **Correction:** the black block between the head and the tape-cleaner slot has a **red translucent window on top** (wide photo). That makes it most likely the **BOT/EOT reflective-marker photosensor**, not an erase head. Clean its window gently with a dry or barely damp swab. The erase element is probably the shiny metal-faced part on the side of the head assembly.
  - **The head cover's inside** (including the grey pad area facing the head) is clean.
  - **Remaining dirt:**
    - dust on the lower side of the black sensor block;
    - a brown line of grime along the deck's front edge, below the head area;
    - rust on the cap screws (cosmetic).
  - **Roller guide (grooved, dark grey):** carries **white flecks or chalky specks** on the grooves and flange. They're possibly dried residue (swab foam, IPA residue or old binder) or old paint/correction-fluid flecks. Wipe them off with a damp IPA swab, without scraping. If they don't shift, note it and leave it for the bearing service. The roller bearings are still rough (see 2026-12-15).
- **No-motion drive-status test after cleaning and J1/J2 reseat: passed.** The head cover and cable plate were refitted, the drive and BEETLE powered on, and the Control Data reel loaded with FPT off ([photo](photos/2026-12-20-tape-loaded-for-retest.png)). Port reads only, from Linux via `/dev/port`; no commands were sent.
  - Tape loaded: `+3=50 +6=02 +8=26`, with `+3` the same as 2026-12-14. (`+8` read `26` rather than the earlier `28`; unexplained, noted.)
  - The user pressed FPT on, then off: **`+3` went `50` → `54` (at 31.4 s) → `50` (at 41.1 s)**. Nothing else changed.
  - **So `+3` bit `04` = file protect (FPT), set when protected.** This matches the driver checking bit 04 for its error 0Fh, presumably "write protected". Bit `10` = ready, and bit `40` is probably online or load point.
  - **Conclusion:** the drive's status lines reach the card live through J1/J2, which have the right orientation after the reseat.
- **Retest after head cleaning, J1/J2 reseat and status test: read OK, write/read still fails, with a new error code (17:08–17:09).** Same Control Data scratch tape, FPT off, real DOS via `DOS_CMD_TIMEOUT=240 dos-session …`. The user was standing by.
  - `TPOS TAPE0: /BOT` → `Tape Already at BOT`.
  - `TDUMP TAPE0:/BOT/FILES:1 C:\READ3.TXT` → `End of Dump` in 1 s: **BOT, then a file mark**, exactly as on 2026-12-14. So despite TBACKUP's attempts on 12-14, the tape still starts with a file mark. Either nothing usable was written, or only file marks were.
  - `COPY /Y TEST.ORG TEST.BIN`, then `ECHO Y| TBACKUP C:\TAPETEST\TEST.BIN TAPE0:` → `Rewinding . . . Beginning Tape Test . . .` then **`TBACKUP Error 46 - File Mark Error on Test`** after about 23 s. Before cleaning it was `Error 2 - Interface Error - DMA Overflow` after about 53 s.
  - The user saw the tape go **back and forth over the BOT marker** during the test.
  - `TDIR TAPE0:` → Error 39, Tape Label Record Not Valid.
  - `DEL TEST.BIN`, then `ECHO Y| TRESTORE TAPE0: C:\TAPETEST\TEST.BIN` → `Block Length Error … Error 40 - Tape Label Record Not Valid`. Nothing restored, so `FC /B` found no file. (Deleting `TEST.BIN` first prevents a false pass; `TEST.ORG` is intact.)
  - `TPOS TAPE0: /BOT` → rewound in about 7 s. REBOOT sent to return to Ubuntu.
  - **Interpretation:**
    - The changed error (DMA Overflow → File Mark Error, sooner) shows **cleaning changed the drive's behaviour**, but the write-then-verify test still fails.
    - TBACKUP's "tape test" writes at BOT and reads back. It now fails at the file-mark stage, so the read-back doesn't match what was written.
    - Reads of an existing file mark work cleanly, but **nothing we write reads back correctly**. Suspects: the drive's write path (write driver/head write current, erase), the rough rollers causing tape speed or skew problems, or the card's write data lines.
  - **Next, the decisive split:** the drive's **built-in diagnostics** (1260 manual Test 4 "Write Blocks" then Test 0/1 "Read", via the S1–S5 DIP switches on the Write/Controller board, J1 unplugged). They write and read back with **no PC, card or cable involved**. If they fail, the fault is in the drive. If they pass, it's on the card or interface side. The 1052's switch settings may differ, so a 1052 manual is needed, or careful inspection of the board's switch labels.
- **J2 flip episode ruled out as a cause:** the user confirms that **everything (drive and BEETLE) was powered off** the whole time the covers were off, including while J2 was briefly flipped. Today's working commands and live status bits also confirm both connectors electrically, so re-checking J2's orientation isn't needed.
- **Card configuration options still untried** (from `TINSTALL`/`TCONFIG.SYS`, see 2026-11-29/12-02). Tried so far: DMA 0 (concurrent PIO, original) and DMA 4 (Pumping PIO, current), each with high-speed inhibit 00 and FF; all with BURST buffering.
  1. **Buffering ASYNCH instead of BURST** (`TCONFIG.SYS` byte 65 `0x89`→`0x81`).
  2. **Real ISA DMA under real DOS:** `TAPE0` DMA 1, IRQ 2 (bytes 3–4 = `02 01`). The card's jumpers are already DACK 1 and IRQ 2. DRQ is "probably 1" from the photo and needs confirming.
  - **Expectation is low:** the shuttling at BOT during `TBACKUP`'s test looks like the driver's write retry (skip back, erase, rewrite, up to 10×) after the **drive** reports an error. In Pumping mode the whole block is in the card's buffer before the go strobe, so a data underrun from the PC is unlikely. That points to the drive's own read-after-write check failing. The drive's built-in self-test remains the decisive test.
- **Config change for a "slowest settings" test (17:3x):** `C:\PERTEC\ATC-16-1\TCONFIG.SYS` backed up to `/dos/PERTEC/TCONFIG.SYS.bak-2026-12-20` (md5 `aa1de65c…`, the reverted 12-14 state). `TAPE0` changed to **high-speed inhibit `FF`** (byte 5, `00`→`FF`: the software never asks for the drive's high speed) and **ASYNCH buffering** (byte 65, `0x89`→`0x81`), keeping DMA 4 (Pumping PIO) and IRQ 0. Density is unchanged: 3200 unlit, presumably 1600 bpi, the drive's lowest. Verified with `xxd`/`cmp`. **Restore with `cp -p /dos/PERTEC/TCONFIG.SYS.bak-2026-12-20 /dos/PERTEC/ATC-16-1/TCONFIG.SYS`** after the test.
- **Slowest-settings write/read test (17:17–17:18): no change, still failing.** Settings: `TAPE0` high-speed inhibit FF, ASYNCH, DMA 4. The status port read `50` beforehand. Same commands as the 17:08 run.
  - `TBACKUP` → `Beginning Tape Test . . .` then **`Error 2 - Interface Error - DMA Overflow`** after about 43 s.
  - `TDIR` → Error 39.
  - `TRESTORE` → `Block Length Error … Error 40`; nothing restored.
  - Rewind fine, in about 7 s.
  - The user counted **about 17 back-and-forths** during the test. **The tape speed looked the same as before**, so high-speed inhibit makes no visible difference on this drive. It may have only one start/stop speed for this kind of operation, or not use the high-speed line at all.
  - **The error code varies run to run:** Error 2 before cleaning, Error 46 at 17:08, Error 2 again now. So the 17:08 change to Error 46 **wasn't a real improvement from cleaning**, just a different way of failing the same write-then-verify test.
  - About 17 reversals fits the driver's write-retry loop (skip back, erase, rewrite) running after the **drive** keeps reporting errors on what it has just written.
  - **Conclusion:** no card setting tried (concurrent or Pumping PIO, high-speed inhibit, BURST or ASYNCH) changes the outcome. The drive can't verify its own writes. The remaining card experiment, real ISA DMA, is very unlikely to help, because it only changes how data reaches the card's buffer, which is already proven good.
  - **Config restored** after the test: `TCONFIG.SYS` copied back from `TCONFIG.SYS.bak-2026-12-20` (md5 `aa1de65c…` matches). `TAPE0` is back to DMA 4, high-speed inhibit 00, BURST.
- **Analysis: ranked suspects after today's tests.**
  - **Key clue:** after five `TBACKUP` attempts over two days, a read at BOT still finds the **same file mark straight after BOT**. If the drive were recording at all, erasing and writing at BOT should have replaced it. So the drive may **not be recording**: write current, erase, or write enable inside the drive.
  - The alternative is that it records, but the read-after-write check fails, from weak or uneven contact or a dead read track. Only a tape mark has ever been read; a **data block has never been read successfully**, so the read path is only partly proven. The interface errors (DMA Overflow, Zero Length Record) also fit a formatter that isn't strobing data across the interface (write/read strobe lines, formatter board).
  - **Ranked suspects:**
    1. the drive's write path (Write/Controller board write drivers, erase, head write windings and the head PCB connector);
    2. read-after-write failing through poor head contact, from the rough rollers or tension;
    3. ageing electronics or a weak supply (boards date-coded 1986; electrolytics; **is the 230→120 V transformer rated well above about 150 VA?** The plate says 1.2 A at 120 V, so sag under motor load could affect write current);
    4. the scratch tape shedding (check the head for fresh brown deposits after these runs);
    5. a single faulty interface line (write strobe, or write-data wire).
  - **Cheap discriminating checks:**
    - the head for fresh deposits;
    - the transformer's VA rating;
    - a different tape;
    - **a known-good recorded tape** (separates read from write);
    - the drive's built-in self-test (separates drive from card and cable);
    - a multimeter on the drive's supply rails.
- **User confirmations:**
  - The **step-down transformer gives the correct voltage** and was bought specifically for this project. Its VA rating hasn't been checked, so sag under motor load isn't formally ruled out, but it's low on the list.
  - **No other tape is available**, so the different-tape check isn't possible for now.
  - **Remaining discriminators:** the head for fresh deposits; the drive's built-in self-test (switch settings needed); buying a known-good recorded tape; the specialist service.
- **Decision (user):** Oxton Hi-Fi is trusted for the **mechanical work only** (roller bearings, runout, fan), not for data or electronics diagnostics. They're a hi-fi firm with reel-to-reel audio experience. The drive self-test, read/write validation and any electronics fault-finding stay in-house. If board-level help is needed, look for a vintage computing contact instead (e.g. VCFed forum, TNMOC or Centre for Computing History volunteers; see the README's "Getting help").
- **Can the self-test be started from the front panel alone? Not on the 1260, and probably not on ours.** 1260 manual §4.1 (p.37):
  - Diagnostic mode is entered **only via DIP switch S1 on the Write/Controller PCBA**. Power off, set S1 ON, power on; the microprocessor reads S1 at power-up. Tests are chosen with S2–S5 (Table 4-1).
  - There's **no front-panel button combination**. In diagnostic mode the front-panel buttons are re-purposed per test.
  - The 1260 procedures use **ONLINE** and **6250**, which our panel (LOAD, FPT, 3200) lacks, so the 1052's mapping must differ.
  - **Don't try power-up button combinations blind.** Unknown modes are possible, and the 1260's Tests 2 and 3 drive the reel motors and **must not be run with a tape mounted** (equipment damage warning).
  - Way forward: open the drive, photograph the Write/Controller board and any DIP switch block with its labels, then work out a sequence. Ideally find a 1052 manual first.
- **Qualstar 1052 manuals found on bitsavers** (forum and web search, 2026-12-20): the **1052 Service Manual 500150B** (diagnostics, J1/J2 pinout, schematics), the user's manual and guide, the product spec and the factory final test procedures. Local copies are in `vendor/qualstar-manuals/` (git-ignored). Notes are in [qualstar-1052-manual-notes.md](qualstar-1052-manual-notes.md). Key points:
  - **3200 bpi = 25 ips, 1600 bpi = 50 ips.**
  - A **flashing 3200 light = Read After Write Fault**: the drive itself couldn't read back what it wrote.
  - **Front-panel tests without opening the drive:**
    - BOT/EOT sensor check in standby;
    - **tape motion exercise**: hold FPT+3200, press LOAD; it shoe-shines BOT↔EOT and reports start-distance faults on LOAD/3200.
  - **DIP-switch tests:**
    - **Test 5** (S1+S2+S4): write file marks to EOT, then read back;
    - **Test 4** (S1+S2): write ~2K records;
    - **Test 6** (S1+S2+S3): write/erase power at W8/W7, no motion.
    - Never change S5–S8.
  - **J2 carries status, read data and the IRSTR/IWSTR strobes; J1 carries commands and write data.** That confirms both connectors are passing signals correctly.
  - **Web search, other hits:**
    - a 2015 cctalk thread where a Qualstar 1260 owner had the same symptom, "read after write failed", refusing to write but loading and rewinding fine; no resolution posted;
    - the VCFed "Pertec ISA interface card" thread mentions a 1052 owner;
    - nothing found on Catamount TBACKUP Error 46.
- **User observations from today's write tests:** the drive is back in its cabinet. During the tests the **LOAD light went on and off as the BOT marker passed back and forth**, which is normal: LOAD is lit whenever the tape is at load point (§2.1.2). **The 3200 light never flashed.**
- **What the missing 3200 flash means (1052 service manual §4.3.5, §3.11):**
  - The drive flashes 3200 ("Read After Write Fault") **only when, after writing, it finds no read envelope and no end-of-record at all**, and so concludes nothing was written.
  - No flash means **the drive does record something and its read-after-write head sees a signal**. So the "not recording at all" theory is **unlikely**.
  - The failures must instead be **data errors reported to the host on IHER/ICER**. Uncorrectable (IHER) causes are:
    - more than one dead track (read envelope below threshold: media flaw, contamination, debris, poor head contact);
    - a parity error;
    - an invalid postamble;
    - a format error such as a bad preamble.
  - The driver then rewrites the block, which is the shuttling at BOT.
- **Interface cable now less likely:** with the default **internal parity generation (jumper W2)**, a faulty write-data line from the card would just record wrong data with matching parity. The drive's read-after-write check would pass, and the error would only show at `TRESTORE`. Since the drive itself is rejecting the writes, the fault is most likely **inside the drive's data path**: head contact or tension (rollers), one or more read or write channels, or **read amplifier gain / tracking oscillator calibration drifted after 35 years**. Test 4 exists to recalibrate this, via the "Read/Formatter FRU Procedure" in §6, which needs a scope. (This assumes W2 is still fitted; to be checked when the drive is opened.)
- **Correction: the write-enable ring is ignored by Qualstar drives** (§2.1.3). The drive **sets file protect automatically on every load**. FPT can be toggled only at load point. Earlier notes tying the FPT light to a missing write ring were wrong. The light was simply the drive's default on load.
- **Drive-side configuration candidates** (the user's hunch: the hardware works and the problem is configuration). Both need the drive opened; record their settings before changing anything.
  1. **Parity jumper W2/W3.** If the drive is set to **external parity (W3)** but the ATC-8 doesn't drive IWP, or drives it wrongly, **every block read back would have parity errors**. That's an uncorrectable IHER error, which makes the driver retry. It fits "drive records, never verifies" with otherwise healthy hardware. Default is W2 (internal). The drive is ex-University of Minnesota, so it may have been jumpered for a different host. Try W2.
  2. **DIP S2, "Read While Write Threshold".** The manual says it has "no effect on current production models" (1990). Our boards are date-coded 1986, so on an early unit it may still set the read-after-write threshold. Note its position, and try the other setting if all else fails.
  - Also noted: S3/S4 (write gap) and W9 (formatter address 0) can't cause this. Commands work, so the address is right. Block length isn't limited by the drive ("one character to the full…"; §4).
- **Drive opened (bottom chassis swung open), first look inside** ([Read/Formatter PCBA](photos/2026-12-20-read-formatter-pcba.png), [Write/Controller PCBA](photos/2026-12-20-write-controller-pcba.png), [DIP switch](photos/2026-12-20-dip-switch-s1-s8.png)). The BEETLE is shut down.
  - **Read/Formatter PCBA:** 9 identical analog read channels across the top (channels labelled 0–7 and P), then the formatter logic. The tachometer encoder is at top left. The edge connector at bottom right is the interface edge. Clean, with no visible burn marks or bulging parts in the photo.
  - **Write/Controller PCBA:**
    - an aluminium shield over the upper half, with a window for the DIP switch;
    - an AMD **P8085A** microprocessor (©1981);
    - firmware EPROM labelled **"1052-1.15(?) A2 ABC2 07-14-86"**, matching the chassis "Configuration history: Level 7, 7-16-86" label;
    - a 74LS-series logic section, with its edge connector on the left;
    - **a jumper header near the bottom centre with two red shunts fitted**: almost certainly **W1–W8**, which includes the **W2/W3 parity** and **W5/W6 status** jumpers. It's partly hidden by the ribbon cable, so a close-up with the silkscreen labels is needed.
  - **DIP switch S1–S8** (red, "ON" arrow pointing up): all eight sliders look **in the same position**. The drive behaves normally rather than entering diagnostic mode, so S1 is off, and therefore **all eight are off**. That means S2 off (read-while-write threshold) and S3/S4 off (default 0.6" write gap). To be confirmed by eye: OFF = slider down, towards the side away from the "ON" arrow.
  - **DIP switch confirmed** ([close-up](photos/2026-12-20-dip-switch-s1-s8-closeup.png)): **all eight sliders are down**, away from the "ON" arrow, so **S1–S8 are all OFF**. That's normal mode, S2 off, S3/S4 0.6" gap. S5–S8 (motor settings) are also off as found; leave them. The DIP switches are ruled out as the configuration fault. The W1–W8 jumper header close-up is still needed.
- **Jumpers W1–W8 read** ([photo](photos/2026-12-20-jumpers-w1-w8.png)): the header is below U31, near the bottom of the Write/Controller PCBA. Shunts are fitted on **W2** and **W5**.
  - **W2 = internal parity generation, the factory default.** **The parity configuration theory is ruled out.**
  - **W5 (instead of the default W6):** the IRWD, IFPT and IONL status lines are shown whenever the drive is selected, even when unloaded or rewinding. That's a non-default setting, probably from the original installation, and harmless for writing. It doesn't affect data.
  - **All drive-side configuration (DIP S1–S8 and jumpers W1–W8) now checked: nothing that would stop writing.** W9–W16 (formatter address) weren't seen, but commands work, so the address is right.
  - **Also visible: the drive's internal mains transformer** (below the board) has its **outer insulating wrap torn and frayed along the top edge**, with the layers underneath exposed. No sign of burning in the photo. Probably age or handling damage to the outer wrap. Keep fingers away while powered, and point it out to whoever services the drive.
- **Decision (user):** the DIP-switch diagnostics (Test 5 etc.) are **deferred**, and the switches are left as found (all off). Next checks need no switches: the front-panel BOT/EOT sensor check, the front-panel tape motion exercise (FPT+3200+LOAD), and a write test at 3200 bpi (25 ips) from the BEETLE.
- **3200 bpi write test after closing the drive (18:21–18:32): `TPOS` hung.**
  - Before the run: `+3=74` with FPT and 3200 on. So **`+3` bit `20` = 3200 selected (IHIDEN)**. With FPT off it read `70`.
  - DOS booted in 51 s, but `TPOS TAPE0: /BOT` (normally an instant "Already at BOT") **produced no output for 300 s**. `dos-session` timed out and sent `REBOOT`, which DOS couldn't act on while `TPOS` was stuck. Ubuntu didn't return within 240 s, so the BEETLE needs a power cycle. No tape motion; the user saw nothing happen.
  - **Suspect: J1**, which was unplugged and replugged to open the chassis. Status (J2) was demonstrably live just before the run. J1 carries the commands and **IFBY (formatter busy)**. A reversed, offset or half-seated J1 would leave status working while commands go nowhere, or IFBY looks stuck. That would make the driver wait forever.
  - Check against the reference photo [j1-j2-restored](photos/2026-12-20-j1-j2-restored.png): numbering ("25 24 23…") at the left end facing out; lower connector shows "1-583717-1". Manual: J1 to the Write PCBA, J2 to the Read PCBA, pin 1 towards the bottom of the drive.
- **J1/J2 after reassembly** ([photo](photos/2026-12-20-j1-j2-after-reassembly.png), compared with the [reference](photos/2026-12-20-j1-j2-restored.png)). The user confirms both are firmly pressed home.
  - The **lower connector** matches the reference: part-number face ("9202", "1-583717-1") outward in the same orientation, and the same wire colour sequence from the left end.
  - The **upper connector** shows its part-number face outward the same way as the lower one, and sits evenly.
  - Nothing visibly wrong. Status (J2) also read correctly after reassembly (`+3` = 74/70, with FPT and 3200 bits following the buttons). **No clear evidence J1 is wrong.**
  - Next discriminator: rerun just `TPOS TAPE0: /BOT` (at BOT, no motion expected) with **3200 off**. If it answers instantly, J1 is fine and the hang was tied to the 3200 setting. If it hangs again, J1 or the drive's command side is suspect.
- **`TPOS` alone, 3200 off (18:41): hung again.**
  - Beforehand `+3=54`: ready, FPT on, 3200 off.
  - `TPOS TAPE0: /BOT` gave no output in 90 s. `REBOOT` was not processed, and the BEETLE stayed in DOS even after the user switched the drive off, so it needs a power cycle.
  - **The 3200 setting is ruled out as the cause.** `TPOS` has hung on every run since the drive was opened; at 17:17 it was instant.
  - **What changed in between:** J1/J2 unplugged and replugged, and **the large grey inter-board ribbon cable moved aside** to photograph the W1–W8 jumpers.
  - **Next:** after the power cycle, rerun the card-only loopback (`tools/atc8-loopback.py`) to confirm the card is healthy. If it passes, reopen the drive and check:
    - both ends of the Read/Formatter ↔ Write/Controller ribbon are fully seated, and it isn't trapped in the hinge;
    - nearby plugs;
    - J1, reseated firmly.
- **Drive reopened to look for a disturbed cable** ([Write/Controller](photos/2026-12-20-write-controller-pcba-reopened.png), [Read/Formatter](photos/2026-12-20-read-formatter-pcba-reopened.png); compare the first-opening photos). Every connector visible in the first photos is still plugged in, in the same places:
  - **the large grey inter-board ribbon**, at the bottom-right header of the Write/Controller and the lower-middle header of the Read/Formatter;
  - the two ribbons at the top left of the Write/Controller;
  - the head ribbon at the top of the Read/Formatter;
  - the white wired connector on the Read/Formatter's right edge.
  - A small plug hanging on wires at the Read/Formatter's left edge looks the same as in the first photo, so it's probably as found.
  - Nothing obviously unseated from the photos alone. The BEETLE was still stuck in DOS or off, so the card loopback check hadn't been run yet.
- **Card loopback after the reopen (19:2x): PASS.** The driver test `55 AA 12 34` and incrementing/random patterns from 16 to 8192 bytes all pass. `+3=54` with the drive on and tape loaded. The card is healthy.
- **Likely real cause of the `TPOS` "hangs": a loose serial cable at the BEETLE's COM1.**
  - The next `dos-session` (19:24) stopped at boot with the German **"A/W/I/U"** (Abort/Retry/Ignore/Fail) critical-error prompt on the BEETLE's screen, the same symptom as 2026-12-14 when the serial cable wasn't connected.
  - The user found **the serial cable loose at the back of the BEETLE** and re-secured it. It was probably disturbed while handling the drive in the cabinet.
  - **Mechanism:** with `CTTY COM1`, every character a program prints goes out through COM1. If the cable is loose (no DSR/CTS), output blocks, and DOS raises a critical-error prompt **on COM1 itself**, where nobody sees it.
  - So `TPOS` looked hung, `REBOOT` was never read, and switching the drive off changed nothing. That matches all three hangs (18:22, 18:41) exactly. The serial link must have been intermittent: the boot banner and first prompt still got through.
  - **So the J1, ribbon and 3200 suspicions were probably red herrings.** To be confirmed with a `TPOS`-only rerun.
- **Confirmed (19:26):** after the COM1 cable was re-secured and the user pressed Retry at the A/W/I/U prompt, the same `dos-session` carried on. `TPOS TAPE0: /BOT` answered instantly with **"Tape Already at BOT - Continuing . . . Normal End of Positioning"**, and Ubuntu was back after 85 s.
  - **The earlier `TPOS` hangs were the loose serial cable, not the drive.** J1/J2, the inter-board ribbon and the 3200 setting are all cleared. The drive's command path works.
  - **Lesson:** if a `dos-session` command produces no output at all (not even the program banner), suspect the COM1 serial link first. Check the cable at the BEETLE before touching the drive.
- **Serial link check, Pi ↔ BEETLE, both in Linux (19:3x): good.** New [`tools/serial-link-test.py`](../tools/serial-link-test.py), run on both ends at once (BEETLE `/dev/ttyS0`, Pi `/dev/ttyUSB0`, 9600 8N1).
  - Each end received the other's `PING` lines cleanly.
  - The BEETLE sees **CTS and DSR** asserted from the Pi side, which DOS needs for output over `CTTY COM1`. The Pi sees CTS and DSR once the BEETLE raises DTR/RTS.
  - The re-secured cable is working.
- **Regular 1600 bpi write/read test with a confirmed-good serial link (20:50–20:52): still failing, new error code.** Serial check passed beforehand. `+3=50`: ready, FPT off, 3200 off. The user stood by.
  - `TBACKUP` → `Beginning Tape Test . . .` then **`Error 45 - Length Error in Test Record`** after about 12 s.
  - The user saw **about 12 back-and-forths** with the LOAD light alternating (tape crossing BOT).
  - `TDIR` → Error 39. `TRESTORE` → `Block Length Error … Error 40`; nothing restored. Rewind fine; Ubuntu back after 85 s.
  - **Error codes so far, for the same test:**
    - Error 2, DMA Overflow: the card received **more** bytes than expected;
    - Error 46, File Mark Error on Test;
    - Error 45, Length Error in Test Record: the read-back record had the **wrong length**;
    - `TRESTORE` always gives Block Length Error;
    - `TINSTALL`'s test once gave Zero Length Record: **no** bytes.
  - **Pattern:** what comes back varies between too long, too short and nothing, and the length of read-back blocks is never right. That points at **the read data path delivering the wrong number of characters**. Candidates:
    - the drive's formatter dropping or adding characters because the read signal is poor (several weak tracks; head contact or tension; read amplifier calibration);
    - the **read strobe (IRSTR, on J2)** being unreliable between drive and card (cable, line receiver on the card, or driver on the drive).
  - Only a tape mark has ever been read successfully; tape marks don't depend on character counts.
  - **Next idea (read only):** `TDUMP` the first block at BOT to see what length and content actually come back from the test record.
- **Read-only `TDUMP` of the first file after the failed write (20:55):** `TDUMP TAPE0:/BOT/FILES:1 C:\READ4.TXT` → `End of Dump` in about 2 s. Contents: **BOT, then a file mark, nothing else**, the same as every dump since 12-14. The user saw **about 3 back-and-forths**. Rewind fine; Ubuntu back after 85 s.
  - **`TBACKUP`'s test record is not readable at BOT.** Either `TBACKUP` overwrites the test area with a file mark after a failed test, or the drive only manages to record file marks (a fixed pattern that's easy to detect) and never a readable data block.
  - **Either way: no data block has ever been read from this tape. File marks write and read fine.** Inconclusive about where in the read chain characters are lost, but it keeps the fault inside the drive's data channel (or the IRSTR/read-data lines).
- **3200 bpi write test (20:58–):** `+3=70` beforehand. During `TBACKUP`'s tape test, the **3200 light started flashing: the drive's own Read After Write Fault** (§7.5.3). After writing, the formatter found **no read envelope and no end-of-record at all**. That's the first time the drive itself has reported this; at 1600 it never has. The user was told to press 3200 once (briefly) to acknowledge, per the manual.
  - **Meaning:** at 3200 bpi (25 ips) the read-after-write head sees **no signal at all** from what was just written. At 1600 (50 ips) it sees *some* signal, but the data is wrong. A weaker signal at half tape speed (head output scales with tape speed) fits a **weak read channel or poor head-to-tape contact**, or **weak write current**, rather than a digital or interface fault.
  - **Rest of the 3200 run:** `TBACKUP` → **Error 45 - Length Error in Test Record** after the user pressed 3200 to acknowledge the fault. The user saw **slower motion, about 2 back-and-forths** before the fault light.
  - **Then the drive ran away during `TDIR`**: `Rewinding . . .` then **`TDIR Error 11 - Interface Error - Lost Command`** about 17 s later. The user had to switch the drive off.
  - The remaining commands (`TRESTORE`, `TDUMP`, `TPOS`) gave Error 3 - Tape Drive Not Ready, as expected with the drive off. REBOOT was sent at 21:00:32. DOS was responsive, so the serial link was fine.
  - **The first runaway since 2026-11-29 (TINSTALL test).** It came straight after a Read After Write Fault at 3200, during a rewind. **Don't repeat 3200 tests.** Check the tape for damage (stretching, creasing, tape spilled off the reel) before reusing it.
  - **Runaway details from the user:** the tape **ran completely off**, and the reel kept spinning with no tape threaded until the drive was switched off. It happened during `TDIR`'s rewind, so the tape most likely wound fully onto the **supply reel** with the free end loose. The drive didn't stop at BOT, consistent with "Lost Command" (the formatter or controller lost control). Inspect the leader (first few metres, including the BOT marker) for creasing or damage before rethreading.
- **Web search for a fix (2026-12-20, late):**
  - **Best lead: Josh Dersch's Qualstar 1052** ([rottedbits blog, "At Home With Josh Part 5", June 2020](https://rottedbits.blogspot.com/2020/06/at-home-with-josh-part-5-tape-drives.html)).
    - Symptoms: shoeshining and data parity errors on reads over the Pertec cabling ("data … isn't making it from the drive to the [controller] intact").
    - Cause: **greenish-white corrosion on the gold contacts inside the Pertec edge connectors**.
    - Fix: spray contact cleaner into the connectors, then **wipe a thin piece of card soaked in isopropyl alcohol in and out of each slot** to scrub the contacts. Afterwards the drive read fine.
    - Our drive shows rust on screws (damp storage). Its J1/J2 are the same kind of card-edge connectors, and our symptom is data wrong but commands and status OK. **That makes corroded contacts a strong, cheap candidate**, on J1/J2 and possibly the internal ribbon and head connectors.
  - [cctalk 2015](https://classiccmp.org/pipermail/cctalk/2015-April/006336.html): a 1260 with "read after write failed", and a 1052 with a motion fault that "throws tape all over the room". No fixes posted.
  - [HP 7980S restoration (ACMS forum)](https://forum.acms.org.au/t/hp-7980s-9-track-tape-drive-restoration/669): faults on old 9-track drives were "mostly bad capacitors", plus cleaning.
  - [TamayaTech](https://www.tamayatech.com/partsindex/qualstar.htm) lists a **refurbished Qualstar 1052, P/N 900003**, the same part number as ours: a fallback (whole replacement drive) or a parts source.
  - Nothing specific found on Catamount error codes or Qualstar runaway fixes.
- **Checks after the drive was put back (no tape loaded, Linux only, no DOS):**
  - **Serial link Pi ↔ BEETLE: good** both ways, with CTS/DSR present. Note: **`/tmp` on the BEETLE is cleared on reboot**, so the tools now live in `~chris/` (`serial-link-test.py`, `atc8-loopback.py`).
  - **Card ports** `0x220–0x22F`: `FF FF FF 00 FF FF 0A FF 2A 34 FF FF FF FF 34 2A`, so the card answers. `+3=00` with no tape, as expected.
  - **Card loopback: 17/17 PASS**, 0 FAIL: the driver test plus 16–8192-byte patterns.
  - **`+8` card status:** `28` during fill with **no tape**, versus `2C` with a tape loaded (19:2x). So **`+8` bit `04` follows the drive (loaded/ready)**, and is another drive-presence indicator.
  - **The drive itself can't be proven present without a tape:** `+3` reads `00` both unloaded and powered off. Loading a tape should make `+3` read `50`/`54` and `+8` gain bit `04`.
