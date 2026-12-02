from __future__ import annotations

from scripts.eval_multihop import DEFAULT_GOLDEN, faltantes, recall
from scripts.eval_retrieval import ROOT, load_golden


def test_recall_counts_each_expected_source_once():
    recuperadas = ["faq/a.txt", "faq/a.txt", "politicas/b.md"]
    assert recall(recuperadas, ["faq/a.txt", "contratos/c.pdf"]) == 0.5
    assert recall(recuperadas, ["faq/a.txt", "politicas/b.md"]) == 1.0


def test_missing_sources_keep_the_golden_order():
    esperadas = ["runbooks/x.md", "contratos/y.pdf", "politicas/z.md"]
    assert faltantes(["politicas/z.md"], esperadas) == ["runbooks/x.md", "contratos/y.pdf"]


def test_every_question_needs_two_existing_documents():
    golden = load_golden(DEFAULT_GOLDEN)
    assert len(golden) == 6
    for q in golden:
        assert len(q["fuentes_esperadas"]) >= 2, q["id"]
        for fuente in q["fuentes_esperadas"]:
            assert (ROOT / "data" / "docs" / fuente).exists(), fuente
