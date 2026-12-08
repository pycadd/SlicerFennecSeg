import json
import logging
import os
import shutil
from pathlib import Path

import ctk
import qt
import slicer
import vtk
from slicer.ScriptedLoadableModule import (ScriptedLoadableModule, ScriptedLoadableModuleLogic,
                                           ScriptedLoadableModuleTest, ScriptedLoadableModuleWidget)

# The fennecseg library, pinned to a commit of the public repository (Apache-2.0). Installed into Slicer's Python
# on first use, after PyTorch (from the PyTorch extension, which picks the build that matches this computer's GPU).
FENNECSEG_COMMIT = "834dfce7fc1ad1e4e293724c403d9fe6fc2b2395"
FENNECSEG_URL = f"https://github.com/pycadd/FennecSeg/archive/{FENNECSEG_COMMIT}.zip"
FENNECSEG_VERSION = "0.2.1"

# Released models. Premium models need access to their gated Hugging Face repository (request it on the model
# page, then paste a Hugging Face access token below or log in once with `hf auth login`).
MODELS = [
    ("abdomen14", "Abdomen", "spleen, kidneys, gallbladder, liver, stomach, pancreas, adrenal glands, esophagus, "
                             "duodenum, aorta, inferior vena cava, portal and splenic veins", False),
    ("thorax7", "Lungs and heart", "five lung lobes, trachea, heart", False),
    ("vessels14", "Vessels", "pulmonary vein, brachiocephalic trunk, subclavian and common carotid arteries, "
                             "brachiocephalic veins, left atrial appendage, superior vena cava, iliac arteries and veins",
     False),
    ("spine26", "Spine", "vertebrae C1-L6 and sacrum", False),
    ("ribs26", "Ribs", "24 ribs, sternum, costal cartilages", False),
    ("skeleton11", "Large bones", "skull, humeri, scapulae, clavicles, femurs, hip bones", False),
    ("muscles10", "Muscles", "gluteus maximus, medius and minimus, deep back muscles, iliopsoas", False),
    ("organs9", "Brain, spinal cord, gut and pelvis", "brain, spinal cord, thyroid, small bowel, colon, urinary bladder, "
                                                       "prostate, kidney cysts", False),
    ("limbs28", "Arms, hands, legs and feet", "humeri, scapulae, femurs, radii, ulnae, carpals, metacarpals, fingers, "
                                              "patellae, tibiae, fibulae, tarsals, metatarsals, toes", True),
]
HF_PAGE = "https://huggingface.co/amine0110/fennecseg"

