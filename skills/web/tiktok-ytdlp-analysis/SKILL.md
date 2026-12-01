---
name: tiktok-ytdlp-analysis
description: Use when analyzing TikTok links with yt-dlp.
version: 1.0.0
author: Nizar + Hermes
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [tiktok, yt-dlp, agent-reach, video-analysis, ffmpeg]
    category: web
---

# TikTok yt-dlp Analysis — Windows

TikTok shortlinks (`vt.tiktok.com/...`) may serve a WAF challenge to raw HTTP
clients. The reliable path is `yt-dlp`, which follows the redirect, solves the
TikTok challenge when possible, and downloads a real MP4. Extract keyframes
with `ffmpeg`, then inspect them with `vision_analyze`.

## Workflow

```bash
cd "$LOCALAPPDATA/hermes/cache/scratch"
python -m yt_dlp -o "tiktok_<name>.mp4" "https://vt.tiktok.com/<SHORT>/"
ffmpeg -y -i tiktok_<name>.mp4 -vf "fps=1/8,scale=720:-1" tiktok_frame_%02d.jpg
ffprobe -v error -show_entries format=duration,size,format_name tiktok_<name>.mp4
```

Use `vision_analyze` on representative frames. For metadata only:

```bash
python -m yt_dlp --no-download --skip-download --print-json "URL"
```

## AgentReach

The local wrapper is `C:/Users/nizar/agent_reach_wrapper.py`:

```bash
python C:/Users/nizar/agent_reach_wrapper.py doctor
```

`agent-reach transcribe URL` requires `groq_api_key` or `openai_api_key`; if
those are unavailable, use yt-dlp plus local frame analysis instead. Do not
claim AgentReach transcribed a video unless command output confirms it.

## Validation and failures

- A valid download must have a non-zero duration and MP4 format from `ffprobe`.
- If `video_analyze` says no video, validate the file; it may be HTML/WAF content.
- `yt-dlp` may warn that no impersonation target is available; the download can
  still succeed. Install `yt-dlp[default]` or `curl_cffi` only if extraction
  actually fails.
- If ffmpeg is missing, install it with `winget install Gyan.FFmpeg` or add it
  to PATH.
- Use scratch storage under `%LOCALAPPDATA%/hermes/cache/scratch`, not system
  temp directories.

## Evidence standard

Separate confirmed metadata from visual inference. Report the resolved TikTok
URL, video ID, uploader, duration, and title from yt-dlp, then cite frame-based
observations. Never invent transcript, product identity, or URLs when frames do
not show them.
