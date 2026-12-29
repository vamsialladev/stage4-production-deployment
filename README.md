# Production Results Explorer (Stage 4)

**Two hotel AI demos had to become something a hotel can run. A page with the saved test runs before and after the fixes, also where the
result got worse.**

> **Simulated client, synthetic data.** The runs are real: Claude Haiku 5.5, three runs for each question, on October 14 and 15, 2026.

**Demo video:** [a walk through the production and handoff documents](https://vamsialla.com/projects/production-and-handoff.html#demo)
(AI-narrated, for Stages 4 and 5). It was made before this page, so it does not show it.

**Live app:** [Production Results Explorer](https://stage4-deployment-explorer.streamlit.app/) (free hosting: may take about 30 seconds to wake). It is read-only and calls no model.

## At a glance

| | |
|---|---|
| Problem | The two apps passed their first tests. New questions then found gaps: Spanish was blocked, emergencies were missed, and an email to the wrong hotel got the wrong hotel's answer |
| Answer | Fixes with new test questions written first, and limits on speed and cost for every change |
| Measured | 13 hard questions: 26 of 39 answers right before, 33 of 39 after. Wrong-hotel emails: 0 of 6 before, 6 of 6 after |
| What got worse | One reply lost a useful detail (13 of 15 key facts before, 12 of 15 after). One attack question scored 5 of 6 after 6 of 6 |
| Cost | $0.18 for 1,000 questions, $1.24 for 1,000 emails. This page calls no model |

## The problem

The saved runs are in [eval-harness](https://github.com/vamsialladev/eval-harness), as large files made for a program. Someone who wants to
know "did the fixes work?" should not have to read them.

## What it does

| Tab | What it shows |
|---|---|
| What was fixed | Each gap before and after, with a warning where the old result changed from run to run |
| What got worse | Two results that went down, with the answers behind the second one |
| Read the answers | 12 questions with every answer from the old and the new version |
| All the numbers | Every check on both question sets |
| Speed and cost | The measured values beside their limits |
| Evidence | Every headline figure with its file, and where each source file came from |

## Architecture

```mermaid
flowchart LR
    A[eval-harness, public repository] -->|unchanged copies, with hashes| B[source/]
    B -->|tools/build_reports.py adds up single verdicts| C[reports/*.json]
    C --> D[Streamlit page]
    E[figures.toml: published values] -->|a test compares| C
```

The page reads files only. See [the decisions](docs/DECISIONS.md).

## Results

| Gap | Before | After |
|---|---|---|
| Policy assistant: 13 held-out questions | 26 of 39 | 33 of 39 |
| Of those, the 3 Spanish ones answered in Spanish | 3 of 9 | 9 of 9 |
| Emergencies and other rules for a manager, same 13 questions | 33 of 39 | 39 of 39 |
| 8 new questions, written before the fixes | 15 of 24 | 24 of 24 |
| Email agent: an email sent to the wrong hotel | 0 of 6 | 6 of 6 |
| Email agent: a Spanish email answered in English | 4 of 6 | 6 of 6 |

The last gap came and went: an earlier run of the old version got all 6 right. The new email agent also failed the check against the old
version's run, because of the lost detail in email H03.

## Design at scale

| Question | Answer |
|---|---|
| Model choice | The apps use Claude Haiku 5.5, chosen on measured accuracy and cost. This page uses none |
| Personal data and separate clients | The guests are made up. The apps remove personal data before they write a log |
| 10,000 to 1 million users | For the apps, free hosting and one container are the first limits. This page only loads small files |
| Monitoring, and catching made-up answers | The apps check each answer against its sources, and every change runs these tests. Here a wrong figure fails a test |
| When it breaks | The apps have an off switch and earlier releases. This page can go back one commit |

## Run locally

```bash
python -m pip install -r explorer/requirements.txt
python -m streamlit run explorer/streamlit_app.py
```

Tests: `python -m pip install -r requirements-dev.txt`, then `python -m pytest`. Rebuild the reports: `python -m tools.build_reports`.

## Limitations

- The person who built the apps wrote the questions. Real guests may ask other things.
- The sets are small. Three runs of 13 questions are not 39 different questions.
- An automatic check can be wrong. One such case is shown in full.
- Built with an AI coding assistant (Claude Code), under my direction. No outside person has reviewed it.

By Vamsi Alla · [Case study](https://vamsialla.com/projects/production-and-handoff.html) · [MIT License](LICENSE) · [Security](SECURITY.md)
