"""Steps 2-4: voice, image and video clip for each shot (fal.ai), with free demo stand-ins."""
import math
import subprocess
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import config


class MediaError(RuntimeError):
    pass


# ---------------------------------------------------------------- fal.ai helpers
def _fill(template: dict, **values) -> dict:
    out = {}
    for k, v in template.items():
        out[k] = v.format(**values) if isinstance(v, str) else v
    return out


def _first_url(result) -> str:
    """Find the first media URL in a fal response (shapes differ per model)."""
    if isinstance(result, dict):
        if isinstance(result.get("url"), str):
            return result["url"]
        for key in ("video", "audio", "image", "images", "audio_url", "output"):
            if key in result:
                try:
                    return _first_url(result[key])
                except MediaError:
                    pass
        for v in result.values():
            try:
                return _first_url(v)
            except MediaError:
                pass
    if isinstance(result, list):
        for v in result:
            try:
                return _first_url(v)
            except MediaError:
                pass
    if isinstance(result, str) and result.startswith("http"):
        return result
    raise MediaError(f"no media URL in response: {str(result)[:300]}")


def _run_fal(model: str, args: dict) -> str:
    import fal_client
    try:
        result = fal_client.subscribe(model, arguments=args)
    except Exception as e:  # fal raises several error types; report the message
        raise MediaError(f"{model} failed: {e}") from e
    return _first_url(result)


def _download(url: str, dest: Path) -> Path:
    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)
    return dest


def media_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        raise MediaError(f"could not read the length of {path.name}")


# ---------------------------------------------------------------- real generation
def make_voice(text: str, dest: Path) -> Path:
    url = _run_fal(config.TTS_MODEL, _fill(config.TTS_ARGS, text=text))
    raw = _download(url, dest.with_name(dest.stem + "_raw" + Path(url.split("?")[0]).suffix))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-ar", "44100", "-ac", "2", str(dest)], check=True)
    return dest


def make_image(prompt: str, dest: Path) -> Path:
    url = _run_fal(config.IMAGE_MODEL, _fill(config.IMAGE_ARGS, prompt=prompt))
    raw = _download(url, dest.with_name(dest.stem + "_raw" + (Path(url.split("?")[0]).suffix or ".png")))
    Image.open(raw).convert("RGB").save(dest)
    return dest


def make_clip(image: Path, motion_prompt: str, image_prompt: str, dest: Path) -> Path:
    import fal_client
    image_url = fal_client.upload_file(image)
    prompt = f"{motion_prompt} {image_prompt}"
    url = _run_fal(config.VIDEO_MODEL, _fill(config.VIDEO_ARGS, prompt=prompt, image_url=image_url))
    return _download(url, dest)


# ---------------------------------------------------------------- demo stand-ins (free, offline)
def demo_voice(text: str, dest: Path) -> Path:
    """Silent track as long as the line would take to read (~2.7 words a second)."""
    secs = max(2.0, len(text.split()) / 2.7)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", f"{secs:.2f}", str(dest)], check=True)
    return dest


def demo_image(index: int, text: str, dest: Path) -> Path:
    w, h = 1280, 720
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    hue = (index * 47) % 360
    for y in range(h):
        k = y / h
        c = tuple(int(v) for v in (
            90 + 120 * k * abs(math.cos(math.radians(hue))),
            60 + 100 * (1 - k),
            140 + 100 * abs(math.sin(math.radians(hue))) * (1 - k)))
        d.line([(0, y), (w, y)], fill=c)
    d.ellipse([w / 2 - 160, h / 2 - 160, w / 2 + 160, h / 2 + 160], outline=(255, 255, 255), width=8)
    d.text((w / 2, h / 2), f"SHOT {index + 1}", font=load_font(80), fill=(255, 255, 255), anchor="mm",
           stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((w / 2, h - 60), "demo placeholder: your AI clip goes here", font=load_font(30), fill=(230, 230, 230), anchor="mm")
    img.save(dest)
    return dest


def demo_clip(image: Path, dest: Path, seconds: float = 5.0) -> Path:
    """Slow zoom over the still, to stand in for an AI clip."""
    frames = int(seconds * config.FPS)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(image), "-vf",
                    f"scale=2560:-2,zoompan=z='min(zoom+0.0015,1.25)':d={frames}:s=1280x720:fps={config.FPS}",
                    "-t", f"{seconds}", "-pix_fmt", "yuv420p", str(dest)], check=True)
    return dest


# ---------------------------------------------------------------- shared
_font_cache: dict = {}


def load_font(size: int):
    if size not in _font_cache:
        font = None
        for path in config.FONT_CANDIDATES:
            if path and Path(path).exists():
                font = ImageFont.truetype(path, size)
                break
        _font_cache[size] = font or ImageFont.load_default(size=size)
    return _font_cache[size]
