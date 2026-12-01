# Organising public transfer discussion into player evidence

An analyst looking at a player may encounter a mixture of recruitment preferences, quoted prices, criticism of performances and praise for a video presenter. A generic sentiment label collapses these into one number. This prototype preserves the distinctions and the original evidence.

The proposed use is a **public-conversation research panel alongside existing player information**. It helps an analyst find relevant comments and questions to investigate. It has not demonstrated an effect on transfer valuations, recruitment outcomes or research time saved.

## Data

The saved case contains six selected West Ham supporter-media videos published from 19–30 November 2026, discussing January priorities, reported player interest and fees. The snapshot completed at 02:57 UTC on 1 December 2026. There are 675 public API-returned comments/replies and 348 eligible first-six-hour top-level comments. The 128 collection requests, raw-response hashes, dates and pagination status are preserved privately.

This is a purposive demonstrator. Some channels share the Hammers Chat brand. Topic selection, presenter emphasis and overlapping audiences affect what appears in the comments. The case does not represent all supporters or the Championship. Video titles, reported offers and injury claims were not verified as football facts.

## What the case shows

| Tracked player | Explicit matching comments | Videos with matches | Eligible comments |
|---|---:|---:|---:|
| Arne Engels | 45 | 4 | 348 |
| Tomáš Souček | 39 | 3 | 348 |
| Jarrod Bowen | 30 | 5 | 348 |
| Jadon Sancho | 11 | 3 | 348 |
| Nick Pope | 5 | 1 | 348 |

There are 130 comment–player pairs across 117 comments. A comment can name several players. The dictionary is limited and identities remain local; no financial database has been joined.

**Exposure matters.** Thirty-four of the 45 Engels mentions appear in one video specifically discussing him. Thirty of the 39 Souček mentions appear in the reported-offer video. These counts demonstrate the effect of the chosen content, rather than a league-wide ranking of player attention or buying demand.

**Whole-comment sentiment can point at the wrong target.** The baseline scores a comment favouring other January options as Positive even though it questions Sancho's fit. Another comment praises Souček and criticises Kilman; its overall Negative label should not be attributed to Souček. A Bowen comment values his playing contribution while questioning captaincy. The app therefore separates document tone from explicit player review.

**Money requires context.** Ninety-eight comments contain transfer or price-like lexical cues. Six contain explicit currency expressions; eight contain unresolved number/unit expressions. These groups overlap and are not a precision estimate. One financial keyword concerns jury-duty pay, not football wages. A quoted £22 million can be retrospective spending criticism rather than a current offer; 22 million without a currency must remain unresolved. The tool retains the words and source, rather than converting them into transfer facts.

**Name matching needs exceptions.** One comment says Tim Pope. It is withheld from the Nick Pope count rather than silently treated as a typo. Other pronoun-only references remain unassigned.

## Model and review

The first version uses an explicit alias dictionary, deterministic topic/amount cues and VADER as a provisional whole-comment baseline. VADER is an English lexicon/rule method, not a model trained or validated on these football comments. No sentiment accuracy or financial prediction is claimed.

Wayne supplied the extraction logic and tests. Kent performed a purposive AI-assisted contextual audit of 15 comment–player pairs and three issues. This audit is a draft, not independent human ground truth or a representative estimate of sentiment prevalence. All human-review fields remain unconfirmed until the user reviews them.

The local app lets the analyst inspect source links, exclude name mismatches, record whole-comment and player-specific labels separately, and export the evidence. Reviews are tied to wording hashes and stale AI audits are suppressed for a different snapshot. The workbook's editable inclusion and review fields drive formulas and a native chart.

## Connection to TransferRoom

TransferRoom describes xTV using player/economic characteristics, comparable transfers and private marketplace signals. Our component supplies a different type of evidence: dated public discussion. It could be attached to a player profile after identity mapping, helping analysts inspect claims and prepare questions. It does not explain xTV's calculation or measure club willingness to pay.

A subsequent valuation experiment would compare the same historical transfers under a baseline and a model augmented with prior-publication YouTube features. It would need reliable contract/performance/fee data, a fixed decision date and chronological evaluation. Post-announcement information must not leak into the prediction. Undisclosed fees and players who do not transfer are not zero-fee labels.

## Next human check

Review the marked Sancho, Souček, Bowen and Pope examples in the Player review tab. Confirm the football interpretation, choose which types of claim are useful, and label an independently selected sample before estimating model accuracy. A before/after research task could then test whether the interface actually saves analyst time.

The project is a bounded prototype for discussion, with a working local interface and inspectable code. It is not a commercial product integration.

## Interview explanation of the algorithm

An algorithm is a defined sequence of operations. Here, deterministic name matching and transfer-language rules produce inspectable evidence, while an existing VADER model suggests whole-comment tone. We have not fitted new parameters to these comments.

For player p, mention rate is the number of eligible comments explicitly matching p divided by the number of eligible comments. Engels has 45/348 = 12.9% in this selected corpus. A comment can count for multiple players. This is a descriptive rate, not a probability of a transfer or a measure of value.

VADER looks up sentiment-bearing words, applies rules such as negation and emphasis, then normalises their adjusted total S as S/sqrt(S*S+15). We use compound >=0.05 for Positive, <=-0.05 for Negative, otherwise Neutral. The score is not a calibrated probability and does not identify which player a comment praises. See the linked VADER implementation for the complete rules.

Software validation checks collection boundaries, identity handling, review persistence and reconciliation. Twenty unit tests, app checks and workbook formula checks passed. These checks do not establish sentiment accuracy.

A quick semantic validation would independently sample 50 comments across the six videos, hide model output, and manually annotate explicit references to the five tracked players, whole-comment tone and transfer cues under written definitions. Use a second human on a subset where possible; record disagreement rather than treating an AI audit as ground truth. Compare whole-comment predictions with whole-comment labels, report the confusion matrix and per-class precision/recall plus macro-F1. Check false name matches and missed explicit names separately. Keep purposively selected tricky examples outside that random evaluation set. Fifty comments provide an initial error check with substantial uncertainty, not general validation across clubs or languages.

Financial validation is a separate future experiment requiring dated realised transfer outcomes and appropriate player/contract/performance data. This pilot supplies no evidence of xTV improvement.
