# First genuine Gemini pilot

Requested model: gemini-3.5-flash-lite. Experiment: normal image plus questions.
Six successful API requests, six valid JSON responses, 36 scored answers and three complete pairs. All six image hashes and the dataset hash match the canonical task manifest. Answers were independently rescored from the retained raw responses: 30/36 correct.

| System on exactly the same six images | Correct | Accuracy | Both paired counts correct |
| --- | ---: | ---: | ---: |
| Gemini 3.5 Flash Lite | 30/36 | 83.3% | 3/3 |
| Tesseract fixed-layout baseline | 26/36 | 72.2% | 2/3 |

Gemini answered all six questions correctly in each of five families, but all six global misplaced-stock questions incorrectly. In standard-100-base it returned one instead of three. The canonical image was visually audited: slot 4 has T30 under a P10 tag; slot 5 has P10 under R56; slot 8 has R97 under T84. These are three separate misplaced boxes.

This is a pilot, not evidence of a general model ranking. All images use seed 100 across three conditions and two variants; standard and shifted conditions reuse the underlying scene. The questions are correlated. The larger 360-question OCR score of 69.4% is not the matched comparison for this pilot.

Do not change reference answers or the prompt merely to remove the observed failure. Any revised prompt should be a separately labelled experiment. The next evaluation should use fresh seeds, followed by no-image or wrong-image controls on the same selected tasks. A larger paid API batch has not been started.

Source files: runs/run_20261206_191216_a302f1.json and runs/template_ocr.json. The matched rescore is runs/ocr_matched_a302f1.json. This report records the requested model ID; the original adapter did not retain the provider-returned model-version field.
