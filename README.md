# FennecSeg for 3D Slicer

A 3D Slicer extension that segments CT scans with the compact [FennecSeg](https://github.com/pycadd/FennecSeg)
models: abdominal organs, lungs and heart, vessels, vertebrae, ribs, large bones and muscles. Each model takes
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
| `limbs28` (premium) | arm, hand, leg and foot bones; needs access to its gated Hugging Face repository |

Benchmarks and the paper: see the [FennecSeg repository](https://github.com/pycadd/FennecSeg).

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

## Licence

Apache License 2.0, © 2026 PYCAD. The free model weights are Apache-2.0; premium model weights are licensed
commercially by agreement with PYCAD. The models are trained on the TotalSegmentator dataset (CC BY 4.0):
Wasserthal J. et al., *TotalSegmentator: Robust Segmentation of 104 Anatomic Structures in CT Images*,
Radiology: Artificial Intelligence, 2023, doi:10.1148/ryai.230024. FennecSeg is not affiliated with the
TotalSegmentator authors.

FennecSeg is a research tool. It is not a medical device and must not be used for diagnosis or treatment
decisions.
