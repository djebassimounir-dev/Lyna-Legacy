"""Freeze a protocol (fingerprints + configuration + timestamp), verify it, and run it once."""
import hashlib, json, os, platform, sys, time, datetime


class FrozenProtocolError(RuntimeError):
    """Raised when a frozen file changed, or when a one-shot run was already done."""


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def freeze(files, config=None, out="protocol_frozen.json", note=""):
    """Write a freeze record: SHA-256 of every file, the configuration, a UTC timestamp, and the Python version.

    Do this BEFORE looking at any model performance. Upload the record (and the files) to a public archive so the
    order of events can be checked by others.
    """
    rec = {
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "python": platform.python_version(),
        "files": {os.path.basename(p): sha256_file(p) for p in files},
        "paths": {os.path.basename(p): os.path.abspath(p) for p in files},
        "config": config or {},
        "note": note,
    }
    names = [os.path.basename(p) for p in files]
    if len(set(names)) != len(names):
        raise ValueError("file names must be unique (they are the keys of the record)")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2, ensure_ascii=False, default=str)
    return rec


def verify(frozen_json, files=None):
    """Recompute the fingerprints; raise FrozenProtocolError listing every file that changed or disappeared."""
    with open(frozen_json, encoding="utf-8") as f:
        rec = json.load(f)
    paths = {os.path.basename(p): p for p in files} if files else rec["paths"]
    bad = []
    for name, expected in rec["files"].items():
        p = paths.get(name)
        if p is None or not os.path.exists(p):
            bad.append(f"{name}: file not found")
        elif sha256_file(p) != expected:
            bad.append(f"{name}: fingerprint differs from the freeze")
    if bad:
        raise FrozenProtocolError("The protocol changed since the freeze:\n  " + "\n  ".join(bad))
    return rec


def run_once(frozen_json, outdir, fn, files=None, force=False):
    """Verify the freeze, refuse a second run (unless force=True, which is logged), run fn(), journal the run.

    `fn` should compute and WRITE all results under `outdir`. The journal `outdir/journal.jsonl` is what proves
    that the test ran once, after the freeze.
    """
    verify(frozen_json, files)
    os.makedirs(outdir, exist_ok=True)
    journal = os.path.join(outdir, "journal.jsonl")
    if os.path.exists(journal) and os.path.getsize(journal) > 0 and not force:
        raise FrozenProtocolError(f"Results already exist in {outdir}/: a second run is refused (force=True is logged).")
    t0 = time.time()
    result = fn()
    entry = {"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "forced": bool(force),
             "seconds": round(time.time() - t0, 1)}
    with open(journal, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return result
