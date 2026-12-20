# Program reference

Purposes and options are from the programs' built-in help and the supplied `.DOC` files (**Source**). `TAPE[n]:` means
`TAPE:` or `TAPE0:` to `TAPE7:`; `TAPE:` is the same as `TAPE0:`.

The main programs identify themselves as version 3.2f, © 1990 IDB Corp. The `.COM` files are not compressed or encrypted.

## Backup

### TBACKUP: disk to tape
`TBACKUP [d:][path][filename[.ext]] TAPE[n]:[/parameter...]`

| Option | Meaning |
|---|---|
| `/S` | Include subdirectories |
| `/M` | Only files modified since the last backup |
| `/A` | Append to the end of a backup tape, without rewinding |
| `/FAST` | High-speed mode on the drive |
| `/STREAM` | Non-buffered streaming mode on the drive |
| `/D:mm-dd-yy` | Files written on or after this date |
| `/RO` | Don't update the archive bit after backup |
| `/C:n` | Mark files with class code 0–65535 |
| `/DISKS:string` | List of disks to back up (not valid with `d:`) |
| `/I` | Ignore files that can't be opened |
| `/EX:filespec` | Exclude matching files |
| `/ALT` | Alternate (no overlap) DMA access |

By default `TBACKUP` clears each file's archive bit (**Code**). Before a new backup it writes and reads back a test
block (**Code**). With the supplied configuration it first tries to read a label, and stops
if that read fails (**Code**), so a never-used tape probably needs `SCRATCH` first. The tests used a tape starting with two file marks.

### TRESTORE: tape to disk
`TRESTORE TAPE[n]:[parameter...] [d:][path][filename[.ext]][parameter...]`

| After `TAPE[n]:` | Meaning |
|---|---|
| `/FAST` | High-speed search |
| `/C:n` | Only files with this class code |
| `/DISK:d` | Original disk drive |
| `/PATH:path` | Original path |
| `/DISKS:string` | List of valid disk drives (not valid with `/DISK:`) |
| `/RESUME` | Resume from the current tape position |

| After the file name | Meaning |
|---|---|
| `/S` | Include subdirectories |
| `/P` | Ask before replacing read-only or modified files |
| `/EX:filespec` | Exclude matching files |

### TDIR: list a backup tape
`TDIR TAPE[n]:[d:][\path][filename[.ext]][parameter...] [dev:]`

Options are `/S` (include subdirectories) and `/FAST` (high-speed search). `dev:` sends the listing to a file or device.

**Original bug:** if a file is split across tapes, `TDIR` prints garbage at the start of the next tape. On second and
later tapes it accepts the first block as a file header, whatever its length (code at `10F5h`–`1118h`). `TRESTORE`
handles the same tapes correctly. (**Tested**)

## General tape tools

### DT: copy between disk and tape
`DT [d:][path]file TAPE[n]:[/parameter...]` or `DT TAPE[n]:[/parameter...] [d:][path]file`

| Option | Meaning |
|---|---|
| `/BOT` | Rewind before positioning |
| `/EOT` | Position at end of tape (disk to tape only) |
| `/SF:n` | Number of file marks to skip |
| `/A` | Append to the preceding file |
| `/U` | Unspecified record mode |
| `/R:n` | Logical record length |
| `/B:n` | Physical block size (disk to tape only; must be a multiple of the record length) |
| `/CR`, `/LF` | Carriage return and line feed modes (`/LF` only after `/CR`) |
| `/NT` | No truncation in `/CR` mode |
| `/T` | Compress or expand tabs (needs `/CR`) |
| `/SHORT` | Accept short records |
| `/RECORDS:n` | Maximum record count |
| `/XOFF` | Turn off text conversion |
| `/X:filespec` | Use an external conversion table |

`/R`, `/CR` and `/LF` can't be combined with `/U`. The emulator tests did not cover `DT`.

### TDUMP: show tape contents
`TDUMP TAPE[n]:[parameter...] [dev:][parameter...]`

| Option | Meaning |
|---|---|
| `/ANSI` | Treat as an ANSI labelled tape |
| `/ASCII`, `/EBCDIC` | Force that display |
| `/NOASCII`, `/NOEBCDIC`, `/NOHEX` | Hide that part of the display |
| `/FORMAT` | Show the tape layout only |
| `/R:n` | Logical record length |
| `/FILES:n` | Number of files |
| `/BOT`, `/EOT` | Rewind, or skip to the logical end of tape |
| `/SB:n`, `/RSB:n` | Skip blocks forward or backward |
| `/SF:n`, `/RSF:n` | Skip files forward or backward |
| `/X:filespec` | Use an external conversion table |
| `/WIDTH:n`, `/LENGTH:n` (after `dev:`) | Characters per line, lines per page |

