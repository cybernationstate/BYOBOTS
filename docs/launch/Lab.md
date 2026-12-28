# Model and developer lab

[Launch library](README.md) / [Engineering](Engineering.md) / [Pinned inventory and terms](../../Derby/docs/Models.md)

![CORE-Z, FutureX and Rhythm exchange the radio call](art/03-crossing.jpg)

Start inside a restored product directory. The Linux host can evaluate local models without an AI subscription. Tests use synthetic inputs and do not demonstrate a working human brain interface, learned safe motion or automatic fleet control.

## Try the installed models

```sh
cd Derby
sh run.sh --infer student
sh run.sh --infer all
sh run.sh --infer all --input assets/ensemble.json
```

Use `--infer NAME` to select a single implemented model below. In ensemble mode supply inputs keyed by selector. Missing numeric observations use fixture values. Optional text and music graph requests join only when explicitly present. Inspect the individual results before trying a different input. Never send an unreviewed output directly to motors.

| Selector | What to try | What it tells you |
| --- | --- | --- |
| student | Run the local four-channel fixture. The research convention is 1,600 samples per channel at 200 Hz. | A candidate cue, rejection and task vectors. Compare with the test fixture. Human calibration is outside scope. |
| g1_deploy | Inspect the supplied 380-observation test case and its 23 outputs. | Check humanoid tensor shape before a projection. |
| g1_moves | Compare the 160-observation case and 29 outputs. | Examine a reference policy beside the G1 Moves projection. |
| sonic_k1 | Inspect 1,220 inputs and 22 outputs. | Compare a second action layout without conflating its joints. |
| microduck | Exercise the 50 × 63 pickup window. | A single detector prediction, useful for checking observation order. |
| codance | Inspect the reference sequence and the clip projection. | Study timing separate from learned locomotion. |
| go1 | Supply the documented 2,100-value observation history. | Review adaptation and body outputs together. |
| himloco | Inspect the 270-value history. | Compare policy output scaling on the quadruped fixture. |
| qwen | With optional weights and GGUF support, run `sh run.sh --infer qwen --input assets/question.json`. | CPU text generation and advisory drafts. An optional projector does not enable speech or vision. |
| ace | With the optional files verified, run `sh run.sh --infer ace --input assets/ace.json`. | Builds a request graph. The host does not generate audio or submit the job. |
| alpamayo | Review the optional source data and the first-forecast example in [Checks](Checks.md). | Trajectory parsing. No onboard implementation of the full prediction model. |

## Optional downloads

Read the model terms first. The combined optional Qwen and ACE selection is about 10.568 decimal GB before working space. A separate upstream trajectory-model option is about 22.16 GB. Keep credentials and personal inputs out of the project. Use an isolated worker environment and verify licenses before accepting anything.

```sh
python3 scripts/weights.py qwen ace --plan
python3 scripts/weights.py qwen --install --accept
python3 scripts/weights.py qwen --verify
python3 scripts/weights.py ace --comfy /absolute/path/to/ComfyUI --install --accept
python3 scripts/weights.py ace --comfy /absolute/path/to/ComfyUI --verify
```

The source lock pins revisions, sizes and hashes. Qwen uses Q4_K_M. The music graph expects the compatible Q4 worker, a Q4_K_M language model and a separate INT8 convolution checkpoint. Confirm a custom node's own build and operating requirements. Stop on a mismatch. Run `--plan` to examine a selection without downloading. No local weights are required for the storyboard.

## Fit, compare and roll back

1. Run `sh run.sh --fit --output trial.f32` in a disposable product copy. Record the report and [reference result](../../Derby/verification/student.json). This is a bounded update on a research fixture. It does not measure absolute learning capacity.
2. Check the held-out result separately from the fit. The reference requires 28 occupied slots, per-task relative error at most 0.22 and below 80% of baseline, drift at most 5.5%, at least 95 of 100 expected cues and zero background false cues. Do not promote an ineligible candidate.
3. In the separate [research environment](../../Derby/docs/Models.md#reproduction-notes) use `python3 lab/refit.py fresh-student` then `sh run.sh --root fresh-student --infer student`. Use a new directory. Compare a fresh-process output. The student path uses no donor sessions. Selecting all starts comparison models deliberately.
4. To roll back, stop the test process and use `sh run.sh --infer student` with the original product root. Keep the original weights unchanged. Only matching cues can request a manual simulation preview. A proposal still requires operator supervision.

## Remote advice and packet tools

- For an explicitly configured text endpoint, set BYOBOTS_API_ORIGIN, BYOBOTS_API_MODEL and BYOBOTS_API_KEY together via a private environment. Use `sh run.sh --ask "Describe the scene"` with harmless text. A remote origin requires HTTPS. This workflow sends the requested text to the chosen service and returns advice. No silent cloud fallback or automatic camera upload is required.
- For a local receiver example run `sh run.sh --job assets/receiver.json`. Change one field in a scratch copy and compare the output. This does not tune a radio.
- In a local `op=skill` request the grid planner takes a rectangular array of strings up to 128 × 128, with `#` for blocked cells and start and end coordinate pairs. Inspect the returned track before any path preview. The kiss selector decodes a framed direct UI example to address and information fields without transmitting.
- For the remaining examples, follow [Checks](Checks.md). Their local comparisons establish specific behaviors, not whole-application parity. The [station coverage](../../singularity/COVERAGE.md) distinguishes short clips, packet transfer and receive-only equipment from continuous calls and analog transmission.
