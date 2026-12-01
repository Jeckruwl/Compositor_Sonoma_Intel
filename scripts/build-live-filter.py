#!/usr/bin/env python3
"""A live, readable view of an xcodebuild run: which file is compiling right now,
errors the moment they appear, and a heartbeat when the compiler goes quiet.

Reads xcodebuild's own output on stdin; the full log is still written by `tee`.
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
seen = set()
errors = 0
warnings = 0
last = None
crash = False


def clock():
    s = int(time.time() - T0)
    return "%02d:%02d" % (s // 60, s % 60)


def emit(text):
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def handle(raw):
    global warnings, errors, last, crash
    line = raw.rstrip("\n")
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
    if "Segmentation fault" in line or "signal" in line.lower():
        crash = True
        emit("  %s‼ %s%s" % (RED, line.strip()[:240], OFF))
        return
    if "** BUILD SUCCEEDED **" in line:
        emit("\n  %s✔ BUILD SUCCEEDED%s" % (GRN, OFF))
        return
    if "** BUILD FAILED **" in line:
        emit("\n  %s✗ BUILD FAILED%s" % (RED, OFF))
        return
    found = SWIFT.findall(line)
    if found and ("Compiling" in line or "CompileSwift" in line):
        for f in found:
            seen.add(f)
        last = found[0]
        more = " (+%d)" % (len(found) - 1) if len(found) > 1 else ""
        emit("  %s%s%s %s%s%s %s%s  %s%d file%s" % (
            DIM, clock(), OFF, CYA, "▸", OFF, last, more, DIM, len(seen), OFF))
        return
    if re.search(r"\bLd\b", line):
        emit("  %s%s%s %scollegamento (link)%s" % (DIM, clock(), OFF, CYA, OFF))
        return
    if "CodeSign" in line and "compositor" in line.lower():
        emit("  %s%s%s firma dell'app" % (DIM, clock(), OFF))
        return


def main():
    buf = b""
    while True:
        try:
            ready, _, _ = select.select([0], [], [], 15)
        except InterruptedError:
            break
        if not ready:
            if last:
                emit("  %s… %s ancora in compilazione: %s%s" % (DIM, clock(), last, OFF))
            else:
                emit("  %s… %s in attesa del compilatore%s" % (DIM, clock(), OFF))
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
    emit("  %s%s%s %d file Swift, %d errori, %d warning" % (
        DIM, clock(), OFF, len(seen), errors, warnings))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        emit("")