# Display colours (the same as the FennecSeg README pictures where they exist); others come from a palette.
COLORS = {
    "spleen": "#8e5bb5", "kidney_right": "#e8964a", "kidney_left": "#e8964a", "gallbladder": "#5fae3e",
    "liver": "#b5523b", "stomach": "#f2c48d", "pancreas": "#f5d94e", "adrenal_gland_right": "#f07ea0",
    "adrenal_gland_left": "#f07ea0", "esophagus": "#d99a8c", "duodenum": "#e7b07a", "aorta": "#e0313b",
    "inferior_vena_cava": "#3a64d8", "portal_vein_and_splenic_vein": "#7d9bf0",
    "lung_upper_lobe_left": "#6fb3f2", "lung_lower_lobe_left": "#4a7fd6", "lung_upper_lobe_right": "#79d6be",
    "lung_middle_lobe_right": "#f3cf6e", "lung_lower_lobe_right": "#4fae84", "trachea": "#d8dce8", "heart": "#d9404f",
    "pulmonary_vein": "#a86bd9", "brachiocephalic_trunk": "#e0313b", "subclavian_artery_right": "#f07a3a",
    "subclavian_artery_left": "#f2a65a", "common_carotid_artery_right": "#ff5c6c",
    "common_carotid_artery_left": "#ff9aa2", "brachiocephalic_vein_left": "#5fb3e8",
    "brachiocephalic_vein_right": "#3a64d8", "atrial_appendage_left": "#e08fbf", "superior_vena_cava": "#7d9bf0",
    "iliac_artery_left": "#ff9aa2", "iliac_artery_right": "#e0313b", "iliac_vena_left": "#5fb3e8",
    "iliac_vena_right": "#3a64d8",
    "skull": "#e9dcc0", "humerus_left": "#f0a35e", "humerus_right": "#5fb3e8", "scapula_left": "#d9786b",
    "scapula_right": "#6b8fd9", "clavicula_left": "#f2d16b", "clavicula_right": "#9fd96b", "femur_left": "#e8615a",
    "femur_right": "#4fc3b0", "hip_left": "#c98fe0", "hip_right": "#e08fbf", "sternum": "#f2d16b",
    "costal_cartilages": "#c9b3ef",
    "gluteus_maximus_left": "#d9483b", "gluteus_maximus_right": "#2f6fd6", "gluteus_medius_left": "#f0a35e",
    "gluteus_medius_right": "#5fb3e8", "gluteus_minimus_left": "#f2d16b", "gluteus_minimus_right": "#7fe0d0",
    "autochthon_left": "#e08fbf", "autochthon_right": "#c98fe0", "iliopsoas_left": "#9fd96b",
    "iliopsoas_right": "#4fc3b0",
    "brain": "#c9a0dc", "spinal_cord": "#f2d16b", "thyroid_gland": "#e0313b", "small_bowel": "#e7b07a",
    "colon": "#d9786b", "urinary_bladder": "#f5d94e", "prostate": "#5fb3e8", "kidney_cyst_left": "#7fe0d0",
    "kidney_cyst_right": "#7fe0d0",
}
PALETTE = ["#e8615a", "#f0a35e", "#f2d16b", "#9fd96b", "#4fc3b0", "#5fb3e8", "#6b8fd9", "#c98fe0", "#e08fbf",
           "#d9786b", "#e9dcc0", "#7d9bf0", "#5fae3e", "#f5d94e"]


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def colour_for(name, index):
    if name in COLORS:
        return hex_rgb(COLORS[name])
    if name.startswith("vertebrae_") or name == "sacrum":  # spine: blue to violet, top to bottom
        order = ["C", "T", "L"]
        try:
            part, n = name.split("_")[1][0], int(name.split("_")[1][1:])
            k = order.index(part) * 12 + n
        except (ValueError, IndexError):
            k = 30
        t = min(k / 30, 1.0)
        return (0.35 + 0.5 * t, 0.6 - 0.4 * t, 0.95)
    if name.startswith("rib_"):  # left ribs warm, right ribs cool
        n = int(name.rsplit("_", 1)[1])
        return hex_rgb("#f0a35e" if "_left_" in name else "#5fb3e8") if n % 2 else \
            hex_rgb("#d9483b" if "_left_" in name else "#2f6fd6")
    return hex_rgb(PALETTE[index % len(PALETTE)])


#
# Module
#

class FennecSeg(ScriptedLoadableModule):
    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = "FennecSeg"
        self.parent.categories = ["Segmentation"]
        self.parent.dependencies = []
        self.parent.contributors = ["PYCAD"]
        self.parent.helpText = (
            "Segments CT scans with the compact FennecSeg models: abdominal organs, lungs and heart, vessels, "
            "vertebrae, ribs, large bones, muscles, brain, spinal cord, bowel and pelvic organs. Each model takes about one second per scan on an NVIDIA GPU, "
            "longer on the CPU.<br>"
            "On first use the module installs PyTorch (through the PyTorch extension) and the fennecseg library, "
            "and each model is downloaded once from "
            f"<a href='{HF_PAGE}'>Hugging Face</a>.<br>"
            "Research use only: FennecSeg is not a medical device and must not be used for diagnosis or treatment.")
        self.parent.acknowledgementText = (
            "FennecSeg models are trained on the TotalSegmentator dataset (CC BY 4.0): Wasserthal J. et al., "
            "Radiology: Artificial Intelligence 2023, doi:10.1148/ryai.230024. FennecSeg is not affiliated with the "
            "TotalSegmentator authors. Paper: arXiv:2611.38223.")


#
# Widget
#

