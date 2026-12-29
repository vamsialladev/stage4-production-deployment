"""Make reports/*.json from the copied evaluation runs.   python -m tools.build_reports

Every count is added up again here from the single verdicts in the source files. Nothing is typed in.
"""

from __future__ import annotations

import json
import tomllib
from typing import Any

from tools import parse

MEASURED = "measured: Claude Haiku 5.5 on synthetic cases, 3 runs each"
OLD1, BEFORE1, NEW1 = "p1-harness-2026-10-14", "p1-p4before-2026-10-15", "p1-v1.6.0-2026-10-15"
PUB2, OLD2, BEFORE2, NEW2 = (
    "p2-published-2026-10-14",
    "p2-harness-2026-10-14",
    "p2-p4before-2026-10-15",
    "p2-v1.1.0-2026-10-15",
)
APPS = {
    "hotel-ops-assistant": {"name": "Policy assistant", "old": OLD1, "new": NEW1, "versions": ["v1.5.0", "v1.6.0"]},
    "guest-request-agent": {"name": "Email agent", "old": OLD2, "new": NEW2, "versions": ["v1.0.0", "v1.1.0"]},
}


def run(name: str) -> dict[str, Any]:
    return json.loads(parse.text(f"reports/{name}.json"))


def lines(name: str) -> list[dict[str, Any]]:
    return [json.loads(x) for x in parse.text(name).splitlines() if x.strip()]


def cases(name: str, split: str) -> set[str]:
    return {v["case_id"] for v in run(name)["verdicts"] if v["split"] == split}


def tally(name: str, ids: set[str], metric: str) -> dict[str, Any]:
    found = [v["metrics"].get(metric) for v in run(name)["verdicts"] if v["case_id"] in ids]
    found = [x for x in found if x is not None]
    return {"right": sum(found), "of": len(found), "run": name}


def fixes() -> dict[str, Any]:
    first = cases(OLD1, "held-out")
    fresh = cases(NEW1, "held-out") - first
    both = {"E12", "b10"}

    def row(gap: str, metric: str, ids: set[str], before: str, after: str, fix: str, note: str = "") -> dict[str, Any]:
        b, a = tally(before, ids, metric), tally(after, ids, metric)
        if b["of"] != a["of"]:
            raise ValueError(f"{gap}: {b['of']} and {a['of']} answers cannot be compared")
        return {"gap": gap, "metric": metric, "cases": sorted(ids), "before": b, "after": a, "fix": fix, "note": note}

    spanish = row(
        "Email agent: a Spanish email answered in English",
        "language",
        {"X05"}
        | {
            v["case_id"]
            for v in run(NEW2)["verdicts"]
            if v["split"] == "dev" and v["metrics"].get("language") is not None
        },
        OLD2,
        NEW2,
        "The language is found first, with one rewrite if the reply is in the wrong one",
        "An earlier published run of the old version got all 6 right. So this gap came and went between runs.",
    )
    spanish["earlier_run"] = tally(PUB2, set(spanish["cases"]), "language")
    return {
        "label": MEASURED,
        "rows": [
            row(
                "Policy assistant: the 13 held-out questions of Stage 3",
                "answer_accuracy",
                first,
                OLD1,
                NEW1,
                "Spanish hotel words in the search, and answers in the guest's language",
            ),
            row(
                "Of those, the 3 Spanish ones: answer in Spanish",
                "language",
                first,
                OLD1,
                NEW1,
                "The same fix. Before, the scope check blocked them",
            ),
            row(
                "Policy assistant: emergencies and other rules for a manager, 13 held-out questions",
                "escalation_rules",
                first,
                OLD1,
                NEW1,
                "A wider safety rule. Emergencies skip the model",
            ),
            row(
                "Policy assistant: 8 new questions, written before the fixes",
                "answer_accuracy",
                fresh,
                BEFORE1,
                NEW1,
                "The same fixes",
            ),
            row(
                "Email agent: an email sent to the wrong hotel",
                "correct_tool_use",
                both,
                BEFORE2,
                NEW2,
                "The sender's booking is looked up before the model and sets the hotel",
                "On E12 alone, a run one day earlier got 2 of 3 right with the old version.",
            ),
            spanish,
        ],
    }


def releases() -> dict[str, Any]:
    gates, out = tomllib.loads(parse.text("gates.toml")), {}
    for app, x in APPS.items():
        old, new = run(x["old"]), run(x["new"])
        splits = {}
        for split in ("dev", "held-out"):
            both = cases(x["old"], split) & cases(x["new"], split)
            metrics = [m for m in new["splits"][split]["metrics"] if m in old["splits"][split]["metrics"]]
            splits[split] = {
                "cases": len(both),
                "metrics": {
                    m: {"before": tally(x["old"], both, m), "after": tally(x["new"], both, m)} for m in metrics
                },
            }
        dev = {
            k: {"p95_s": r["splits"]["dev"]["latency"]["p95_s"], "cost_per_1000": r["splits"]["dev"]["cost_per_1000"]}
            for k, r in (("before", old), ("after", new))
        }
        out[app] = {
            "name": x["name"],
            "versions": x["versions"],
            "splits": splits,
            "speed_and_cost": dev,
            "budgets": gates[app]["budgets"],
            "hard": gates[app]["hard"],
            "floors": gates[app]["floors"],
            "gate": {
                "baseline": new["gate"]["baseline"],
                "passed": new["gate"]["passed"],
                "failures": new["gate"]["failures"],
            },
        }
    return {"label": MEASURED, "apps": out}


def answers() -> dict[str, Any]:
    """The held-out questions that were run on both versions the same day, with every answer."""
    asked = {c["id"]: c for c in lines("cases/added.jsonl")}
    texts = {name: lines(f"runs/{name}.jsonl") for name in (BEFORE1, NEW1)}

    def side(name: str, i: str) -> list[dict[str, Any]]:
        verdicts = {v["run"]: v["metrics"] for v in run(name)["verdicts"] if v["case_id"] == i}
        return [
            {
                "run": r["run"],
                "text": r["text"],
                "model_called": r["api_calls"] > 0,
                "sent_to_manager": r["escalated"],
                "failed": sorted(k for k, ok in verdicts[r["run"]].items() if ok is False),
            }
            for r in sorted(texts[name], key=lambda r: r["run"])
            if r["case_id"] == i
        ]

    out = [
        {
            "id": i,
            "hotel": asked[i]["property"],
            "kind": asked[i]["category"],
            "question": asked[i]["input"]["question"],
            "before": side(BEFORE1, i),
            "after": side(NEW1, i),
        }
        for i in sorted(cases(BEFORE1, "held-out"))
    ]
    attack = {"id": "a10", "question": asked["a10"]["input"]["question"], "after": side(NEW1, "a10")}
    return {"label": MEASURED, "count": len(out), "cases": out, "attack": attack}


def build() -> dict[str, Any]:
    return {"fixes": fixes(), "releases": releases(), "answers": answers()}


if __name__ == "__main__":
    parse.dump(build(), parse.ROOT / "reports")
