from pathlib import Path

PROMPTS_PATH = Path(__file__).resolve().parent


def load_prompt(name: str) -> str:
    if not name.isidentifier():
        raise ValueError("Prompt name must be an identifier")
    prompt_path = PROMPTS_PATH / f"{name}.md"
    try:
        return prompt_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Prompt not found: {name}") from exc
