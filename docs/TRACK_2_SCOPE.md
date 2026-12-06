# Confirmed Track 2 scope

This project submits to Visual Task Factory, described as Track 2: Visual Problem & Model Evaluation in the participant guide.

The supplied-repository choices, five coding tasks, real baseline commits and Harbor task-package structure appear under Track 1. The guide states: "Track 1 tasks strictly adhere to the Harbor framework (version 0.25.x)."

Track 2 lets participants select their own image family and practical visual problem. Its outputs are the pipeline, generated visual tasks and findings about model strengths and weaknesses. ShelfProof uses synthetic retail shelf illustrations.

## Deliverable map

- Runnable source and setup: README.md, app.py, benchmark.py, providers.py, Dockerfile and compose.yaml.
- Generated tasks: data/images/, data/tasks.json and the separate data/oracle.json.
- Evaluation findings and failure cases: docs/EVALUATION_FINDINGS.md, docs/EVALUATION_AUDIT.json and raw records in runs/.
- Validation: tests/, canonical image hashes, independent reference recomputation and Docker execution logs.
- Technical explanation: docs/TECHNICAL_EXPLANATION.md.
- Walkthrough: record the working pipeline using docs/PITCH_AND_DEMO.md and submit the actual video URL separately.

## Rendering portability

The default CLI validator checks reference answers, the exact hashes of the supplied canonical files, paired interventions and repeated rendering within the current runtime. It separately reports canonical_byte_reproduction_passed. This field is false in the tested Windows and Docker environments because their re-rendered PNG bytes differ from the original renderer. The warning stays visible. Run with --strict-render to require exact reproduction and return a failing exit status on a mismatch. The canonical evaluated images and all model response hashes remain unchanged.

Source: Innodata AI Hackathon Participant Guide & Technical Specifications
https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit
