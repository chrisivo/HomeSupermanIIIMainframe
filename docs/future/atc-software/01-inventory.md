# File inventory

Every original file, with its size, file date and SHA-256 checksum, recorded on 2026-12-20. Dates are as found and may
not be original; 1980-01-01 usually means a PC with no clock set.

To check a copy, compare these with the output of `shasum -a 256 Atc-16-1/* Atc-16-2/*`.

Most text files look like binary data to some tools because they end with old DOS end-of-file characters (`1A`).

## Atc-16-1: main programs and configuration

| File | Purpose | Size | Date | SHA-256 |
|---|---|---|---|---|
| `ASCII.ASM` | Source for `ASCII.XLT` | 4,480 | 1988-03-29 | `6d9abb622dca8408c29f83bf2d07a94f0423762bcb019cd4c5c0a9bb282911d8` |
| `ASCII.XLT` | ASCII conversion table | 512 | 1980-01-01 | `26d19dc0f4075c10fab421562b4eb64701748f58f97421851f6fadb7c9019acc` |
| `BASIC.BAT` | Loads BPS, then starts BASIC | 128 | 1980-01-01 | `a9dbc6d793c135d652a33b39851b154ab38c272e93a8a99f4af177e955546244` |
| `BPS.BAS` | BASIC start-up for BPS | 173 | 1988-05-12 | `31aeb20a62c5d69615acd8897c4c9d141e3bb321be08133654ec1ffd0ae87bfd` |
| `BPS.COM` | Tape support for BASIC | 23,911 | 1990-02-24 | `b0782b4e49b8eb8253dc671702b86e75931365c9ea9f9a0b748a7e45d20c62c4` |
| `CONFIG.SYS` | Loads `TDS.DEV` | 16 | 1980-01-01 | `48af464d267093cc950670b9ad2c2ae854284149abdccc5c13e36cbffb23db56` |
| `DT.COM` | Copy files between disk and tape | 24,289 | 1990-02-24 | `597680714d50513533f0c6657a4fff5d4762da41a68bb2339e5aef81445bbb2e` |
| `EBCDIC.ASM` | Source for `EBCDIC.XLT` | 4,352 | 1988-03-29 | `1ea5d0525fc6a7da0b581cb386548cabd7913c7263fb8fbf1b1d96a6c1396f61` |
| `EBCDIC.XLT` | EBCDIC conversion table | 512 | 1980-01-01 | `a81eaefe98cedf00a6fa8737d23f66358b2f63d6ef9e954c2170699110461ee2` |
| `FREE.COM` | Unload BPS and TDS | 2,915 | 1990-02-24 | `82d13294741a0aea077fc412ab0192925c3c8f7f6eb21535d6e6c570f51f24a8` |
| `IOCTL.COM` | Send commands to a device | 3,765 | 1990-02-24 | `1084f6f5783c9d487287c65bd9a2b7a359671896ce83c7d29589da243dfc58f0` |
| `N.DAT` | The letter "n": answers the "install again?" question in `BASIC.BAT` | 3 | 1980-01-01 | `d7fa28c3026137549d1a22ea54d81a96a3c684ad9d3c8c1bcec2287e25ac4961` |
| `SCRATCH.COM` | Prepare or erase a tape | 13,773 | 1990-02-24 | `35a63a373ee0d29c7e98a16800ca6f3fba583a4b5230fe913b75a016b7f23763` |
| `TBACKUP.COM` | Disk to tape backup | 25,541 | 1990-02-24 | `caae8f75ae586f9d156aee75abb78bc24f17f89cb54fa2f3494d1d398ed5b416` |
| `TCONFIG.SYS` | Tape configuration | 73 | 1989-08-01 | `d0de74cb17b3471dbf7d1b243817a95c57f249a73cdb903af55ee0fccf90b08c` |
| `TDIR.COM` | List a backup tape | 22,795 | 1990-02-24 | `ead947658d2c09ab96d5349760dcd55d887ccf21933c5d7824e1d63bb66c826c` |
| `TDS.COM` | TDS driver, loaded on demand | 26,311 | 1990-02-24 | `fee478b0ecbedc2ee1d5417c71874c992c27fa113d09ef770a68d90d0864ecda` |
| `TDS.DEV` | TDS driver for `CONFIG.SYS`; identical to `TDS.DIS` | 11,552 | 1990-02-24 | `ad9805627d9de4863c785e380fa5e5bfc49f0408ed1fbddbc2c86c7cbc0dabcc` |
| `TDS.DIS` | Master copy of the TDS driver | 11,552 | 1990-02-24 | `ad9805627d9de4863c785e380fa5e5bfc49f0408ed1fbddbc2c86c7cbc0dabcc` |
| `TDUMP.COM` | Show tape contents | 25,063 | 1990-10-09 | `1675d390d0df626093540f215cac00a89707309fc949fa6a00de9a0d268b37e7` |
| `TINSTALL.COM` | Install, configure and test | 36,384 | 1990-02-24 | `9e8884f392f59b6e455f99a645aee8e4687ce1c2d76371be5a7e873e6962cc33` |
| `TINSTALL.OVL` | Tutorial text for `TINSTALL` | 28,288 | 1988-05-09 | `95bb55c9ea8090814e80b873b9ced2a394e45fc9a6ebd264b782111fb54834a9` |
| `TPOS.COM` | Position a tape | 14,489 | 1990-02-24 | `3d7538640feece165cb93f36b2852b6d01e9e137d91aa41b65594b5603c2aac9` |
| `TRESTORE.COM` | Restore from a backup tape | 24,943 | 1990-02-24 | `be6de23b66ab62f91943b6c6dab259c98f83d962eeec02890c26694004b3324d` |

