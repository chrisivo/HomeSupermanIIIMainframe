# CLAUDE.md

Project: reviving a Qualstar 9-track tape drive driven by an ISA Pertec card in a Linux PC. See [README.md](README.md) for background and roadmap.

## Record all findings in the repo

Whenever you discover something about the hardware, software, host machine or configuration (a diagnosis, a config change, a command that works or fails, an identified part or version, the result of a tape command), write it into the applicable `.md` file in this repository in the same session. Don't leave findings only in the conversation.

- Host access, DOSEMU, the DOS drive and command results: [docs/host-and-dosemu.md](docs/host-and-dosemu.md). Add dated entries to its **Findings log**.
- Anything that changes the README's diagnosis, hardware inventory or open questions: update [README.md](README.md) too.
- Create a new file under `docs/` when a topic doesn't fit an existing one, and link it from the README.

## Keep the README current

The README is the project's front page and must always reflect the latest status. Whenever a finding changes the picture, update the README in the same session as the findings log, before committing. That includes something starting or stopping working, a suspect being ruled in or out, a part identified, a plan changing, or a step done.

Check and update these sections:
- the **Status** block at the top, with its date;
- **Next steps**: strike or remove done items, and keep the order realistic;
- the **Hardware inventory** and **Still to acquire**;
- **Known issues & diagnosis**: the current understanding, plus a one-line history entry;
- the **Roadmap** phase status and the Phase checklists;
- **Open questions / TODO**;
- **Further docs** and **Repo layout**, for any new files.

Before finishing a session that produced findings, re-read the Status block and Next steps, and confirm they still match the findings log.

## Working on the host

- SSH: `ssh chris@192.168.2.146` with passwordless sudo. Not `root@`.
- Run DOS commands with `sudo -n dosrun "CMD" ...` (see [docs/host-and-dosemu.md](docs/host-and-dosemu.md)).
- Use `DOSRUN_TIMEOUT=60` for tape commands.
- **Never run a command that moves the tape (`TPOS`, `TDUMP`, `RUNTAPE.BAT`, etc.) without the user confirming they're standing by at the drive.** The tape can spin out of control.
- Back up any config file on the host before changing it, and note the change in the docs.
