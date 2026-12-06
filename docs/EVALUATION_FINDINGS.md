# Expanded evaluation audit

## Recovery completed
The two HTTP-failed image requests were retried with the same model, prompt, canonical PNGs and generation settings. Both succeeded on their first new attempt. All 22 completed original responses, including wrong answers and the null abstention, are unchanged. The original run remains separate, with its file hash recorded as recovery lineage.

| System on the same 24 images | Correct | Accuracy | Both paired counts correct |
| --- | ---: | ---: | ---: |
| Gemini 3.5 Flash Lite, after transport recovery | 102/144 | 70.8% | 7/12 (58.3%) |
| Tesseract with fixed-layout parsing | 93/144 | 64.6% | 4/12 (33.3%) |

This is a descriptive result for this synthetic sample, not proof of statistical superiority. Recovery is a composite of 22 original responses and two retried transport failures, not a fresh 24-request rerun. There are no remaining transport failures or JSON parse failures in the recovered run. One explicit null spatial answer remains incorrect.

On exactly the six control images, the recovered image run scores 27/36 (75.0%) and the no-image control scores 3/36 (8.3%). This is the current matched ablation comparison. The earlier 83.3% six-image pilot is retained as historical evidence, not substituted for the expanded run.

Misplacement remains difficult: 2/24 correct. Do not rerun valid mistakes selectively. Source: runs/run_20261206_193410_recovery.json. Provider-returned model ID on the two recovered responses is gemini-3.5-flash-lite. The earlier responses record requested model IDs only.

The sections below document the original expanded run and the diagnosis that led to recovery.

## Original expanded-run result
Gemini 3.5 Flash Lite, normal image input: 92/144 correct (63.9%) across 24 scenes, 12 pairs and four seeds (100-103). Both counts are correct for 5/12 pairs (41.7%). There were 22 successful responses and two HTTP 429 rate-limit failures. Missing responses remain incorrect in the original end-to-end score.

Completed-response accuracy is 92/132 (69.7%). This is a separate conditional metric, not a replacement for 63.9%. One explicit null spatial answer is a model abstention. Neither failed request was silently removed or overwritten.

## Matched OCR comparison
On exactly the same 24 images, the fixed-layout OCR baseline scored 93/144 (64.6%), with 4/12 count pairs correct (33.3%). The tested model does not outperform OCR on end-to-end overall accuracy in this run. Its count/decision results and its global misplacement results should be discussed separately; this small descriptive study establishes no broad ranking.

## No-image control
All six no-image requests succeeded and returned parseable JSON. The score is 3/36 (8.3%); nulls are deliberate returned abstentions, not failed requests. The provider usage records text tokens without image tokens, and recorded image hashes/source IDs are null.

The comparable initial six-image normal pilot scored 30/36 (83.3%) on the exact same scene IDs. This supports image dependence on that small subset. It does not prove the benchmark has no shortcuts. Do not directly compare 63.9% on 144 questions with 8.3% on 36 as if they used the same sample.

## Observed failure
Global misplacement is weak: 2/24 correct end-to-end, or 2/22 completed responses. The standard seed-100 base image was visually audited: T30 in slot 4, P10 in slot 5 and R97 in slot 8 each disagree with their slot's shelf tag. The reference count of three is supported by the visible image.

For dense-101-changed, the model predicts four target units instead of five. It predicts two replenishment units instead of one, and inventory value 488 INR instead of 610 INR. This links a visual count error to downstream stock decisions in a synthetic example; it is not a real-store loss estimate.

## Reliability correction
The recorded provider errors specify a free-tier limit of 15 requests per minute and retry advice of roughly 15-20 seconds. The old short retry loop exhausted its attempts too early. The updated adapter spaces Gemini request starts by six seconds per process, honors bounded retry advice/Retry-After, adds jitter, and limits retries to transient errors. It now records HTTP attempt counts and provider-returned model versions on new responses. The old runs remain unchanged.

No new paid requests were made to generate this audit. Recovery should retry only the two transport-failed scene IDs and save a new derived run with explicit lineage. Do not retry valid wrong answers or abstentions selectively.

## Limits and demo claims
This is a small synthetic benchmark with fixed layouts, four seeds, correlated questions and a single evaluated API model. Performance varies across repeated runs; keep the initial pilot and expanded result. Exact cross-platform re-rendering differs between Linux and Windows; canonical images and their hashes remain intact.

For the demo, show generation, independent answer checks, a paired edit, the per-family failure profile, the clean matched no-image comparison, and the distinction between provider failure and model error. The benchmark's value is exposing and explaining these failures, not forcing the tested model to score highly.

See EVALUATION_AUDIT.json for exact matched counts and health details. Original raw runs are preserved in runs/.
