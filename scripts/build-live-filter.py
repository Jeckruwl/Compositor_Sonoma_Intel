#!/usr/bin/env python3
"""A live, readable view of an xcodebuild run: which file is compiling right now,
errors the moment they appear, a heartbeat while the compiler is quiet, and — if
the compiler itself dies — the file it was working on.

Reads xcodebuild's output on stdin; `tee` still writes the complete log.
"""
import os
import re
import select
import sys
import time

T0 = time.time()
RED, YEL, GRN, CYA, DIM, OFF = (
    "\033[31m", "\033[33m", "\033[32m", "\033[36m", "\033[2m", "\033[0m")
if not sys.stdout.isatty():
    RED = YEL = GRN = CYA = DIM = OFF = ""

SWIFT = re.compile(r"([A-Za-z0-9_+@-]+\.swift)\b")
PRIMARY = re.compile(r"-primary-file\s+(\S+\.swift)")
seen = set()
errors = 0
warnings = 0
last = None
in_dump = 0
crashed = False


def clock():
    s = int(time.time() - T0)
    return "%02d:%02d" % (s // 60, s % 60)


def emit(text):
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def handle(raw):
    global warnings, errors, last, in_dump, crashed
    line = raw.rstrip("\n")

    # A compiler crash prints a "Stack dump" whose "Program arguments" line names the
    # -primary-file it was working on. That name is the answer to "which file?".
    if in_dump:
        if "Program arguments" in line or (in_dump == 1 and line.strip()):
            m = PRIMARY.search(line)
            if m:
                crashed = True
                emit("\n  %s‼ IL COMPILATORE È MORTO SU:%s %s" % (RED, OFF, m.group(1)))
                emit("  %s   (era il file %d-esimo del build)%s" % (DIM, len(seen), OFF))
        in_dump += 1
        if in_dump > 8:
            in_dump = 0
        return

    if "Stack dump" in line:
        in_dump = 1
        emit("\n  %s‼ stack dump del compilatore, cerco il file…%s" % (RED, OFF))
        return

    if not line.strip():
        return
    if "error:" in line:
        errors += 1
        emit("  %s✗%s %s" % (RED, OFF, line.strip()[:400]))
        return
    if "warning:" in line:
        warnings += 1
        if warnings <= 20:
            emit("  %s⚠%s %s" % (YEL, OFF, line.strip()[:240]))
        elif warnings == 21:
            emit("  %s⚠ altri warning solo nel log completo%s" % (YEL, OFF))
        return
    if "Segmentation fault" in line or "illegal instruction" in line.lower():
        crashed = True
        emit("  %s‼ %s%s" % (RED, line.strip()[:240], OFF))
        return
    if "** BUILD SUCCEEDED **" in line:
        emit("\n  %s✔ BUILD SUCCEEDED%s  %s%s · %d file Swift · %d warning%s" % (
            GRN, OFF, DIM, clock(), len(seen), warnings, OFF))
        return
    if "** BUILD FAILED **" in line:
        emit("\n  %s✗ BUILD FAILED%s  %s%s · %d file Swift · %d errori · %d warning%s" % (
            RED, OFF, DIM, clock(), len(seen), errors, warnings, OFF))
        return
    if re.search(r"\bLd\b", line):
        emit("  %s%s%s %scollegamento (link)%s" % (DIM, clock(), OFF, CYA, OFF))
        return
    found = SWIFT.findall(line)
    if found and ("Compiling" in line or "CompileSwift" in line):
        new = [f for f in found if f not in seen]
        seen.update(found)
        if new or last is None:
            last = new[0] if new else last
            label = ", ".join(new) if new else found[0]
            emit("  %s%s%s %s▸%s %s  %s%d file%s" % (
                DIM, clock(), OFF, CYA, OFF, label, DIM, len(seen), OFF))
        return


def main():
    buf = b""
    while True:
        try:
            ready, _, _ = select.select([0], [], [], 15)
        except InterruptedError:
            break
        if not ready:
            if last and not crashed:
                emit("  %s… %s ancora su %s%s" % (DIM, clock(), last, OFF))
            continue
        try:
            chunk = os.read(0, 1 << 16)
        except OSError:
            break
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            handle(raw.decode("utf-8", "replace"))
    if buf:
        handle(buf.decode("utf-8", "replace"))
    if not crashed:
        emit("  %s%s%s %d file Swift, %d errori, %d warning" % (
            DIM, clock(), OFF, len(seen), errors, warnings))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        emit("")
