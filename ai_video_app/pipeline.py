"""Runs the whole pipeline: script -> voice + image + clip per shot -> finished video.

Every file is kept in runs/<name>/, and a step whose file already exists is
skipped. If a run fails halfway, run it again with the same run name and you
only pay for the shots that are missing.

Command line:
  python pipeline.py "Yuji" "Neji" --winner Yuji --shots 12
  python pipeline.py "Yuji" "Neji" --demo        # free test, no API keys
"""
import argparse
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import config
import media
import assemble
from script_gen import Script, write_script, demo_script


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:60]


def run(fighter_a: str, fighter_b: str, winner: str = "", setting: str = "desert battlefield under a bright blue sky",
        n_shots: int = 12, demo: bool = False, music: str | None = None, run_name: str | None = None,
        log=print) -> tuple[Path, Script]:
    run_name = run_name or f"{slug(fighter_a)}_vs_{slug(fighter_b)}{'_demo' if demo else ''}"
    work = config.RUNS_DIR / run_name
    work.mkdir(parents=True, exist_ok=True)
    log(f"Run folder: {work}")

    # 1. script
    script_file = work / "script.json"
    if script_file.exists():
        script = Script.from_dict(json.loads(script_file.read_text()))
        log("Script: reusing script.json from this run folder (delete it to write a new one).")
    else:
        log("Script: Claude is writing the narration and shot list..." if not demo else "Script: demo script.")
        script = (demo_script if demo else write_script)(fighter_a, fighter_b, winner, setting, n_shots)
        script_file.write_text(script.to_json())
    log(f"Script ready: {len(script.shots)} shots.")

    # 2-4. media per shot, several shots at a time
    def make_shot(i: int):
        shot = script.shots[i]
        voice = work / f"shot{i:02d}_voice.wav"
        image = work / f"shot{i:02d}_image.png"
        clip = work / f"shot{i:02d}_clip.mp4"
        if not voice.exists():
            (media.demo_voice if demo else media.make_voice)(shot.narration, voice)
        if not image.exists():
            media.demo_image(i, shot.narration, image) if demo else media.make_image(shot.image_prompt, image)
        if not clip.exists():
            media.demo_clip(image, clip) if demo else media.make_clip(image, shot.motion_prompt, shot.image_prompt, clip)
        return i

    t0 = time.time(); failed = []
    with ThreadPoolExecutor(max_workers=config.PARALLEL_JOBS) as pool:
        futures = {pool.submit(make_shot, i): i for i in range(len(script.shots))}
        for k, fut in enumerate(as_completed(futures), 1):
            i = futures[fut]
            try:
                fut.result()
                log(f"Shot {i + 1}: voice, image and clip ready ({k}/{len(futures)}, {time.time() - t0:.0f}s)")
            except Exception as e:
                failed.append(i)
                log(f"Shot {i + 1} FAILED: {e}")
    if failed:
        raise RuntimeError(f"{len(failed)} shot(s) failed: {[i + 1 for i in sorted(failed)]}. "
                           f"Fix the problem and run again with the same run name; finished shots are kept.")

    # 5. assemble
    log("Assembling the 9:16 video with captions...")
    title_png = assemble.title_overlay(script.title, script.hook, work / "title.png")
    parts = [assemble.render_shot(i, work / f"shot{i:02d}_clip.mp4", work / f"shot{i:02d}_voice.wav",
                                  s.narration, title_png, work) for i, s in enumerate(script.shots)]
    out = assemble.join(parts, work / f"{run_name}.mp4", work, Path(music) if music else None)
    log(f"Done: {out} ({media.media_duration(out):.1f}s)")
    return out, script


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Make a narrated AI fight video for TikTok.")
    p.add_argument("fighter_a"); p.add_argument("fighter_b")
    p.add_argument("--winner", default="", help="who wins (leave out to let Claude decide)")
    p.add_argument("--setting", default="desert battlefield under a bright blue sky")
    p.add_argument("--shots", type=int, default=12)
    p.add_argument("--music", help="optional background music file")
    p.add_argument("--run-name", help="folder name under runs/ (reuse it to resume)")
    p.add_argument("--demo", action="store_true", help="free test run with placeholder visuals and no API calls")
    a = p.parse_args()
    if not a.demo and not config.has_fal_key():
        p.error("FAL_KEY is not set. Add it to .env, or use --demo for a free test run.")
    run(a.fighter_a, a.fighter_b, a.winner, a.setting, a.shots, a.demo, a.music, a.run_name)
