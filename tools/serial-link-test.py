#!/usr/bin/env python3
# Serial link check between the Pi (/dev/ttyUSB0) and the BEETLE (/dev/ttyS0), both in Linux.
# Run on both ends at once: sudo python3 serial-link-test.py /dev/ttyS0 BEETLE  |  python3 serial-link-test.py /dev/ttyUSB0 PI
# Each end sends PING lines for 12 s at 9600 8N1 and prints what it received plus the incoming modem lines (DOS needs CTS+DSR).
import os, sys, termios, fcntl, struct, time, select
dev, role = sys.argv[1], sys.argv[2]
fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd); a[0]=0; a[1]=0; a[2]=termios.CS8|termios.CREAD|termios.CLOCAL; a[3]=0
a[4]=a[5]=termios.B9600; a[6][termios.VMIN]=0; a[6][termios.VTIME]=0
termios.tcsetattr(fd, termios.TCSANOW, a); termios.tcflush(fd, termios.TCIOFLUSH)
fcntl.ioctl(fd, termios.TIOCMBIS, struct.pack('I', termios.TIOCM_DTR | termios.TIOCM_RTS))
def lines():
    m = struct.unpack('I', fcntl.ioctl(fd, termios.TIOCMGET, struct.pack('I', 0)))[0]
    return " ".join(n for n,b in [("CTS",termios.TIOCM_CTS),("DSR",termios.TIOCM_DSR),("DCD",termios.TIOCM_CAR),("RI",termios.TIOCM_RNG)] if m & b) or "none"
print(role, "modem lines in:", lines(), flush=True)
msg = ("PING-from-" + role + "\r\n").encode()
got = b""; end = time.time() + 12
nxt = 0
while time.time() < end:
    if time.time() > nxt: os.write(fd, msg); nxt = time.time() + 1
    r,_,_ = select.select([fd],[],[],0.2)
    if r: got += os.read(fd, 1024)
print(role, "received:", repr(got[:120]), flush=True)
print(role, "modem lines in (end):", lines(), flush=True)
