# file-digest-kit

A read-only Python CLI that generates SHA-256 manifests for local directories.

## Usage

Requires Python 3.9+; no third-party packages.

```sh
python3 main.py examples
```

Skips symlinks, .git, and __pycache__. Reads files in 1 MiB blocks and prints sorted relative paths. This is not a security boundary for untrusted directories or a filesystem snapshot; do not modify files while scanning. Redirect output outside the scanned directory.

## Tests

```sh
python3 -m unittest discover -v
```

## History disclosure

This project was created on November 27, 2026. Its earlier calendar commits are synthetic and backdated for a contribution-calendar experiment; they do not represent development performed on those dates. Actual project implementation is committed with its creation date.
