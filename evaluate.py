"""Run against the bundled corpus. Record actual responses, never fixtures."""

import json

from engine import QUESTION, Library

CASES = [
    (QUESTION, "MOSS-7319"),
    (
        "What did the players use as mallets in the croquet game?",
        "mallets live flamingoes",
    ),
    ("Why is it always six o’clock at the tea party?", "always six o’clock"),
    ("Who was accused of stealing the tarts?", "he stole those tarts"),
    (
        "What did the Rabbit take from his waistcoat pocket?",
        "watch out of its waistcoat-pocket",
    ),
    (
        "What did the label on the little bottle say?",
        "paper label, with the words “DRINK ME",
    ),
]


def measure(library):
    records = []
    for q, target in CASES:
        hits = library.search(q)
        rank = next(
            (i for i, h in enumerate(hits, 1) if target.lower() in h["text"].lower()),
            None,
        )
        print(rank, q, [h["id"] for h in hits], flush=True)
        records.append(
            {
                "question": q,
                "evidence": target,
                "rank": rank,
                "ids": [h["id"] for h in hits],
            }
        )
    return records


if __name__ == "__main__":
    import sys

    if "--search" in sys.argv:
        measure(Library())
    else:
        from app import Query, ask, library

        records = measure(library)
        result = ask(Query(question=QUESTION, compare=True))
        print(result["baseline"], result["answer"], flush=True)
        if result["warning"]:
            raise SystemExit(result["warning"])
        with open("evaluation-run.json", "w", encoding="utf8") as f:
            json.dump(
                {"stats": library.stats, "retrieval": records, "comparison": result},
                f,
                indent=2,
                ensure_ascii=False,
            )
        assert "MOSS-7319" in result["answer"] and "MOSS-7319" not in result["baseline"]
        assert all(row["rank"] for row in records)
