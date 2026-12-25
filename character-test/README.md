# HEA one-character appearance test

A small Android sandbox for Amy's clothing color, using six supplied still scenes from **Happily Ever After: Rethought v0.7.0** and its Ren'Py 8.5.3 runtime.

The test offers Original, Teal, Blue, and Crimson presets, a hue slider, color strength, original comparison, a focus view, and previous/next scene controls. A bounded hue shader changes the purple garment while retaining the image's shading. Preferences persist between launches.

## Try the Android build

Install `HEA_Character_Test_v0.1.0.apk` and open **HEA Character Test**. It uses application ID `escovic.games.hea.r.charactertest`, so it installs alongside the original game. This build contains the ARM64 runtime and six still images. Its download is approximately 30 MB.

Select **Teal**, **Blue**, or **Crimson**, try **Next**, and use **Compare original**. **Reset appearance** restores the original color. This first test covers clothing color in these six views.

The APK is a standalone test. The source add-on below provides the corresponding integration for the full game's six scenes.

## Full-game add-on

Copy only `game/hea_character_test.rpy` into the full Ren'Py game's `game/` directory. A **Character Test** button opens its controls, and the chosen color is applied to scene images `v01_01-031` through `v01_01-036`. It discovers the existing image paths and does not include replacement artwork.

For Android, the script belongs in the packaged game assets; the add-on ZIP is not an Android installer. Existing Android builds without an external mod loader require a build that includes this file. Do not copy this demo's `options.rpy` or `script.rpy` into the full game.

## Build

Use the matching **Ren'Py 8.5.3 SDK**, Android SDK **Build Tools 36.0.0**, Java 21, and Python 3. The helper reads only selected APK members over HTTP; it does not download the 1.6 GB story/media package.

```sh
python3 tools/index_release.py \
  --url https://github.com/iammax711-stack/HEA-Character-Mod/releases/download/Gametest/Kimochi.hea-v0.7.0-Android.apk \
  --size 1597128187 --output build/original-index.json
python3 tools/prepare_runtime.py --index build/original-index.json --cache build/runtime
/path/to/renpy-8.5.3-sdk/renpy.sh "$PWD" compile
python3 tools/build_test_apk.py \
  --cache build/runtime --tools /path/to/android-build-tools \
  --private ../private-hea-signing \
  --output dist/HEA_Character_Test_v0.1.0.apk
```

Keep the signing directory for future builds of this test application. Artwork, APKs, runtime caches, and signing material are excluded from the source commit.

## Validation

- Ren'Py 8.5.3 lint and script compilation passed.
- Headless checks passed for presets, slider values, six image hooks, scene navigation, resolution-aware focus crops, and reset.
- Eighteen EGL/OpenGL render checks passed: three color presets on six scenes. A zero-strength effect preserved original pixels; sampled skin/background pixels stayed unchanged.
- Android Build Tools verified v1, v2, and v3 APK signatures and ZIP alignment. `aapt` confirmed the separate application ID, launcher label, and ARM64 architecture.
- Windowed automated UI testing could not finish in the execution environment. Android installation and launch still need a device test.

To repeat the headless checks:

```sh
/path/to/renpy-8.5.3-sdk/renpy.sh "$PWD" hea-check
python3 -m pip install moderngl pillow numpy
python3 tools/check_shader.py
```

`game/test_character.rpy` is for development and is excluded from the APK. The OpenGL checker uses a headless EGL context. The full interactive suite can run on a machine with a working display using `renpy.sh "$PWD" test hea_character`.
