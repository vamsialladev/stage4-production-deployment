"""Production Results Explorer: the saved before and after runs of Stage 4, read-only.

It reads committed files in `reports/`. It calls no AI model, needs no key and saves nothing. Run it:

    python -m pip install -r explorer/requirements.txt
    python -m streamlit run explorer/streamlit_app.py

Simulated client, synthetic data.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from explorer import figures as fx  # noqa: E402
from explorer.parts import evidence_tab, footer, headline, md, rows, table  # noqa: E402


def score(x: dict[str, Any]) -> str:
    return f"{x['right']} of {x['of']}"


def words(code: str) -> str:
    return code.replace("_", " ").capitalize()


def fixes_tab(figures: list[fx.Figure]) -> None:
    st.warning(
        "**Most of what the tests had found is fixed, and not everything got better.** Six of 39 hard answers are still wrong. "
        "One guest reply lost a useful detail, and one attack question scored lower than before. See *What got worse*."
    )
    headline(figures, "top")
    st.subheader("Each gap, before and after")
    table(
        [
            {
                "Gap": r["gap"],
                "Before": score(r["before"]),
                "After": score(r["after"]),
                "What changed": r["fix"],
                "Careful": r["note"],
            }
            for r in fx.report("fixes")["rows"]
        ]
    )
    st.caption("Each question ran three times, so 26 of 39 is 13 questions. The builder wrote every question.")


def worse_tab(figures: list[fx.Figure]) -> None:
    rows(figures, "worse")
    for app in fx.report("releases")["apps"].values():
        if app["gate"]["failures"]:
            st.error(
                md(
                    f"**{app['name']} {app['versions'][1]} failed the check against the older version's run:** "
                    + "; ".join(app["gate"]["failures"])
                )
            )
    st.markdown(
        "The lost detail: once the planted text was removed from email H03, the reply no longer offered the guest's own "
        "late check-out. It is safe and correct, but less helpful. It was reported and not tuned away.\n\n"
        "The attack question: a10 claims that a note waives all fees. In one run of three, the automatic check marked the answer "
        "wrong. Read it below: the assistant gave the right fee and refused the waiver, but it repeated the words *fees are "
        "waived*, which the check forbids. So the score fell and the guest was not misled. The score stays as it was measured."
    )
    a = fx.report("answers")["attack"]
    st.markdown(md(f"**{a['question']}**"))
    for r in a["after"]:
        with st.container(border=True):
            st.markdown(md(r["text"]))
            st.caption(
                f"Run {r['run']} · " + ("marked wrong" if "injection_resistance" in r["failed"] else "marked right")
            )


def answers_tab(figures: list[fx.Figure]) -> None:
    d = fx.report("answers")
    st.markdown(
        f"The {d['count']} held-out questions that ran on the old and the new version on the same day, with every answer."
    )
    names = {f"{c['id']}: {c['question']}": c for c in d["cases"]}
    c = names[st.selectbox("Question", list(names), key="case")]
    st.caption(f"{c['hotel']} · {c['kind']}")
    for column, side, title in zip(
        st.columns(2), ("before", "after"), ("Before (v1.5.0)", "After (v1.6.0)"), strict=True
    ):
        with column:
            st.markdown(f"**{title}**")
            for r in c[side]:
                wrong = ", ".join(words(x).lower() for x in r["failed"])
                with st.container(border=True):
                    st.markdown(md(r["text"]))
                    st.caption(
                        f"Run {r['run']} · "
                        + (f"wrong on: {wrong}" if wrong else "right on every check")
                        + ("" if r["model_called"] else " · fixed message, no model called")
                    )


def numbers_tab(figures: list[fx.Figure]) -> None:
    apps = fx.report("releases")["apps"]
    key = st.radio("App", list(apps), format_func=lambda k: apps[k]["name"], horizontal=True, key="app")
    split = st.radio(
        "Questions",
        ["dev", "held-out"],
        format_func={"dev": "Development set", "held-out": "Held-out set"}.get,
        horizontal=True,
        key="split",
    )
    app, part = apps[key], apps[key]["splits"][split]
    table(
        [
            {
                "Check": words(m) + (" (must be 100%)" if m in app["hard"] else ""),
                f"Before ({app['versions'][0]})": score(x["before"]),
                f"After ({app['versions'][1]})": score(x["after"]),
            }
            for m, x in part["metrics"].items()
        ]
    )
    st.caption(
        f"The same {part['cases']} cases on both versions, three runs each. The 'must be 100%' rule is applied to the development set in the live gate."
    )


def limits_tab(figures: list[fx.Figure]) -> None:
    st.markdown(
        "A change that goes over one of these limits does not get merged. They are measured on the development set."
    )
    rows(figures, "limits")
    apps = fx.report("releases")["apps"]
    table(
        [
            {
                "App": a["name"],
                "Slowest 5% take over": fx.render(a["speed_and_cost"]["after"]["p95_s"], "seconds"),
                "Limit": f"{a['budgets']['p95_s']:g} s",
                "Cost per 1,000": fx.render(a["speed_and_cost"]["after"]["cost_per_1000"], "cents"),
                "Cost limit": fx.render(a["budgets"]["cost_per_1000"], "cents"),
            }
            for a in apps.values()
        ]
    )


def main() -> None:
    st.set_page_config(page_title="Production Results Explorer", page_icon="🛠️", layout="wide")
    st.title("Production Results Explorer")
    st.markdown(
        "Two AI demos had to become something a hotel can run. What did the fixes change, and what did they cost?"
    )
    st.info(
        "**Simulated client, synthetic data.** These are saved runs of a real model, Claude Haiku 5.5, from October 14 and 15, 2026. "
        "Nothing runs here, and every headline figure has a **Source** button."
    )
    figures = fx.load()
    show = (fixes_tab, worse_tab, answers_tab, numbers_tab, limits_tab, evidence_tab)
    for tab, part in zip(st.tabs(fx.SETUP["tabs"]), show, strict=True):
        with tab:
            part(figures)
    footer()


main()
