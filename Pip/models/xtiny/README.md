---
library_name: pytorch
tags:
- brain-decoding
- eeg
- fmri
- fnirs
- ieeg
- meg
- neuroscience
- self-supervised-learning
license: cc-by-nc-4.0
---

<div align="center">

<h1 style="font-size: 3em; line-height: 1.15; margin-bottom: 0.2em;">Universal Brain Model (XTiny)</h1>

**One foundation model for EEG, MEG, iEEG, fMRI and fNIRS**

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/facebookresearch/universal-brain/blob/main/tutorials/eeg_meg_decoding.ipynb)
[![Code: GitHub](https://img.shields.io/badge/Code-GitHub-24292f?logo=github&logoColor=white)](https://github.com/facebookresearch/universal-brain)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)

📄 [Paper](https://github.com/facebookresearch/universal-brain/blob/main/paper/universal_brain_model.pdf)  |  ▶️ [Demo](https://aidemos.atmeta.com/universal-brain/)  |  📊 [NeuralBench](https://facebookresearch.github.io/neuroai/stable/neuralbench)

</div>

> **Note:** this checkpoint was trained on a subset of the pretraining studies. Updated checkpoints and the large model are coming soon.

**Universal Brain Model** is a foundation model jointly trained on five recording devices of human brain activity: EEG, MEG, intracranial EEG (iEEG), fMRI and fNIRS.
It was pretrained as a masked autoencoder on public recordings (113k hours for the full corpus, 61k for this checkpoint), as a masked autoencoder: 75% of the brain tokens are masked, and the model predicts them together with the features of the presented stimuli (if available), extracted by [Llama-3.2-3B](https://huggingface.co/meta-llama/Llama-3.2-3B) (text), [w2v-BERT 2.0](https://huggingface.co/facebook/w2v-bert-2.0) (speech and sounds) and [DINOv2](https://huggingface.co/facebook/dinov2-large) (images and videos).
In the paper, its large version obtains the highest overall score on each of the five device benchmarks of NeuralBench.

This repository holds the **encoder** of the XTiny size, to embed brain recordings for decoding (classification, regression, retrieval), frozen or fine-tuned.

## The family

| Model | Encoder | # Params | # Params (+ Input Proj) |
|:--|:--|--:|--:|
| **[universal-brain-xtiny](https://huggingface.co/facebook/universal-brain-xtiny)** | 6 layers, width 128 | 1.6M | 46M |
| [universal-brain-tiny](https://huggingface.co/facebook/universal-brain-tiny) | 12 layers, width 192 | 5.3M | 50M |
| [universal-brain-small](https://huggingface.co/facebook/universal-brain-small) | 12 layers, width 384 | 21M | 66M |
| [universal-brain-base](https://huggingface.co/facebook/universal-brain-base) | 12 layers, width 768 | 85M | 130M |
| universal-brain-large (coming soon) | 24 layers, width 1024 | 308M | 354M |

## Installation

```bash
pip install git+https://github.com/facebookresearch/universal-brain
```

`universal-brain` needs Python 3.12 or later and the [neuroai](https://github.com/facebookresearch/neuroai) packages (NeuralSet, NeuralTrain, NeuralFetch and NeuralBench), from their December 2026 release on.
Building the iEEG input layer downloads MNE's `fsaverage` template the first time (`mne.datasets.fetch_fsaverage`).

## Embed brain recordings

`load_processor` preprocesses a recording as in pretraining (any file MNE reads, or for fMRI a CIFTI file in fs_LR), and `load_encoder` downloads the encoder of one device.
The encoder returns one 128-dimensional token per channel and time patch, which you can average, or pool with a trained attention layer, for a downstream decoder.

For example, three 8-s windows of EEG from the [MNE sample dataset](https://mne.tools/stable/documentation/datasets.html#sample) (1.6 GB download):

```python
import mne
import torch

from universal_brain import load_encoder, load_processor

path = mne.datasets.sample.data_path() / "MEG" / "sample" / "sample_audvis_raw.fif"
processor = load_processor("hf://facebook/universal-brain-xtiny", device="eeg")
encoder = load_encoder("hf://facebook/universal-brain-xtiny", device="eeg")

inputs = processor(path, starts=[0, 8, 16], duration=8)  # three 8-s windows
with torch.no_grad():
    tokens = encoder(**inputs)  # (3 windows, 60 channels x 16 patches, 128)
```

The tutorials decode from these tokens:

- [Stimuli from EEG and MEG](https://github.com/facebookresearch/universal-brain/blob/main/tutorials/eeg_meg_decoding.ipynb) ([Colab](https://colab.research.google.com/github/facebookresearch/universal-brain/blob/main/tutorials/eeg_meg_decoding.ipynb))
- [Grip force from iEEG](https://github.com/facebookresearch/universal-brain/blob/main/tutorials/ieeg_decoding.ipynb) ([Colab](https://colab.research.google.com/github/facebookresearch/universal-brain/blob/main/tutorials/ieeg_decoding.ipynb))
- [Finger tapping from fNIRS](https://github.com/facebookresearch/universal-brain/blob/main/tutorials/fnirs_decoding.ipynb) ([Colab](https://colab.research.google.com/github/facebookresearch/universal-brain/blob/main/tutorials/fnirs_decoding.ipynb))
- [Images from fMRI](https://github.com/facebookresearch/universal-brain/blob/main/tutorials/fmri_decoding.ipynb) ([Colab](https://colab.research.google.com/github/facebookresearch/universal-brain/blob/main/tutorials/fmri_decoding.ipynb))
- [Age group from fMRI volumes in MNI space](https://github.com/facebookresearch/universal-brain/blob/main/tutorials/fmri_volumetric.ipynb), projected onto fs_LR with Connectome Workbench ([Colab](https://colab.research.google.com/github/facebookresearch/universal-brain/blob/main/tutorials/fmri_volumetric.ipynb))

`load_processor` and `load_encoder` take `device="eeg"`, `"meg"`, `"ieeg"`, `"fnirs"` and `"fmri"`; `load_encoder(..., representation="registers")` returns the 4 register tokens instead, and `hf://facebook/universal-brain-xtiny@<revision>` pins a revision.

## Expected inputs

Signals must be preprocessed as in pretraining; the full settings are in `config.json`, under `brain_model_config.tokenizers.<device>.extractor` and `.patchifiers`.
`load_processor` reproduces them for every device (see above).

| Device | Sampling | Filters | Scaling | Pretraining window | One token | Channel description |
|:--|:--|:--|:--|:--|:--|:--|
| EEG | 200 Hz | band-pass 0.1–75 Hz, notch 50 and 60 Hz | robust scaling per channel, clipped at ±20 | 8 s | 0.5 s of a channel | 3D position in MNI305, metres |
| MEG (magnetometers, gradiometers) | 200 Hz | as EEG | as EEG | 8 s | 0.5 s of a sensor | 8 values (`MegChannelPositions`): MNI305 position (3), direction (3), one-hot magnetometer / gradiometer (2) |
| iEEG (sEEG, ECoG, DBS) | 500 Hz | band-pass 0.1–200 Hz, notch 50 and 60 Hz | as EEG | 8 s | 0.5 s of a contact | 3D position in the head frame, metres; region and type optional |
| fMRI | 1 Hz | detrended | z-scored per grayordinate | 16 s, starting 5 s after the stimulus window | 2 s of a Glasser parcel (or subcortical structure) | the 91k fs_LR CIFTI grayordinates, in standard order |
| fNIRS (each pair's HbO and HbR as consecutive channels) | 5 Hz | band-pass 0.01–0.5 Hz | robust scaling, clipped at ±5 | 16 s, starting 5 s after the stimulus window | 2 s of a source–detector pair | MNI305 position of the pair's midpoint, metres, the same for its two channels; region and type optional; pairs closer than 15 mm dropped |

## Evaluate on NeuralBench

```bash
neuralbench eeg lite -m universal_brain_eeg -w frozen_no-agg_attentive lpft_no-agg_attentive \
    --checkpoint hf://facebook/universal-brain-xtiny@v0.1
```

## Intended use and limitations

- **Intended use:** research on brain decoding and brain foundation models: extracting features from, or fine-tuning on, research recordings of EEG, MEG, iEEG, fMRI and fNIRS, and comparing models on NeuralBench.
- **Out of scope:** clinical diagnosis, monitoring or any decision about an individual; inferring the traits, mental states or health of people; use without validation on the target population, device and task.
- **Limitations:** pretrained on public research datasets, whose populations, devices and paradigms are not representative of every use; performance varies widely across tasks and devices; several pretraining datasets are also NeuralBench datasets. For the current releases (xtiny to base), the test data of each task’s main dataset were held out, but not those of the other NeuralBench-Extended datasets. The upcoming Large model holds out the test data of every NeuralBench dataset; one pretraining seed.

## Citation

```bibtex
@article{banville2026universal,
  title  = {Universal Brain Model: A unified architecture to scale with human brain activity},
  author = {Banville, Hubert and d'Ascoli, St{\'e}phane and Dahan, Simon and
            Gadonneix, Julien and Aristimunha, Bruno and Benchetrit, Yohann and
            Guetschel, Pierre and Rapin, J{\'e}r{\'e}my and Careil, Marl{\`e}ne and
            L{\'e}vy, Jarod and Panchavati, Saarang and Ratouchniak, Antoine and
            Evanson, Linnea and Zhang, Mingfang (Lucy) and Cascardi, Elisa and
            Begany, Katelyn and Brooks, Teon and Raugel, Josephine and
            Houhamdi, Sophia and Bel, Corentin and Santos Revilla, Andrea and
            Rommel, C{\'e}dric and Kowshik, Bhargav and Cobos {\'A}lvarez, Juan and
            {Cuong Trinh Manh} and Nguyen, Quoc Duc and Bonnaire, Julie and
            Bourdillon, Pierre and Pallier, Christophe and Moreau, Thomas and
            Delorme, Arnaud and King, Jean-R{\'e}mi},
  year   = {2026}
}
```