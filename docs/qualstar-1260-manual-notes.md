# Qualstar 1260 Technical Service Manual: notes

Source: *Qualstar 1260 Series Magnetic Tape Transport Technical Service Manual*, 500244H, 1994, 118 pages. It's on Bitsavers ([mirror](https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/qualstar/500244H_1260_Technical_Service_Manual_1994.pdf)) and saved locally as `~/Downloads/500244H_1260_Technical_Service_Manual_1994.pdf`. Page numbers below are PDF pages.

> ⚠️ **It may not be our exact model.** The 1260 does 1600 PE and 6250 GCR, with 3200 DPE on the 1260T only. Its front panel has **LOAD, ON LINE, DENSITY/6250, REWIND, FPT**. Our MiniStreamer's panel shows only **LOAD, FPT, 3200**, so it's probably an earlier MiniStreamer (e.g. 1052/1054). The mechanics look very similar: reel motors, two black roller guides at the corners, a head with a tape cleaner, and reference guides. But the switch and diagnostic details may differ. Confirm the model from the rear plate.

## Tape path cleaning (§5.2, p.44–45)
- Use **only 91% isopropyl alcohol** with non-abrasive applicators (Texwipe TexPads or similar). No abrasives, detergents or general cleaners: they damage the head and the roller bearings.
- Steps:
  1. Pull the **head cover** straight off.
  2. Clean the whole head face, **including the erase head**. Rub firmly until all deposits are gone. Deposits look like dark brown or black smudges.
  3. Clean the **tape cleaner blade** and the area behind it.
  4. Clean the **reference guides**, including **under their caps**.
  5. Clean the **two black roller guides near the corners**, including between the roller surface and its flanges. **Don't let alcohol seep into their bearings**; it degrades the lubricant.
- The rough area either side of the head that the user felt is the **tape cleaner blade and reference guides** (Figure 5-1: take-up reference guide, read/write/erase heads, tape cleaner, supply reference guide).

## Built-in diagnostics (Chapter 4, p.37–41)
- To enter: power off, set **S1 ON** on the **Write/Controller PCBA** (inside the chassis, right-hand side), choose the test with S2–S5, then power on. To exit: stop the tape, set S1 off.
- Tests (S2–S5 per Table 4-1):
  - **0/1 Read:** moves tape. Reads forward and reverse with no host connected.
  - **2 Motor Calibration: no tape mounted.** S1+S3 ON, then press LOAD. ON LINE spins the take-up motor, 6250 spins the supply motor (1 A each), FPT stops both. **This answers "can the motors be run without a tape".**
  - **3 Motor amplifier linearity ramp:** no tape.
  - **4 Write Blocks / 5 Write Filemarks:** the drive writes test blocks itself (2000 bytes at 1600 cpi). **This tests the drive's write/read path with no PC or Pertec card involved.** Unplug interface connector J1 first. Press 6250 while stopped to read back in reverse.
  - **6/7 Write/Erase switching:** no tape motion.
  - **8 Shoe-shine.**
- Our panel lacks ON LINE and 6250 buttons, so the procedure on our model will differ. Needs our own manual.

## Bearings (Chapter 8, p.89–97)
- **Replace bearings when** (§8.1):
  - the motor or tape guide **feels rough when turned by hand**;
  - there are **clicking or whirring noises during tape motion**, most obvious during rewind;
  - the tape loops or leaves the guide when direction reverses.
  
  The roller spin test (short coast, rasping noise; see the findings log, 2026-12-15) fits the first two.
- The two black roller guides are the **tachometer tape guide** (§8.5) and the **fixed tape guide** (§8.6). Each is a one-piece guide and shaft running in **two ball bearings (0.250" bore)** in the base casting. Spacers and a spring set the **preload**, and the bearings are held with **Loctite 609**.
- **The tach guide is a precision job:** it's centred for **runout under 0.0005"**, and the locking screw on the back must not be loosened without Qualstar's runout kit (P/N 600138-01-0). Disassembly is from the rear: remove the Read/Formatter PCBA and shield, then the Allen screw (3/32") on the back of the shaft.
- Qualstar's rules: use new bearings only, **always replace both in an assembly**, never reuse one, and don't let them cock in the bore when tapping them out.
- Parts (Figures 8-2 and 8-3):
  - Bearing 0.250 ID (PN appears as 716-2501-6)
  - Spring 715-1001-0
  - Tach spacer 500017-01-1
  - Bearing spacer 500017-03-3
  - Spring spacers 500097-01-9 / -02-7
  - Allen screw 4-40 × 5/16" (704-0405-8)
  - Flat washer 711-0404-6

## Practical next steps
1. Buy 91% IPA and lint-free pads or foam swabs. Clean per §5.2, keeping alcohol out of the roller bearings.
2. Read the model plate and find the matching MiniStreamer manual for the exact diagnostics switch positions.
3. Use **diagnostic Test 4 then Test 0** (or our model's equivalent) to check whether the **drive alone** can write and read back. That splits "drive fault" from "PC/card/cable fault".
4. Roller bearings: the fixed guide is the easier job. The tach guide needs runout measurement, so it's a specialist job or needs care and a dial indicator.

## Part numbers (Appendix B, FRU list, p.117)
| Qualstar P/N | Part | Qty |
|---|---|---|
| **500015-01-1** | **Tape Guide** (the black roller guide) | 2 |
| **716-2501-6** | **Bearing, .250 ID** | 4 |
| 500002-01-9 | Tach Disk | |
| 500039-01-1 | EOT/BOT Sensor Assembly | |
| 500316-02-1 | Tape Cleaner | |
| 645-0001-0 | Head, nine-track | |
| 600-0022-1 | Motor | 2 |
| 613-0001-8 / -0002-6 | Switch, LOAD / FPT | |
| 604-0010-8 | Fan, 21 CFM, DC (noisy on our drive, 2026-12-16) | 1 |

- These are 1260 numbers; the MiniStreamer may share them. Qualstar parts turn up rarely, if at all. eBay searches worth trying: `Qualstar 500015-01-1`, `Qualstar 716-2501-6`, `Qualstar tape guide`, `Qualstar 1260 parts`, `Qualstar 1052`/`1054`, and whole "for parts" Qualstar drives.
- **The bearing is the wear part, not the roller.** 716-2501-6 is a 1/4" (0.250") bore miniature ball bearing, a standard inch size. Likely candidates are the R-series: R188 (1/4 × 1/2 × 3/16"), R4 (1/4 × 5/8 × 0.196"), R168 (1/4 × 3/8 × 1/8"). Confirm the **outer diameter and width** by measuring a removed bearing or the bore before buying. Precision (ABEC-5 or better), shielded, low-noise grade.

## Step-by-step guide
A printable checklist for replacing the roller guide bearings: [roller-bearing-replacement.html](roller-bearing-replacement.html).
