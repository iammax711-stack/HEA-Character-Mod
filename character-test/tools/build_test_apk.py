"""Package and sign the small ARM64 test using the supplied game's runtime."""

import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import zipfile

from patch_manifest import patch_manifest, patch_resource_package


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--tools", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    unsigned = args.output.with_suffix(".unsigned.apk")
    aligned = args.output.with_suffix(".aligned.apk")
    package = "escovic.games.hea.r.charactertest"
    with zipfile.ZipFile(unsigned, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as apk:
        for path in sorted(args.cache.rglob("*")):
            if not path.is_file():
                continue
            name = path.relative_to(args.cache).as_posix()
            # Story scenes are deliberately limited to the six test images below.
            if name.startswith("assets/x-game/"):
                continue
            data = path.read_bytes()
            if name == "AndroidManifest.xml":
                data = patch_manifest(data, package)
            elif name == "resources.arsc":
                data = patch_resource_package(data, package)
            elif name == "assets/x-android.json":
                settings = json.loads(data)
                settings.update(package=package, name="HEA Character Test", icon_name="HEA Test", version="0.1.0", numeric_version=1, permissions=[])
                data = json.dumps(settings, indent=2).encode()
            # The runtime unpacks this gzip tar directly, so avoid ZIP recompression.
            compression = zipfile.ZIP_STORED if name in {"assets/private.mp3", "resources.arsc"} else zipfile.ZIP_DEFLATED
            apk.writestr(name, data, compress_type=compression)
        for name in ("hea_character_test", "options", "script"):
            source = project / "game" / (name + ".rpyc")
            if not source.exists():
                raise RuntimeError("Run Ren'Py compile/lint before building the APK.")
            apk.writestr("assets/x-game/x-" + source.name, source.read_bytes())
        for source in sorted((project / "game" / "images").glob("*.webp")):
            apk.writestr("assets/x-game/x-images/x-" + source.name, source.read_bytes(), compress_type=zipfile.ZIP_STORED)
        apk.writestr("assets/x-game/x-script_version.txt", "(8, 5, 3)\n")
        apk.writestr("assets/x-game/x-TEST-INFO.txt", "HEA Character Test 0.1.0\nOne character, six still frames, clothing color controls.\n")
    subprocess.run([str(args.tools / "zipalign"), "-P", "16", "-f", "4", str(unsigned), str(aligned)], check=True)
    args.private.mkdir(parents=True, exist_ok=True)
    args.private.chmod(0o700)
    key = args.private / "hea-character-test.jks"
    password_file = args.private / "signing-password.txt"
    if not key.exists():
        password_file.write_text(secrets.token_urlsafe(32))
        password_file.chmod(0o600)
        env = os.environ.copy()
        env["HEA_TEST_SIGNING_PASSWORD"] = password_file.read_text()
        subprocess.run([
            "keytool", "-genkeypair", "-keystore", str(key), "-alias", "hea-character-test",
            "-storepass:env", "HEA_TEST_SIGNING_PASSWORD", "-keypass:env", "HEA_TEST_SIGNING_PASSWORD",
            "-keyalg", "RSA", "-keysize", "3072", "-validity", "3650",
            "-dname", "CN=HEA Character Test, OU=Local Prototype, O=HEA Character Test, C=US",
        ], env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        key.chmod(0o600)
    signing_env = os.environ.copy()
    signing_env["HEA_TEST_SIGNING_PASSWORD"] = password_file.read_text()
    subprocess.run([
        str(args.tools / "apksigner"), "sign", "--ks", str(key),
        "--ks-pass", "env:HEA_TEST_SIGNING_PASSWORD", "--key-pass", "env:HEA_TEST_SIGNING_PASSWORD",
        "--ks-key-alias", "hea-character-test", "--out", str(args.output), str(aligned),
    ], check=True, env=signing_env)
    subprocess.run([str(args.tools / "apksigner"), "verify", "--verbose", str(args.output)], check=True)
    subprocess.run([str(args.tools / "zipalign"), "-c", "-P", "16", "4", str(args.output)], check=True)
    unsigned.unlink()
    aligned.unlink()
    print("Built", args.output.name, args.output.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