`/SB`, `/RSB` and `/RSF` can't be combined with `/ANSI`.

### TCOPY: tape to tape
`TCOPY TAPE[m]: TAPE[n]:[/parameter...]`. Blocks can be up to 64 KB.

| Option | Meaning |
|---|---|
| `/ALL` | Rewind both tapes and copy to the logical end (two file marks) |
| `/BOT` | Rewind both tapes first |
| `/FILE` | Copy up to the first file mark (not valid with `/ALL` or `/REST`) |
| `/REST` | Copy from here to the logical end; this is the default |
| `/HP` | As `/ALL`, for Hewlett-Packard system tapes: allows leading file marks and writes three at the end |

### TPOS: position a tape
`TPOS TAPE[n]:[parameter...]`

`/BOT` rewind, `/EOT` go to logical end, `/UNL` rewind and unload, `/SB:n` and `/RSB:n` skip blocks forward or
backward, `/SF:n` and `/RSF:n` skip files forward or backward, `/WFM` write a file mark.

### SCRATCH: prepare or erase a tape
`SCRATCH TAPE[n]:[/UNL][/ALL][/REST]`

`/UNL` unload afterwards, `/ALL` security-erase the whole tape, `/REST` security-erase the rest of the tape.
**Destroys data.**

### SEISMIC: very long blocks to disk
`SEISMIC TAPE[n]: [d:][path][filename[.ext]]`

Copies one long block to disk while the tape runs. If the disk falls behind, it repositions and rereads until it has the
whole block. It needs DMA and interrupts, and controls the card directly. (See `SEISMIC.DOC`.)

## Drivers and setup

| Program | Purpose |
|---|---|
| `TDS.COM`, `TDS.DEV` | Make the tape available to other DOS programs. `.COM` is loaded on demand: `TDS [/M:i][/D:j][/S:k][/X:file]` (maximum block size, highest drive number, sectors to buffer, conversion table). `.DEV` loads from `CONFIG.SYS` |
| `TDS.DIS` | Master copy of `TDS.DEV`. `TINSTALL` adds the configuration to create `TDS.DEV` |
| `BPS.COM` | Tape support for BASIC: `BPS[/B:i][/M:j][/D:k][/XOFF][/RO][/X:file]` (write block size, maximum block size, highest drive number, no conversion, read-only, conversion table) |
| `FREE.COM` | Unload `BPS` and `TDS` from memory |
| `IOCTL.COM` | Send commands to a device: `IOCTL dev: [command string]` |
| `TINSTALL.COM` | Install, configure and test the card. Its tutorial text is in `TINSTALL.OVL` |

`TINSTALL` supports nine drive types, from 25 IPS 1600 BPI drives to buffered drives above 640 KB/s. Its drive test
needs a scratch tape and **writes to it**.

## Samples

`TDS-C`, `TDS-PAS` and `TDS-ASM` show how to use TDS from C, Turbo Pascal 3 and assembler. `GPTR-C.C` shows the linkable
tape library. `BPSREAD.BAS` and `BPSWRITE.BAS` copy a small tape using one drive, via `SAMPLE.NTI` (data) and
`SAMPLE.NIX` (block lengths, with 0 for a file mark). `BASIC.BAT` loads `BPS` and then starts BASIC.

## Shared code

The main tape programs each contain about 11–12 KB of near-identical code, which appears to be mostly the tape driver.
Figures are approximate: 12-byte sequences also found in `SCRATCH.COM`, ignoring filler.

| Program | Size | Shared | Other |
|---|---|---|---|
| DT | 24,289 | 11,616 | 12,673 |
| BPS | 23,911 | 11,533 | 12,378 |
| TBACKUP | 25,541 | 11,653 | 13,888 |
| TRESTORE | 24,943 | 11,610 | 13,333 |
| TDIR | 22,795 | 11,643 | 11,152 |
| TDUMP | 25,063 | 11,714 | 13,349 |
| TPOS | 14,489 | 11,582 | 2,907 |
| TDS | 26,311 | 11,615 | 14,696 |
| TINSTALL | 36,384 | 12,115 | 24,269 |
| SEISMIC | 15,173 | 11,609 | 3,564 |
| TCOPY | 19,597 | 11,590 | 8,007 |

The `GPTR` library shares no such sequences, so it is separate code for the same card.
