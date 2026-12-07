"""Runs FennecSeg models on one CT, outside Slicer's main process (started by the FennecSeg module with
PythonSlicer, so the Slicer window stays responsive and a crash cannot take Slicer down).

  PythonSlicer fennecseg_runner.py --input ct.nii.gz --out-dir DIR --models abdomen14,thorax7 [--device auto]

The CT is read once; each model is downloaded on first use (Hugging Face cache), loaded and run in turn.
Writes DIR/<model>.nii.gz (labels on the input grid) and DIR/result.json; prints one line per step.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path


def say(msg):
    print(msg, flush=True)


def rosetta():
    """True when this Python is an Intel build running translated on an Apple Silicon Mac. (The native Slicer
    Preview still starts Python through an Intel launcher, so the process check alone is not enough.)"""
    import platform
    if sys.platform != "darwin" or platform.machine() != "x86_64":
        return False
    import subprocess
    try:
        return subprocess.run(["sysctl", "-n", "sysctl.proc_translated"], capture_output=True,
                              text=True).stdout.strip() == "1"
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()

    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")  # one line per step in Slicer's log, no bars
    import nibabel as nib
    import torch
    import fennecseg

    ros = rosetta()  # PyTorch reports MPS there, but the Python process crashes when it is used
    mps = not ros and getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available()
    dev = a.device
    if dev == "auto":
        dev = "cuda" if torch.cuda.is_available() else "mps" if mps else "cpu"
    if dev == "cuda" and not torch.cuda.is_available():
        sys.exit("FennecSeg: a GPU (CUDA) was requested but PyTorch sees none; choose CPU or Automatic")
    if dev == "mps" and not mps:
        sys.exit("FennecSeg: the Apple GPU (MPS) was requested but PyTorch sees none; choose CPU or Automatic"
                 + (". This Slicer is an Intel build running under Rosetta, where the Apple GPU cannot be used;"
                    " a native Apple Silicon Slicer build is needed" if ros else ""))
    where = {"cuda": lambda: torch.cuda.get_device_name(0), "mps": lambda: "Apple GPU (MPS)"}.get(dev, lambda: "CPU")()
    if dev == "cpu" and ros:
        where += " (Intel Slicer under Rosetta: slower, and no Apple GPU; a native Apple Silicon Slicer is faster)"
    say(f"fennecseg {fennecseg.__version__}, PyTorch {torch.__version__}, running on {where}")

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t = time.time()
    img = fennecseg.read_image(a.input)
    say(f"read the CT ({'x'.join(map(str, img.shape[:3]))} voxels) in {time.time() - t:.1f} s")
    results = []
    for name in [m for m in a.models.split(",") if m]:
        t = time.time()
        say(f"{name}: loading (downloaded once, then cached)")
        try:
            model = fennecseg.load(name, device=dev)
        except PermissionError as e:  # premium model without access
            say(f"{name}: {e}")
            results.append({"model": name, "error": str(e)})
            continue
        tl = time.time() - t
        t = time.time()
        seg = fennecseg.predict(model, img)
        ts = time.time() - t
        f = out / f"{name}.nii.gz"
        nib.save(seg, str(f))
        say(f"{name} {model.manifest['version']}: {len(model.labels)} structures in {ts:.1f} s (loading {tl:.1f} s)")
        results.append({"model": name, "version": model.manifest["version"], "file": str(f),
                         "labels": {str(k): v for k, v in model.labels.items()},
                         "colors": model.manifest.get("colors", {}), "seconds": round(ts, 2), "device": dev})
        del model
        if dev == "cuda":
            torch.cuda.empty_cache()
        elif dev == "mps":
            torch.mps.empty_cache()
    (out / "result.json").write_text(json.dumps(results, indent=1))
    say("done")


if __name__ == "__main__":
    main()
