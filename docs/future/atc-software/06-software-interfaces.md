# Software interfaces

## Internal driver used by the main programs (**Code**)

Each program calls one driver routine with `BX` pointing to a control block. This is where the emulator tests replace
the hardware. Entry points are offsets in the loaded program; control block addresses are likewise.

| Program | Entry | Control block |
|---|---|---|
| TBACKUP | `4C58` | `0850` |
| TRESTORE | `4A02` | `087D` |
| TDIR | `419E` | `072C` |

| Offset | Size | Contents |
|---|---|---|
| 0 | 1 | Operation |
| 1 | 1 | Mode flags (04 = interrupts configured, 02 = always set by the programs checked) |
| 2 | 1 | Skip count/unit working value |
| 4 | 2 | Buffer segment |
| 6 | 2 | Count: block length, or number of items |
| 9 | 1 | Error code returned |
| 10 | 2 | Status returned (same bits as the STATUS register) |
| 14 | 8 | Copy of the drive's `TCONFIG.SYS` entry |

| Operation | Meaning | Evidence |
|---|---|---|
| 0 | Start up | Tested |
| 1 | Not investigated | |
| 2 | Read a block | Tested |
| 3 | Get a write buffer of the given size | Tested |
| 4 | Write that buffer | Tested |
| 5 | Write a file mark | Tested |
| 6 | Finish pending work | Code |
| 7 | Rewind | Tested |
| 8 | Rewind and unload | Tested |
| 9 | Get status | Tested |
| 10 | Shut down or reset | Tested |
| 11 | Skip files forward. Count `FFFF` with error 12 = logical end found | Tested for single skips; the rest Code |
| 12 | Skip files backward | Tested |
| 13 | Skip blocks forward | Tested |
| 14 | Skip blocks backward | Tested |
| 15, 16 | High and low density | Inferred from matching command codes |

"Tested" means the programs behaved correctly with the operation simulated this way.

## Error codes

### Main programs (**Code**, read from the message tables; identical in the five programs checked)

| Code | Message | Code | Message |
|---|---|---|---|
| 1 | Unexpected end of file (file mark) | 11 | Lost command |
| 2 | DMA overflow | 12 | Unexpected end of tape |
| 3 | Drive not ready | 13 | BOT found on reverse operation |
| 4 | Non-correctable data error | 14 | Noise block |
| 5 | Correctable error | 15 | Write without write ring |
| 6 | Reverse operation attempted at BOT | 16 | Device not present |
| 7 | Invalid call | 29, 30 | Bad number on command line; out of range |
| 8 | Zero length record | 31 | Unknown error type |
| 9 | Block length overflow | 99 | Can't access `TCONFIG.SYS` |

Code 10 has no message in these tables, although the driver sets it internally. Codes from 32 up are specific to each program.

### GPTR library (**Source**)

**These differ from the codes above**, notably 6, 13 and 15.

| Code | Meaning | Code | Meaning |
|---|---|---|---|
| 0 | No error | 9 | Block too large on read |
| 1 | File mark found | 10 | Lost position |
| 2 | DMA overflow | 11 | Lost command |
| 3 | Drive not ready | 12 | End of tape |
| 4 | Non-correctable error | 13 | Reverse command at BOT |
| 5 | Correctable error | 14 | Trivial block |
| 6 | BOT found by `TAPERSKIP` | 15 | Invalid mode |
| 7 | Bad write, DMA not complete | 255 | Invalid value |
| 8 | Zero length record | | |

Codes 5 and 14 mean the operation succeeded after some correction.

## TDS: tape as a DOS device

Programs open a file such as `E:TAPE` (as a disk drive) or `TAPE0` (as a character device) and send commands by IOCTL,
DOS function `44h`: subfunctions 4 and 5 for the drive form, 2 and 3 for the character form. (**Source**)

- **Commands** are strings such as `/RESET/XOFF/BOT/U/B:3000`.
- **Errors** are read back as five characters: three digits, CR, LF. Keep reading until `000`.

Commands found in `TDS.COM` (**Code**): `R: B: XON XOFF RO RW BOT EOT UNL SF: SB: SR: SC: RSF: RSB: RSR: RSC: WFM CR LF T NT RESET U PURGE`.
Most match the options in [02-programs.md](02-programs.md). The rest, such as `SR:` and `SC:`, are presumably record and
character skips (**Inferred**).

## BPS: tape from BASIC (**Source**: the decoded `.BAS` files)

Set up with `DEF SEG=0: DEF USR=&H180: DEF USR1=&H185: DEF USR2=&H18A`.

| Call | Use in the samples |
|---|---|
| `USR(n)` | Read up to n characters |
| `USR1(a$)` | Write a string |
| `USR2(0)` | Get the error code |
| `USR2(7)` | Appears to rewind |
| `USR2(8)` | Write a file mark |
| `USR2(10)` | Appears to turn off conversion |
| `USR2(12)+USR2(n)` | Set the write block size to n |
| `USR2(25)` | Get the last block size |

Codes 7 and 10 are inferred from how the samples use them. The `.BAS` files are stored in BASIC's compressed format, not as text.

## GPTR: linkable library (**Source**: `GPTR.DOC`)

| Function | FORTRAN | C | Purpose |
|---|---|---|---|
| TAPEINIT | TINIT | MTINIT | Start up; supply a buffer |
| TAPEBLOCK | TBLOCK | MTBLOCK | Set or get block size |
| TAPEREAD | TREAD | MTREAD | Read |
| TAPEWRITE | TWRITE | MTWRITE | Write |
| TAPEREWIND | TREW | MTREW | Rewind |
| TAPEUNLOAD | TUNLD | MTUNLD | Unload |
| TAPEMARK | TMARK | MTMARK | Write a file mark |
| TAPETRANS | TXLATE | MTXLATE | Set text conversion |
| TAPEFSKIP | TSKIP | MTSKIP | Skip bytes forward |
| TAPERSKIP | TRSKIP | MTRSKIP | Skip bytes backward |
| TAPEFFILESKIP | TFILE | MTFILE | Skip file forward |
| TAPERFILESKIP | TRFILE | MTRFILE | Skip file backward |
| TAPECLOSE | TCLOSE | MTCLOSE | Finish |

It works on records within blocks, has no interrupt support, and **converts EBCDIC by default**.

## Text conversion

`DT`, `TDUMP`, `TDS` and `BPS` contain EBCDIC tables. `TBACKUP`, `TRESTORE` and `TDIR` do not.

A conversion file (`/X:`) is 512 bytes: 256 for reading from tape, then 256 for writing to tape. `EBCDIC.XLT` converts
between EBCDIC and ASCII. `ASCII.XLT` clears the top bit when reading and leaves data unchanged up to `7F` when
writing; its second half is simply `80`–`FF` repeated, so **check it before using it for writing**. `EBCDIC.ASM` and
`ASCII.ASM` are the sources.

**Use the supplied `EBCDIC.XLT` rather than a standard Python EBCDIC codec.** Characters outside the basic set may
differ, and many tape codes are deliberately read as `7F`.
