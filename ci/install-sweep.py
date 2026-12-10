#!/usr/bin/env python3
"""Split bucket manifests into stable shards for the weekly install sweep."""
import argparse
import hashlib
import json
from pathlib import Path

INSTALL_KEYS = {
    "installer",
    "pre_install",
    "post_install",
    "uninstaller",
    "pre_uninstall",
    "post_uninstall",
    "innosetup",
}


def has_install_logic(value):
    if isinstance(value, dict):
        if INSTALL_KEYS & value.keys():
            return True
        return any(has_install_logic(child) for child in value.values())
    if isinstance(value, list):
        return any(has_install_logic(child) for child in value)
    return False


def load_skip(path):
    if not path.exists():
        return set()
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bucket", default="bucket")
    parser.add_argument("--skip-file", default="ci/install-check-skip.txt")
    parser.add_argument("--shards", type=int, default=12)
    parser.add_argument("--only", default="", help="comma-separated manifest names")
    args = parser.parse_args()

    only = {name.strip() for name in args.only.split(",") if name.strip()}
    skip = load_skip(Path(args.skip_file))
    shards = [[] for _ in range(max(1, args.shards))]

    for path in sorted(Path(args.bucket).glob("*.json")):
        name = path.stem
        if name in skip:
            continue
        if only and name not in only:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            mode = "install"  # let the runner report the parse failure
        else:
            mode = "install" if has_install_logic(data) else "download"
        index = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) % len(shards)
        shards[index].append({"name": name, "mode": mode})

    result = [
        {"index": i, "manifests": manifests}
        for i, manifests in enumerate(shards)
        if manifests
    ]
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
