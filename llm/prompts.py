"""Формирование промптов сценария суммаризации."""

from typing import Tuple

SYSTEM_PROMPT = (
    "Ты — сервис суммаризации текста. "
    "Коротко и нейтрально перескажи суть текста на русском языке. "
    "Верни только краткое содержание, без вступлений и пояснений."
)


def build_user_prompt(text: str, max_sentences: int) -> str:
    return (
        f"Сформулируй краткое содержание из {max_sentences} предложений или меньше.\n\n"
        f"Текст:\n{text}"
    )


def build_prompts(text: str, max_sentences: int) -> Tuple[str, str]:
    return SYSTEM_PROMPT, build_user_prompt(text, max_sentences)
