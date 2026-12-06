# ShelfProof

**A reproducible Visual Task Factory for retail inventory reasoning.**

Code_Forge AI | Innodata AI Hackathon 2026 | Track 2: Visual Task Factory

ShelfProof generates shelf images, six visual question families, independently recomputed reference answers, and paired scenes in which one product code changes. It scores conventional OCR or API vision models without sending reference answers to the provider.

## Start on Windows

1. Extract the project ZIP completely.
2. Double-click `start_windows.bat`. Python 3.10+ and internet access for the initial Pillow install are required. The development environment used Python 3.12.16 and Pillow 13.0.0.
3. The dashboard opens at **http://localhost:8080**.
4. For model runs, choose **Model evaluation**, select your provider, enter an exact vision-model ID and enter your own key locally. Start with **3 pairs / 6 requests**. Never paste credentials into the submission or commit them.

The generator, paired comparisons, reference answers, recorded OCR results and exports work without any API key. A fresh API evaluation requires a valid key, quota and network access. ChatGPT Plus does not supply API credits for these integrations.

## Start with Python

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py --open
```

Open http://localhost:8080 if a browser does not open automatically. Use `--port 8081` if port 8080 is occupied.

## Docker

```bash
docker compose up --build
```

Open http://localhost:8080. Compose binds only to the local host. The `runs/` folder is mounted so evaluation evidence persists. The Docker image was built on Docker Desktop. All 43 tests passed inside the image, and an actual container startup and HTTP/PNG smoke test passed. Logs are in docs/docker_test_results.txt and docs/docker_smoke_test.json.

## What is implemented

- Seeded scene generation with random SKU identity, target position, stock, minimum thresholds, prices and misplaced boxes.
- Three conditions: standard, dense and a known camera-shift transformation.
- Six tasks: global SKU count, replenishment, price binding, misplaced units, stock value and spatial relation.
- Matched base/changed scenes: one target unit becomes its neighbour's SKU; other geometry and shelf labels remain unchanged.
- Public tasks and image bytes separated from private oracle records.
- Separate loop-based reference validator, image hashes and deterministic re-render checks.
- Local dashboard with arbitrary-seed exploration, paired view, reference answers, run ledger, family scores and failure cases.
- Gemini, OpenAI-compatible and Anthropic image adapters; raw response, model ID, usage, latency and image hash retention.
- No-image and wrong-image experiments; exact-match accuracy and paired count accuracy.
- Import/export, command-line generation and scoring, Windows launcher and Docker configuration.
- An executed image-only Tesseract baseline and 43 automated tests.

## Measured evidence shipped with this project

The default suite uses seeds **100–109**, each in 3 conditions and 2 variants: **60 images, 360 questions, 30 pairs**. Studio exploration does not change this evaluation suite.

| Executed system | Correct answers | Accuracy | Paired count accuracy | Interpretation |
| --- | ---: | ---: | ---: | --- |
| Tesseract 5.5.0 + fixed-layout parsing | 250/360 | 69.4% | 46.7% | Actual pixel-based OCR pipeline |
| Slot-only metadata policy | 209/360 | 58.1% | 0.0% | Deliberately limited engineering control |
| Always-zero control | 43/360 | 11.9% | 0.0% | Scoring control |
| Oracle replay | 360/360 | 100.0% | 100.0% | Scorer plumbing check; not a model |

**Genuine Gemini evaluation is included on this laptop.** The recovered Gemini 3.5 Flash Lite run scored 102/144 (70.8%) with 7/12 count pairs correct (58.3%). Matched OCR scored 93/144 (64.6%). The six-image matched ablation is 27/36 (75.0%) with images versus 3/36 (8.3%) without images. Two transport failures were recovered in a separate lineage-preserving run; no valid wrong answers were retried. See docs/EVALUATION_FINDINGS.md and docs/EVALUATION_AUDIT.json.

The OCR solver receives only PNG pixels and public questions. It has a disclosed fixed-layout crop prior and a known camera-angle correction. It does not receive scene metadata or answers. Oracle records are loaded by its scorer after all predictions have been produced. Details and raw TSV evidence are in `runs/template_ocr.json`.

## Reproduce and validate

```bash
python -m unittest discover -s tests -v
python cli.py validate
# Optional: Tesseract installed on PATH is required for this command.
python ocr_baseline.py
```

On Debian/Ubuntu, install the optional baseline engine with `sudo apt-get install tesseract-ocr`. The baseline is not required to start the dashboard or use API models. Tesseract engine versions can change OCR outputs; the shipped run records its exact version.

Generate a separate fresh suite without overwriting the submission evidence:

```bash
python cli.py generate --out data_holdout --seed-start 5000 --seeds 10
python cli.py validate --data data_holdout --out docs/holdout_validation.json
python ocr_baseline.py --data data_holdout --out runs/holdout_ocr.json
```

For byte-identical image reproduction, use the same Python/Pillow/font environment recorded in `docs/runtime.json`. The included font and license travel with the source. Different rasterizer versions can alter image hashes without changing the scene's mathematical answers.

## Run protocol

1. Use the same scene IDs and experiment for every compared model.
2. Run a 3-pair smoke test, then increase sample size if quota permits.
3. Use **normal** for the main result; no-image and wrong-image are separate controls, not additional ordinary test cases.
4. Retain the raw run JSON and disclose model IDs, successful requests and parse failures. Missing or invalid answers score incorrect.
5. Report all six families and paired count accuracy. Delta accuracy alone is insufficient: two wrong counts can still differ by one.
6. Refresh the results page after a command-line run. Download raw evidence from the run inspector.

A request includes six questions about one image, so 3 pairs cost 6 requests, 30 pairs cost 60 requests. Paid providers may charge for them. Keys are held in memory for the run and excluded from configuration records and exports. Provider response bodies are not copied into network-error messages.

## Imported predictions

```json
{
  "model": "provider-model-id (externally executed)",
  "predictions": {
    "standard-100-base": {
      "count": 1,
      "restock": 2,
      "price_binding": 155,
      "misplacement": 3,
      "inventory_value": 155,
      "spatial": "T35"
    }
  }
}
```

Use the IDs in `data/tasks.json`. Import through the dashboard or run `python cli.py score predictions.json`. Imported provenance remains unverified. Missing scenes are excluded from an import; missing answers within included scenes score incorrect. Incomplete pairs do not enter paired count accuracy. Always disclose the sample size.

## Project map

| File | Responsibility |
| --- | --- |
| `benchmark.py` | Generation, rendering, reference answers, independent validator, scoring |
| `providers.py` | Image/question-only API request construction and parsing |
| `app.py` | Local HTTP server, evaluation jobs and evidence export |
| `ocr_baseline.py` | Actual image-only OCR baseline with fixed-layout prior |
| `cli.py` | Reproducible batch generation, validation and prediction scoring |
| `web/` | Dashboard HTML, CSS and JavaScript |
| `data/tasks.json` | Public questions and image hashes, no reference answers |
| `data/oracle.json` | Private scene specifications and reference answers |
| `runs/` | Actual OCR evidence and clearly labelled engineering controls |
| `docs/` | Validation, tests, technical explanation, pitch and demo script |

## Limits

This is a benchmark for structured synthetic shelf illustrations, not a deployed store-camera inventory product. It has one renderer family, fixed shelf geometry and six target positions. The independent validator shares the scene specification, so arithmetic agreement does not independently establish visual readability. One standard image was visually inspected; the rest were checked programmatically. Full visual inspection across all new styles is still needed.

The conditions reuse seeds and the six questions within each scene are correlated. Treat the pilot as descriptive. The exported question-level Wilson interval is not a population or independence claim. Generalisation to photographs, occlusion, new fonts and unseen store layouts has not been established. Model providers may change supported IDs, API behaviour and prices; Gemini 3.5 Flash Lite has genuine image-input evaluation evidence. Other provider adapters have mocked response-parsing tests and still require live-key verification.

## Canonical images and rendering portability
The default validator checks canonical image hashes, reference values, paired edits and repeatability within the current runtime. It reports cross-runtime byte reproduction separately. The tested Docker renderer differs from the original canonical PNG bytes, and the warning remains visible. Use python cli.py validate --strict-render to require exact original-byte reproduction. See docs/TRACK_2_SCOPE.md for the full scope and limitation.
