> **Status: deferred.** These notes come from an earlier, separate investigation into reverse-engineering the Catamount/IDB DOS tape software, with a view to replacing it with modern Python and a small C library. **They're parked until the drive reliably writes and reads a tape using the existing DOS utilities** (see the main [README](../../../README.md), Phase 2).
>
> How they relate to this project:
> - **Where the originals are.** The docs refer to `Atc-16-1/` and `Atc-16-2/`. Those folders hold Catamount's copyrighted programs and source, and are **deliberately not in this public repo** (see [08-plan.md](08-plan.md#licensing)). Put a local copy in [`vendor/catamount-3.2f/`](../../../vendor/catamount-3.2f/README.md), which is git-ignored and whose README gives the download links (Internet Archive, WinWorld). Copies are also on the BEETLE at `C:\PERTEC\ATC-16-1` and `ATC-16-2` (`/dos/PERTEC/…` from Linux).
> - **Most of the open questions in [08-plan.md](08-plan.md) are now answered:**
>   - **Card:** a Catamount/IDB **ATC-8**, the 8-bit version, at 0x220. The jumpers are IRQ 2, DACK 1, DRQ 1, and `TCONFIG.SYS` byte 4 = `04` means ATC-8 with "pumping" programmed I/O. Much of [05-atc16-hardware.md](05-atc16-hardware.md) describes the **ATC-16**, so check what applies to the ATC-8.
>   - **Drive:** a **Qualstar MiniStreamer 1052**, sold by Catamount as the "PCT-9", with a Pertec interface.
>   - **Host:** a Wincor Nixdorf BEETLE with a real ISA slot.
> - **Possibly useful sooner:** the driver's tape-free **card loopback self-test** ([05-atc16-hardware.md](05-atc16-hardware.md#card-self-test-without-a-tape-code)) could help diagnose the current "DMA Overflow" / bad read-back fault without moving tape. It's described for the ATC-16 and hasn't been tested on the ATC-8.
>
> Copied in on 2026-12-20, unchanged apart from this note.

# DataTrac / ATC-16 tape software: findings and plan

Working notes on the DOS software in `Atc-16-1/` and `Atc-16-2/`: what it does, how it works, the tape format it
writes, the card it drives, and how it could be replaced with maintainable code.

Written 2026-12-20. The original files have not been modified.

## Summary

- The directories hold version 3.2 of the software for the **Catamount / I.D.B. Corporation DataTrac ATC-8 and ATC-16**,
  ISA cards that connect a PC to ½-inch open-reel (9-track) tape drives. Files date from 1986 to 1990.
- The **`TBACKUP` tape format is fully recovered** for this version, and confirmed by running the original programs in an emulator.
- **The ATC-16 card is well documented** by assembly source included in `Atc-16-2/`: every register, status bit and
  basic operation. The shipped driver adds a tape-free card self-test and a non-DMA mode that works while the tape moves.
- A replacement in **Python with a small C library** is realistic. The main risk is the hardware, not the software.
- **Nothing has been tested on a real card, drive or tape.**

## Documents

| File | Contents |
|---|---|
| [01-inventory.md](01-inventory.md) | Every file: purpose, size, date, checksum |
| [02-programs.md](02-programs.md) | What each program does, and all its options |
| [03-configuration.md](03-configuration.md) | `TCONFIG.SYS` layout, decoded values, jumpers |
| [04-tbackup-format.md](04-tbackup-format.md) | Specification of the backup tape format |
| [05-atc16-hardware.md](05-atc16-hardware.md) | Card registers, commands and operating sequences |
| [06-software-interfaces.md](06-software-interfaces.md) | Internal driver, TDS, BPS, GPTR, text conversion, error codes |
| [07-verification.md](07-verification.md) | How the findings were tested, with a script to repeat it |
| [08-plan.md](08-plan.md) | Way forward, risks, and decisions needed |

## How sure is each finding?

The documents use these labels:

- **Tested**: confirmed by running the original programs in the emulator.
- **Source**: stated in the supplied documentation, help text or source code.
- **Code**: read from disassembled program code, but not run.
- **Inferred**: a reasonable conclusion that nothing directly confirms.

## Glossary

| Term | Meaning |
|---|---|
| Block | One physical record on tape. Blocks can vary in length |
| File mark (tape mark) | A special marker on tape separating files. Two in a row normally mean the end of the data |
| BOT / load point | Beginning of tape |
| EOT | End of tape: the physical marker near the end of the reel |
| Write ring | A plastic ring on the reel that allows writing. Remove it and the tape is read-only |
| EBCDIC | The character encoding used by IBM mainframes |
| DMA | The card copying data to memory without the processor |
| Programmed I/O | The processor copying the data itself, with no DMA |
| FIFO | The card's own small data buffer |
| PE / GCR / NRZI | Recording methods, typically 1600, 6250 and 800 bits per inch |