class FennecSegWidget(ScriptedLoadableModuleWidget):
    def setup(self):
        ScriptedLoadableModuleWidget.setup(self)
        self.logic = FennecSegLogic()
        self.logic.logCallback = self.addLog

        box = ctk.ctkCollapsibleButton()
        box.text = "Inputs"
        self.layout.addWidget(box)
        form = qt.QFormLayout(box)

        self.inputSelector = slicer.qMRMLNodeComboBox()
        self.inputSelector.nodeTypes = ["vtkMRMLScalarVolumeNode"]
        self.inputSelector.addEnabled = False
        self.inputSelector.removeEnabled = False
        self.inputSelector.noneEnabled = False
        self.inputSelector.setMRMLScene(slicer.mrmlScene)
        self.inputSelector.setToolTip("CT volume to segment (any resolution and orientation)")
        form.addRow("CT volume:", self.inputSelector)

        modelsBox = qt.QWidget()
        grid = qt.QGridLayout(modelsBox)
        grid.setContentsMargins(0, 0, 0, 0)
        saved = qt.QSettings().value("FennecSeg/models", "abdomen14")
        saved = set(str(saved).split(",")) if saved else {"abdomen14"}
        self.modelChecks = {}
        for i, (key, title, structures, premium) in enumerate(MODELS):
            cb = qt.QCheckBox(f"{title} ({key})" + ("  [premium]" if premium else ""))
            cb.setToolTip(structures + ("\nPremium: needs access to the gated Hugging Face repository "
                                        f"{HF_PAGE}-{key}" if premium else ""))
            cb.checked = key in saved
            grid.addWidget(cb, i // 2, i % 2)
            self.modelChecks[key] = cb
        form.addRow("Models:", modelsBox)

        self.deviceCombo = qt.QComboBox()
        self.deviceCombo.addItem("Automatic (GPU if available)", "auto")
        self.deviceCombo.addItem("GPU (NVIDIA CUDA)", "cuda")
        self.deviceCombo.addItem("Apple GPU (Mac, MPS)", "mps")
        self.deviceCombo.addItem("CPU (slower)", "cpu")
        form.addRow("Run on:", self.deviceCombo)

        self.outputSelector = slicer.qMRMLNodeComboBox()
        self.outputSelector.nodeTypes = ["vtkMRMLSegmentationNode"]
        self.outputSelector.addEnabled = True
        self.outputSelector.renameEnabled = True
        self.outputSelector.removeEnabled = True
        self.outputSelector.noneEnabled = True
        self.outputSelector.noneDisplay = "Create new segmentation"
        self.outputSelector.setMRMLScene(slicer.mrmlScene)
        self.outputSelector.setToolTip("Results are added to this segmentation (a new one if none is selected)")
        form.addRow("Segmentation:", self.outputSelector)

        adv = ctk.ctkCollapsibleButton()
        adv.text = "Advanced"
        adv.collapsed = True
        self.layout.addWidget(adv)
        aform = qt.QFormLayout(adv)
        self.tokenEdit = qt.QLineEdit()
        self.tokenEdit.setEchoMode(qt.QLineEdit.Password)
        self.tokenEdit.placeholderText = "only for premium models; not saved"
        self.tokenEdit.setToolTip("Hugging Face access token of an account that has access to the premium model. "
                                  "Used for this session only. Alternatively log in once with `hf auth login`.")
        aform.addRow("Hugging Face token:", self.tokenEdit)
        self.installButton = qt.QPushButton("Install / update FennecSeg")
        self.installButton.setToolTip("Install PyTorch (PyTorch extension) and the fennecseg library into Slicer's "
                                      "Python. Done automatically on the first run.")
        aform.addRow(self.installButton)
        self.versionLabel = qt.QLabel(f"fennecseg {FENNECSEG_VERSION} (commit {FENNECSEG_COMMIT[:7]})")
        aform.addRow("Library:", self.versionLabel)

        self.applyButton = qt.QPushButton("Segment")
        self.applyButton.toolTip = "Run the selected models on the CT volume"
        self.layout.addWidget(self.applyButton)
        self.statusText = qt.QPlainTextEdit()
        self.statusText.setReadOnly(True)
        self.statusText.setMaximumHeight(170)
        self.layout.addWidget(self.statusText)
        note = qt.QLabel("Research use only, not for diagnosis or treatment.")
        note.setStyleSheet("color: gray")
        self.layout.addWidget(note)
        self.layout.addStretch(1)

        self.applyButton.connect("clicked(bool)", self.onApply)
        self.installButton.connect("clicked(bool)", self.onInstall)
        self.inputSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.updateButtons)
        for cb in self.modelChecks.values():
            cb.connect("toggled(bool)", self.updateButtons)
        self.updateButtons()

    def selectedModels(self):
        return [k for k, cb in self.modelChecks.items() if cb.checked]

    def updateButtons(self, *_):
        ok = self.inputSelector.currentNode() is not None and bool(self.selectedModels())
        self.applyButton.enabled = ok
        self.applyButton.toolTip = "Run the selected models on the CT volume" if ok else \
            "Select a CT volume and at least one model"

    def addLog(self, text):
        self.statusText.appendPlainText(text)
        slicer.app.processEvents()

    def onInstall(self):
        self.statusText.clear()
        with slicer.util.tryWithErrorDisplay("Installing FennecSeg failed.", waitCursor=True):
            self.logic.setupPythonRequirements(upgrade=True)
            self.addLog("FennecSeg is ready.")

    def onApply(self):
        models = self.selectedModels()
        qt.QSettings().setValue("FennecSeg/models", ",".join(models))
        self.statusText.clear()
        self.applyButton.enabled = False
        try:
            with slicer.util.tryWithErrorDisplay("FennecSeg failed.", waitCursor=True):
                if not self.logic.setupPythonRequirements():
                    return
                seg = self.logic.process(self.inputSelector.currentNode(), models,
                                         self.deviceCombo.currentData, self.outputSelector.currentNode(),
                                         self.tokenEdit.text.strip())
                self.outputSelector.setCurrentNode(seg)
        finally:
            self.updateButtons()


