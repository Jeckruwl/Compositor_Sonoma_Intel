#!/usr/bin/env python3
"""Read a macOS .ips crash report and print the part that says what happened.

Usage: python3 scripts/crash-report.py ~/Library/Logs/DiagnosticReports/Compositor-....ips
       python3 scripts/crash-report.py            (uses the newest Compositor report)
"""
import glob
import json
import os
import sys


def newest():
    pats = [
        os.path.expanduser("~/Library/Logs/DiagnosticReports/Compositor*.ips"),
        "/Library/Logs/DiagnosticReports/Compositor*.ips",
        os.path.expanduser("~/Library/Logs/DiagnosticReports/Retired/Compositor*.ips"),
    ]
    files = [f for p in pats for f in glob.glob(p)]
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def load(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    # An .ips file is one JSON header line, then the report body.
    first, _, rest = text.partition("\n")
    try:
        header = json.loads(first)
    except json.JSONDecodeError:
        return {}, {}
    try:
        body = json.loads(rest)
    except json.JSONDecodeError:
        return header, {}
    return header, body


def frames(thread, images, limit=18):
    out = []
    for i, frame in enumerate(thread.get("frames", [])[:limit]):
        image = ""
        idx = frame.get("imageIndex")
        if isinstance(idx, int) and 0 <= idx < len(images):
            image = images[idx].get("name") or os.path.basename(images[idx].get("path", ""))
        symbol = frame.get("symbol") or "?"
        where = frame.get("symbolLocation")
        extra = " + %s" % where if where is not None else ""
        source = frame.get("sourceFile")
        if source:
            extra += "  (%s:%s)" % (os.path.basename(source), frame.get("sourceLine"))
        out.append("%2d  %-28s %s%s" % (i, image, symbol, extra))
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else newest()
    if not path or not os.path.exists(path):
        print("Nessun report di Compositor trovato in ~/Library/Logs/DiagnosticReports/.")
        print("Se l'app è ancora viva ma si comporta male, guarda il log unificato:")
        print("  log show --predicate 'process == \"Compositor\"' --last 10m | tail -60")
        return 1

    header, body = load(path)
    print("report : %s" % path)
    print("app    : %s" % header.get("app_name", "?"))
    print("quando : %s" % header.get("timestamp", "?"))
    print("sistema: %s" % (body.get("osVersion", {}) or {}).get("train", header.get("os_version", "?")))

    exc = body.get("exception", {}) or {}
    print("\nECCEZIONE: %s  signal=%s  %s" % (
        exc.get("type", "?"), exc.get("signal", "?"), exc.get("subtype", "")))

    term = body.get("termination", {}) or {}
    if term:
        reason = "; ".join(term.get("reasons", []) or [])
        print("TERMINAZIONE: code=%s flags=%s %s" % (
            term.get("code"), term.get("flags"), reason))

    asi = body.get("asi", {}) or {}
    if asi:
        print("ASI: %s" % json.dumps(asi, ensure_ascii=False)[:400])

    images = body.get("usedImages", []) or []
    threads = body.get("threads", []) or []
    fault = body.get("faultingThread", 0)
    print("\nTHREAD %s (quello che è caduto):" % fault)
    if 0 <= fault < len(threads):
        for line in frames(threads[fault], images):
            print("  " + line)
    print()
    # The thread that was doing the work is often not the faulting one.
    for i, thread in enumerate(threads):
        if i == fault:
            continue
        name = thread.get("name") or thread.get("queue") or ""
        if thread.get("triggered") or "Main" in str(name):
            print("THREAD %d (%s):" % (i, name or "main"))
            for line in frames(thread, images, limit=12):
                print("  " + line)
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
