# SPEC-001 vertical render

Run these commands from the repository root using Python 3.11 or later and local FFmpeg and FFprobe. Use an ignored scratch folder for generated media, word timings, temporary files, and the npm cache.

## Captions-only fallback

```powershell
$spikeMedia = Join-Path (Get-Location) 'spec001.local.scratch'
New-Item -ItemType Directory -Path $spikeMedia -Force | Out-Null
python -B scripts/spec001_render.py fallback --output "$spikeMedia/fallback.mp4"
python -B scripts/spec001_render.py qa --input "$spikeMedia/fallback.mp4" --captions "$spikeMedia/fallback.words.json"
```

This 36-second fixture highlights the active word from the original text in `fallback.txt`. FFmpeg synthesizes a bed at 110, 165, and 220 Hz and adds a 0.36-second, 880 Hz cue at 11.50 seconds with short fades. The fixture uses only synthesized tones for audio.

## Remotion composition

```powershell
$env:npm_config_cache = "$spikeMedia/npm-cache"
$env:TEMP = $spikeMedia
$env:TMP = $spikeMedia
Push-Location remotion/spec001
npm ci --no-audit --no-fund
Pop-Location

$spikeChrome = '<path to a local Chromium executable>'
python -B scripts/spec001_render.py fallback --engine remotion --browser-executable $spikeChrome --output "$spikeMedia/remotion.mp4"
```

`--browser-executable` points to a local Chromium-based browser. With the option omitted, Remotion can provision its headless browser.

To render authorized narration, put the final WAV and word timing JSON in the authorized-narration scratch folder. Each word has a nonblank `word` and numeric `start` and `end` in seconds since the beginning of that WAV.

```powershell
$spikeVoice = Join-Path $spikeMedia 'authorized-narration'
python -B scripts/spec001_render.py render --narration "$spikeVoice/narration.wav" --captions "$spikeVoice/words.json" --browser-executable $spikeChrome --output "$spikeMedia/narrated.mp4"
```

Both renderers normalize the FFmpeg mix to −16 LUFS and encode H.264 at 24 fps with AAC audio. The command publishes the MP4 to the requested local path after decoding both encoded streams and checking dimensions, duration, word timings, and encoded integrated loudness. Audition the opening, joins, closing, and the cue before accepting a narrated sample.

Both renderers highlight a word on the frames whose start times are inside its interval. When a short word falls entirely between frame starts, it uses the frame that contains it. If several short words share that frame, the longest wins and ties go to the first word. A caption already scheduled on just that one frame keeps it. The original word timings remain in the JSON.
