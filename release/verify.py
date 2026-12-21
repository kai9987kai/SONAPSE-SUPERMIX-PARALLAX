"""Verify the v1 research payload in a checkout or in the exact release ZIP.

Only the Python standard library is required. No code inside the payload runs.
"""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "0d365747211159b4a4184c3033efb6466cfab8989a537053448fff04ef15d5d2"
INDEX = "346e1954ea1e5316e55fd541808a47304a1cb1c3d7ad7b22f400df2d62e76090"
COUNT = 8867


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def check(read):
    index = read("SHA256SUMS")
    require(sha256(index).hexdigest() == INDEX, "Changed SHA256SUMS")
    files = {}
    for line in index.decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        require(name not in files, f"Duplicate path {name}")
        files[name] = digest
    require(len(files) == COUNT, "Incomplete release inventory")
    for name, digest in files.items():
        require(sha256(read(name)).hexdigest() == digest, f"Changed file {name}")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, help="Verify a downloaded ZIP instead of the checkout")
    args = parser.parse_args()
    if args.zip:
        require(sha256(args.zip.read_bytes()).hexdigest() == ARCHIVE, "Changed v1 archive")
        with ZipFile(args.zip) as archive:
            files = check(archive.read)
            names = archive.namelist()
            require(len(names) == COUNT + 1 and set(names) == set(files) | {"SHA256SUMS"},
                    "Unexpected ZIP contents")
        print(f"Archive SHA-256 {ARCHIVE}")
    else:
        def local(name):
            path = ROOT / name
            require(path.resolve().is_relative_to(ROOT) and not path.is_symlink(),
                    f"Unexpected link {name}")
            return path.read_bytes()
        check(local)
    print(f"Verified all {COUNT:,} PARALLAX v1 payload files.")


if __name__ == "__main__":
    main()
