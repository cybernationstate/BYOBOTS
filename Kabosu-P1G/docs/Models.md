# Inference and model inventory

The Linux host runs the ONNX policies and, when selected, Qwen through the bundled llama.cpp CPU backend. The GPU fit studies do not imply CUDA acceleration. The Windows binary has the ONNX backend. The ACE request creates a ComfyUI prompt for an optional external worker. Music synthesis and multimodal Qwen audio, vision and talker execution were not tested or bundled as native C++ capabilities.

| Selector | Local material | What is exercised |
|---|---|---|
| student | XTiny safetensors, edited block-5 ONNX, feature edit, projections, calibration and synthetic test data | Four channels × 1,600 samples at 200 Hz. Same fixed montage as the synthetic fixture. Returns five possible cues or a rejection, plus task vectors. |
| g1_deploy | Uploaded G1 deployment policy | 380 observations to 23 values |
| g1_moves | B_DadDance policy from exptech/g1-moves | 160 to 29 |
| sonic_k1 | Kyry10/sonic-k1 policy_g1 | 1,220 to 22 |
| microduck | Uploaded pickup detector | 50 × 63 samples to one prediction. This is not the whole locomotion controller. |
| codance | Uploaded robot sequence and reduced clip | Lookup and rhythm projection, no training pipeline |
| go1 | Walk These Ways adaptation and body TorchScript plus exported ONNX | 2,100 history values |
| himloco | RL SAR HIMLoco TorchScript and ONNX | 270 history values |
| qwen | Optional Unsloth Qwen2.5-Omni-3B Q4_K_M | Text generation. A separate F16 projector can be downloaded, but the native text path does not consume it. |
| ace | Optional ComfyUI-ACE-Flash-Cpp-Q4 node and weights | Q4_K_M language model paired with the node's INT8 convolution checkpoint. Only graph construction and the two file checksums were verified. |
| alpamayo | Optional model files in upstream format, 22.16 GB | Prediction trajectory parsing only. No native Alpamayo inference. |

Use a separate environment for the Python research and CAD tools. Check the relevant model terms before download. The supplied source locks specify the revisions and byte counts. Changes to upstream downloads fail closed if a checksum differs.

```sh
./run.sh --infer all
./run.sh --infer student
python3 scripts/weights.py qwen ace --plan
python3 scripts/weights.py qwen --install --accept
python3 scripts/weights.py qwen --verify
./run.sh --infer qwen --input assets/question.json
./run.sh --infer all --input assets/ensemble.json
python3 scripts/weights.py ace --comfy /path/to/ComfyUI --install --accept
python3 scripts/weights.py ace --comfy /path/to/ComfyUI --verify
./run.sh --infer ace --input assets/ace.json > ace-request.json
```

The Qwen and ACE selections total 10.568 GB in decimal units. With --weights-only the ACE files go to weights/ComfyUI unless --comfy specifies another destination. Review the pinned extension and its own build instructions before loading it. The graph is an API request body. The simulator never submits it automatically. To run it, use an independently installed ComfyUI with compatible custom nodes and the documented dependencies. No generated music is included.

In all mode, the host creates one async task per local policy or reference. Supply inputs keyed by selector. Missing numeric inputs use finite synthetic probes. Qwen and the ACE graph join only when explicitly present in inputs. Supplying obs uses a flat array in row-major order. No latent vector is sent to a motor. The cue preview operation accepts an optional preview flag in manual mode. It maps a small subset of accepted cues to simulated patterns when a mapping exists. All others remain advisory. Do not use this calibration on people.

## What transfer means here

[Universal Brain](https://github.com/facebookresearch/universal-brain/tree/8bb91c7dfe6336eb3839436aee4568d4b9bad0ed) XTiny is the encoder. The source checkpoint remains immutable. A widened block and a bounded projection represent seven donor probes and an intent head. [Plato’s Imprint](https://github.com/divergentlabsxyz/platos-imprint/tree/26f53a1ca818c967e18b46d0d23d36e13fd88515) inspired the feature alignment. [TABULARASA](https://github.com/cybernationstate/TABULARASA/tree/1fc0d00b2b63a34dc3b49c33a97c3b3fd522b27f) informed the protected ridge solve and bounded expansion. These are independent task vectors. They do not establish universal cross-model latent communication, transfer of language or music generation, maximum possible learning or equivalence to donor policies outside the probe distribution.

The native solver in src/ai.cpp uses 250 fit windows, 60 validation windows, 100 held-out test windows, 50 background and 60 retention probes. It requires a relative error at most 0.22 per task and below 80% of the original error, 28 used feature slots, drift at most 5.5%, at least 95 correct test cues and no false cues on the background check. The bundled run scored 100 of 100 and about 2.37% drift on deliberately synthetic signals. This is a reproducibility test only. Training cuts off at a defined budget and validation plateau. A failed candidate is not promoted. The student uses zero donor sessions. Selecting all deliberately starts donor evaluation again for comparison.

```sh
./run.sh --fit --output trial.f32
python lab/refit.py fresh-student
./run.sh --root fresh-student --infer student
```

The last two commands require the research environment. The script refuses to overwrite an existing directory. It independently exports a candidate from the native edit, compares a fresh-process prediction and produces a donor-free inference directory with no direct actuation. See verification/student.json for measured differences. Use the original --infer student command for rollback.

## Reproduction notes

Research used Python 3.12, CPU PyTorch 2.10.0, ONNX 1.20.1, ONNX Runtime 1.32.0 and universal-brain 0.1.1. Install CPU torch from the corresponding PyTorch index and install lab/requirements-lab.txt plus onnx. The release does not need this environment. lab/brain/prepare.py records immutable policy hashes and sources, lab/quadruped/sources.json holds the quadruped revision locks. Keep the provided model licenses and provenance with every copy.

The precomputed deck can be edited directly. To regenerate from original inputs, place the supplied G1_deploy-main.zip and codance-main.zip in upload, use the pinned quadruped source files from `python -m quadruped.assets lab/quad --download` with PYTHONPATH=lab, compile `c++ -std=c++20 -shared -fPIC src/canine.cpp -o build/gait.so` after creating build, then run `python lab/deck.py`, the menu tests, and repack the HTML. Never replace launch assets during a running session.

## Rights and versions

Use these private research copies only within the permissions of the respective licenses. The upstream XTiny model card identifies CC BY-NC 4.0. Check the individual model and motion permissions before commercial deployment or redistribution. Source-code licensing does not automatically cover weights, datasets, figures or trademarks.

- [XTiny model card](https://huggingface.co/facebook/universal-brain-xtiny) and models/xtiny/README.md
- [Unsloth GGUF](https://huggingface.co/unsloth/Qwen2.5-Omni-3B-GGUF), [ACE Flash Q4 extension](https://github.com/theSharque/ComfyUI-ACE-Flash-Cpp-Q4), [ACE terms](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE), [Alpamayo](https://huggingface.co/nvidia/Alpamayo-R1-10B)
- [G1 Moves](https://huggingface.co/datasets/exptech/g1-moves) and [SONIC-K1](https://huggingface.co/Kyry10/sonic-k1). Original uploaded G1, Microduck and CoDance archives supplied the other small model assets.
- C++ dependencies include cpp-httplib 0.22.0, nlohmann/json 3.12.0, ONNX Runtime C++ headers 1.23.2, Linux runtime 1.32.0, Windows runtime 1.23.2 and selected llama.cpp sources from llama-cpp-python 0.3.38. See vendor, third_party and bin/ros/dependencies.json. UI includes Three.js, Space Grotesk, jsQR and qrcode-generator. The model and channel files stay outside Git history.
