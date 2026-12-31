"""Opt-in coaching preferences. No network, essay text or free-form notes."""

import argparse
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile

OPTIONS = ("one-question", "evidence-first", "challenge-first", "brief-feedback")
ROOT = Path.home() / ".writing-coach"
ID = re.compile("[0-9a-f]{16}")


def validate(data):
    if not isinstance(data, dict) or not data.keys() <= set(OPTIONS):
        raise ValueError
    for row in data.values():
        if not isinstance(row, dict) or set(row) != {"pieces", "active"}:
            raise ValueError
        ids = row["pieces"]
        if (type(row["active"]) is not bool or not isinstance(ids, list)
                or not all(isinstance(i, str) and ID.fullmatch(i) for i in ids)
                or len(set(ids)) != len(ids) or len(ids) > 3
                or (row["active"] and len(ids) != 3)):
            raise ValueError


def update(data, action, option, piece):
    if action in ("dispute", "revoke"):
        if option not in data:
            raise ValueError
        data.pop(option)
    elif action == "support":
        row = data.setdefault(option, {"pieces": [], "active": False})
        if piece not in row["pieces"] and len(row["pieces"]) < 3:
            row["pieces"].append(piece)
    elif action == "approve":
        if option not in data or len(data[option]["pieces"]) != 3:
            raise ValueError
        data[option]["active"] = True
    validate(data)
    return {key: {"supports": len(r["pieces"]),
                  "status": "active" if r["active"] else
                  "candidate" if len(r["pieces"]) == 3 else "collecting"}
            for key, r in data.items()}


def run(args):
    if args.action == "id":
        return secrets.token_hex(8)
    if not args.profile or not ID.fullmatch(args.profile):
        raise ValueError
    if args.action == "support" and not ID.fullmatch(args.piece):
        raise ValueError
    import fcntl
    ROOT.mkdir(mode=0o700, exist_ok=True)
    if ROOT.is_symlink() or ROOT.stat().st_uid != os.getuid() or ROOT.stat().st_mode & 0o077:
        raise ValueError
    path = ROOT / (args.profile + ".json")
    with ROOT.joinpath(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.is_symlink() or (path.exists() and path.stat().st_mode & 0o077):
            raise ValueError
        if not path.exists() and args.action != "support":
            raise FileNotFoundError
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        validate(data)
        report = update(data, args.action, getattr(args, "option", None),
                        getattr(args, "piece", None))
        if args.action != "show":
            with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, delete=False) as f:
                json.dump(data, f, sort_keys=True)
            os.replace(f.name, path)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("id")
    for name in ("show", "support", "approve", "dispute", "revoke"):
        cmd = commands.add_parser(name)
        cmd.add_argument("profile")
        if name != "show":
            cmd.add_argument("option", choices=OPTIONS)
        if name == "support":
            cmd.add_argument("piece")
    try:
        print(json.dumps(run(parser.parse_args())))
    except FileNotFoundError:
        print("Profile not found. No change confirmed.", file=sys.stderr)
        return 2
    except (ImportError, ValueError, OSError):
        print("Preferences unavailable. Check OS, permissions, IDs and support count.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
