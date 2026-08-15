import pytest
from components.tab_add_question import validate_question_input

def _siks(**overrides):
    siks = {"A": "optA", "B": "optB", "C": "optC", "D": "optD", "E": "optE"}
    siks.update(overrides)
    return siks

def test_requires_soru_metni():
    assert validate_question_input("   ", "A", _siks()) is not None

def test_correct_answer_sik_must_not_be_empty():
    siks = _siks(B="")
    assert validate_question_input("Soru metni", "B", siks) is not None

def test_whitespace_only_sik_is_rejected():
    siks = _siks(C="   ")
    assert validate_question_input("Soru metni", "C", siks) is not None

def test_other_siks_are_optional():
    siks = _siks(A="", D="", E="")
    assert validate_question_input("Soru metni", "C", siks) is None

def test_valid_input_passes():
    assert validate_question_input("Soru metni", "D", _siks()) is None
