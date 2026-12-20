# ATC-16 card: registers and operation

Registers and basic sequences are from the supplied `GPTR.SYM`, `GPTR.DEF`, `GPTR.FUN`, `GPTR.RDR` and `GPTR.WRT`
(**Source**). Items marked **Code** were read from the shipped driver inside `TBACKUP.COM`.

**None of this has been tried on a real card.** The 8-bit ATC-8 uses a different register layout. Its driver code is
also in the programs, but has not been analysed.

## Registers

Offsets are from the base address, normally 220. All are 16-bit.

| Offset | Name | Direction | Purpose |
|---|---|---|---|
| 00 | COMMAND | Write | Low byte: command. High byte: drive selection |
| 02 | STATUS | Read | Main status |
| 04 | WDATA | Write | Data to tape |
| 06 | RDATA | Read | Data from tape |
| 08 | CONFIG | Write | Card configuration |
| 0A | EXTENDED | Read | Extended status |
| 0C | CYCLE | Write | Force a DMA cycle |
| 0E | CLEAR_FIFO | Write | Clear the buffer and sequencer |
| 10 | CLEAR_OFFLINE | Write | Clear offline interrupt |
| 12 | COUNTER | Read | Number of 16-bit words transferred |
| 14 | CLEAR_TC | Write | Clear DMA-complete interrupt |
| 16 | CLEAR_READY | Write | Clear ready interrupt |
| 18 | CLEAR_CLOCK | Write | Clear clock interrupt |
| 1A | CLEAR_DBUSY | Write | Clear data-busy interrupt |
| 1C | CLEAR_FIRST | Write | Clear first-byte interrupt |
| 1E | CLEARF | Write | Clear status flags |

### STATUS (02)

| Bit | Meaning | Bit | Meaning |
|---|---|---|---|
| 8000 | Hard error | 0080 | Formatter busy |
| 4000 | File mark found | 0040 | At load point (BOT) |
| 2000 | PE identification burst found | 0020 | NRZI tape |
| 1000 | End of tape marker | 0010 | Online and ready |
| 0800 | Source of interrupt | 0008 | Rewinding |
| 0400 | Error corrected | 0004 | File not protected (per its name; see below) |
| 0200 | Online | 0002 | Data transfer busy |
| 0100 | Data overrun or underrun | 0001 | High speed selected |

The source describes bit 0004 as "file not protected", but `TBACKUP` asks for another tape when the status
returned by its driver has this bit **set**. The driver may change the bit on the way.
**Check its real meaning with a write-protected tape before relying on it.**

### EXTENDED (0A)

| Bit | Meaning | Bit | Meaning |
|---|---|---|---|
| 8000 | Drive went offline | 0080 | Memory parity error |
| 4000 | First byte transferred | 0040 | Formatter busy |
| 2000 | Drive became ready | 0020 | Data request pending |
| 1000 | Hard error at drive | 0010 | Data busy |
| 0800 | Clock count wrapped | 0008 | Data busy released |
| 0400 | DMA count complete | 0004 | Drive online |
| 0200 | Interface parity error | 0002 | Buffer not empty |
| 0100 | Last byte odd | 0001 | Buffer not full |

### COMMAND (00)

| Low byte | Command | Low byte | Command |
|---|---|---|---|
| 00 | Read | 10 | Skip block forward |
| 02 | **Write** | 11 | Skip block backward |
| 04 | Skip file forward | 16 | **Erase gap** |
| 05 | Skip file backward | 1C | Low density |
| 06 | **Write file mark** | 1D | High density |
| 0A | **Rewrite block** | | |

Extra low-byte bits: 80 = go strobe, 40 = threshold 0, 20 = high speed.

High byte:

| Bit | Meaning | Bit | Meaning |
|---|---|---|---|
| 80 | Formatter enable | 08 | Gate (1 = block read data) |
| 40 | Formatter address | 04 | Rewind strobe |
| 20 | Drive address, high bit | 02 | Rewind and unload strobe |
| 10 | Drive address, low bit | 01 | Check character gate / threshold 1 |

