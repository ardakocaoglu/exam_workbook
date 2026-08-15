import random
from components.tab_test import sample_questions, score_test

def test_sample_questions_returns_n_items():
    havuz = [{"id": i} for i in range(10)]
    picked = sample_questions(havuz, 3, rng=random.Random(7))
    assert len(picked) == 3

def test_sample_questions_returns_all_when_n_exceeds_pool():
    havuz = [{"id": i} for i in range(4)]
    picked = sample_questions(havuz, 5, rng=random.Random(7))
    assert len(picked) == 4

def test_score_test_counts():
    sorular = [
        {"id": 1, "dogru_cevap": "A"},
        {"id": 2, "dogru_cevap": "B"},
        {"id": 3, "dogru_cevap": "C"},
    ]
    assert score_test(sorular, {1: "A", 2: "C"}) == (1, 1, 1)
    assert score_test(sorular, {}) == (0, 0, 3)

def test_render_tab_test_exists():
    import components.tab_test
    assert hasattr(components.tab_test, "render_tab_test")
