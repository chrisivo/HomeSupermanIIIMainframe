# Handover and plan

For whoever, person or AI agent, builds the replacement. **The trigger is getting real tapes that contain data.** Some
work can be done before then.

## Start here

1. Read [README.md](README.md), [04-tbackup-format.md](04-tbackup-format.md) and [05-atc16-hardware.md](05-atc16-hardware.md).
2. Run the script in [07-verification.md](07-verification.md) to confirm the baseline still passes.
3. Get answers to the open questions at the end of this document.

### Rules

- **Never modify** `Atc-16-1/` or `Atc-16-2/`. Check them against [01-inventory.md](01-inventory.md).
- **Never write to an original tape.** Remove the write ring before loading it.
- **Copy first, decode later.** Work from image files, and keep the first image of each tape unchanged.
- Treat tape contents as untrusted and possibly private: make paths safe, and don't upload data without permission.
- Where real tapes disagree with these documents, believe the tapes and update the documents.
- Don't copy the supplied source into new code (see Licensing).

### Settled

- `TBACKUP` 3.2f layout, including files split across tapes and appended backups
- ATC-16 register map and basic command sequences, on paper
- Contents belong in Python; the C library should only move blocks and report status

### Not settled

- Anything about real tapes, the card, or the drive
- Other `TBACKUP` versions
- The card's buffer size and real timing

## When tapes arrive

1. **Record** each reel's labels, photos, length and any density marking (800, 1600 or 6250 BPI).
2. **Check condition.** Old tapes can shed or stick and be ruined by one pass. Get specialist advice before loading any
   that look doubtful or can't be replaced.
3. **Choose how to read them:**

| Route | When it fits |
|---|---|
| Recovery service | Few or irreplaceable tapes. **Recommended default** |
| 9-track drive with SCSI | Several tapes; avoids the old card |
| Original ATC-16 card | The card and drive work, or keeping them working is itself the aim |

4. **Ask for complete images** that keep block lengths, file marks and read errors. SIMH `.tap` is a good choice. Plain
   extracted files or raw `dd` output lose block boundaries.
5. **Identify the contents.** They may not be `TBACKUP` tapes: `DT`, `TDS`, mainframe and seismic tapes are just as possible.

| First block | Likely type |
|---|---|
| 179 bytes starting `TBACKUP` | `TBACKUP` backup |
| 80 bytes starting `VOL1` (ASCII or EBCDIC) | Standard labelled tape |
| Equal-sized blocks of readable text | `DT` or mainframe data |
| Very long blocks | Possibly seismic |

## Design

```
Python tools:  list, restore, dump, convert, copy; backup last
Python formats: TBACKUP, labelled tapes, plain records, EBCDIC
Python tape interface: read block, skip, rewind, status; write only if enabled
   ├── image files (.tap)
   ├── simulated drive, with faults and end of tape
   └── C library (ctypes) ── ATC-16 card, on Linux
```

Reading returns one of: data, file mark, end of tape, or error with any partial data. Keep both the drive's raw status
and a readable error.

**C library, smallest useful set:** open, close, self-test, status, rewind, read block, skip block, skip file. Add
writing later, as a separate option. Use fixed-size types, timeouts on every wait, and no knowledge of file formats.

**Why C and not Zig:** both would work. C is more stable over the long term and works directly with `ctypes`.

**Why Linux:** a privileged program can use the card's ports without a kernel driver. DMA and interrupts would need one,
so avoid them unless testing proves they're needed. The card needs a PC with a real 16-bit ISA slot. That PC can serve
tapes over the network to another computer.

## Phases

| # | Work | Needs | Done when |
|---|---|---|---|
| 0 | Archive the originals in two places. Put `docs/` in version control | Nothing | Checksums match in both |
| 1 | Python tape interface, `.tap` support and simulated drive | Nothing | Reads and writes images, including file marks and errors |
| 2 | `TBACKUP` list and restore | Phase 1 | Output matches the originals for every case in the verification script. Damaged and missing tapes are reported clearly |
| 3 | Dump and identify tool | Phase 1 | Describes any image, including unknown types |
| 4 | **Read real tapes** | Tape images | Every file is restored or its loss reported; format document updated |
| 5 | Other formats and conversion, as the tapes require | Phase 4 | Real data converted and checked by its owner |
| 6 | C library, read-only | Card, drive, ISA PC | See below |
| 7 | Writing and new backups | Phase 6 and a clear need | Original `TRESTORE` reads the result |

Phases 1–3 can start now. **Phase 6 isn't needed to recover data** if the tapes are imaged another way.

### Phase 6 in order

1. Identify the card from photos and its markings. Compare its jumpers with [03-configuration.md](03-configuration.md).
2. Run the self-test with **no drive connected**.
3. Try measuring the buffer.
4. Connect the drive: read status and rewind, using a scratch tape with no write ring.
5. Read short blocks, then 32 KB blocks, using concurrent programmed I/O.
6. Compare several reads of the same tape, and compare with another drive or service if possible.
7. Consider a kernel driver with DMA only if this can't keep up.

## Risks

| Risk | What to do |
|---|---|
| Tapes deteriorate or are damaged by reading | Specialist advice; image once; copy before decoding |
| Tapes aren't in `TBACKUP` format | Build the identify tool early |
| Format has no checksums | Keep the drive's error reports; compare repeat reads |
| No working card, drive or ISA PC | Use a service or SCSI drive |
| Card behaves differently from its source | Start with the self-test; change one thing at a time |
| Another version of `TBACKUP` | Check label and block lengths strictly, and report differences |

## Licensing

The programs are copyrighted. The source says using it with equipment not made by I.D.B. "constitutes theft". Write new
code from the behaviour described here, don't copy or translate the supplied source, and get advice before distributing
the originals or anything based on them.

## Open questions for the owner

1. Is there a card? Which model? Clear photos of both sides would help.
2. Is there a drive? What make, model and interface?
3. How many tapes, what condition, and what do their labels say?
4. Is the aim to recover the data once, or keep the equipment working?
5. Is writing new tapes needed at all?
6. Is any of the data confidential?
