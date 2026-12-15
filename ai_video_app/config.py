"""Settings for the AI fight-video generator.

API keys are read from the environment (or a .env file next to this one):
  ANTHROPIC_API_KEY  - Claude writes the script   (or run `ant auth login` instead)
  FAL_KEY            - fal.ai makes voice, images and video clips

Model IDs and their arguments live here so you can swap models without touching
the code. Check each model's page on fal.ai/models for its current ID, inputs
and price before a big run: providers rename and re-price models often.
In the argument templates, "{text}", "{prompt}" and "{image_url}" are filled in.
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).with_name(".env"))
except ImportError:
    pass

ROOT = Path(__file__).parent
RUNS_DIR = ROOT / "runs"

# ---------------------------------------------------------------- Claude (script)
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = os.environ.get("CLAUDE_EFFORT", "medium")

# ---------------------------------------------------------------- fal.ai models
# Text to speech: narrator voice.
TTS_MODEL = os.environ.get("TTS_MODEL", "fal-ai/kokoro/american-english")
TTS_ARGS = {"prompt": "{text}", "voice": os.environ.get("TTS_VOICE", "am_michael")}

# Text to image: one still per shot (16:9).
IMAGE_MODEL = os.environ.get("IMAGE_MODEL", "fal-ai/flux/schnell")
IMAGE_ARGS = {"prompt": "{prompt}", "image_size": "landscape_16_9"}

# Image to video: animates each still. This is the expensive step.
VIDEO_MODEL = os.environ.get("VIDEO_MODEL", "fal-ai/kling-video/v1.6/standard/image-to-video")
VIDEO_ARGS = {"prompt": "{prompt}", "image_url": "{image_url}", "duration": "5", "aspect_ratio": "16:9"}

# How many shots are generated at the same time.
PARALLEL_JOBS = int(os.environ.get("PARALLEL_JOBS", "4"))

# ---------------------------------------------------------------- video output
WIDTH, HEIGHT, FPS = 1080, 1920, 30
CAPTION_SIZE = 74
TITLE_SIZE = 64
MUSIC_VOLUME = 0.15
# Bold font for captions; the first one that exists is used.
FONT_CANDIDATES = [
    os.environ.get("FONT_PATH", ""),
    "C:/Windows/Fonts/impact.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def has_claude_credentials() -> bool:
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    return (Path.home() / ".config" / "anthropic").exists()  # `ant auth login` profile


def has_fal_key() -> bool:
    return bool(os.environ.get("FAL_KEY"))
