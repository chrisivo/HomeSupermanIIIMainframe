# Configuration: TCONFIG.SYS

Each program looks for `TCONFIG.SYS` in the current directory, then along the DOS `PATH`. The file is 73 bytes. An older
66-byte version is also accepted, with one buffering value applied to every drive. (**Code**)

## Layout

| Offset | Size | Contents |
|---|---|---|
| 0 | 64 | Eight 8-byte drive entries, `TAPE0:` to `TAPE7:` |
| 64 | 1 | `TBACKUP` append mode |
| 65 | 8 | Buffering method, one byte per drive |

Each drive entry:

| Offset | Size | Contents | Confidence |
|---|---|---|---|
| 0 | 2 | Card base address, little-endian | Code |
| 2 | 1 | Drive unit number, 0–7 | Code |
| 3 | 1 | Interrupt level; 0 = none | Code |
| 4 | 1 | High four bits: 0 = ATC-8, 1 = ATC-16. Low bits: DMA channel | Code |
| 5 | 1 | High-speed inhibit: 00 = allow, FF = inhibit | Inferred from screen order |
| 6 | 1 | Bus enable override | Code |
| 7 | 1 | TDS size: high digit = cluster size, low digit = sector size | Inferred from screen order |

| Setting | Values (**Source**: `TINSTALL`) |
|---|---|
| DMA channel | 1–3 for ATC-8, 5–7 for ATC-16, 0 = concurrent programmed I/O, 4 = "pumping" programmed I/O |
| Append mode | 00 = start a new backup automatically; 40 = check the tape is scratched first; 80 = append automatically |
| Buffering | 80 = none, 81 = asynchronous, 85 = double, 89 = burst |
| TDS cluster size | 0 = 4 KB, 1 = 8 KB, 2 = 16 KB. The sector digit must be 0 for DOS 2.0–3.x |

Interrupts must be off when DMA isn't used. Asynchronous buffering needs both.

## The supplied file, decoded

| Drive | Address | Unit | Interrupt | Card | Data transfer | Buffering |
|---|---|---|---|---|---|---|
| TAPE0 | 220 | 0 | 11 | ATC-16 | DMA 5 | Asynchronous |
| TAPE1 | 240 | 0 | 11 | ATC-16 | DMA 5 | Asynchronous |
| TAPE2 | 280 | 0 | 11 | ATC-16 | DMA 5 | Asynchronous |
| TAPE3 | 2A0 | 0 | 11 | ATC-16 | DMA 5 | Asynchronous |
| TAPE4 | 2C0 | 0 | 11 | ATC-16 | DMA 5 | Burst |
| TAPE5 | 220 | 0 | none | ATC-8 | Programmed I/O | Burst |
| TAPE6 | 220 | 4 | none | ATC-8 | Programmed I/O | Burst |
| TAPE7 | 220 | 4 | none | ATC-8 | Programmed I/O | Burst |

The append mode is 80 (append automatically).

- This is the best clue to the original card: an **ATC-16 at 220, interrupt 11, DMA 5**. It could also just be the
  supplier's standard file, so check it against the card.
- `TDS.DEV` is identical to `TDS.DIS`, so no configuration was ever added to it. This copy of the TDS boot driver
  appears never to have been set up.

## Address jumpers

The card uses 32 consecutive addresses. Jumpers run left to right from 2⁵ to 2⁸; X = fitted, O = removed. (**Source**)

| Jumpers | Base | Jumpers | Base | Jumpers | Base | Jumpers | Base |
|---|---|---|---|---|---|---|---|
| XXXX | 200 | OXXX | **220** (default) | XOXX | 240 | OOXX | 260 |
| XXOX | 280 | OXOX | 2A0 | XOOX | 2C0 | OOOX | 2E0 |
| XXXO | 300 | OXXO | 320 | XOXO | 340 | OOXO | 360 |
| XXOO | 380 | OXOO | 3A0 | XOOO | 3C0 | OOOO | 3E0 |

On the ATC-16, the DMA channel (5–7) and interrupt (3, 4, 5, 7, 10, 11, 12 or 15) are set by software. On the ATC-8
they are also set by jumpers: DMA 1–3 and interrupts 2–7.