#
# Logic
#

class FennecSegLogic(ScriptedLoadableModuleLogic):
    def __init__(self):
        ScriptedLoadableModuleLogic.__init__(self)
        self.logCallback = None

    def log(self, text):
        logging.info(text)
        if self.logCallback:
            self.logCallback(text)

    # -- dependencies ------------------------------------------------------------------------------------------

    @staticmethod
    def installedFennecSegVersion():
        from importlib import metadata
        try:
            return metadata.version("fennecseg")
        except metadata.PackageNotFoundError:
            return None

    def setupPythonRequirements(self, upgrade=False):
        """PyTorch through the PyTorch extension (asks the user first), then the fennecseg library."""
        try:
            import PyTorchUtils
        except ModuleNotFoundError:
            raise RuntimeError("FennecSeg needs the PyTorch extension. Install 'PyTorch' from the Extensions "
                               "Manager, restart Slicer and try again.")
        torchLogic = PyTorchUtils.PyTorchUtilsLogic()
        if not torchLogic.torchInstalled():
            self.log("Installing PyTorch (this can take a few minutes)...")
            torch = torchLogic.installTorch(askConfirmation=True, torchVersionRequirement=">=2.2")
            if torch is None:
                self.log("PyTorch was not installed: FennecSeg cannot run without it.")
                return False
        have = self.installedFennecSegVersion()
        if have is None or upgrade or have != FENNECSEG_VERSION:
            self.log(f"Installing the fennecseg library {FENNECSEG_VERSION}...")
            keep = self.keepInstalledConstraints()  # never move PyTorch or numpy (old PyTorch builds need numpy 1)
            slicer.util.pip_install(["huggingface_hub>=0.23", FENNECSEG_URL, "-c", keep]
                                    + (["--force-reinstall", "--no-deps"] if have and upgrade else []))
            if have and upgrade:  # dependencies of a newer library version, without touching PyTorch
                slicer.util.pip_install(["huggingface_hub>=0.23", "nibabel", "SimpleITK", "safetensors", "scipy",
                                         "dynamic_network_architectures==0.4.4", "-c", keep])
            self.log(f"fennecseg {self.installedFennecSegVersion()} installed.")
        return True

    @staticmethod
    def keepInstalledConstraints():
        """A pip constraints file pinning the installed torch and numpy, so installing fennecseg cannot replace
        them (e.g. Intel Macs only get PyTorch 2.2, which fails with numpy 2)."""
        from importlib.metadata import PackageNotFoundError, version
        pins = []
        for pkg in ("torch", "numpy"):
            try:
                pins.append(f"{pkg}=={version(pkg)}")
            except PackageNotFoundError:
                pass
        path = os.path.join(slicer.app.temporaryPath, "fennecseg-constraints.txt")
        with open(path, "w") as f:
            f.write("\n".join(pins) + "\n")
        return path

    # -- segmentation ------------------------------------------------------------------------------------------

    @staticmethod
    def runnerPath():
        return os.path.join(os.path.dirname(__file__), "Resources", "Scripts", "fennecseg_runner.py")

    def process(self, inputVolume, models, device="auto", segmentationNode=None, hfToken=""):
        if inputVolume is None:
            raise ValueError("No CT volume selected")
        if not models:
            raise ValueError("No model selected")
        import time
        t0 = time.time()
        tmp = Path(slicer.util.tempDirectory("FennecSeg"))
        try:
            ct = tmp / "ct.nii.gz"
            self.log(f"Writing {inputVolume.GetName()} for FennecSeg...")
            if not slicer.util.saveNode(inputVolume, str(ct)):
                raise RuntimeError("could not write the CT volume to a temporary file")
            env = {"HF_TOKEN": hfToken} if hfToken else None  # premium models; this run only, never saved
            cmd = [shutil.which("PythonSlicer"), self.runnerPath(), "--input", str(ct), "--out-dir", str(tmp / "out"),
                   "--models", ",".join(models), "--device", device]
            proc = slicer.util.launchConsoleProcess(cmd, updateEnvironment=env)
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    self.log(line)
            proc.wait()
            if proc.returncode != 0:
                raise RuntimeError(f"FennecSeg stopped with an error (exit code {proc.returncode}); see the messages "
                                   "above and the Python console")
            results = json.loads((tmp / "out" / "result.json").read_text())
            if segmentationNode is None:
                segmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode",
                                                                      f"{inputVolume.GetName()} FennecSeg")
            segmentationNode.CreateDefaultDisplayNodes()
            segmentationNode.SetReferenceImageGeometryParameterFromVolumeNode(inputVolume)
            for r in results:
                if "error" in r:
                    continue
                n = self.importLabelmap(r["file"], r["labels"], segmentationNode, r["model"])
                self.log(f"{r['model']}: {n} structures added")
            segmentationNode.CreateClosedSurfaceRepresentation()
            failed = [r["model"] for r in results if "error" in r]
            self.log(f"Done in {time.time() - t0:.1f} s" + (f" ({', '.join(failed)} not run: see above)" if failed
                                                             else ""))
            return segmentationNode
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def importLabelmap(self, path, labels, segmentationNode, modelName):
        """Add one model's labels to the segmentation: one segment per structure present, named and coloured."""
        labelmap = slicer.util.loadLabelVolume(path, {"show": False})
        colorNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLColorTableNode", f"{modelName} colours")
        try:
            colorNode.SetTypeToUser()
            top = max(int(k) for k in labels)
            colorNode.SetNumberOfColors(top + 1)
            colorNode.SetColor(0, "background", 0, 0, 0, 0)
            for i in range(1, top + 1):
                name = labels.get(str(i), f"{modelName}_{i}")
                r, g, b = colour_for(name, i)
                colorNode.SetColor(i, name, r, g, b, 1.0)
            labelmap.CreateDefaultDisplayNodes()
            labelmap.GetDisplayNode().SetAndObserveColorNodeID(colorNode.GetID())
            before = segmentationNode.GetSegmentation().GetNumberOfSegments()
            slicer.modules.segmentations.logic().ImportLabelmapToSegmentationNode(labelmap, segmentationNode)
            seg = segmentationNode.GetSegmentation()
            added = seg.GetNumberOfSegments() - before
            for k in range(before, seg.GetNumberOfSegments()):  # tidy names: "kidney_right" -> "kidney right"
                s = seg.GetNthSegment(k)
                s.SetTag("FennecSegModel", modelName)
                s.SetName(s.GetName().replace("_", " "))
            return added
        finally:
            slicer.mrmlScene.RemoveNode(labelmap)
            slicer.mrmlScene.RemoveNode(colorNode)


