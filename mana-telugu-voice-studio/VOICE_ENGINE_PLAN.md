# Mana Telugu Voice Studio — Neural Voice & Social Style Plan

Updated: 2026-12-10

## Product decisions

- Support both social-media style research and user/consenting-speaker voice references.
- Keep the APK small. Download neural voice packs only after the user chooses them; verify checksums and retain packs for offline use.
- No ads, paid API, coins, subscription, or mandatory cloud account.
- Public Reels/YouTube clips are research references for broad delivery traits (pace, pauses, energy, narration structure). Do not download/repackage creator audio or imitate a recognisable creator/celebrity voice.
- Voice cloning is allowed only for the user's own voice or a speaker who has explicitly consented. Keep reference audio local by default, provide delete controls, and never upload it silently.

## Research findings

### 1. Android engine direction: sherpa-onnx

Use the official sherpa-onnx Android/Kotlin API as the first integration candidate, with voice packs stored outside the APK. The upstream project supports Android and offline TTS; its code is Apache-2.0. Each model's own license must still be checked.

- https://github.com/k2-fsa/sherpa-onnx
- https://k2-fsa.github.io/sherpa/onnx/android/index.html
- https://k2-fsa.github.io/sherpa/onnx/tts/apk.html

### 2. Telugu starter voices: Piper te_IN

Akasavani documents three downloadable Piper Telugu voices (Padmavathi, Venkatesh, Maya), approximately 63 MB each, with offline use after download. This is a practical first test pack, not a claim that the voices sound identical to human actors. The cited project says its Telugu voice training data is CC-BY-4.0; verify each model card and attribution before redistribution.

- https://github.com/vvsnmurthy3758/akasavani
- https://huggingface.co/rhasspy/piper-voices

### 3. Small multilingual candidate: Mithi v1 Edge

Mithi v1 Edge lists Telugu and English, ten named voices (five male/five female), approximately 39 MB of weights plus tokenizer files, and Apache-2.0. It also states that emotion/intonation are flatter than natural speech and that it has no published human listening evaluation. Its published quick-start is Python/PyTorch; the repository lists ONNX assets for a browser demo, but a verified Android-native inference path has not yet been established. Do not wire it into the APK until an Android inference test succeeds.

- https://huggingface.co/Oomni/mithi-v1-edge

Mithi Tiny is smaller (under 10 MB) but only has two voices and the same expressiveness caveat:
- https://huggingface.co/Oomni/mithi-tiny

### 4. Voice cloning

HayaiTTS demonstrates Android recording/file-import and reference-audio cloning using sherpa-onnx ZipVoice/Pocket model families. However, the currently documented cloning catalog does not establish a Telugu-capable cloning model. Therefore, add the recording-import/consent/profile UI separately, but do not advertise Telugu voice cloning as working until a Telugu model is verified on the target Android device.

- https://github.com/HayaiApp/HayaiTTS
- https://github.com/praxelhq/praxy
- https://huggingface.co/ai4bharat/IndicF5

Praxy documents Telugu, English, code-mix and voice-prompt workflows, but its documented serving setup is not yet a proven fully-offline Android implementation. IndicF5 is a possible later quality experiment; verify model access terms, compute requirements, and phone performance before selection.

## Proposed implementation sequence

1. Add a Neural Voices screen with pack catalogue, download progress, storage size, checksum validation, delete/re-download, and offline status.
2. Integrate sherpa-onnx on Android and test one Telugu Piper voice plus one English voice on the actual phone. Keep Android system TTS as fallback.
3. Add sentence-level language routing so Telugu sentences use Telugu voices and English sentences use English voices; code-mixed lines are split carefully at language boundaries where possible.
4. Add voice reference import/recording with consent confirmation, exact transcript entry, local-only storage, playback preview, and delete controls. Enable synthesis only for verified compatible model packs.
5. Add social-style presets as performance controls: cinematic, storyteller, news, friendly, comedy, calm, emotional, energetic. These describe general delivery patterns; they are not copied voices. True emotional acting requires a model that supports it, not just pitch/rate changes.
6. Add MP3/WAV export only after local synthesis and long-file memory use are tested.

## Acceptance tests before release

- Telugu script, English, Roman Telugu, and Telugu-English mixed TXT files.
- Male/female voice pack audition and switching.
- Long TXT playback without loading the entire generated waveform into memory.
- Offline playback after one-time model download.
- Seek, pause/resume, last-position restore, and export.
- No audio/network upload during local synthesis; reference audio can be deleted.
- Test CPU speed, memory use, battery and heat on the actual Android phone.
- Include each model's attribution and license in the voice-pack details.