## Atc-16-2: library source, samples and extra tools

| File | Purpose | Size | Date | SHA-256 |
|---|---|---|---|---|
| `BPSREAD.BAS` | BPS sample: copy tape to disk | 454 | 1986-07-28 | `2a632c12e876e2e978fe01d0c14b0e056e2f72f4bbe6e97786b33dbb54ccef0d` |
| `BPSWRITE.BAS` | BPS sample: copy disk to tape | 406 | 1986-07-28 | `83c6a59b648393f532bd11cb2071bcf8be01d0b99224d6dec3340d5f0b02f1dc` |
| `GPTR-C.C` | GPTR sample, C | 3,818 | 1989-02-02 | `0a85c6c17f5d2b89a0851350cd2ccbd2695009ecd1f1ee58c6d80186381e1447` |
| `GPTR.ASM` | GPTR source: main file | 7,168 | 1990-03-08 | `4db46521f267591ef4425b486e2809d99df9464240554c1e97157445d23522b5` |
| `GPTR.DEF` | GPTR source: hardware settings and DMA | 5,477 | 1988-08-06 | `436c9948c513f8788ab3eb3323b13054aa6ecb9d91b8a9e1c553c2cc754901c6` |
| `GPTR.DOC` | GPTR documentation | 15,488 | 1990-03-08 | `ad439449ccc8fcba8bb80ddea38a2b99d7a2b5dd0778fab1ac7718e5a3405b00` |
| `GPTR.FTN` | GPTR FORTRAN interface source | 7,898 | 1987-09-12 | `0cdac66437f9a2c76dfe8b088d3c50ffa83d6a51a4c4223413b9b8edbe9c7357` |
| `GPTR.FTO` | GPTR FORTRAN interface, compiled | 861 | 1988-05-06 | `36be4c7c2df1e972f6f4f78e0988e97c1c91498fb5825416c1f929e8cb87a802` |
| `GPTR.FUN` | GPTR source: commands and positioning | 7,424 | 1990-07-10 | `f8355134b70da3ce3d821498b263ae9b6f905a8472484a4aa0d6c3ed8ff9d2f6` |
| `GPTR.LIN` | GPTR source: entry points | 4,574 | 1987-09-12 | `1531f7784bb503d5d3b7131c2e1382d9a25a6e8df9ad9f1a75775710375bcda4` |
| `GPTR.MSC` | GPTR Microsoft C interface source | 7,782 | 1988-02-23 | `8214f06237e6bf9141ca4d07b7ac7a1b4245b1f7fd46dee6bf2e2e84d1c16180` |
| `GPTR.MSO` | GPTR Microsoft C interface, compiled | 843 | 1988-02-23 | `0c8a0aa6a8e13172c9a61dd014ecbfaeb799a6510fec10e9355486b349037a8e` |
| `GPTR.OBJ` | GPTR library, compiled | 5,699 | 1990-07-10 | `0660625f712f885de20fc63927dd7309538719087e35b742d639aba2a4755adb` |
| `GPTR.RDR` | GPTR source: reading | 4,717 | 1989-10-17 | `a5a7fb1f7fde3accf463d8fc0d7ae863960e7b68dc2309c0297b4f6a04e73ea4` |
| `GPTR.SYM` | **GPTR source: ATC-16 registers** | 3,947 | 1987-09-12 | `fd3df6397feb8bdfa6542154a52f91494f55a6cedc16dac81a9236560eb53887` |
| `GPTR.WRT` | GPTR source: writing | 3,840 | 1990-03-08 | `888d5e957fe6a08cdfcd5214a7c1bc0387a0f1c3821079b1a921d7aefee86f58` |
| `GPTR.XLT` | GPTR source: conversion tables | 2,616 | 1987-09-12 | `e1591bc0c38c06f8409c732086a74fd99d98b2abbb8c01aad2b4d9a4300632c6` |
| `IOCTLFTN.ASM` | FORTRAN IOCTL routines source | 4,756 | 1988-12-05 | `cbd2aa1e4165954bdc1918f441e94ef7e45fd9136a0826da3de07c886134147f` |
| `IOCTLFTN.OBJ` | FORTRAN IOCTL routines, compiled | 144 | 1988-12-05 | `ddf3254f2dfeae0d30f8ddcdf1aa97e535642a551cf4718dbed286275b028dcb` |
| `README.DOC` | Notes on the samples | 2,620 | 1989-03-29 | `6645bedf94e3256b33c9fc1c9a370c99f6cef91221ee077a9ff09ec415f23d3d` |
| `SEISMIC.COM` | Long tape blocks to disk | 15,173 | 1990-02-24 | `d1d6b05a7b7afc8c1c2bb55de651ee452ae150860a3fdd0826f6617e77ee5e0d` |
| `SEISMIC.DOC` | SEISMIC documentation | 3,072 | 1987-09-09 | `bf007ca1656a1ef26a4587d0dbf860c13271bb6fb7065566f09fd47268f1cd31` |
| `TAPE.H` | C header for GPTR | 1,773 | 1989-02-02 | `a32813e96b76cd589437d83cad65a566095e0a739c5fc7b4485ae5aace3df3c7` |
| `TCOPY.COM` | Tape to tape copy | 19,597 | 1990-02-24 | `a04edf0618e8254f912f71fcbe16c38cdca0e904f46334e57f0f91731abd3152` |
| `TCOPY.DOC` | TCOPY documentation | 4,992 | 1987-09-10 | `ce2775ac75604241999d82f96d32528382c140921abbd5c2f814edbbae5f4a19` |
| `TDS-ASM.ASM` | TDS sample, assembler | 5,318 | 1988-12-07 | `afabbfe1999ee4c8f076f22a60f98c0c6184628f85a04fb0ec468ae1e274976f` |
| `TDS-ASM.EXE` | TDS sample, assembler, compiled | 3,352 | 1988-12-07 | `cdedb9e372515f168c3589686fac9d9dc857e879795920e5575f828dcd9798c0` |
| `TDS-C.C` | TDS sample, C | 3,146 | 1988-12-09 | `bc81cb8d42c442f559a436d974babd7c4c6d6da4844e22853b2de830b0ac1253` |
| `TDS-C.EXE` | TDS sample, C, compiled | 11,290 | 1988-12-09 | `3c2c62d312957834f10d03ed2c47e1c63408bdfab4ecf26da6ea3effde575c82` |
| `TDS-PAS.COM` | TDS sample, Turbo Pascal, compiled | 12,389 | 1988-12-12 | `1e13cbc8b9dc3f6b9078fd8fdfcc570deecf2765b6416bb64d0f662049ff6a4d` |
| `TDS-PAS.PAS` | TDS sample, Turbo Pascal | 5,121 | 1988-12-12 | `25978b8447be3589d29d0e6e752fcac0e2556831d60288e1a3f99edab253ee38` |
