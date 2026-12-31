from __future__ import annotations

import asyncio
import difflib
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts

HERE = Path(__file__).resolve().parent
VOICE = "zh-CN-YunyangNeural"
RATE = "-4%"
PITCH = "-1Hz"
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
SR = 24000
FPS = 60

# Spoken-only pronunciation fixes (subtitles keep exact technical spelling)
PRONUNCIATIONS = [
    ("CUDA", "酷达"),
    ("GLSL", "G L S L"),
    ("OpenGL", "Open G L"),
    ("SPIR-V", "S P I R 5"),
    ("SIMT", "S I M T"),
    ("SIMD", "S I M D"),
    ("Warp", "Warp"),
    ("SSBO", "S S B O"),
    ("VBO", "V B O"),
    ("UBO", "U B O"),
    ("VAO", "V A O"),
    ("FBO", "F B O"),
    ("ROP", "R O P"),
    ("SM", "S M"),
    ("HBM", "H B M"),
    ("GDDR", "G D D R"),
    ("AoS", "A o S"),
    ("SoA", "S o A"),
    ("H2D", "H 到 D"),
    ("D2H", "D 到 H"),
    ("API", "A P I"),
    ("CPU", "C P U"),
    ("GPU", "G P U"),
    ("PCIe", "P C I E"),
    ("<<<", "三尖括号 "),
    (">>>", " 闭合"),
    ("atomicAdd", "atomic Add"),
    ("__syncthreads()", "syncthreads"),
    ("__syncthreads", "syncthreads"),
    ("__shared__", "shared"),
    ("__global__", "global"),
    ("__constant__", "constant"),
    ("cudaMallocHost", "cuda Malloc Host"),
    ("cudaMalloc", "cuda Malloc"),
    ("cudaMemcpyAsync", "cuda Memcpy Async"),
    ("cudaMemcpy", "cuda Memcpy"),
    ("cudaFree", "cuda Free"),
    ("glDrawArrays", "G L Draw Arrays"),
    ("C++", "C 加加"),
    ("Python", "Python"),
    ("dataclass", "data class"),
    ("Protocol", "Protocol"),
    ("std::optional", "std optional"),
    ("std::expected", "std expected"),
    ("std::variant", "std variant"),
    ("std::ranges", "std ranges"),
    ("std::visit", "std visit"),
    ("asyncio", "async I O"),
    ("RAII", "R A I I"),
    ("GC", "G C"),
    ("V8", "V 8"),
    ("nullopt", "null opt"),
    ("nullptr", "null ptr"),

    ("TypeScript", "Type Script"),
    ("JavaScript", "Java Script"),
    ("tsconfig.json", "T S config dot json"),
    ("tsconfig", "T S config"),
    ("tsc", "T S C"),
    ("ESM", "E S M"),
    ("CJS", "C J S"),
    ("API", "A P I"),
    ("JSON", "JSON"),
    ("DTO", "D T O"),
    ("OOP", "O O P"),
    ("std::variant", "std variant"),
    ("std::visit", "std visit"),
    ("unknown", "unknown"),
    ("never", "never"),
    ("any", "any"),
    ("typeof", "type of"),
    ("keyof", "key of"),
    ("instanceof", "instance of"),
    ("enum", "enum"),
    ("satisfies", "satisfies"),
    ("readonly", "readonly"),
    ("as const", "as const"),
    ("node gateway.ts", "node gateway dot T S"),
    ("gateway.ts", "gateway dot T S"),
    ("gateway.py", "gateway dot P Y"),
    ("AbortSignal.timeout", "Abort Signal timeout"),
    ("AbortSignal.any", "Abort Signal any"),
    ("AbortSignal", "Abort Signal"),
    ("AbortController", "Abort Controller"),
    ("AsyncGenerator", "Async Generator"),
    ("Promise.race", "Promise race"),
    ("NewType", "New Type"),
    ("assert_never", "assert never"),
    ("assertNever", "assert Never"),
    ("ToolId", "Tool I D"),
    ("TraceId", "Trace I D"),
    ("ToolError", "Tool Error"),
    ("Result<T, E>", "Result T E"),
    ("InferArgs", "Infer Args"),
    ("defineTool", "define Tool"),
    ("validateArgs", "validate Args"),
    ("slow_eval", "slow eval"),
    ("SSE", "S S E"),
    ("RPC", "R P C"),
    ("std::stop_token", "std stop token"),
    ("__brand", "brand"),
    ("noUncheckedIndexedAccess", "no Unchecked Indexed Access"),
    ("exactOptionalPropertyTypes", "exact Optional Property Types"),
    ("erasableSyntaxOnly", "erasable Syntax Only"),
    ("typing.NewType", "typing New Type"),
    ("asyncio.Semaphore", "async I O Semaphore"),
    ("TaskGroup", "Task Group"),
    ("Pydantic", "Pydantic"),
    ("FastAPI", "Fast A P I"),
    ("P2996", "P 2996"),
    ("topK", "top K"),
    ("01.03", "零一点零三"),
    ("03.01", "零三点零一"),
    ("03.02", "零三点零二"),
    ("03.03", "零三点零三"),
    ("03.04", "零三点零四"),
    ("03.05", "零三点零五"),
    ("03.06", "零三点零六"),
    ("std::queue", "std queue"),
    ("std::stack", "std stack"),
    ("deque", "deck"),
    ("popleft()", "pop left"),
    ("popAt", "pop At"),
    ("emplace_back", "emplace back"),
    ("emplace", "emplace"),
    ("splice", "splice"),
    (".at(-1)", "at 负一"),
    ("FIFO", "F I F O"),
    ("LIFO", "L I F O"),
    ("erasableSyntaxOnly", "erasable Syntax Only"),
    ("shift()", "shift"),
    ("02.02", "零二点零二"),
    ("02.03", "零二点零三"),
    ("02.04", "零二点零四"),
    ("02.05", "零二点零五"),
    ("02.06", "零二点零六"),
    ("02.07", "零二点零七"),
    ("02.08", "零二点零八"),
    ("ListNode", "List Node"),
    ("unordered_set", "unordered set"),
    ("divmod", "div mod"),
    ("Math.trunc", "Math trunc"),
    ("is not", "is not"),
    ("Floyd", "Floyd"),
    ("O(m+n)", "O M 加 N"),
    ("O(max(m, n))", "O max M N"),
    ("delete", "delete"),
    ("nullptr", "null ptr"),
    ("null", "null"),
    ("None", "None"),
    ("carry", "carry"),
    ("dummy", "dummy"),
    ("01.02", "零一点零二"),
    ("01.04", "零一点零四"),
    ("01.05", "零一点零五"),
    ("01.06", "零一点零六"),
    ("01.07", "零一点零七"),
    ("01.08", "零一点零八"),
    ("01.09", "零一点零九"),
    ("std::array", "std array"),
    ("Int32Array", "Int 32 Array"),
    ("Counter", "Counter"),
    ("all_of", "all of"),
    ("__uint128_t", "uint 128 t"),
    ("BigInt", "Big Int"),
    ("mask ^= bit", "mask 异或等于 bit"),
    ("mask & (mask - 1)", "mask 与 mask 减 1"),
    ("zip(*mat[::-1])", "zip 星号 mat 逆序"),
    ("reserve", "reserve"),
    ("npos", "n pos"),
    ("includes", "includes"),
    ("subarray", "sub array"),
    ("every", "every"),
    ("some", "some"),
    ("fill(0)", "fill 0"),
    ("O(m*n)", "O M 乘 N"),
    ("O(n^2)", "O N 平方"),
    ("O(1)", "O 1"),
    ("O(n)", "O N"),
    ("1n <<", "1 n 左移"),
    ("0n", "0 n"),
    ("uint32_t", "u int 32 t"),
    ("1u <<", "1 u 左移"),
    ("1 <<", "1 左移"),
    ("ord(ch)", "ord c h"),
    ("charCodeAt", "char Code At"),
    ("mask & bit", "mask 按位与 bit"),
    ("mask |= bit", "mask 按位或等于 bit"),
    ("O(min(n, 26))", "O min N 26"),
    ("len(set(s))", "len set s"),
    ("UB", "未定义行为"),
    ("%20", "百分号二十"),
    ("O(n)", "O N"),
    ("O(1)", "O 1"),
    ("O(n²)", "O N 平方"),
    ("std::string", "std string"),
    ("string[]", "string 数组"),
    ("newLen", "new Len"),
    ("replaceAll", "replace All"),
    ("buf.count", "buf count"),
    ("buf.length", "buf length"),
    ("buf[i]!", "buf i 非空断言"),
    ("buf[j-2:j+1]", "buf j 减 2 到 j 加 1"),
    ("60 fps", "60 帧"),
    ("Comic Sans", "Comic Sans"),

    ("Linux", "Linux"),
    ("POSIX", "POSIX"),
    ("ELF", "E L F"),
    ("PLT/GOT", "P L T, G O T"),
    ("RPATH", "R PATH"),
    ("fd", "F D"),
    ("mmap", "m map"),
    ("sendfile", "send file"),
    ("splice", "splice"),
    ("fork", "fork"),
    ("exec", "exec"),
    ("CoW", "Copy on Write"),
    ("SIGPIPE", "Sig Pipe"),
    ("SIGSEGV", "Sig Seg V"),
    ("sigaction", "sig action"),
    ("IPC", "I P C"),
    ("pthread", "P thread"),
    ("jthread", "J thread"),
    ("epoll", "E poll"),
    ("EPOLLET", "E poll E T"),
    ("EAGAIN", "E AGAIN"),
    ("eventfd", "event F D"),
    ("io_uring", "I O U ring"),
    ("ASan", "A San"),
    ("TSan", "T San"),
    ("UBSan", "U B San"),
    ("gdb", "G D B"),
    ("perf", "perf"),
    ("strace", "S trace"),
    ("lsof", "L S O F"),
    ("ldd", "L D D"),
    ("objdump", "obj dump"),
    ("tcpdump", "T C P dump"),
    ("jemalloc", "J E malloc"),
    ("brk", "brk"),
    ("RSS", "R S S"),
    ("SO_REUSEADDR", "S O reuse addr"),
    ("MSG_NOSIGNAL", "M S G no signal"),

    ("VAO", "V A O"),
    ("VBO", "V B O"),
    ("EBO", "E B O"),
    ("MVP", "M V P"),
    ("NDC", "N D C"),
    ("UV", "U V"),
    ("BRDF", "B R D F"),
    ("PBR", "P B R"),
    ("IBL", "I B L"),
    ("HDR", "H D R"),
    ("SSAO", "S S A O"),
    ("TBN", "T B N"),
    ("PCF", "P C F"),
    ("G-Buffer", "G Buffer"),
    ("Z-Buffer", "Z Buffer"),
    ("Mipmap", "Mip Map"),
    ("lookAt", "look At"),
    ("dot", "dot"),
    ("normalize", "normalize"),
    ("reflect", "reflect"),
    ("max", "max"),
    ("pow", "pow"),
    ("vec2", "vec 2"),
    ("vec3", "vec 3"),
    ("vec4", "vec 4"),
    ("mat3", "mat 3"),
    ("mat4", "mat 4"),

    ("glBufferData", "G L Buffer Data"),
    ("glBindBufferBase", "G L Bind Buffer Base"),
    ("glMemoryBarrier", "G L Memory Barrier"),
    ("glGetBufferSubData", "G L Get Buffer Sub Data"),
    ("glGenBuffers", "G L Gen Buffers"),
    ("glBindBuffer", "G L Bind Buffer"),
    ("barrier()", "barrier"),
    ("TILE", "TILE"),
    ("FLOPs", "FLOPs"),
    ("cuBLAS", "cu BLAS"),

    ("glDispatchCompute", "G L Dispatch Compute"),
    ("gl_GlobalInvocationID", "G L Global Invocation I D"),
    ("gl_LocalInvocationID", "G L Local Invocation I D"),
    ("gl_WorkGroupID", "G L WorkGroup I D"),
    ("gl_WorkGroupSize", "G L WorkGroup Size"),
    ("gl_NumWorkGroups", "G L Num WorkGroups"),
    ("blockIdx", "block I D X"),
    ("blockDim", "block Dim"),
    ("threadIdx", "thread I D X"),
    ("gridDim", "grid Dim"),
]


