import pytest

def test_imports():
    import app
    import components.tab_rag
    import components.tab_test
    import components.tab_add_question
    import components.tab_question_bank
    import components.tab_stats
    assert hasattr(app, "main")
