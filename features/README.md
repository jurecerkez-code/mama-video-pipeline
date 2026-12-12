# Acceptance criteria (Gherkin)

What the pipeline must do, written from mom's side and Jure's side, in Given / When / Then. These files are the definition of done: a block is finished when its "Done when" check passes **and** every scenario tagged with that block passes.

The whole project in one line is [00_success.feature](00_success.feature): mom finishes recording, plugs the camera into her laptop, and gets the video by mail.

| File | Covers |
|---|---|
| [00_success.feature](00_success.feature) | the success criterion, end to end |
| [01_camera.feature](01_camera.feature) | the app notices the camera by itself |
| [02_script.feature](02_script.feature) | one video, series or recipe; with or without a script; how Hermes handles each |
| [03_send.feature](03_send.feature) | save, send, confirm, then wipe the camera; no internet; full disk |
| [04_edit.feature](04_edit.feature) | the approved look, script driven titles, held jobs |
| [05_delivery.feature](05_delivery.feature) | mail to mom or Jure, speed, mail account problems |
| [06_runs_by_itself.feature](06_runs_by_itself.feature) | reboots, crashes, server down, cleanup, half a year later, each module tested alone |
| [07_build_machine.feature](07_build_machine.feature) | accounts, the build machine and the editor on Windows, before any pipeline code |
| [08_self_check.feature](08_self_check.feature) | executable checks of the pipeline's own decisions |
| [09_review.feature](09_review.feature) | versions, the review page and timed corrections (D16) |
| [10_quality.feature](10_quality.feature) | brand kit, render in layers, Hermes in two sessions, the quality card (D17, D18) |
| [11_self_healing.feature](11_self_healing.feature) | the server cleans and heals itself (D20) |
| [12_changes_by_mail.feature](12_changes_by_mail.feature) | mom asks for changes by replying (D19) |

## Tags

| Tag | Meaning |
|---|---|
| `@block-X.Y` | the block in [IMPLEMENTATION_PLAN.md](../docs/IMPLEMENTATION_PLAN.md) that makes this scenario pass; `python tools/next.py` lists them for the next block |
| `@manual` | checked by Jure by hand (real camera, mom's laptop); the result goes into [BUILD_LOG.md](../docs/BUILD_LOG.md) |
| `@client` `@server` `@ops` | which part of the system |
| `@success` | the project's success criterion |

## Rules

- Keywords in English (`Given`, `When`, `Then`), so `pytest-bdd` can run them.
- Every text mom sees is quoted exactly as in [UX_COPY_HR.md](../docs/UX_COPY_HR.md); `tests/test_docs_consistency.py` fails if they differ.
- Step definitions live in `tests/acceptance/`, written by the agent in the block that makes the scenario pass. A scenario never changes to make a test pass; if the behaviour should change, Jure changes the scenario first.
