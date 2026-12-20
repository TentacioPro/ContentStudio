# ContentStudio

Short-video drafts can lose their source trail as a hook changes, a storyboard gets edited, and a preview gets rendered. ContentStudio keeps those decisions together. It scores sourced hook candidates, asks the creator to choose an angle, and produces a preview bound to the storyboard and sources the creator approved.

## Run the judge walkthrough

On Windows, install Python 3.11, uv, and an FFmpeg build that includes FFprobe. Make sure all four commands are available on your PATH. The first dependency sync needs access to the package index. The walkthrough runs locally and uses a bundled authored fixture, a temporary SQLite database, and synthetic audio. It requires no API keys, GPU, or local model.

Extract `ContentStudio-v0.1.0.zip` and open PowerShell in the `ContentStudio-v0.1.0` folder. If you have a Git checkout, open PowerShell in its root.

```powershell
uv sync --locked --python 3.11
uv run --locked --python 3.11 python -m scripts.spec002_walkthrough --output-dir judge.local.preview
```

1. Review the sourced hook, its score, and the proposed angle. Enter `y` to select it.
2. Review the four compiled beats and the edited closing line. Enter `y` to approve the displayed storyboard hash.
3. When the CLI prints **Approved preview**, open `judge.local.preview/demo.mp4`. The sidecars record timed caption words and the storyboard, source snapshot, and MP4 hashes.

Approval advances the task revision while preserving the approved storyboard hash. Press Enter to decline either confirmation. Use a new output directory for each run.

A fresh reviewer completed the first preview in 31.44 seconds after the locked sync, including both confirmations. [Goldfish verification](docs/codex-evidence/sessions/2026-12-19-worker-3-goldfish.md)

## What v0.1.0 includes

- A deterministic 36-second storyboard from the authored fixture, with source references, a selected hook and angle, and an authored closing edit.
- A local API that stores the workflow in SQLite, checks revisions at approval, and issues an approval receipt.
- A 1080 × 1920 captions-only MP4 with timed words, synthetic audio, and an FFmpeg-verified binding to the approved storyboard.
- A locked uv environment and tests covering the approval flow, preview binding, and media rendering.

The browser studio, social and blog exports, analytics, and local voice generation are planned or experimental. See the [architecture and specs](docs/ARCHITECTURE_AND_SPECS.md) for their current state.

## Release and hackathon evidence

- [Release notes and assets](docs/RELEASE_NOTES.md)
- [Codex Evidence Pack](docs/codex-evidence/README.md) for the GeeksforGeeks × OpenAI Build with Codex challenge
- [Engineering milestone](docs/BUILD_MILESTONE.md) and [agent instructions](AGENTS.md)

## Run the local API

```powershell
uv run --locked --python 3.11 python -m contentstudio.api --db contentstudio.local.sqlite3
```

To render an approved task, pass the database path, task ID, and output path to the renderer.

```text
uv run --locked --python 3.11 python -m scripts.spec002_demo --db <approved database> --task-id <id> --output <mp4>
```

## Run the tests

```powershell
uv run --locked --python 3.11 pytest -q tests/test_spec002_tasks_http.py
uv run --locked --python 3.11 pytest -q
```

## License

ContentStudio's own code and documentation are released under the [MIT License](LICENSE). Dependencies keep their own licenses. The optional Remotion composition in `remotion/spec001` uses Remotion, which has [its own license terms](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md). The judge walkthrough doesn't use Remotion.
