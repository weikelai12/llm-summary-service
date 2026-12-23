import pytest

from postprocessing.cleaner import PostprocessingError, clean_model_output


def test_strips_code_fences():
    raw = "```\nПервое предложение.\nВторое предложение.\n```"
    assert clean_model_output(raw) == "Первое предложение.\nВторое предложение."


def test_collapses_blank_lines():
    assert clean_model_output("A.\n\n\n\nB.") == "A.\n\nB."


def test_empty_raises():
    with pytest.raises(PostprocessingError):
        clean_model_output("   \n  ")


def test_non_string_raises():
    with pytest.raises(PostprocessingError):
        clean_model_output(None)
