"""Check the portrait assets with Python alone. Fetch the full-size GLB on request."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import urllib.request

SOURCE = Path(__file__).resolve().parent
AVATAR = SOURCE.parent / "Avatar"
MODEL_URL = "https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai.glb"


def record(name):
    return json.loads((SOURCE / "checks" / name).read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def check_file(path, expected):
    if digest(path) != expected:
        raise ValueError(f"SHA-256 mismatch for {path}")


def fetch_model(path, expected):
    """Verify the temporary file before installing. Leave existing work intact."""
    if path.exists():
        check_file(path, expected)
        return
    print("Downloading Kai.glb from the v1.0.0 release...", flush=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        incoming = Path(tmp) / path.name
        with urllib.request.urlopen(MODEL_URL, timeout=120) as src, incoming.open("wb") as out:
            shutil.copyfileobj(src, out)
        check_file(incoming, expected)
        # Both paths are on the same volume. A file created concurrently wins.
        path.hardlink_to(incoming)


def verify(fetch=False, candidate=False):
    assets = record("delivery-sha256.json")
    for movie in record("videos.json").values():
        if movie["model"] != assets["Kai.glb"]:
            raise ValueError("The movie was rendered from a different GLB")
        name = Path(movie["file"]).relative_to("Avatar").as_posix()
        assets[name] = movie["sha256"]
    if fetch:
        fetch_model(AVATAR / "Kai.glb", assets["Kai.glb"])
    count = 0
    for name, expected in assets.items():
        path = AVATAR / name
        if name == "Kai.glb" and not path.exists() and not fetch:
            print("Optional Kai.glb absent. Use --fetch-model for the animation tools.")
            continue
        check_file(path, expected)
        count += 1
    print(f"Verified {count} files in Avatar against the release checksums.")
    if candidate:
        for ext in ("glb", "html"):
            check_file(SOURCE / "cache" / f"candidate.{ext}", assets[f"Kai.{ext}"])
        print("The rebuilt model and viewer match the release byte for byte.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-model", action="store_true",
                        help="Install the original GLB in Avatar if it is missing")
    parser.add_argument("--candidate", action="store_true",
                        help="Also compare the two local build outputs with the release")
    args = parser.parse_args()
    try:
        verify(args.fetch_model, args.candidate)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
