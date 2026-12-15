"""Web app: type a matchup, get a narrated AI fight video.

Run:  python app.py   then open http://127.0.0.1:7860
"""
import gradio as gr

import config
import pipeline


def generate(fighter_a, fighter_b, winner_choice, setting, shots, demo, music):
    fighter_a, fighter_b = fighter_a.strip(), fighter_b.strip()
    if not fighter_a or not fighter_b:
        yield None, "Type both fighters' names.", ""
        return
    if not demo and not config.has_fal_key():
        yield None, "FAL_KEY is missing. Add it to the .env file, or tick Demo mode for a free test.", ""
        return
    if not demo and not config.has_claude_credentials():
        yield None, "Claude credentials are missing. Run `ant auth login` or put ANTHROPIC_API_KEY in .env.", ""
        return
    winner = {"Fighter 1": fighter_a, "Fighter 2": fighter_b}.get(winner_choice, "")

    lines = []
    def log(msg):
        lines.append(msg)

    # run in a thread so the log can update while it works
    import threading
    result = {}
    def work():
        try:
            result["out"] = pipeline.run(fighter_a, fighter_b, winner, setting, int(shots), demo, music, log=log)
        except Exception as e:
            result["err"] = e
    t = threading.Thread(target=work); t.start()
    shown = 0
    while t.is_alive():
        t.join(1.0)
        if len(lines) != shown:
            shown = len(lines); yield None, "\n".join(lines), ""
    if "err" in result:
        lines.append(f"\nERROR: {result['err']}")
        yield None, "\n".join(lines), ""
        return
    out, script = result["out"]
    yield str(out), "\n".join(lines), script.to_json()


with gr.Blocks(title="AI Fight Video Maker") as ui:
    gr.Markdown("# AI Fight Video Maker\nType a matchup. Claude writes the narration, fal.ai makes the voice and the "
                "anime clips, and the app builds a 9:16 TikTok video with word-by-word captions.")
    with gr.Row():
        with gr.Column():
            a = gr.Textbox(label="Fighter 1", value="Yuji Itadori")
            b = gr.Textbox(label="Fighter 2", value="Neji Hyuga")
            winner = gr.Radio(["Fighter 1", "Fighter 2", "Let Claude decide"], value="Let Claude decide", label="Winner")
            setting = gr.Textbox(label="Setting (same in every shot)", value="desert battlefield under a bright blue sky")
            shots = gr.Slider(4, 20, value=12, step=1, label="Shots (about 5 seconds each)")
            demo = gr.Checkbox(label="Demo mode (free: placeholder visuals, silent voice, no API calls)",
                               value=not (config.has_fal_key() and config.has_claude_credentials()))
            music = gr.Audio(label="Background music (optional)", type="filepath")
            go = gr.Button("Generate video", variant="primary")
            gr.Markdown("Cost: each shot is one image-to-video clip, the expensive part. Check prices on fal.ai "
                        "before a big run. If a run fails, run the same matchup again: finished shots are reused.")
        with gr.Column():
            video = gr.Video(label="Video")
            log = gr.Textbox(label="Progress", lines=14)
            script = gr.Code(label="Script (script.json)", language="json")
    go.click(generate, [a, b, winner, setting, shots, demo, music], [video, log, script])

if __name__ == "__main__":
    ui.launch()
