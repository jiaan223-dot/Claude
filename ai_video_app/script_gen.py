"""Step 1: Claude writes the narration and a shot list."""
import json
from dataclasses import dataclass, field, asdict

import anthropic

import config

SYSTEM = """You write short narrated anime fight videos for TikTok.
The viewer sees AI-generated anime clips while a narrator explains the fight
and why the winner wins. Captions appear one word at a time, so write punchy,
spoken sentences.

Rules:
- Narration: each shot's line is one spoken sentence of 9-16 words (about 4-5
  seconds read aloud). The first shot is a hook question. The last shot
  states the winner and invites viewers to comment.
- Explain the fight with the characters' real abilities and named techniques,
  and say why the winner's abilities beat the loser's.
- image_prompt: a self-contained description of ONE still frame for an image
  model: anime style, the characters' appearance (hair, outfit, colours)
  described every time so they look the same in every shot, the action, the
  camera angle, and the same setting in every shot. One or two sentences.
- motion_prompt: what moves in the 5-second clip (camera move, the strike,
  energy, debris). One sentence.
- No gore or blood; keep it suitable for TikTok."""

SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "e.g. 'YUJI vs NEJI'"},
        "hook": {"type": "string", "description": "2-4 word banner, e.g. 'WHO WINS?'"},
        "shots": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "narration": {"type": "string"},
                    "image_prompt": {"type": "string"},
                    "motion_prompt": {"type": "string"},
                },
                "required": ["narration", "image_prompt", "motion_prompt"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "hook", "shots"],
    "additionalProperties": False,
}


@dataclass
class Shot:
    narration: str
    image_prompt: str
    motion_prompt: str


@dataclass
class Script:
    title: str
    hook: str
    shots: list[Shot] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)

    @staticmethod
    def from_dict(d: dict) -> "Script":
        return Script(d["title"], d["hook"], [Shot(**s) for s in d["shots"]])


class ScriptError(RuntimeError):
    pass


def write_script(fighter_a: str, fighter_b: str, winner: str, setting: str, n_shots: int) -> Script:
    """winner: a fighter's name, or '' to let Claude decide."""
    who = f"{winner} wins." if winner else "Decide who wins, based on their abilities."
    user = (f"Fight: {fighter_a} vs {fighter_b}. {who}\n"
            f"Setting for every shot: {setting}.\n"
            f"Write exactly {n_shots} shots.")
    client = anthropic.Anthropic()
    try:
        response = client.beta.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=16000,
            system=SYSTEM,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": config.CLAUDE_EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
            # If the model declines, the API retries on a fallback model in the same call.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as e:
        raise ScriptError("Claude rejected the credentials: run `ant auth login` or set ANTHROPIC_API_KEY.") from e
    except anthropic.RateLimitError as e:
        raise ScriptError("Claude is rate limited right now. Try again in a minute.") from e
    except anthropic.APIStatusError as e:
        raise ScriptError(f"Claude API error {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise ScriptError("Could not reach the Claude API. Check your internet connection.") from e

    if response.stop_reason == "refusal":
        raise ScriptError("Claude declined to write this script. Try different wording.")
    if response.stop_reason == "max_tokens":
        raise ScriptError("The script was cut off. Try fewer shots.")
    text = next((b.text for b in response.content if b.type == "text"), None)
    if not text:
        raise ScriptError("Claude returned no script.")
    return Script.from_dict(json.loads(text))


def demo_script(fighter_a: str, fighter_b: str, winner: str, setting: str, n_shots: int) -> Script:
    """A fixed script, so the app can be tried without any API key."""
    w = winner or fighter_a
    l = fighter_b if w == fighter_a else fighter_a
    lines = [
        f"{fighter_a} versus {fighter_b}. Who really wins this fight?",
        f"{fighter_a} opens with a blinding rush that cracks the ground.",
        f"{fighter_b} answers instantly, and the shockwave throws dust across the {setting}.",
        f"{l} lands a clean hit, and for a moment it looks over.",
        f"But {w} gets back up, stronger than before.",
        f"{w} reads every move and counters with perfect timing.",
        f"{l} goes all out with a final technique.",
        f"{w} breaks straight through it and ends the fight.",
        f"{w} wins. Do you agree? Comment who you think wins.",
    ]
    while len(lines) < n_shots:
        lines.insert(-1, f"The clash between {fighter_a} and {fighter_b} shakes the whole {setting}.")
    lines = lines[:n_shots - 1] + [lines[-1]]
    shots = [Shot(n, f"anime style, {fighter_a} and {fighter_b} fighting, {setting}", "fast camera push in, energy and debris")
             for n in lines]
    return Script(f"{fighter_a.upper()} vs {fighter_b.upper()}", "WHO WINS?", shots)
