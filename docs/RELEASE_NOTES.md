# ContentStudio v0.1.0

ContentStudio is a local short-video review workflow. This release takes a judge from an authored source fixture through hook selection and storyboard approval to an FFmpeg preview bound to that approval.

## Run the release

Use Windows with PowerShell, Python 3.11, uv, FFmpeg, and FFprobe on your PATH. The first sync downloads the locked dependencies. Extract `ContentStudio-v0.1.0.zip`, open PowerShell in the extracted `ContentStudio-v0.1.0` folder, and run the two commands below.

```powershell
uv sync --locked --python 3.11
uv run --locked --python 3.11 python -m scripts.spec002_walkthrough --output-dir judge.local.preview
```

Enter `y` at the hook and storyboard prompts after reviewing the displayed choices. When the CLI prints **Approved preview**, open `judge.local.preview/demo.mp4`. The clip runs for 36 seconds at 1080 × 1920. It contains animated captions and synthetic audio. The preview’s two JSON sidecars contain word timings and hashes for the storyboard, source snapshot, and MP4.

## Release assets

| File | Purpose |
| --- | --- |
| `ContentStudio-v0.1.0.zip` | Runnable source package with the fixture, uv lockfile, README, and Codex Evidence Pack. |
| `demo.mp4` | Optional standalone example for a quick look at the authored preview. Run the walkthrough to reproduce the approval and generate its sidecars. |
| `SHA256SUMS.txt` | Checksums for the accompanying release files. |

On Windows, compare the archive’s checksum with `SHA256SUMS.txt` using `Get-FileHash -Algorithm SHA256 .\ContentStudio-v0.1.0.zip`.

## Rebuild the source package

From the root of a Git checkout, pass an explicit reviewed commit to the packaging script.

```powershell
.\scripts\package_release.ps1 -Revision <commit>
```

The script writes the ZIP to `dist` and packages the committed tree referenced by that revision. Existing archives are protected from overwrite. The sample MP4 is generated separately by the walkthrough.

[Judge walkthrough](../README.md#run-the-judge-walkthrough) · [Codex Evidence Pack](codex-evidence/README.md) · [Goldfish verification](codex-evidence/sessions/2026-12-19-worker-3-goldfish.md)
