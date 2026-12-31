"""Compare Python environment reads to a flat dotenv template, offline."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import sys

KEY = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist", ".agents"}


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError
    return path.read_text(encoding="utf-8-sig")


def template(path):
    keys, duplicates = set(), set()
    for line in read(path).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=", line)
        if not match:
            raise ValueError
        key = match[1]
        if key in keys:
            duplicates.add(key)
        keys.add(key)
    return keys, sorted(duplicates)


def dotted(node, names):
    if isinstance(node, ast.Name):
        return names.get(node.id, "")
    if isinstance(node, ast.Attribute):
        return dotted(node.value, names) + "." + node.attr
    return ""


def reads(tree):
    names = {"os": "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                if item.name == "os":
                    names[item.asname or "os"] = "os"
        if isinstance(node, ast.ImportFrom) and node.module == "os" and not node.level:
            for item in node.names:
                names[item.asname or item.name] = "os." + item.name
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
            if dotted(node.value, names) == "os.environ":
                yield node, node.slice, "index"
        elif isinstance(node, ast.Call) and dotted(node.func, names) in ("os.getenv", "os.environ.get"):
            key = node.args[0] if node.args else next(
                (k.value for k in node.keywords if k.arg == "key"), None)
            yield node, key, "get"


def abort(error):
    raise error


def audit(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError
    keys, duplicates = template(root / ".env.example")
    missing, unresolved = [], []
    count = 0
    for folder, dirs, files in os.walk(root, onerror=abort):
        base = Path(folder)
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not (base / d).is_symlink())
        for name in sorted(files):
            path = base / name
            if not name.endswith(".py") or path.is_symlink():
                continue
            count += 1
            tree = ast.parse(read(path))
            for node, key, kind in reads(tree):
                loc = dict(file=path.relative_to(root).as_posix(), line=node.lineno, access=kind)
                if not (isinstance(key, ast.Constant) and isinstance(key.value, str)
                        and KEY.fullmatch(key.value)):
                    unresolved.append(loc)
                elif key.value not in keys:
                    missing.append(dict(key=key.value, **loc))
    if not count:
        raise ValueError
    order = lambda row: (row["file"], row["line"], row.get("key", ""), row["access"])
    return dict(files=count, missing=sorted(missing, key=order),
                duplicates=duplicates, unresolved=sorted(unresolved, key=order))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--stub", action="store_true", help="print only missing KEY= lines")
    args = parser.parse_args()
    try:
        report = audit(args.root)
    except (OSError, ValueError, SyntaxError, RecursionError, OverflowError):
        print("Cannot scan. Check .env.example, Python syntax, UTF-8, file sizes and paths.",
              file=sys.stderr)
        return 2
    if args.stub:
        for key in sorted({row["key"] for row in report["missing"]}):
            print(key + "=")
    else:
        print(json.dumps(report, indent=2))
    return int(any(report[k] for k in ("missing", "duplicates", "unresolved")))


if __name__ == "__main__":
    sys.exit(main())
