# Evaluation results

## 1. All modes

| Mode | Right | Wrong | Missed | Precision | Recall | F0.5 | Exact match | Correct sentences changed | Right category | Time |
|---|---|---|---|---|---|---|---|---|---|---|
| Change nothing | 0 | 0 | 57 | 100.0% | 0.0% | 0.000 | 15 of 60 (25%) | 0 of 15 (0%) | - | 0.00 s |
| Raw T5 | 34 | 1 | 24 | 97.1% | 58.6% | 0.859 | 41 of 60 (68%) | 1 of 15 (7%) | - | 0.43 s |
| LanguageTool | 15 | 4 | 42 | 78.9% | 26.3% | 0.564 | 25 of 60 (42%) | 0 of 15 (0%) | 7 of 10 (70%) | 0.06 s |
| T5, without Other | 28 | 0 | 30 | 100.0% | 48.3% | 0.824 | 36 of 60 (60%) | 0 of 15 (0%) | 18 of 21 (86%) | 0.43 s |
| Hybrid, no gate | 29 | 3 | 29 | 90.6% | 50.0% | 0.780 | 36 of 60 (60%) | 0 of 15 (0%) | 17 of 21 (81%) | 0.48 s |
| **Hybrid (our app)** | 27 | 1 | 30 | 96.4% | 47.4% | 0.799 | 36 of 60 (60%) | 0 of 15 (0%) | 17 of 21 (81%) | 0.52 s |

Detection: the right place is enough, even with the wrong new words.

| Mode | Precision | Recall | F0.5 |
|---|---|---|---|
| Change nothing | 100.0% | 0.0% | 0.000 |
| Raw T5 | 97.1% | 58.6% | 0.859 |
| LanguageTool | 89.5% | 29.3% | 0.634 |
| T5, without Other | 100.0% | 49.1% | 0.828 |
| Hybrid, no gate | 93.8% | 51.7% | 0.806 |
| **Hybrid (our app)** | 96.4% | 47.4% | 0.799 |

## 2. Our app by type of mistake

| Type (named by ERRANT) | Needed | Right | Wrong | Missed | Recall |
|---|---|---|---|---|---|
| Subject-verb agreement | 12 | 9 | 0 | 3 | 9 of 12 (75%) |
| Other | 11 | 0 | 0 | 11 | 0 of 11 (0%) |
| Article and determiner | 7 | 4 | 0 | 3 | 4 of 7 (57%) |
| Verb tense and aspect | 7 | 6 | 0 | 1 | 6 of 7 (86%) |
| Singular/plural noun | 7 | 2 | 0 | 5 | 2 of 7 (29%) |
| Pronoun agreement | 6 | 1 | 0 | 5 | 1 of 6 (17%) |
| Spelling | 3 | 3 | 0 | 0 | 3 of 3 (100%) |
| Preposition | 3 | 2 | 1 | 1 | 2 of 3 (67%) |
| Word order | 1 | 0 | 0 | 1 | 0 of 1 (0%) |
| **Total** | 57 | 27 | 1 | 30 | 27 of 57 (47%) |

## 3. The 10 sentences from the brief

| No. | Input | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | She go to college every day. | She goes to college every day. | She goes to college every day. | Pass |
| 2 | He have completed the assignment. | He has completed the assignment. | He has completed the assignment. | Pass |
| 3 | They was playing cricket. | They were playing cricket. | They were playing cricket. | Pass |
| 4 | I am interested on NLP. | I am interested in NLP. | I am interested in NLP. | Pass |
| 5 | Each student have submitted the report. | Each student has submitted the report. | Each student has submitted the report. | Pass |
| 6 | The results of the experiment is significant. | The results of the experiment are significant. | The results of the experiment are significant. | Pass |
| 7 | She discussed about the research proposal. | She discussed the research proposal. | She discussed the research proposal. | Pass |
| 8 | He bought an university book. | He bought a university book. | He bought a university book. | Pass |
| 9 | I have seen him yesterday. | I saw him yesterday. | I have seen him yesterday. | **Fail** |
| 10 | The students completed their assignments. | The students completed their assignments. | The students completed their assignments. | Pass |
