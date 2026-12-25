"""Materialize only the runtime and six supplied, non-explicit test frames."""

from pathlib import Path
import argparse
import shutil
import zlib

from remote_apk import RemoteAPK


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--uploads", type=Path)
    args = parser.parse_args()
    apk = RemoteAPK(args.index, args.cache)
    names = []
    for name, entry in apk.files.items():
        if (
            name in {"classes.dex", "classes2.dex", "resources.arsc", "AndroidManifest.xml", "assets/private.mp3", "assets/x-android.json", "assets/android-presplash.jpg", "assets/android-downloading.jpg"}
            or name == "lib/arm64-v8a/librenpython.so"
            or name.startswith("res/")
            or name.startswith("assets/x-renpy/")
        ):
            names.append(name)
        elif any(name.endswith(f"/x-v01_01-{number:03}.webp") for number in range(31, 37)):
            names.append(name)
        else:
            continue
        if args.uploads:
            source = args.uploads / Path(name).name
            if source.exists():
                data = source.read_bytes()
                if len(data) == entry["size"] and zlib.crc32(data) == entry["crc32"]:
                    destination = args.cache.joinpath(*Path(name).parts)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(data)
    apk.prefetch(names)
    for name in names:
        apk.read(name)
    project = Path(__file__).resolve().parents[1]
    images = project / "game" / "images"
    images.mkdir(parents=True, exist_ok=True)
    for number in range(31, 37):
        source = next(name for name in names if name.endswith(f"/x-v01_01-{number:03}.webp"))
        (images / f"v01_01-{number:03}.webp").write_bytes(apk.read(source))
    total = sum(apk.files[name]["compressed_size"] for name in names)
    print(f"Runtime prepared: {len(names)} files, {total:,} compressed bytes", flush=True)


if __name__ == "__main__":
    main()
