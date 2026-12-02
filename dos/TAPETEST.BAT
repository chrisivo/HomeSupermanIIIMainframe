@ECHO OFF
REM TAPETEST.BAT - Pertec card / tape drive test under REAL DOS (not DOSEMU).
REM Run at the PC's keyboard: C:\TAPETEST\TAPETEST.BAT
REM Each step's output is saved in C:\TAPETEST\S*.TXT (= /dos/TAPETEST on Linux).
REM Ctrl+C stops it at any time (answer J to "Stapelverarbeitung abbrechen").
C:
CD \TAPETEST
SET T=C:\PERTEC\ATC-16-1
IF EXIST S*.TXT DEL S*.TXT
IF EXIST TEST.ORG DEL TEST.ORG
ECHO TAPETEST run under real DOS > S0.TXT
VER >> S0.TXT
ECHO. | DATE >> S0.TXT
ECHO. | TIME >> S0.TXT
MEM /C >> S0.TXT
CLS
ECHO ======================================================
ECHO  TAPE TEST (real DOS)
ECHO  1. Tape loaded, drive switched on and ON-LINE.
ECHO  2. Stand by the drive's power switch.
ECHO  Steps 1-2 only read. Step 3 asks before writing.
ECHO ======================================================
PAUSE

ECHO.
ECHO [1/7] Rewind - commands only, no data transfer
%T%\TPOS.COM TAPE0: /BOT > S1.TXT
TYPE S1.TXT
PAUSE

ECHO.
ECHO [2/7] Read first file - DMA READ test (about 1 min if tape is blank)
%T%\TDUMP.COM TAPE0:/BOT/FILES:1 C:\TAPETEST\S2DUMP.TXT > S2.TXT
TYPE S2.TXT
ECHO Dump saved to C:\TAPETEST\S2DUMP.TXT:
DIR S2DUMP.TXT | FIND "S2DUMP"
PAUSE

ECHO.
ECHO [3/7] WRITE TEST - ERASES THE START OF THIS TAPE.
ECHO       The reel needs its write-enable ring fitted.
ECHO       If nothing happens for 2 minutes, press Ctrl+C.
CHOICE /C:YN Write the 32 KB test file to tape
IF ERRORLEVEL 2 GOTO NOWRITE
ECHO Y| %T%\TBACKUP.COM C:\TAPETEST\TEST.BIN TAPE0: > S3.TXT
IF ERRORLEVEL 1 ECHO *** TBACKUP returned errorlevel 1 or higher >> S3.TXT
TYPE S3.TXT
PAUSE

ECHO.
ECHO [4/7] Tape directory - DMA READ of what was written
%T%\TDIR.COM TAPE0: > S4.TXT
TYPE S4.TXT
PAUSE

ECHO.
ECHO [5/7] Restore from tape and compare byte-for-byte
MOVE TEST.BIN TEST.ORG > NUL
%T%\TRESTORE.COM TAPE0: C:\TAPETEST\TEST.BIN > S5.TXT
TYPE S5.TXT
IF NOT EXIST TEST.BIN ECHO *** TEST.BIN was NOT restored > S5FC.TXT
IF EXIST TEST.BIN FC /B TEST.ORG TEST.BIN > S5FC.TXT
TYPE S5FC.TXT
PAUSE

ECHO.
ECHO [6/7] Raw dump of the first file now on tape
%T%\TDUMP.COM TAPE0:/BOT/FILES:1 C:\TAPETEST\S6DUMP.TXT > S6.TXT
TYPE S6.TXT
PAUSE
GOTO REWIND

:NOWRITE
ECHO Write test skipped. > S3.TXT

:REWIND
ECHO.
ECHO [7/7] Rewind
%T%\TPOS.COM TAPE0: /BOT > S7.TXT
TYPE S7.TXT
ECHO. | TIME >> S7.TXT
ECHO.
ECHO ======================================================
ECHO  Finished. Results are in C:\TAPETEST.
ECHO  Press Ctrl+Alt+Del to reboot into Linux.
ECHO ======================================================
