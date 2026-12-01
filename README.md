# Player mentions and transfer stance — YouTube case study

A Python/Streamlit research prototype that organises public YouTube discussion into explicit player mentions, transfer-language review candidates and source-linked evidence. The case uses six West Ham supporter-media videos published 19–30 November 2026. It does not estimate transfer value.

**Start here:** [case study and mathematics](CASE_STUDY.md) · [aggregate results](results/players.csv) · [dated player/video features](results/features.csv) · [source ledger](results/video_sources.csv)

## Transfer stance: the revised question

A user review exposed a false positive: an anti-Sancho comment was labelled Positive by VADER. The project now separates overall tone from support/opposition towards a player transfer. The lightweight experiment uses human labels, word TF-IDF features and regularised logistic regression; it needs no downloaded neural checkpoint.

**Publication status:** 2/20 human-reviewed stance labels. Pending complete human labels. No real-data stance accuracy measured yet.

The assistant has read and diagnosed **all 20 examples**, with proposed labels and reasons kept separate from the user's confirmations: [contextual review](ANALYST_REVIEW.md). The [source audit](results/source_audit.json) checks saved API response hashes, video/comment/reply links and the six-hour cohort. The review view includes UTC publication/edit/collection times and hours after each source video's publication.

The split was fixed as 12 training and 8 held-out examples before labels. A most-frequent-training-label classifier is the benchmark. VADER is retained as a different-task diagnostic, not scored as a stance model. [Read the question, mathematics and limits](STANCE_METHODS.md), [fixed protocol](results/stance_protocol.json), [current status](results/stance_status.json).

Run `python prepare_stance_sample.py` after collecting the original sample, then use the **Transfer stance** tab to label examples. Training is blocked until human review is complete. `python run_stance.py` runs the fixed experiment; raw text and private review files remain outside this repository.

## What the case contains

675 API-returned comments/replies; 348 eligible first-six-hour top-level comments; 117 comments naming at least one tracked player; 130 comment–player pairs. Snapshot completed 1 December 2026 at 02:57 UTC.

| Tracked player | Matching comments | Share of 348 eligible comments |
|---|---:|---:|
| Arne Engels | 45 | 12.9% |
| Tomáš Souček | 39 | 11.2% |
| Jarrod Bowen | 30 | 8.6% |
| Jadon Sancho | 11 | 3.2% |
| Nick Pope | 5 | 1.4% |

One comment can name several players. These are counts within selected discussions, not unique fans or a ranking of player value. Thirty-four Engels mentions came from one Engels-focused video, illustrating the importance of exposure and sample selection.

![Local app showing the saved case and explicit player mentions](assets/app_overview.png)

The image is a local-app screenshot. No website is hosted by this repository.

## How the algorithm works

```mermaid
flowchart LR
  A[Selected public videos] --> B[Paginated comments and replies]
  B --> C[Six-hour top-level cohort]
  C --> D[Explicit player aliases]
  C --> E[VADER whole-comment tone]
  C --> F[Transfer and amount cues]
  D --> G[Source-linked evidence and human review]
  E --> G
  F --> G
  G --> H[CSV and optional local Excel]
```

Player mention rate = matching eligible comments / all eligible comments. Names count once per comment. VADER supplies an existing English lexicon/rule baseline: its adjusted total S is normalised as S/sqrt(S*S+15), then labelled with thresholds +0.05 and -0.05. These are not probabilities. Whole-comment tone is never automatically assigned to a named player. Monetary expressions remain unverified comment text.

## What was checked

30 unit tests passed, covering cohort boundaries, review hashes, multi-player matching and monetary ambiguity. App checks exercised filters and review saving. Workbook checks reconciled 348 comments, 130 pairs and 30 feature rows and tested formula changes. See [verification record](results/verification.json).

Software checks do not establish sentiment accuracy. Human-labelled evaluation is outstanding; the case study describes an initial evaluation design. AI-assisted contextual review is not human ground truth.

<details>
<summary>View the earlier local Excel summary (before the stance experiment)</summary>

![Excel summary with formula-linked counts and video sources](assets/workbook_summary.png)

</details>

## Run locally

Python 3.12:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

This public repository contains code, aggregate results and screenshots. Original comments, private reviews, credentials and raw API responses are excluded. You can inspect the findings without running the app.

To collect a fresh case, set YOUTUBE_API_KEY privately in your environment and run:

```bash
python collect.py --out data/my_snapshot
python -m streamlit run app.py
```

sample.json records the six selected video IDs. Public records can change or disappear, so a fresh collection may differ from the archived aggregate results. The app also accepts one to eight video URLs and a key in a password field. Without a local snapshot, it displays collection instructions.

CSV exports use the Python dependencies above. Optional Excel regeneration currently uses a Windows-specific Codex artifact-tool runtime and is not portable with pip alone. The Excel image documents that local output; the full workbook with comment text is excluded from this repository.

## Scope and intended use

The purpose is to help an analyst locate public claims and inspect the original evidence beside a player profile. The purposive sample is not representative of a league or fan population. Channels sharing the Hammers Chat brand are not independent corroboration. No demographics, club buying interest, financial prediction or xTV improvement is inferred. A financial study would need dated transfer outcomes and chronological evaluation against a valuation baseline.

This is an independent portfolio prototype with no affiliation to or endorsement from TransferRoom, YouTube or the clubs/channels discussed.

## Sources

- [YouTube comment fields](https://developers.google.com/youtube/data/reference/rest/v3/comments)
- [VADER source and method](https://github.com/cjhutto/vaderSentiment)
- [TransferRoom xTV explanation](https://blog.transferroom.com/expected-transfer-value-xtv-qa)
