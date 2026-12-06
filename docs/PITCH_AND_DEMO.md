# ShelfProof submission copy and demo

## Project title

ShelfProof — Verifiable Visual Tasks for Retail Inventory Reasoning

## Short description

ShelfProof generates synthetic shelf images, visual questions and independently recomputed reference answers to evaluate AI inventory reasoning. Paired scenes change one product code while keeping the shelf fixed, making it possible to test whether counts and stock decisions follow the visual evidence. The prototype includes a reproducible generator, six question families, API model adapters, raw evidence and a dashboard for inspecting failures.

## Problem statement

Track 2: Visual Task Factory. Build synthetic visual tasks with independently verified answers and use them to assess visual understanding. Our application is retail inventory: counting a requested SKU across slots, interpreting shelf tags, detecting misplaced units and calculating replenishment.

## What makes the approach useful

A single overall score can hide business-critical mistakes. ShelfProof connects perception failures to stock decisions and evaluates controlled one-box interventions. Reference answers come from a structured scene and a separate validator. Models receive only image pixels and questions. The dashboard separates executed pixel-baseline evidence, model API runs, imported predictions and engineering controls.

## Current execution evidence

60 images, 360 questions and 30 matched pairs are included and validated. All 40 automated tests passed. The executed Tesseract image-only baseline scored 69.4% overall and 46.7% paired count accuracy. Raw TSV and prediction evidence is included. Gemini 3.5 Flash Lite was evaluated on 24 images and 144 questions: 70.8% accuracy after recovery of two transport failures, versus 64.6% for OCR on the same images. The matched six-image no-image control scored 8.3%, versus 75.0% with images. Raw responses, failures and recovery lineage are retained.

## Ninety-second demonstration

**0:00–0:15 — Problem.** “A shelf-reading AI can get the price right and still make the wrong stock decision. ShelfProof lets us measure those errors with verifiable visual tasks.”

**0:15–0:35 — Generation.** Open Scene studio. Generate seed 104. Point to coded boxes and shelf tags. Switch to Counterfactual pair. Reveal the reference answers and show that one target box changed while the tags stayed fixed. Mention that new seeds create new tasks.

**0:35–0:55 — Validation.** Explain the six question families. Show `docs/validation.json`: all 60 images, 360 questions and 30 pairs passed independent recomputation and integrity checks. Explain that the provider never sees the answers.

**0:55–1:15 — Actual evidence.** Open Evidence & results and inspect the Tesseract pixel baseline. Show its 69.4% accuracy, the lower paired count score and one failure. For `standard-102-base`, explain the 1-versus-6 count and the incorrect replenishment decision. Do not call this a GPT/Gemini result.

**1:15–1:30 — Reuse.** Open Model evaluation. Explain how the same suite can evaluate a supported vision model and run no-image/wrong-image controls. Show the recovered Gemini run and the six-image no-image control. Explain the transport-recovery lineage and the remaining misplaced-stock failures. Finish with the public task export and source instructions.

## Before portal submission

- Run a genuine vision model when a working key is available. A small disclosed run is better than invented large-scale coverage.
- Review the participant dashboard's actual mandatory fields and current upload limits.
- If a presentation template is mandatory, transfer this verified content into that template. This package does not claim to include the organiser's template.
- Record the working demo from the running app. Do not submit the script in place of a requested video.
- Ensure any repository URL or hosted demo actually exists and is accessible before entering it.
- Keep API keys and private team information out of all uploads.

## Judge Q&A

**Is the oracle another LLM?** No. It is derived from the scene data and recomputed with separate code.

**Can you prove the image matters?** Paired edits test response changes; no-image and wrong-image model runs are supported. Those model ablations must actually be run before claiming their results.

**Why not use only OCR?** The actual OCR result exposes a gap: price reading is correct while SKU counting and downstream calculations fail. A multimodal-model comparison remains to be executed.

**Does this work on real store photos?** That is unproven. This prototype controls synthetic visual evidence so errors can be diagnosed precisely.

**Why is the pair score lower than delta accuracy?** Two wrong counts can still differ by one. We require both answers to be right for paired count accuracy.

**What would you improve next?** Genuine multimodal-model comparison, more layouts/fonts, stronger visual audit, unseen-seed holdouts and calibrated photographic evaluation. These are future work, not shipped claims.

## Verified final demonstration result
Use the recovered 144-question run as the main Gemini result. Show 70.8% overall accuracy and 58.3% paired count accuracy. Show the matched OCR result of 64.6% and 33.3%. Explain that misplacement is only 2/24 correct. For the ablation, compare the same six images: 75.0% with images versus 8.3% without images. Disclose that two HTTP 429 failures were recovered separately; all valid original answers were preserved.
