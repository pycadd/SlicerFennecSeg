<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/fennecseg-slicer-lockup-dark.svg">
    <img src="docs/fennecseg-slicer-lockup-light.svg" alt="FennecSeg for 3D Slicer" width="568">
  </picture>
</p>

A 3D Slicer extension that segments CT scans with the compact [FennecSeg](https://github.com/pycadd/FennecSeg)
models: abdominal organs, lungs and heart, vessels, vertebrae, ribs, large bones, muscles, brain, spinal cord,
bowel and pelvic organs. Each model takes
about one second per scan on an NVIDIA GPU.

| model | structures |
|---|---|
| `abdomen14` | spleen, kidneys, gallbladder, liver, stomach, pancreas, adrenal glands, esophagus, duodenum, aorta, inferior vena cava, portal and splenic veins |
| `thorax7` | five lung lobes, trachea, heart |
| `vessels14` | pulmonary vein, brachiocephalic trunk, subclavian and common carotid arteries, brachiocephalic veins, left atrial appendage, superior vena cava, iliac arteries and veins |
| `spine26` | vertebrae C1–L6 and sacrum |
| `ribs26` | 24 ribs, sternum, costal cartilages |
| `skeleton11` | skull, humeri, scapulae, clavicles, femurs, hip bones |
| `muscles10` | gluteus maximus, medius and minimus, deep back muscles, iliopsoas |
| `organs9` | brain, spinal cord, thyroid, small bowel, colon, urinary bladder, prostate, kidney cysts |
| `limbs28` (premium) | arm, hand, leg and foot bones; needs access to its gated Hugging Face repository |

Benchmarks: see the [FennecSeg repository](https://github.com/pycadd/FennecSeg). Paper: Mokhtari et al.,
*FennecSeg: Compact CT Segmentation Models that Match TotalSegmentator at a Fraction of the Compute*,
[arXiv:2611.38223](https://arxiv.org/abs/2611.38223).

<p align="center"><img src="Screenshot01.png" alt="FennecSeg in 3D Slicer: seven models on one CT, shown in the slice views and in 3D" width="100%"></p>

## Install

Until FennecSeg is listed in Slicer's Extensions Manager:

1. In Slicer, open **View > Extensions Manager**, install **PyTorch**, and restart Slicer.
2. Download this repository (**Code > Download ZIP** on GitHub) and unzip it.
3. Open **Edit > Application Settings > Modules** (**Slicer > Settings** on macOS), add the inner `FennecSeg` folder (the one that contains
   `FennecSeg.py`) to **Additional module paths**, and restart Slicer.

The module then appears under **Segmentation > FennecSeg**.

## Use

1. Load a CT (File > Add Data, DICOM module, or Sample Data).
2. Open **Segmentation > FennecSeg**, pick the CT, tick one or more models, press **Segment**.
3. The structures appear as one segmentation, named and coloured, ready for the Segment Editor, Segment
   Statistics, 3D view or export.

On first use the module installs PyTorch through the **PyTorch** extension (it asks first, and picks the build
that matches the computer's GPU) and the fennecseg library into Slicer's Python. Each model (about 72 MB) is
downloaded once from [Hugging Face](https://huggingface.co/amine0110/fennecseg) and cached.

Premium models: request access on the model's Hugging Face page, then paste a Hugging Face access token under
**Advanced** (used for the session only, not saved) or log in once with `hf auth login`.

## Supported Slicer versions

Slicer 5.10 and later (Python 3.12). The extension is pure Python; it is tested on the current stable release.

| computer | runs on | abdomen14, one abdominal CT (whole run in Slicer) |
|---|---|---|
| Windows/Linux, NVIDIA GPU | CUDA | not measured in Slicer yet |
| Windows, CPU | CPU | 20–45 s |
| Mac with Apple silicon, native Slicer (Preview 5.13+) | Apple GPU (MPS) | 5.5 s |
| Mac with Apple silicon, native Slicer, CPU | CPU | 23–38 s |
| Mac with Apple silicon, Slicer 5.12 (Intel build under Rosetta) | CPU only | 42–44 s |

On a Mac, **Automatic** uses the Apple GPU when Slicer is a native Apple silicon build. Slicer 5.12 for macOS
is an Intel build; under Rosetta PyTorch is limited to version 2.2 and the Apple GPU cannot be used, so the module
runs on the CPU and says so in its log.

## Licence

Apache License 2.0, © 2026 PYCAD. The free model weights are Apache-2.0; premium model weights are licensed
commercially by agreement with PYCAD. The models are trained on the TotalSegmentator dataset (CC BY 4.0):
Wasserthal J. et al., *TotalSegmentator: Robust Segmentation of 104 Anatomic Structures in CT Images*,
Radiology: Artificial Intelligence, 2023, doi:10.1148/ryai.230024. FennecSeg is not affiliated with the
TotalSegmentator authors.

FennecSeg is a research tool. It is not a medical device and must not be used for diagnosis or treatment
decisions.
