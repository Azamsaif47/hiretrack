import argparse
import hashlib
import json
from pathlib import Path


def digest_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def manifest(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("input must be a directory")
    records = []
    def walk(directory):
        for path in sorted(directory.iterdir()):
            if path.is_symlink() or path.name in {".git", "__pycache__"}:
                continue
            if path.is_dir():
                walk(path)
            elif path.is_file():
                records.append({"path": path.relative_to(root).as_posix(),
                                "sha256": digest_file(path)})
    walk(root)
    return sorted(records, key=lambda record: record["path"])


def main():
    parser = argparse.ArgumentParser(description="Print a deterministic SHA-256 directory manifest as JSON.")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        records = manifest(args.directory)
    except (OSError, ValueError) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(records, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
