# Learning to classify transfer stance

## Question and labels

Does a comment express a transfer preference towards its named player? Acquisition and retention are covered separately in interpretation: support signing/keeping, oppose signing/keeping (including selling), no explicit transfer position, or conditional/mixed/unclear. Praise or criticism alone is not a transfer instruction. Selection for a match is not a transfer. Price-dependent positions are conditional.

This reframes the question after a real error review. VADER labelled the user's abusive anti-Sancho comment Positive (+0.7717). Its recognised contributions were lazy -1.5, play +1.4, championship +1.9, sure +1.3 and clear +1.6. The total +4.7 normalised to +0.7717; the masked insult was unrecognised. Normalising apostrophes alone left an incorrect +0.5047. This is a documented baseline failure, not evidence that every VADER label is wrong.

## Inputs and fixed protocol

Twenty purposively selected real comments contain one explicit tracked-player match each. Review IDs and a 12-training/8-test split were fixed before the user's labels. Selection is diagnostic, not representative; several comments name untracked people as well. Hashes and source IDs are in results/stance_protocol.json. Raw wording and private labels are stored locally. Public annotations, if supplied, contain only IDs, wording hashes, review source and labels.

Labels must come from the user. AI contextual notes and VADER predictions are not training labels. Changed raw wording, target identity or hash invalidates a review. The app hides predictions during annotation and blocks training until review is complete. Rewriting the frozen split is rejected by the CLI/UI manifest check.

## Representation and model

Timing is displayed separately: video publication, comment publication, latest edit and collection timestamps (all UTC), plus hours after video publication and the six-hour cutoff. The primary cohort uses comment publication relative to its video, excludes later-edited wording, and requires a mature window. Collection time is not the time the opinion was expressed. These timestamps are context, not classifier predictors, and do not by themselves establish whether a comment preceded an independently verified transfer event. Club colours alone are not sufficient for entity resolution: claret and blue is shared by West Ham and Aston Villa.

1. Normalise diacritics/case and typographic apostrophes. Replace aliases for the named player with targetplayer to reduce direct player-name memorisation. This does not remove every possible identity clue.
2. Extract word unigrams and bigrams. Keep negations; do not remove stop words. Fit the vocabulary and IDF weights on training text only.
3. Fit L2-regularised logistic regression with C=1, lbfgs and max_iter=1000. Hyperparameters are fixed for this experiment.

For a feature j occurring tf times in a training document, sublinear term frequency is 1+log(tf). Smoothed IDF is log((1+n)/(1+df_j))+1, with n training documents and df_j documents containing j. Each feature row is L2-normalised.

The classifier learns a weight w_kj and intercept b_k for each stance class k. Its score is z_k=b_k+sum_j(w_kj*x_j). For multiple classes, softmax produces p_k=exp(z_k)/sum_l(exp(z_l)); the highest score supplies the prediction. A binary fit uses the corresponding logistic formulation. Scores are not calibrated probabilities of correctness. Training balances fit against a penalty on large weights; it does not manually declare every occurrence of a word positive or negative.

## Evaluation and limitations

Fit a most-frequent-training-label classifier as the benchmark. Compare it and logistic regression on the same eight held-out comments. Report correct/total, class support, a confusion matrix and macro-F1 over classes actually present in the test labels. Disclose absent training/test classes. VADER whole-comment sentiment is a different target and is not scored as a stance classifier.

Exact raw duplicates and identical masked input across splits are rejected. Held-out comments may share videos, source brands, topics and audiences with training comments; this is not a new-video or future-period validation. Eight examples cannot establish a dependable accuracy estimate or performance across a league. No test-set tuning, financial prediction, demographic inference or xTV improvement is claimed. A small trained model can fail; report that outcome rather than replacing test labels or selecting only successes.

## Reproduce locally

After collecting the sample videos with a private YouTube key:

```bash
python prepare_stance_sample.py
python -m streamlit run app.py
```

Use the Transfer stance tab to label the fixed examples. Then run the guarded experiment button or:

```bash
python run_stance.py
```

Raw comments and reviews are deliberately excluded from the public repository. A new API collection may differ; changed wording requires fresh review. See results/stance_status.json for whether real labels/results were available at publication. Software tests use synthetic fixtures only; they do not establish NLP accuracy.

The scoring interface is small: model_text prepares input; fit_model learns from training rows; run_experiment evaluates the frozen holdout. These functions can later support a separately validated contextual model without changing collection or source tracing.

References: [scikit-learn text features](https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction), [logistic regression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html), [VADER](https://github.com/cjhutto/vaderSentiment).
