"""Public-benchmark plumbing, tested on a tiny SYNTHETIC conversation in LoCoMo's format (no download)."""

from __future__ import annotations

import json

from jeff import bench, mcp

SAMPLE = [{
    "sample_id": "synthetic-1",
    "conversation": {
        "speaker_a": "Ana", "speaker_b": "Ben",
        "session_1_date_time": "1:00 pm on 8 May, 2023",
        "session_1": [
            {"speaker": "Ana", "dia_id": "D1:1", "text": "I adopted a grey cat named Pixel last week."},
            {"speaker": "Ben", "dia_id": "D1:2", "text": "Nice! I started learning the violin."},
            {"speaker": "Ana", "dia_id": "D1:3", "text": "Look at this", "blip_caption": "a sunset over a lake"},
        ],
        "session_2_date_time": "2:00 pm on 9 June, 2023",
        "session_2": [
            {"speaker": "Ben", "dia_id": "D2:1", "text": "My violin teacher moved to Lisbon."},
            {"speaker": "Ana", "dia_id": "D2:2", "text": "Pixel knocked a plant over again."},
        ],
    },
    "qa": [
        {"question": "What is the name of Ana's cat?", "answer": "Pixel", "evidence": ["D1:1"], "category": 4},
        {"question": "Where did Ben's violin teacher move?", "answer": "Lisbon", "evidence": ["D:2:1"], "category": 2},
        {"question": "What did Ana photograph?", "answer": "a sunset", "evidence": ["D1:3; D9:9"], "category": 1},
        {"question": "What is Ben's dog called?", "answer": "none", "evidence": ["D1:2"], "category": 5},
        {"question": "Broken label", "answer": "?", "evidence": ["D"], "category": 4},
    ],
}]


def write(tmp_path):
    f = tmp_path / "locomo10.json"
    f.write_text(json.dumps(SAMPLE), encoding="utf-8")
    return f


def test_load_parses_evidence_and_skips_adversarial(tmp_path):
    (conv,) = bench.load(write(tmp_path))
    assert len(conv["notes"]) == 5
    assert [q["evidence"] for q in conv["queries"]] == [{"D1:1"}, {"D2:1"}, {"D1:3"}]  # D9:9 does not exist
    assert conv["skipped"] == 1                                                         # "D" is unusable
    assert all(q["category"] != "adversarial" for q in conv["queries"])
    photo = next(n for n in conv["notes"] if n.id == "D1:3")
    assert "sunset" in photo.body and "8 May, 2023" in photo.body


def test_keyword_engine_finds_the_evidence(tmp_path):
    convs = bench.load(write(tmp_path))
    m = bench.run(convs, "fts")
    assert m["questions"] == 3 and m["recall@10"] == 1.0
    assert m["recall@5"] >= 2 / 3


def test_chance_level_is_probability_of_a_random_hit(tmp_path):
    convs = bench.load(write(tmp_path))
    assert bench.chance(convs, k=1) == round(1 / 5, 3)
    assert bench.chance(convs, k=5) == 1.0


def test_metrics_count_empty_answers_as_misses():
    rows = [{"ids": [], "q": {"evidence": {"a"}, "category": "single-hop"}, "ms": 1.0},
            {"ids": ["b", "a"], "q": {"evidence": {"a"}, "category": "single-hop"}, "ms": 2.0}]
    m = bench.metrics(rows)
    assert m["recall@5"] == 0.5 and m["mrr@10"] == 0.25 and m["empty_answers"] == 1


def test_token_estimate_and_compact_mcp_output():
    assert bench.approx_tokens("") == 0 and bench.approx_tokens("abcde") == 2
    pretty = json.dumps({"a": [1, 2], "b": "x"}, indent=2)
    assert mcp.compact(pretty) == '{"a":[1,2],"b":"x"}'
    assert mcp.compact("not json") == "not json"
