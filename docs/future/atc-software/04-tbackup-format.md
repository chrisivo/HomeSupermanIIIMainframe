# TBACKUP tape format, version 3.2f

Recovered from `TBACKUP.COM`, `TRESTORE.COM` and `TDIR.COM`, and **tested** in the emulator unless noted.

- All numbers are little-endian. Text is plain DOS text, padded with spaces.
- File contents are stored unchanged: no compression, encryption or text conversion.
- The format has **no checksums**. A reader can check block lengths and file sizes, but must rely on the drive to report bad data.

## Order on tape

```
volume label                     179 bytes
  file header                     95 bytes     \
  data block(s)                   18–32,768     |  repeated for each file
  file mark                                    /
end label "END OF TBACKUP"        95 bytes
file mark
file mark
```

There is no file mark between the volume label and the first file header. An empty file is a header followed by a file mark.

## Volume label (179 bytes)

| Offset | Size | Contents |
|---|---|---|
| 0 | 10 | `TBACKUP3.0` |
| 10 | 2 | Year, e.g. 1990 |
| 12 | 1 | Day |
| 13 | 1 | Month |
| 14 | 1 | Minute |
| 15 | 1 | Hour, 0–23 |
| 16 | 1 | Hundredths of a second |
| 17 | 1 | Second |
| 18 | 80 | The command line used |
| 98 | 66 | Starting directory, e.g. `C:\DATA` |
| 164 | 13 | File specification; the part tested held `C:\DATA\*.*` |
| 177 | 2 | Tape number, starting at 0 |

`TRESTORE` and `TDIR` check only the first seven characters (`TBACKUP`), so labels from other versions may pass this check.

## File header (95 bytes)

| Offset | Size | Contents |
|---|---|---|
| 0 | 80 | Full path, e.g. `C:\DATA\BIG.BIN` |
| 80 | 4 | File size in bytes |
| 84 | 2 | DOS time: hours (5 bits), minutes (6), seconds ÷ 2 (5) |
| 86 | 2 | Unused; zero in tests |
| 88 | 2 | DOS date: year − 1980 (7 bits), month (4), day (5) |
| 90 | 2 | Unused; zero in tests |
| 92 | 1 | DOS attributes: 01 read-only, 02 hidden, 04 system, 20 archive |
| 93 | 2 | Class code from `/C:n` |

## Data blocks

- Each block holds 32,768 bytes, except the last, which holds what is left.
- A last block under 18 bytes is **padded to 18**. The padding is leftover memory, not zeros, so always trim to the file size.
- A data block can also be exactly 95 or 179 bytes. **Use position, not length, to tell blocks apart.**

## End labels (95 bytes)

Text padded with spaces to 80 characters, then zeros. Compare the 15 characters from offset 10, as the original programs do.

| Text | Meaning |
|---|---|
| `TBACKUP3.0 END OF TBACKUP` | End of the backup |
| `TBACKUP3.0 END OF VOLUME` | Continues on the next tape |

## Backups across several tapes

`TBACKUP` acts when the drive reports the end-of-tape marker.

**Between files:** after the last file's file mark come an `END OF VOLUME` label and two file marks. The next tape has a
volume label, then the next file header.

**Within a file:** if at least 32,768 bytes of the file are left, it is split. Otherwise the file is finished first.
```
first tape:  ... data block, END OF VOLUME, file mark, END OF VOLUME, file mark, file mark
next tape:   volume label, remaining data blocks, file mark, next file header ...
```
The file header is **not** repeated, and there is no note that the tape starts part-way through a file. A reader must
remember how many bytes it still expects. If only a later tape survives, its first blocks belong to an unknown file.

## Appended backups

`/A` replaces the old end label and its file marks with the new files, then writes a new end label. (**Tested** on one tape)
```
volume label, first backup's files, second backup's files, END OF TBACKUP, file mark, file mark
```
There is no marker between the two backups and no second volume label. The label's date, command and directory describe
**only the first backup**.

## Advice for a reader

1. Check that the label starts with `TBACKUP` and is 179 bytes long.
2. Keep one state value: bytes still expected for the current file.
3. Before writing to disk, make paths safe: drop the drive letter and reject `..`.
4. Compare each tape's number and backup date, to catch tapes loaded in the wrong order.
5. On a bad block, record the gap and carry on. Don't hide it.

## Not covered

Versions other than 3.2f, appending across several tapes, tapes with read errors, and any real tape.
