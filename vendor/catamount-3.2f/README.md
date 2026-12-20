# Catamount / I.D.B. DataTrac tape software v3.2f (not in git)

This folder holds a local copy of the original DOS software for the Catamount (I.D.B. Corporation) **ATC-8 / ATC-16** ISA Pertec cards and the **PCT-9** tape system, version 3.2f (files dated 1986–1990):

- `Atc-16-1/`: the main utilities (`TBACKUP`, `TRESTORE`, `TDIR`, `TDUMP`, `TPOS`, `TINSTALL`, `SCRATCH`, `TDS`, `DT`, `BPS`, …) and `TCONFIG.SYS`.
- `Atc-16-2/`: the programmer's kit, including `GPTR` assembly source for the ATC-16.

**The programs are copyrighted, so the contents are git-ignored** (see `/.gitignore`). Only this README is committed.

## Where to get it
- **Internet Archive, software:** <https://archive.org/details/Catamount_ATC-16> (ZIP and IMD disk images). It was uploaded in November 2015 ([announcement on cctalk](https://classiccmp.org/pipermail/cctalk/2015-November/015324.html)). Our copy's files are dated 13 Nov 2015, consistent with coming from this upload.
- **Internet Archive, manual (v3.2):** <https://archive.org/details/3.2Manual>
- **WinWorld:** [Catamount Pertec 9-Track Tape Drivers 3.x](https://winworldpc.com/product/catamount-pertec-9-track-tape-drivers), the 3.2F 5.25" disk image plus manuals.

## Checking a copy
Unpack the files so that `Atc-16-1/` and `Atc-16-2/` sit in this folder, then run:

```sh
shasum -a 256 Atc-16-1/* Atc-16-2/*
```

Compare the output with the table in [docs/future/atc-software/01-inventory.md](../../docs/future/atc-software/01-inventory.md). The local copy placed here on 2026-12-20 matched all 55 checksums.

The same utilities are installed on the BEETLE at `C:\PERTEC\ATC-16-1` and `ATC-16-2` (`/dos/PERTEC/…` from Linux).