def to_spoken(text: str) -> str:
    s = text.replace("`", "")
    # replace longer keys first
    for k, v in sorted(PRONUNCIATIONS, key=lambda kv: -len(kv[0])):
        s = s.replace(k, v)
    return s


def norm_chars(s: str) -> str:
    return re.sub(r"[\s，。；：、！？,.!?;:\-\—\(\)（）\"'“”‘’`\[\]{}<>_/\\+*=#|]+", "", s).lower()


async def synth_one(key: str, spoken: str, cache_dir: Path, force: bool = False):
    mp3 = cache_dir / f"{key}.mp3"
    wj = cache_dir / f"{key}-words.json"
    if not force and mp3.exists() and wj.exists() and mp3.stat().st_size > 1000:
        return
    comm = edge_tts.Communicate(
        spoken, VOICE, rate=RATE, pitch=PITCH, boundary="WordBoundary"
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
    out = subprocess.check_output([
        FFMPEG, "-v", "error", "-i", str(mp3),
        "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1", "-ar", str(SR), "-"
    ])
    return out


def split_cues(raw: str) -> list[tuple[str, float]]:
    """Split scene narration by ^ (cue boundary) and ~ (pause marker).
    Returns list of (display_text, pause_after_seconds)."""
    parts = raw.split("^")
    cues: list[tuple[str, float]] = []
    for i, part in enumerate(parts):
        part = part.strip()
        if not part:
            continue
        if "~" in part:
            subs = [s.strip() for s in part.split("~") if s.strip()]
            for j, sp in enumerate(subs):
                pause = 0.0
                if j < len(subs) - 1:
                    pause = -1.0  # sentinel for thinking pause
                elif i < len(parts) - 1:
                    pause = 0.75
                cues.append((sp, pause))
        else:
            pause = 0.75 if i < len(parts) - 1 else 0.0
            cues.append((part, pause))
    return cues


def align_cue(raw_cue: str, spoken_cue: str, words: list[dict], cue_offset: float) -> list[dict]:
    """Map word boundaries inside a single cue to local cue offset."""
    out = []
    for w in words:
        out.append({
            "text": w["text"],
            "at": round(cue_offset + w["offset"], 4),
            "end": round(cue_offset + w["offset"] + w["duration"], 4),
        })
    return out


def make_silence(seconds: float) -> bytes:
    n = int(round(seconds * SR))
    return b"\x00\x00" * n


async def main():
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

    # Pre-flight lint: catch stray markdown ** or accidental '^' splits before hitting TTS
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
    if lint_errors:
        for e in lint_errors:
            print("WARN:", e)

    # Synthesize each cue individually for rock-solid zero-drift alignment
    tasks = []
    cue_map = {}
    for key, title, tag, narration in scenes:
        cues = split_cues(narration)
        cue_map[key] = cues
        for ci, (txt, pause) in enumerate(cues):
            ckey = f"{key}_c{ci:02d}"
            tasks.append((ckey, to_spoken(txt)))

    print(f"Synthesizing {len(tasks)} cues across {len(scenes)} scenes...")
    sem = asyncio.Semaphore(2)

    async def bounded(ckey, spoken):
        async with sem:
            for attempt in range(5):
                try:
                    await synth_one(ckey, spoken, cache_dir)
                    return
                except Exception as e:
                    if attempt == 4:
                        raise
                    print(f"  retry {ckey} ({attempt+1}/5)")
                    await asyncio.sleep(2.5 * (attempt + 1))

    await asyncio.gather(*(bounded(ckey, sp) for ckey, sp in tasks))
    print("All cues synthesized. Stitching audio & timeline...")

    timeline = []
    all_pcm = bytearray()
    global_t = 0.0
    total_frames = 0

    for si, (key, title, tag, narration) in enumerate(scenes):
        cues_raw = cue_map[key]
        scene_pcm = bytearray()
        lead_s = 0.42
        scene_pcm.extend(make_silence(lead_s))
        cur_t = lead_s

        cues_out = []
        all_words = []
        for ci, (txt, pause) in enumerate(cues_raw):
            ckey = f"{key}_c{ci:02d}"
            mp3 = cache_dir / f"{ckey}.mp3"
            wj = cache_dir / f"{ckey}-words.json"
            pcm = decode_pcm(mp3)
            dur = len(pcm) / 2.0 / SR
            words = json.loads(wj.read_text(encoding="utf-8"))
            aligned = align_cue(txt, to_spoken(txt), words, cur_t)
            all_words.extend(aligned)
            cues_out.append({
                "index": ci,
                "text": txt,
                "at": round(cur_t, 4),
                "until": round(cur_t + dur, 4),
                "dur": round(dur, 4),
                "words": aligned,
            })
            scene_pcm.extend(pcm)
            cur_t += dur
            if pause < 0:
                # thinking pause: quiz = 5.6s, recap = 4.0s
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

        # Quantize scene length to exact integer frames @ 30fps (800 samples/frame @ 24kHz)
        frames = round(cur_t * FPS)
        target_samples = frames * (SR // FPS)
        cur_samples = len(scene_pcm) // 2
        if cur_samples < target_samples:
            scene_pcm.extend(b"\x00\x00" * (target_samples - cur_samples))
        else:
            scene_pcm = scene_pcm[: target_samples * 2]
        scene_dur = frames / FPS

        # Make sure last cue until <= scene_dur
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
        print(f"  [{si:02d}] {key:12s}  {scene_dur:6.2f}s  ({frames:5d} frames, {len(cues_out)} cues)")

    wav_path = HERE / "narration.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(all_pcm))

    tl_path = HERE / "timeline.json"
    tl_path.write_text(json.dumps({
        "fps": FPS,
        "sample_rate": SR,
        "total_frames": total_frames,
        "total_duration": round(total_frames / FPS, 4),
        "scenes": timeline,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    mm = int(global_t // 60)
    ss = global_t - mm * 60
    print(f"DONE: {mm}m {ss:05.2f}s ({global_t:.2f}s, {total_frames} frames)")


if __name__ == "__main__":
    asyncio.run(main())