#
# Test (no PyTorch, no download: checks the import of a model's labels into a segmentation)
#

class FennecSegTest(ScriptedLoadableModuleTest):
    def setUp(self):
        slicer.mrmlScene.Clear()

    def runTest(self):
        self.setUp()
        self.test_importLabelmap()

    def test_importLabelmap(self):
        import numpy as np
        self.delayDisplay("Import of a labelmap with FennecSeg names and colours")
        vol = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLScalarVolumeNode", "ct")
        arr = np.full((20, 30, 40), -1000, np.int16)
        slicer.util.updateVolumeFromArray(vol, arr)
        lab = np.zeros((20, 30, 40), np.uint8)
        lab[2:8, 2:10, 2:10] = 5   # liver
        lab[10:15, 12:20, 20:30] = 1  # spleen
        tmp = Path(slicer.util.tempDirectory("FennecSegTest"))
        labNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLabelMapVolumeNode", "lab")
        slicer.util.updateVolumeFromArray(labNode, lab)
        f = tmp / "lab.nii.gz"
        slicer.util.saveNode(labNode, str(f))
        slicer.mrmlScene.RemoveNode(labNode)
        seg = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
        seg.SetReferenceImageGeometryParameterFromVolumeNode(vol)
        labels = {"1": "spleen", "2": "kidney_right", "3": "kidney_left", "4": "gallbladder", "5": "liver"}
        n = FennecSegLogic().importLabelmap(str(f), labels, seg, "abdomen14")
        self.assertEqual(n, 2)
        names = sorted(seg.GetSegmentation().GetNthSegment(i).GetName() for i in range(2))
        self.assertEqual(names, ["liver", "spleen"])
        liver = seg.GetSegmentation().GetSegment(seg.GetSegmentation().GetSegmentIdBySegmentName("liver"))
        self.assertAlmostEqual(liver.GetColor()[0], 0xb5 / 255, places=2)
        shutil.rmtree(tmp, ignore_errors=True)
        self.delayDisplay("Test passed")
