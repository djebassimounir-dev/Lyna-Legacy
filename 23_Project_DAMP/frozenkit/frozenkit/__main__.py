"""Command line: python -m frozenkit freeze|verify ..."""
import argparse, json, sys
from . import freeze, verify, FrozenProtocolError

def main():
    ap = argparse.ArgumentParser(prog="frozenkit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze"); f.add_argument("files", nargs="+"); f.add_argument("--config", default=None, help="JSON file with the configuration")
    f.add_argument("--out", default="protocol_frozen.json"); f.add_argument("--note", default="")
    v = sub.add_parser("verify"); v.add_argument("record"); v.add_argument("--files", nargs="*", default=None)
    a = ap.parse_args()
    if a.cmd == "freeze":
        cfg = json.load(open(a.config, encoding="utf-8")) if a.config else {}
        rec = freeze(a.files, cfg, a.out, a.note)
        print(json.dumps(rec["files"], indent=2)); print("written:", a.out)
    else:
        try:
            verify(a.record, a.files); print("OK: all fingerprints match the freeze.")
        except FrozenProtocolError as e:
            print(e); sys.exit(1)

if __name__ == "__main__":
    main()
