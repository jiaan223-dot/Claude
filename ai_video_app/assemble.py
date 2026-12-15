"""Step 5: build the 9:16 TikTok video: 16:9 clips between black bars, title, word-by-word captions."""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

import config
from media import load_font, media_duration

W, H, FPS = config.WIDTH, config.HEIGHT, config.FPS
CLIP_H = W * 9 // 16                     # 16:9 clip height on a 1080-wide canvas
CLIP_TOP = (H - CLIP_H) // 2
CAPTION_Y = CLIP_TOP + CLIP_H - 110      # captions sit on the lower part of the clip, like the reference


def _ff(args: list[str]):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {r.stderr.strip()[-800:]}")


def title_overlay(title: str, hook: str, dest: Path) -> Path:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = CLIP_TOP // 2
    size = config.TITLE_SIZE
    while size > 30 and load_font(size).getlength(title.upper()) > W - 80:
        size -= 2
    d.text((W / 2, y - 45), title.upper(), font=load_font(size), fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=5, stroke_fill=(0, 0, 0, 255))
    d.text((W / 2, y + 45), hook.upper(), font=load_font(int(config.TITLE_SIZE * 0.85)), fill=(255, 210, 60, 255),
           anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 255))
    img.save(dest)
    return dest


def word_png(word: str, dest: Path) -> Path:
    f = load_font(config.CAPTION_SIZE)
    l, t, r, b = f.getbbox(word.upper(), stroke_width=7)
    img = Image.new("RGBA", (r - l + 20, b - t + 20), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((10 - l, 10 - t), word.upper(), font=f, fill=(255, 255, 255, 255),
                             stroke_width=7, stroke_fill=(0, 0, 0, 255))
    img.save(dest)
    return dest


def word_timings(words: list[str], total: float, start: float = 0.08) -> list[tuple[float, float]]:
    """Spread words over the voice line, longer words get more time."""
    weights = [len(w) + 2 for w in words]
    span = max(0.5, total - start - 0.05)
    out, t = [], start
    for wgt in weights:
        dt = span * wgt / sum(weights)
        out.append((t, t + dt)); t += dt
    return out


def render_shot(i: int, clip: Path, voice: Path, narration: str, title_png: Path, work: Path) -> Path:
    voice_len = media_duration(voice)
    length = max(1.5, voice_len + 0.3)
    clip_len = media_duration(clip)
    slow = min(2.0, length / clip_len) if clip_len < length else 1.0

    words = [w.strip() for w in narration.split() if w.strip(".,!?\"'")] or ["..."]
    times = word_timings(words, voice_len)
    inputs = ["-i", str(clip), "-i", str(voice), "-loop", "1", "-i", str(title_png)]
    for j, w in enumerate(words):
        inputs += ["-loop", "1", "-i", str(word_png(w.strip(".,!?\"'"), work / f"shot{i:02d}_w{j:02d}.png"))]

    chain = [f"[0:v]setpts={slow:.4f}*PTS,fps={FPS},tpad=stop_mode=clone:stop_duration={length:.2f},"
             f"trim=duration={length:.2f},scale={W}:{CLIP_H}:force_original_aspect_ratio=increase,crop={W}:{CLIP_H},"
             f"pad={W}:{H}:0:{CLIP_TOP}:black,setsar=1[v0]",
             f"[v0][2:v]overlay=0:0:shortest=1[v1]"]
    last = "v1"
    for j, (a, b) in enumerate(times):
        nxt = f"v{j + 2}"
        chain.append(f"[{last}][{j + 3}:v]overlay=(W-w)/2:{CAPTION_Y}-h/2:shortest=1:enable='between(t,{a:.3f},{b:.3f})'[{nxt}]")
        last = nxt
    chain.append(f"[1:a]apad,atrim=duration={length:.2f},aresample=44100[a]")

    out = work / f"shot{i:02d}.mp4"
    _ff([*inputs, "-filter_complex", ";".join(chain), "-map", f"[{last}]", "-map", "[a]",
         "-t", f"{length:.2f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ac", "2", str(out)])
    return out


def join(shots: list[Path], out: Path, work: Path, music: Path | None = None) -> Path:
    lst = work / "shots.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in shots))
    joined = work / "joined.mp4"
    _ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    if music:
        _ff(["-i", str(joined), "-stream_loop", "-1", "-i", str(music), "-filter_complex",
             f"[1:a]volume={config.MUSIC_VOLUME}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    else:
        _ff(["-i", str(joined), "-c", "copy", "-movflags", "+faststart", str(out)])
    return out
