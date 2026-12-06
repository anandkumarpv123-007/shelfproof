# ShelfProof technical explanation

## Problem and application

A visually plausible inventory answer can cause a wrong purchasing action. A model might correctly read a shelf price but confuse similarly formatted SKU codes, count tags as products, or ignore misplaced units. ShelfProof creates controlled cases in which the correct visual and downstream business answers are known before the model is called.

## Task factory

A seeded Python generator creates eight slots, unique SKU codes, tag prices and minimum levels. Individual boxes can carry a SKU different from the tag under their slot. The renderer uses non-overlapping labelled boxes. Standard, dense and shifted-image conditions vary the presentation; the target SKU can occupy six different positions.

Each scene yields six tasks. The generator creates a paired version by replacing exactly one target-SKU box with the neighbouring tag's SKU. This lowers the target count by one, lowers its stock value by one unit price, increases misplacement by one, and preserves the price and spatial answers. Restock answers change only when the minimum threshold makes the intervention consequential.

## Reference validity

The primary oracle uses counts and tag lookups over the latent scene. A separate loop-based implementation recomputes all six answers. Batch validation checks agreement, unique IDs, image SHA-256, byte-identical re-rendering and counterfactual arithmetic. A hand-written fixture supplies expected values independently of the random generator. The tests additionally exercise 450 pairs across three conditions.

This verifies consistency with the structured scene; it is not proof that every image is human-readable. Non-overlapping geometry, a bundled font, PNG metadata checks and direct visual inspection of a representative image complement programmatic validation. Future rendering variants need additional visual audits.

## Evaluation isolation

The model receives only PNG data and question text, not seed metadata, latent scene attributes or reference answers. Request tests check that oracle records do not appear in the prompt. Public export excludes the oracle. Model responses are parsed into six scalar answers; invalid or absent answers are incorrect. Each image is sent in a separate request, with both pair variants in the evaluation but no shared conversation history. Request order is fixed and shuffled for repeatability.

Raw response, provider/model ID, experiment, image hash, token usage, elapsed time and parse status are recorded. Credentials are removed from the job configuration before persistence. External imports are labelled unverified.

## Executed findings

The shipped run evaluates an image-only Tesseract 5.5.0 baseline with a disclosed fixed-layout parsing prior and known-angle correction. Its solver generates all predictions from public PNGs/questions before the scorer reads reference answers.

- 250/360 exact answers correct: 69.4% overall.
- Price binding and spatial relation: 60/60 each.
- SKU counting and inventory value: 30/60 each.
- Replenishment: 37/60; misplacement: 33/60.
- Both counts correct in 14/30 pairs: 46.7%.
- Correct count delta in 19/30 pairs: 63.3%.

The gap between delta accuracy and both-count accuracy shows why a model that reacts to an image edit can still be wrong. For `standard-102-base`, the OCR system reads the unit price as 201 INR correctly but predicts 1 target unit instead of 6. That produces 6 replenishment units instead of 1 and a stock value of 201 INR instead of 1,206 INR. This is an observed synthetic failure, not a measured financial loss in a real shop.

A genuine Gemini 3.5 Flash Lite evaluation is included: 102/144 correct (70.8%), compared with 93/144 (64.6%) for OCR on the same 24 images. Both paired counts are correct in 7/12 Gemini pairs and 4/12 OCR pairs. Two HTTP rate-limit failures were retried in a separate recovery run, preserving every completed original response. On the same six control images, the recovered image run scores 27/36 (75.0%) versus 3/36 (8.3%) without images. Misplacement remains weak at 2/24 correct. All raw runs, original failures and recovery lineage are retained. These are small-sample descriptive results; see EVALUATION_FINDINGS.md for the full audit.

## Novelty and limits

The contribution is an auditable task-generation and paired evaluation workflow for SKU-to-action reasoning. No claim of being the first synthetic retail benchmark is made. The current scope does not establish photographic realism, deployment readiness or superiority over published benchmarks. The suite is small, shares seeds across conditions and contains correlated questions. Report descriptive scores and sample sizes; do not infer broad model rankings from this pilot.

## Provider integration references

- Gemini image understanding: https://ai.google.dev/gemini-api/docs/image-understanding
- OpenAI Chat Completions image content: https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create
- Anthropic Messages image content: https://docs.anthropic.com/en/api/messages

The code uses the Gemini generateContent endpoint, OpenAI-compatible Chat Completions and Anthropic Messages. Use a supported exact vision-model ID and perform a live-key smoke test before a demonstration.
