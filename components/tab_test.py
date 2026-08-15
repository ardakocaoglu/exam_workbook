import random

def sample_questions(havuz: list, n: int, rng=None) -> list:
    rng = rng or random
    if n >= len(havuz):
        mixed = havuz[:]
        rng.shuffle(mixed)
        return mixed
    return rng.sample(havuz, n)

def score_test(sorular: list, cevaplar: dict) -> tuple:
    dogru = sum(1 for q in sorular if cevaplar.get(q["id"]) and cevaplar[q["id"]] == q["dogru_cevap"])
    yanlis = sum(1 for q in sorular if cevaplar.get(q["id"]) and cevaplar[q["id"]] != q["dogru_cevap"])
    bos = sum(1 for q in sorular if not cevaplar.get(q["id"]))
    return dogru, yanlis, bos
