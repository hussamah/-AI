# /eval: evaluation harness (Phase 1)

Built in Phase 1. It will report, separately for each language and dialect
(MSA, Iraqi dialect, English):

- precision, recall, and false-positive rate
- share of cases that fall in the inconclusive band (40%-60% initially)
- latency against the target of under 15 seconds for typical inputs

Private validation data is stored outside the repository (`eval/data/private/` is git-ignored).
Training data may only be generated with open-weight models under commercial-use licenses
(e.g., Apache 2.0 or MIT). Outputs from commercial AI APIs are not used.
