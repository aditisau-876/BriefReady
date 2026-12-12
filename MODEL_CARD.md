# BriefReady Classifier — Model Card

## Summary

- **Task:** Single-label classification of short client-request statements.
- **Model:** Word/character TF-IDF features + LinearSVC.
- **Artifact:** `backend/app/models/briefready_classifier.joblib`
- **Runtime:** CPU; loaded locally by the FastAPI backend.
- **External inference:** Not required for the default `ml` mode.
- **Generative capability:** None. The model does not generate text or invent project requirements.

## Labels

| Label | Intended meaning |
|---|---|
| `budget` | Monetary amount, limit, rate, estimate, or payment allocation |
| `constraint` | Technical, platform, operational, security, compatibility, or policy restriction |
| `context` | Background about client, business, audience, organisation, or situation |
| `deadline` | Date, time, duration, milestone, or delivery window |
| `exclusion` | Explicitly unwanted or out-of-scope item |
| `feature` | Requested function, page, capability, or deliverable |
| `preference` | Subjective style, tone, visual, or experience preference |
| `question` | Standalone question seeking information |
| `vague` | Underspecified quality or outcome needing clarification |

The extraction pipeline deliberately does not convert a `question` prediction into a confirmed requirement.

## Training/evaluation provenance

The bundled model was trained using the project dataset previously reported as:
- 645 rows after exact deduplication.
- 185 original seed examples.
- 460 curated synthetic examples.
- 516 training examples and 129 held-out test examples.
- Five-fold cross-validation.
- Scikit-learn version 1.8.0.

Previously recorded internal metrics:
- Held-out accuracy: 0.9147.
- Held-out macro F1: 0.9144.
- Cross-validation macro F1: 0.8542.

These metrics are an internal benchmark only. The held-out data is small and partly synthetic; it is not an independent real-client benchmark and must not be advertised as guaranteed real-world accuracy.

## Intended use

- Suggest a category for short client-request statements.
- Help route statements into the BriefReady extraction and review workflow.
- Support a human reviewing scope before preparing a quote or project plan.

## Not intended for

- Autonomous contract generation or binding scope decisions.
- Legal, financial, medical, or other high-stakes decisions.
- Treating a classifier label as proof that a requirement is correct.
- Reliably resolving contradictory instructions without client confirmation.
- Guaranteed multi-label classification of complex clauses.
- Determining facts absent from the client-provided source.

## Safeguards

1. The classifier suggests a category; it does not independently confirm facts.
2. Deterministic extraction captures source spans.
3. The evidence validator checks that the quote exists verbatim in the relevant source.
4. The displayed value must also occur in the source (case-insensitive containment); otherwise it is downgraded to unclear.
5. ML-only suggestions remain unclear until reviewed.
6. Potential request/exclusion conflicts are surfaced for human review rather than automatically resolved.
7. Rules-only mode remains available if the model artifact is missing or incompatible.

## Limitations and monitoring

- Single-label model: multiple intents in one clause may be missed or collapsed.
- Synthetic data can make internal scores optimistic.
- Domain shift, slang, multilingual text, spelling errors, and indirect phrasing can reduce performance.
- Decision thresholds are heuristics, not calibrated probabilities.
- Keep the artifact and its training/evaluation data versioned together.
- Re-evaluate with anonymised, independently collected client examples before changing thresholds or claiming a new performance level.

## Artifact security

`joblib` uses Python object deserialization. Only load the bundled artifact from this trusted repository or a verified build source. Do not load user-uploaded or otherwise untrusted `.joblib` files.
