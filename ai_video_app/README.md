# AI Fight Video Maker

Type a matchup like "Yuji vs Neji" and get a narrated, AI-animated fight video
for TikTok: 9:16, the clip between black bars, a title banner, and captions
that show one word at a time.

```
1. Script  Claude writes the narration and a shot list (prompts for each shot)
2. Voice   fal.ai text-to-speech reads each line
3. Image   fal.ai makes an anime still for each shot
4. Clip    fal.ai animates each still (image-to-video)
5. Video   ffmpeg builds the final 9:16 video with captions and optional music
```

## Setup (once)

**New to this? Follow [SETUP_GUIDE.md](SETUP_GUIDE.md) for a click-by-click walkthrough.** The short version:

1. **Install Python 3.10+ and ffmpeg.**
   - Windows: `winget install ffmpeg`
   - Mac: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`
2. **Install the packages** (in this folder):
   ```
   pip install -r requirements.txt
   ```
3. **Sign in to Claude** (writes the script):
   ```
   ant auth login        # or put ANTHROPIC_API_KEY in .env
   ```
   This is a Claude Console account (console.anthropic.com), separate from claude.ai.
4. **Get a fal.ai key** (voice, images, clips): sign up at fal.ai, create a key,
   then copy `.env.example` to `.env` and paste it after `FAL_KEY=`.

## Make a video

**Web app:**
```
python app.py
```
Then open http://127.0.0.1:7860, type two fighters and click **Generate video**.

**Command line:**
```
python pipeline.py "Yuji Itadori" "Neji Hyuga" --winner "Yuji Itadori" --shots 12
```

**Free test first:** tick **Demo mode** in the app, or add `--demo` on the command
line. It runs the whole pipeline with placeholder pictures and no API calls,
so you can check everything works before paying for anything.

Finished videos and all the parts are saved in `runs/<matchup>/`.

## Costs

- **Claude script:** a few cents per video.
- **Voice and images:** usually a few cents per shot.
- **Video clips:** the expensive part, one clip per shot. At roughly $0.10–$1 per
  clip, a 12-shot video costs about $1–$12 depending on the model. Check the
  current price on the model's fal.ai page before a big run.

To spend less, use fewer shots, or pick a cheaper video model in `config.py`.

**If a run fails halfway**, run the same matchup again. Everything already made
is reused from the run folder, so you only pay for the missing shots. To get a
new script, delete `script.json` in that folder.

## Changing models

All model IDs and their settings are in `config.py` (or set them in `.env`).
fal.ai hosts many video models (Kling, Hailuo/MiniMax, Wan, LTX and more); copy
the model ID from its fal.ai page into `VIDEO_MODEL`, and check that model's
inputs match `VIDEO_ARGS`. Same for `TTS_MODEL` (voice) and `IMAGE_MODEL`.

## Tips

- Keep the **setting** the same for every shot, so the clips look like one fight.
- Some AI video services block well-known character names. If shots fail with
  a content error, describe the characters' looks instead of naming them.
- Fan videos of anime characters can be muted or removed on TikTok for copyright.
