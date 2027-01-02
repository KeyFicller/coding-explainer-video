"""Cue-by-cue edge-tts synthesis with WordBoundary timestamps & exact 60 fps PCM alignment.

Reads script.txt (format: key|Title|Tag|Narration with ^ cue delimiters and optional ~ pause).
Optional per-episode pronunciations.json ({"term": "spoken"}) overrides/extends defaults.

Environment overrides:
  CEV_VOICE  (default: zh-CN-YunyangNeural)
  CEV_RATE   (default: -4%)
  CEV_PITCH  (default: -1Hz)
  CEV_FPS    (default: 60)
  CEV_PROXY  (optional HTTP/HTTPS proxy URL; falls back to HTTPS_PROXY / HTTP_PROXY)
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import edge_tts.communicate

# Microsoft migrated Edge Read Aloud from speech.platform.bing.com (v1) to api.msedgeservices.com (v2).
edge_tts.communicate.WSS_URL = (
    "wss://api.msedgeservices.com/tts/cognitiveservices/websocket/v1"
    "?Ocp-Apim-Subscription-Key=" + edge_tts.constants.TRUSTED_CLIENT_TOKEN
)
TTS_PROXY = (
    os.environ.get("CEV_PROXY")
    or os.environ.get("HTTPS_PROXY")
    or os.environ.get("HTTP_PROXY")
    or None
)

HERE = Path(__file__).resolve().parent
VOICE = os.environ.get("CEV_VOICE", "zh-CN-YunyangNeural")
RATE = os.environ.get("CEV_RATE", "-4%")
PITCH = os.environ.get("CEV_PITCH", "-1Hz")
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
SR = 24000
FPS = int(os.environ.get("CEV_FPS", "60"))

# Minimal universal acronyms only — put episode-specific terms in ./pronunciations.json
BASE_PRONUNCIATIONS: dict[str, str] = {
    "C++": "C 加加",
    "API": "A P I",
    "CPU": "C P U",
    "GPU": "G P U",
    "CLI": "C L I",
    "SDK": "S D K",
    "SQL": "S Q L",
    "URL": "U R L",
    "SSE": "S S E",
    "RPC": "R P C",
    "IPC": "I P C",
    "OOP": "O O P",
    "O(1)": "O 1",
    "O(n)": "O N",
    "O(n²)": "O N 平方",
    "O(log n)": "O log N",
    "uint32_t": "u int 32 t",
    "uint64_t": "u int 64 t",
    "nullptr": "null ptr",
    "TypeScript": "Type Script",
    "JavaScript": "Java Script",
}


def load_pronunciations() -> list[tuple[str, str]]:
    merged = dict(BASE_PRONUNCIATIONS)
    custom = HERE / "pronunciations.json"
    if custom.exists():
        data = json.loads(custom.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            merged.update({str(k): str(v) for k, v in data.items()})
    return sorted(merged.items(), key=lambda kv: -len(kv[0]))


PRONUNCIATIONS = load_pronunciations()


def to_spoken(text: str) -> str:
    s = text.replace("`", "")
    for k, v in PRONUNCIATIONS:
        s = s.replace(k, v)
    return s


def norm_chars(s: str) -> str:
    return re.sub(r"[\s，。；：、！？,.!?;:\-\—\(\)（）\"'“”‘’`\[\]{}<>_/\\+*=#|]+", "", s).lower()


async def synth_one(key: str, spoken: str, cache_dir: Path, force: bool = False) -> None:
    mp3 = cache_dir / f"{key}.mp3"
    wj = cache_dir / f"{key}-words.json"
    if not force and mp3.exists() and wj.exists() and mp3.stat().st_size > 1000:
        return
    comm = edge_tts.Communicate(
        spoken, VOICE, rate=RATE, pitch=PITCH, boundary="WordBoundary", proxy=TTS_PROXY
    )
    audio = bytearray()
    words = []
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            words.append({
                "text": chunk["text"],
                "offset": chunk["offset"] / 1e7,
                "duration": chunk["duration"] / 1e7,
            })
    mp3.write_bytes(audio)
    wj.write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")


def decode_pcm(mp3: Path) -> bytes:
    return subprocess.check_output([
        FFMPEG, "-v", "error", "-i", str(mp3),
        "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1", "-ar", str(SR), "-"
    ])


def split_cues(raw: str) -> list[tuple[str, float]]:
    """Split scene narration by ^ (cue boundary) and ~ (thinking pause marker)."""
    parts = raw.split("^")
    cues: list[tuple[str, float]] = []
    for i, part in enumerate(parts):
        part = part.strip()
        if not part:
            continue
        if "~" in part:
            subs = [s.strip() for s in part.split("~") if s.strip()]
            for j, sp in enumerate(subs):
                pause = -1.0 if j < len(subs) - 1 else (0.75 if i < len(parts) - 1 else 0.0)
                cues.append((sp, pause))
        else:
            cues.append((part, 0.75 if i < len(parts) - 1 else 0.0))
    return cues


def align_cue(words: list[dict], cue_offset: float) -> list[dict]:
    return [
        {
            "text": w["text"],
            "at": round(cue_offset + w["offset"], 4),
            "end": round(cue_offset + w["offset"] + w["duration"], 4),
        }
        for w in words
    ]


def make_silence(seconds: float) -> bytes:
    return b"\x00\x00" * int(round(seconds * SR))


async def main() -> None:
    script_path = HERE / "script.txt"
    cache_dir = HERE / "tts_cache"
    cache_dir.mkdir(exist_ok=True)

    scenes = []
    for line in script_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("|", 3)
        if len(parts) != 4:
            raise ValueError(f"Bad line: {line}")
        key, title, tag, narration = parts
        scenes.append((key.strip(), title.strip(), tag.strip(), narration.strip()))

    # Pre-flight lint: catch raw markdown ** or accidental '^' splits before hitting TTS
    lint_errors = []
    for key, title, tag, narration in scenes:
        if "**" in narration:
            lint_errors.append(f"[{key}] contains raw markdown '**' — remove before rendering")
        cues = split_cues(narration)
        if not cues:
            lint_errors.append(f"[{key}] has no narration cues")
        for ci, (txt, _) in enumerate(cues):
            if len(txt.strip()) < 6:
                lint_errors.append(f"[{key}] cue {ci} suspiciously short ({txt!r}) — accidental '^' split?")
    if "--check-script" in sys.argv:
        for e in lint_errors:
            print("LINT:", e)
        sys.exit(1 if lint_errors else 0)
    for e in lint_errors:
        print("WARN:", e)

    tasks = []
    cue_map = {}
    for key, _, _, narration in scenes:
        cues = split_cues(narration)
        cue_map[key] = cues
        for ci, (txt, _) in enumerate(cues):
            tasks.append((f"{key}_c{ci:02d}", to_spoken(txt)))

    print(f"Synthesizing {len(tasks)} cues across {len(scenes)} scenes ({VOICE}, {RATE})...")
    sem = asyncio.Semaphore(2)

    async def bounded(ckey: str, spoken: str) -> None:
        async with sem:
            for attempt in range(5):
                try:
                    await synth_one(ckey, spoken, cache_dir)
                    return
                except Exception:
                    if attempt == 4:
                        raise
                    print(f"  retry {ckey} ({attempt + 1}/5)")
                    await asyncio.sleep(2.5 * (attempt + 1))

    await asyncio.gather(*(bounded(ckey, sp) for ckey, sp in tasks))
    print("All cues synthesized. Stitching audio & timeline...")

    timeline = []
    all_pcm = bytearray()
    global_t = 0.0
    total_frames = 0

    for si, (key, title, tag, _) in enumerate(scenes):
        cues_raw = cue_map[key]
        scene_pcm = bytearray()
        lead_s = 0.42
        scene_pcm.extend(make_silence(lead_s))
        cur_t = lead_s

        cues_out = []
        for ci, (txt, pause) in enumerate(cues_raw):
            ckey = f"{key}_c{ci:02d}"
            pcm = decode_pcm(cache_dir / f"{ckey}.mp3")
            dur = len(pcm) / 2.0 / SR
            words = json.loads((cache_dir / f"{ckey}-words.json").read_text(encoding="utf-8"))
            cues_out.append({
                "index": ci,
                "text": txt,
                "at": round(cur_t, 4),
                "until": round(cur_t + dur, 4),
                "dur": round(dur, 4),
                "words": align_cue(words, cur_t),
            })
            scene_pcm.extend(pcm)
            cur_t += dur
            if pause < 0:
                think_s = 5.6 if "quiz" in key else 4.0
                cues_out[-1]["think_after"] = think_s
                cues_out[-1]["think_at"] = round(cur_t, 4)
                cues_out[-1]["think_until"] = round(cur_t + think_s, 4)
                scene_pcm.extend(make_silence(think_s))
                cur_t += think_s
            elif pause > 0:
                scene_pcm.extend(make_silence(pause))
                cur_t += pause

        tail_s = 2.80 if si == len(scenes) - 1 else 2.10
        scene_pcm.extend(make_silence(tail_s))
        cur_t += tail_s

        frames = round(cur_t * FPS)
        target_samples = frames * (SR // FPS)
        cur_samples = len(scene_pcm) // 2
        if cur_samples < target_samples:
            scene_pcm.extend(b"\x00\x00" * (target_samples - cur_samples))
        else:
            scene_pcm = scene_pcm[: target_samples * 2]
        scene_dur = frames / FPS

        timeline.append({
            "index": si,
            "key": key,
            "title": title,
            "tag": tag,
            "start": round(global_t, 4),
            "duration": round(scene_dur, 4),
            "frames": frames,
            "cues": cues_out,
        })
        all_pcm.extend(scene_pcm)
        global_t += scene_dur
        total_frames += frames
        print(f"  [{si:02d}] {key:14s}  {scene_dur:6.2f}s  ({frames:5d} frames, {len(cues_out)} cues)")

    with wave.open(str(HERE / "narration.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(all_pcm))

    (HERE / "timeline.json").write_text(json.dumps({
        "fps": FPS,
        "sample_rate": SR,
        "total_frames": total_frames,
        "total_duration": round(global_t, 4),
        "scenes": timeline,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    m, s = divmod(global_t, 60)
    print(f"DONE: {int(m)}m {s:05.2f}s ({global_t:.2f}s, {total_frames} frames)")


if __name__ == "__main__":
    asyncio.run(main())
