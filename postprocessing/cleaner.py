"""Пост-обработка: проверка и очистка ответа модели."""

import re


class PostprocessingError(ValueError):
    """Ответ модели не приводится к ожидаемому формату."""


def clean_model_output(raw: str) -> str:
    if not isinstance(raw, str):
        raise PostprocessingError(f"unexpected output type: {type(raw).__name__}")
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)
    if not text:
        raise PostprocessingError("model returned empty content")
    return text