The source forms the normal high byte as `(unit << 4) | 81`.

### CONFIG (08)

| Value | Use in the source |
|---|---|
| 8000 | Card enabled |
| 8100 | Card enabled, no DMA, while running a command |
| 0000 | Card released |
| Low bits 0–1 | DMA channel − 4 (0 = no DMA) |
| 0080 | Writing an odd number of bytes |

The shipped driver also uses bits 2–5 for the interrupt level (**Code**).

## Sequences

**Select:** write the drive selection to COMMAND, write 8000 to CONFIG, then check STATUS bit 0010 (ready).

**Run a command**
1. Write to CLEARF and CLEAR_DBUSY, then write CONFIG.
2. Write the command to COMMAND, again with bit 80 set, then again with it clear. Pause briefly between writes; the source uses dummy writes to port 84.
3. Check EXTENDED for formatter busy (0040) or data busy released (0008). If neither is set, the command was lost.
4. Wait until data busy released (0008) is set and data busy (0010) is clear.
5. Read STATUS, then write to CLEAR_DBUSY.

**Rewind:** pulse bit 04 in the COMMAND high byte, write to CLEARF, then wait for STATUS 0040 and 0010 together. Stop if EXTENDED 0004 shows the drive has gone offline.

**Unload:** the same, with bit 02.

**Write retry:** on an error or unexpected file mark, skip back a block, erase a gap and write again, up to 10 times.

The source's wait loops have no timeout. A new library should add them.

## Moving data without DMA

There are two methods.

### Whole block ("pumping", channel 4)
For reading, run the command, then take COUNTER words from RDATA. For writing, put the whole block in the buffer, then
run the command. The card's buffer must hold the **whole block**. The `GPTR` source works this way for both 0 and 4.

### While the tape moves ("concurrent", channel 0) (**Code**)
The shipped driver does this for both reading and writing:

- **Reading** (`3B69h`–`3C23h`): after starting the command it polls COUNTER until two readings agree, rounds down to a
  multiple of 16 words, and takes the new words from RDATA. When the command ends, it takes the rest.
- **Writing** (`3FC4h`–`409Ah`): it puts up to 256 words (512 bytes) in the buffer, starts the command, then writes the
  rest to WDATA with a dummy port write after each word. It doesn't check for a full buffer in this loop, so the card
  must either slow the processor down or have enough space. Which one is unknown.

For an odd length, EXTENDED bit 0100 says the final word holds one valid byte.

**Why it matters:** a replacement may be able to read full 32 KB `TBACKUP` blocks with no DMA, no kernel driver and no
large buffer on the card, provided the PC keeps up.

## Card self-test without a tape (**Code**)

The driver checks for an ATC-16 (`4B7Dh`–`4C0Dh`) by looping data through its buffer:

1. Enable the card and write to CLEAR_FIFO. Write one word to WDATA, pause, then write to CLEAR_FIFO again.
2. Write `55AA`, `AA55`, `1234`, `5678` to WDATA, pausing after each.
3. Write 0900 to COMMAND (gate and check character bits), combined with the current drive selection.
4. Read RDATA once and discard it. The next four reads should return the same four values.

If they don't, the driver reports error 16, "Device Not Present". This sequence sends no go strobe, so it shouldn't
start a tape command. It is the natural **first test for a new library**.

**Measuring the buffer (idea, untested):** in the same state, write words while EXTENDED bit 0001 (not full) is set and
count them. That may reveal the buffer size without inspecting the chips.

## DMA

The ATC-16 uses the PC's 16-bit DMA channels 5–7, in single-cycle mode. A transfer can't cross a 128 KB boundary on
these channels; the source also keeps its buffers within 64 KB. On Linux, DMA and interrupts need a kernel driver, but
plain port access doesn't.

## Still unknown

- Buffer size, and whether the card can make the processor wait
- Which card revision this is, and the meaning of the revision
- Real timing needs, especially at 6250 BPI
- The exact drive interface. The signal names suggest the common Pertec-style formatted interface (**Inferred**)
