#!/usr/bin/env python3
"""ATC-8 buffer loopback test, mirroring Catamount driver function 2Fh (TBACKUP 378Fh).
Never writes base+0 (command/go register). Reads/writes via /dev/port. Run as root."""
import os, sys, random
BASE = 0x220
fd = os.open("/dev/port", os.O_RDWR)
def outb(port, val): os.pwrite(fd, bytes([val & 0xFF]), port)
def inb(port): return os.pread(fd, 1, port)[0]
def delay(): outb(0x84, 0)           # same dummy delay write the driver uses
def hx(b): return " ".join("%02X" % x for x in b)
def dump(tag): print(tag, " ".join("%02X" % inb(BASE + i) for i in range(16)))
SEL = 0x80                           # (unit 0 << 4) | 80, as driver 273Dh
dump("before   ")
# --- setup, as driver 3297h (IRQ/DMA masking skipped: none used under Linux) ---
outb(BASE + 2, 0x00)                 # config: [bx+1b] = 0 for our TCONFIG (no IRQ, no DMA)
outb(BASE + 1, SEL)
for _ in range(0xFFFF):
    s = inb(BASE + 8)
    if not (s & 0x40) or not (s & 0x10): break
if inb(BASE + 8) & 0x40:
    outb(BASE + 1, SEL & 0x7F); outb(BASE + 1, SEL | 0x80)
outb(BASE + 5, SEL)
dump("after set")

def loop(data):
    outb(BASE + 0xC, 0); delay(); delay()   # dummy write
    outb(BASE + 7, 0); delay()              # clear buffer
    st = []
    for i, b in enumerate(data):
        outb(BASE + 0xC, b); delay()
        if i in (0, len(data) - 1): st.append(inb(BASE + 8))
    outb(BASE + 1, 0x09 | SEL)              # gate + check-char bits, no go strobe
    inb(BASE + 9); delay()                  # first read discarded (as driver)
    got = []
    for _ in data:
        got.append(inb(BASE + 9)); delay()
    outb(BASE + 1, SEL)                     # restore select
    return bytes(got), st

ok, back, st = None, *loop(bytes([0x55, 0xAA, 0x12, 0x34]))
print("driver test 55 AA 12 34 ->", hx(back), "PASS" if back == bytes.fromhex("55AA1234") else "FAIL",
      "| +8 status during fill:", " ".join("%02X" % x for x in st))
random.seed(1)
for n in tuple(int(x) for x in sys.argv[1:]) or (16, 64, 256, 512, 1024, 2048, 4096, 8192):
    pats = {"incr": bytes(i & 0xFF for i in range(n)), "rand": bytes(random.randrange(256) for _ in range(n))}
    for name, d in pats.items():
        back, st = loop(d)
        bad = [i for i in range(n) if back[i] != d[i]]
        first = bad[0] if bad else None
        print("n=%-5d %-4s %s" % (n, name, "PASS" if not bad else
              "FAIL: %d bad, first at %d (wrote %02X read %02X), tail read %s" %
              (len(bad), first, d[first], back[first], hx(back[-8:]))),
              "| +8:", " ".join("%02X" % x for x in st))
dump("after    ")
