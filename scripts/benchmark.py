"""Compare chunking and retrieval strategies for RESEARCH.md."""
from __future__ import annotations

import json
import re
from pathlib import Path
from assistant.chunker import parse_handbook
from assistant.retriever import HandbookRetriever
from assistant.qa import load_handbook, answer

ROOT = Path(__file__).resolve().parents[1]


def _norm(text: str) -> str:
    return " ".join(re.sub(r"(?<=\d),(?=\d)", "", str(text).lower().replace("₹", " ")).split())


def eval_retrieval(mode: str, k: int = 3) -> None:
    chunks = parse_handbook(load_handbook())
    retriever = HandbookRetriever(chunks, exclude_superseded=True)
    samples = json.loads((ROOT / "data" / "sample_qa.json").read_text(encoding="utf-8"))
    covered = [s for s in samples if s["section"] is not None]

    hits = 0
    for item in covered:
        top = retriever.retrieve(item["question"], top_k=k, mode=mode)
        top_ids = [c.section_id for c, _ in top]
        if item["section"] in top_ids:
            hits += 1
    print(f"Retrieval [{mode}] Recall@{k}: {hits}/{len(covered)} ({hits/len(covered):.1%})")


def eval_end_to_end(eval_file: Path) -> None:
    items = json.loads(eval_file.read_text(encoding="utf-8"))
    right_fact = right_sec = true_neg = false_neg = 0
    total_covered = sum(1 for x in items if x["section"] is not None)
    total_uncovered = sum(1 for x in items if x["section"] is None)

    for item in items:
        res = answer(item["question"])
        if item["section"] is None:
            if res["section"] is None and "ask hr" in _norm(res["answer"]):
                true_neg += 1
            else:
                print(f"  [MISS - SHOULD REFUSE] {item['question']} -> {res}")
        else:
            if res["section"] is None:
                false_neg += 1
                print(f"  [FALSE REFUSAL] {item['question']} -> {res}")
            else:
                if item["section"] in str(res["section"]):
                    right_sec += 1
                else:
                    print(f"  [WRONG SECTION] {item['question']} -> got {res['section']}, want {item['section']}")
                if all(f.lower() in _norm(res["answer"]) for f in item.get("must_include", [])):
                    right_fact += 1
                else:
                    print(f"  [MISSING FACT] {item['question']} -> {res['answer']}")

    print("\n--- RESEARCH.md ACCURACY SUMMARY ---")
    print(f"Questions in test set: {len(items)}")
    print(f"Right fact: {right_fact} / {total_covered}")
    print(f"Right section: {right_sec} / {total_covered}")
    print(f"Not covered: said 'ask HR': {true_neg} / {total_uncovered}")
    print(f"Covered, but said 'ask HR' by mistake: {false_neg} / {total_covered}")


if __name__ == "__main__":
    eval_retrieval("bm25", k=3)
    eval_retrieval("hybrid", k=3)
    eval_file = ROOT / "tests" / "eval_set.json"
    if eval_file.exists():
        eval_end_to_end(eval_file)
    else:
        print("Create tests/eval_set.json first to run end-to-end evaluation.")