# Windows verification

The API diagnostic patch was applied after backing up replaced files outside the project. All 31 automated tests passed on Python 3.14 / Windows. The app started on port 8765.

Cross-platform validation: original packaged PNG SHA-256 integrity and reference answers passed. All 60 byte-for-byte re-render comparisons against the Linux-generated PNG files differ on this Windows runtime. A representative decoded-pixel comparison also differs, while repeated rendering within Windows is identical. The likely cause is the platform-dependent font/rasterizer stack; this has not been isolated further. The exact validation output is retained in windows_validation.json, including its failed reproduction result. No canonical dataset or existing evaluation evidence was overwritten.

API evaluation uses the packaged images from data/images; the local diagnostic uses a freshly rendered image. Studio preview rendering may differ slightly from the canonical files across operating systems. Do not claim cross-platform pixel-identical rendering.

The local key-entry window keeps the API key in memory. It performs one image smoke test with gemini-2.5-flash, then runs the six-request, three-pair benchmark only if that test succeeds. The sanitized status is written to desktop_diagnostic.json. Successful real runs are saved separately in runs/; API success is not assumed before the provider returns.
