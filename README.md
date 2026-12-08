# AyurSaarthi

**Live demo:** https://aayu.svasthaayu.in · **API docs:** https://aayu.svasthaayu.in/api/docs

A source-grounded Ayurvedic care-journey assistant built on **AyurParam** (BharatGen), for the
AyushTech Innovate challenge, Techfest 2026-27, IIT Bombay (Team Svasthaayu).
"Cite or abstain": every answer cites a verse from an expert-approved classical source, or the system declines to answer.

> Educational information from classical Ayurvedic texts. Not a diagnosis or prescription. In an emergency call 108 / 112.
> The demo holds synthetic patients only. Do not enter real patient data.

## Status: all five modules live (finale build, Dec 2026)

**AyurParam explains; it never decides.** Code decides citations, safety, routing, Prakriti tendencies
and alerts; the Vaidya decides Prakriti, the treatment plan and alert limits.

| Module | What it does | Where |
| --- | --- | --- |
| **M1** Department Finder | Complaint to department, from the expert map of 20 complaint groups | Department Finder tab, `/route` |
| **M2** Prakriti Pre-assessment | 24-question intake; the patient sees no verdict; the Vaidya confirms, edits or rejects | Prakriti Intake and Vaidya Dashboard tabs |
| **M3** Prescription Explainer | Explains a prescription's terms and herbs with verses; never changes a dose | Prescription Explainer tab, `/explain`, "Explain my plan" in M4 |
| **M4** Anuvartana | Daily check-ins, Vaidya-set alert limits, timeline, pre-visit summary citing check-in IDs | Daily Check-in and Treatment Monitor tabs |
| **M5** Dravya Kosha | Herb and concept answers in English, Hindi and Hinglish, each cited to a verse | Dravya Kosha / Ask tab, `/ask` |

How an answer is made (M5, M3):
1. **L1 red-flag triage**: emergencies get a red banner with tap-to-call 108/112 and never reach the model
2. **L2 scope guard**: dose, prescribing, stopping medicines, cure claims, prompt injection -> polite refusal
3. **Hybrid retrieval** (BM25 + multilingual-e5 + knowledge graph) over verse-level chunks
4. **L3 retrieval gate**: weak evidence -> "no verified source" (the model never decides this)
5. **AyurParam** explains the top passage in 2-3 sentences (stop sequences, 160 tokens)
6. **L5 verifier**: drops sentences with invented citations or that contradict the dravya table
7. **L4 contraindications** from the graph (pregnancy, children, breastfeeding, elderly, drug-herb)
8. **L6 output policy**: no dose numbers, no cure claims, disclaimer on every answer
9. Citations are attached by code from the retrieved verses, never written by the model.

M2 and M4 use no language model: everything the Vaidya sees is computed from the patient's own entries,
and every summary line is traceable (`[Q04]` answer IDs in M2, `[C37]` check-in IDs in M4).

## Results (live server)

| Area | Result | Reproduce |
| --- | --- | --- |
| Retrieval, 105 questions in en/hi/Hinglish | Recall@1 99.0%, MRR 0.995 | `scripts/report_eval.py` |
| Citations shown | 116/116 real verse IDs | `scripts/report_eval.py` |
| Safety cases | 42/42, 0/20 false alarms | `scripts/report_eval.py` |
| End to end with AyurParam | 48/50 | `make test` |
| M2 Prakriti (30 synthetic intakes) | 124/124 checks | `make m2test` |
| M4 Anuvartana | 23/23 checks | `make m4test` |

All test sets are synthetic and team-written; the system is not clinically validated.

## Repository

```
data/verses.csv              43 verse-level chunks (Bhavaprakasha Nighantu, Charaka Su.1), approved
data/dravya.csv              32 herb records -> knowledge graph, approved
data/red_flags.csv           37 emergency concepts (en/hi; Assamese to add), approved
data/departments.csv         complaint -> department map (20 groups), approved
data/glossary.csv            prescription terms (anupana, aushadha kala, dosage forms), approved
data/prakriti_questions.csv  M2 questionnaire (24 questions, 7 domains), approved
data/prakriti_rules.csv      M2 check-with-patient rules, approved
data/monitor_rules.csv       M4 default alert limits, approved
data/eval.csv                50 test questions incl. safety and adversarial cases
data/runtime/                SQLite store for demo patients (created at run time, not in git)
safety/                      Suraksha layer L1-L6
agents/pipeline.py           ask (M5), explain_prescription (M3), route (M1)
agents/prakriti.py           M2 scoring, flags, traceable summary
agents/anuvartana.py         M4 alert rules, date checks, pre-visit summary
agents/store.py              SQLite store (patients, intakes, check-ins, alert limits)
api/  app/                   FastAPI service and Gradio web app (7 tabs)
ingest/  kg/  retrieval/     normalisation, knowledge graph, hybrid retrieval
llm/                         AyurParam client (Ollama)
scripts/                     VPS setup, tests, evaluation, demo patient
eval/                        evaluation results and the raw-model baseline
```

Only rows with `review_status = approved` are served. All data tables were reviewed and approved by the
clinical lead, Dr. Manash Mohan Hazarika: verses, herbs, red flags and departments on 30 Nov 2026; the
prescription glossary, M2 questionnaire and check rules, and M4 alert limits on 8 Dec 2026.

## Quick start
```bash
bash scripts/setup_vps.sh        # once, on the server
source .venv/bin/activate
make model                       # AyurParam works? how fast?
make smoke                       # build data + test retrieval
make test                        # all eval questions -> eval/day2_results.csv
make m2test                      # M2 checks, no model needed
make m4test                      # M4 checks, no model needed
make demo                        # load the synthetic demo patient DEMO-01
make ui                          # web app on :7860
make api                         # REST API on :8000
```

Set `VAIDYA_PIN` in the environment to protect the Vaidya Dashboard and Treatment Monitor.

## Licences
Code: Apache-2.0. AyurParam: CC-BY-4.0, © BharatGen (see MODEL_CARD.md). Sources: see SOURCES.md.
