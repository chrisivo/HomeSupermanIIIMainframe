# DOS networking (real DOS, onboard LAN)

Goal: when the host PC is booted into real DOS (Phase 2), use its onboard LAN to move files in and out (tape images, utilities) with mTCP.

> **Status (2026-11-29): staged, untested.** Everything is on the DOS partition at `C:\NET`, but it can only be tested under real DOS. DOSEMU can't use the PCI NIC, which Linux owns.

## Hardware

| | |
|---|---|
| Motherboard | Wincor Nixdorf **D2-CPU** (i686) |
| Onboard NIC | **Intel 82801BA/ICH2 PRO/100 VE**, PCI `8086:2449` rev 03 (Linux driver `e100`, interface `enp1s8`, MAC `00:03:56:05:83:5e`) |
| Also present | USB Wi-Fi `rtl8821cu` (Linux only, no DOS use) |

## Driver stack

Intel never shipped a packet driver for this NIC in the final DOS packages, only ODI and NDIS2. mTCP needs a packet driver, so the ODI driver is wrapped with the **ODIPKT** shim:

```
LSL.COM  →  E100BODI.COM (Intel ODI)  →  ODIPKT.COM 0 0x60 (packet driver on INT 0x60)  →  mTCP
```

`C:\NET\NETSTART.BAT` runs all of this and then gets an address by DHCP.

## Files on the DOS partition (`C:\NET`)

| File | From | Notes |
|---|---|---|
| `LSL.COM`, `E100BODI.COM` | HP/Compaq SoftPaq **SP37611** (Intel PRO/100 DOS drivers v4.57 Rev. A) | ODI drivers |
| `NDIS\E100B.DOS` | same | NDIS2 driver, fallback if ODI doesn't work (would need PROTMAN + DIS_PKT) |
| `ODIPKT.COM` | `odipkt24.zip` (ODIPKT v2.4, Don Lanciani, 1993) | ODI → packet driver shim |
| `MTCP\*` | **mTCP 2026-10-10** (Michael Brutman) | `DHCP`, `PING`, `FTP`, `FTPSRV`, `NETDRIVE`, `HTGET`, … |
| `NET.CFG`, `MTCP.CFG`, `NETSTART.BAT` | this repo, [`dos/NET/`](../dos/NET/) | configs (CRLF line endings) |

The original downloads are kept on the host at `~/downloads/dos-net/` (sha256):

```
1dba61315b6386691d8e7c708eb31dc02dfda83d80a5a71846752843051d69dd  sp37611.exe
a9a64ec2e590a08400aa3eddef67d453301e49a67994686419e8f799d784523f  odipkt24.zip
bc201d7c0afe6de9ce54576345b79b7e692b7bd40de8e5362c5823b73117dd16  mTCP_2026-10-10.zip
008bedc6692c3587f44874d21b5c18fec6907d20b9037dca39c4cddbe6288f9d  mTCP_NetDrive_server-bin_2026-10-10.zip
```

Sources: SP37611 from the [ftp.compaq.com mirror](https://ftpmirror.infania.net/sites/ftp.compaq.com/pub/softpaq/sp37501-38000/sp37611.html); ODIPKT from [sunsite2.icm.edu.pl](https://sunsite2.icm.edu.pl/pub/novell/drivers/odipkt24.txt); mTCP from [brutman.com/mTCP](http://www.brutman.com/mTCP/mTCP.html).

## File transfer options (once networking is up)

- **FTP server on the DOS PC:** `FTPSRV` (needs a password file, see `MTCP\samples\ftppass.txt`). Pull tape images from any machine with an FTP client.
- **NetDrive:** `NETDRIVE` mounts a disk image served from another machine as a DOS drive letter. Server binaries (incl. macOS arm64 and Linux) are in `mTCP_NetDrive_server-bin_2026-10-10.zip`.
- **FTP client from DOS:** `FTP` to push files to a server elsewhere.

mTCP has **no remote shell**. Remote control of the DOS prompt still needs the serial console (README Phase 3) or a KVM.

## To test (under real DOS)

- [ ] `C:\NET\NETSTART.BAT` loads without errors and DHCP gets an address. Check whether E100BODI v4.57 recognises the 82801BA (`8086:2449`); if not, try the NDIS2 route.
- [ ] If ODIPKT can't find the board, try `ODIPKT 1 0x60` (board numbering depends on the frame types in `NET.CFG`). The mTCP mailing list reports DHCP problems with some ODI+ODIPKT setups; static IP in `MTCP.CFG` is the fallback.
- [ ] `PING` the Mac, then run `FTPSRV` and fetch a file.
