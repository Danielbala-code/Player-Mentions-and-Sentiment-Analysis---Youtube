# Contextual review of the 20 examples

These are AI-assisted analyst proposals, not model predictions or independent human ground truth. The user explicitly confirmed example 2 as a keep preference and example 6 as a sell preference. The user also described example 5 as negative towards Bowen; that confirms tone, while its transfer interpretation below remains an analyst proposal. Other comments were reviewed by the assistant rather than left for the user to diagnose.

S = support signing/keeping; O = oppose signing/keeping (including selling); N = no explicit transfer position; C = conditional/mixed/unclear. IDs, source videos, UTC dates, window positions and the frozen split are in [the protocol](results/stance_protocol.json). Full original wording stays in the local evidence app.

| Example | Player | Proposed stance | Reason and distinction |
|---:|---|---|---|
| 1 | Engels | S | Keeper is clarified as someone to retain, not a goalkeeper position. |
| 2 | Souček | S — user confirmed | Directly opposes letting him leave. The reported offer is the commenter's claim, not verified news. |
| 3 | Engels | S | Explicitly asks to keep him; favourable descriptions support that request. |
| 4 | Engels | O | Get rid is a direct departure preference, beyond performance criticism. |
| 5 | Bowen | O | Explicitly proposes selling him to fund replacements. User confirmed negative tone. |
| 6 | Engels | O — user confirmed | Calls him the obvious sale and criticises the inability to sell. |
| 7 | Souček | N | Praises effort and reports a belief about his wish to retire at the club; it does not directly state the writer's transfer preference. Club-colour shorthand alone cannot resolve a club. |
| 8 | Engels | N | Positive appraisal and a desired midfield partner, with no explicit acquisition or departure position. |
| 9 | Bowen | N | Mixed assessment of playing importance and captaincy, plus match cover; neither is a transfer decision. |
| 10 | Souček | C | Affection coexists with willingness to sell if a quoted price is met. The price condition controls the position. |
| 11 | Engels | C | Opposes selling at one price but allows it at a higher threshold. It is not unconditional support or opposition. |
| 12 | Souček | C | Willingness to sell depends on funding a replacement and whether that replacement is available. |
| 13 | Sancho | O | Explicit instruction to stay clear, reinforced by abuse and criticism. The positive VADER result is wrong for both the overall tone and this recruitment interpretation. |
| 14 | Pope | S | Direct request to acquire him; the percentage expresses conviction, not a fee. |
| 15 | Pope | N | Strong criticism of ball skills without an explicit sign/avoid preference. Negative tone alone is insufficient. |
| 16 | Sancho | N | Jury-service joke; no transfer preference. |
| 17 | Sancho | S | Expresses desire for him in a transfer-discussion context. The video context matters because the short sentence omits the verb sign. |
| 18 | Pope | S | Expresses satisfaction with the prospect of acquiring him; the general need for a miracle is not a specific transfer condition. |
| 19 | Sancho | O, review-sensitive | Prefers other January options because of positional fit. This is inferred opposition from the recruitment context, not a literal do-not-sign instruction. |
| 20 | Sancho | C, review-sensitive | Fitness concern plus a named alternative leaves the precise recruitment instruction unresolved. It could be read as implicit opposition; retain ambiguity rather than force agreement. |

## Timing and source integrity

The relevant time difference is comment publication minus publication of its source video. Video date, comment date, latest edit and collection date are shown separately in UTC. A first-six-hour cohort equalises observation duration, not views, audience mix or discussion subject. Collection time must not be mistaken for the time the opinion was expressed. Event-relative statements require a separately verified event timestamp; the video title alone is not that verification.

Source tracing uses immutable IDs rather than title similarity: request videoId, returned thread snippet.videoId, top-level comment ID, reply parentId and saved-table video ID. The saved raw responses are hash-checked and reconciled against the tables; see [the audit](results/source_audit.json). A comment can be in the right time window and still be joined to the wrong video, so those are separate checks.

Claret and blue is shared by West Ham and Aston Villa. Example 7 comes from a West Ham discussion, so its colours do not justify assigning an Aston Villa reference. The club identity should use explicit naming and source context; the transfer-stance ambiguity remains separate. Official references: [West Ham](https://www.whufc.com/en/news/be-a-part-of-billy-bonds-claret-and-blue-army-on-sunday), [Aston Villa](https://www.avfc.co.uk/news/2026/may/07/prematch-we-bleed-claret-and-blue/).

## How this affects model validation

These proposals are useful error-analysis and review aids. They are not 20 human labels. A model trained or evaluated on AI-proposed labels would measure agreement with those proposals, not independently established accuracy. The current experiment guard therefore remains in place. If a human later consults these proposals when annotating, the review is AI-assisted and must not be described as an independent blind evaluation.
