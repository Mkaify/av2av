
# VoCloneTranslate: Advanced CPU-Optimized AV2AV Pipeline

**VoCloneTranslate** is an engineered, system-level automation wrapper built to run high-fidelity Audio-Visual to Audio-Visual (AV2AV) speech translation on constrained consumer hardware. It extends the foundational research of the CVPR 2024 Highlight paper: [AV2AV: Direct Audio-Visual Speech to Audio-Visual Speech Translation with Unified Audio-Visual Speech Representation](https://github.com/choijeongsoo/av2av) by Choi et al. (KAIST).

While the original repository mandates a Linux server backend requiring 40GB+ of GPU VRAM, this project introduces a resource-aware architecture optimized entirely for **CPU-only inference** on standard Windows machines with limited RAM.


## 🚀 Key Features & Architectural Extensions

● **End-to-End Automation (`automate.py`):** Replaces traditional multi-stage manual processing with a single-command automated pipeline that orchestrates segmentation, independent preprocessing, inference tasks, and final clip stitching.
● **Smart Chunking Segmentation:** Intelligently slices incoming video assets into discrete, safe 5-second overlapping micro-tasks to strictly restrict peak runtime memory footprints.
● **Fault-Tolerant State Caching (Smart Resume):** Dynamically tracks loop state by verifying the explicit physical presence of lip-sync matrix dependencies (`.bbox.pkl`) and translation segments, seamlessly bypassing completed workloads during crashes.
● **OS-Level Process Isolation:** Bypasses shared-heap memory fragmentation leaks common to standard Python threads by invoking isolated `subprocess` calls, forcing the Windows kernel to perform a hard resource reclamation at the end of every video segment cycle.
● **Runtime Configuration Monkey Patching:** Intercepts cross-library environment drift dynamically at execution time, overriding structural constraints (`ConfigKeyError`) within Fairseq to allow legacy pre-trained checkpoints to load on modern environments without retraining.
● **Identity-Preserving Audio Post-Processing:** Incorporates an automated FFmpeg filter chain (Low-Pass Filter and Loudness Normalization) directly into output generation to completely erase robotic quantization tones and voice frequency noise.



## 🛠️ Prerequisites

Before executing the pipeline, ensure you have configured:
1. **OS:** Windows 10/11.
2. **RAM:** 16GB physical memory minimum.
3. **Storage:** High-speed NVMe SSD (Required for Pagefile virtual swapping swap access).
4. **Environment Managers:** Anaconda or Miniconda installed and initialized.
5. **Compilation Environment:** Microsoft C++ Build Tools installed (Required for building native extensions).



## 📦 Installation Guide

*Follow these steps precisely within an initialized terminal to avoid library version conflicts.*

### 1. Clone the Application Workspace
```bash
git clone [https://github.com/yourusername/VoCloneTranslate.git](https://github.com/yourusername/VoCloneTranslate.git)
cd VoCloneTranslate
```
### 2. Create the Isolated Target Environment

We utilize Python 3.9 to maintain strict backwards-compatibility with legacy deep learning dependencies.


```bash
conda create -n av2av_env python=3.9 -y
conda activate av2av_env
```

### 3. Deploy PyTorch CPU Architecture

We strictly decouple execution from CUDA to ensure predictable execution graphs under standard hardware processors.

```bash
pip install torch==2.1.2 torchvision==0.16.2 torchaudio==2.1.2 --index-url [https://download.pytorch.org/whl/cpu](https://download.pytorch.org/whl/cpu) --no-cache-dir
```

### 4. Install Pinned Core Dependencies

```bash
pip install -r req.txt "numpy==1.23.5" "hydra-core==1.0.7" "omegaconf==2.0.6" "librosa>=0.9" cython regex sacrebleu scikit-learn tqdm packaging cffi face-alignment webrtcvad-wheels tensorboardX
```

**Manual Overrides for Cross-Library Incompatibilities:** If your environment throws a `numpy.core.multiarray failed to import` error during runtime, force an isolated reinstall of your media processing bridges:
```bash
pip install "numpy==1.23.5" "opencv-python==4.6.0.66" --force-reinstall --no-cache-dir
```

### 5. Install the Fairseq Pipeline Framework
```bash
pip install --ignore-installed fairseq
```

## 🎬 How to Run (Automated Inference)

The entire multi-stage framework has been simplified into an environment-aware wrapper that targets your isolated virtual ecosystem natively.

### Step 1: Stage Your Media Assets

1.  Place your target source video file into the `invideo/` directory and rename it to `tiny.mp4`.
    
2.  Ensure you have downloaded the pre-trained weights (`mavhubert_large_noise.pt`, `utut_sts_ft.pt`, and `unit_av_renderer.pt`) and placed them within the `models/` directory.
    

### Step 2: Fire the Automation Pipeline

Execute the automated sequence wrapper script from your terminal:
```bash
python automate.py
```

### Step 3: Access Results

The automation script will handle chunk slicing, load checkpoints safely, process translation matrices, and output the finalized, audio-enhanced dubbed clip directly to:

```bash
results/Automated_Final.mp4
```

## ⚠️ Core Optimization Patches (Crucial Fixes)

Because this pipeline ports research-grade tools into modern architectures, you **must** apply these small structural patches if executing on clean installs:

### 1. Windows Virtual Memory Expansion (The 25GB Pagefile Hack)

To load models exceeding your physical memory footprint without triggering the OS Out-Of-Memory (OOM) killer, you must manually allocate virtual paging swap fields:

1.  Open Windows **Advanced System Settings > Advanced > Performance Settings > Advanced > Virtual Memory**.
    
2.  Uncheck _Automatically manage paging file size for all drives_.
    
3.  Click your NVMe SSD drive, select **Custom Size**, and declare **Initial Size: 25600 MB** and **Maximum Size: 25600 MB**.
    
4.  Apply the settings and restart your machine.
    

### 2. Fairseq Checkpoint Security Bypass

Modern PyTorch builds block older serialized file structures. Open your environment file: `K:\Miniconda\envs\av2av_env\lib\site-packages\fairseq\checkpoint_utils.py` Locate line 315 and modify the loader method to bypass strict checking:

```python
# Change this line
state = torch.load(f, map_location=torch.device("cpu"))

# To this explicit configuration
state = torch.load(f, map_location=torch.device("cpu"), weights_only=False)
```

### 3. Structural Dataclass Typing Patch

Modern task managers expect structured schema registration. Open your project task file: `unit2unit/task.py` Ensure the stub configuration class inherits the explicit base definitions required by the task loader:

```python
from fairseq.tasks.multilingual_denoising import MultilingualDenoisingTask
from fairseq.dataclass import FairseqDataclass
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class MultilingualDenoisingConfig(FairseqDataclass):
    data: Optional[str] = field(default="")
```

## 📁 Project Structure

```
VoCloneTranslate/
├── invideo/             # Input video storage (e.g., tiny.mp4)
├── results/             # Final audio-enhanced output assets
├── temp_chunks/         # Dynamically managed 5s segments and face .pkl caches
├── models/              # Pre-trained checkpoint weight storage (.pt formats)
├── fairseq/             # Cloned task core matrix utilities
├── unit2unit/           # Textless Unit Translation files
├── av2unit/             # Speech extraction frameworks
├── automate.py          # Custom core wrapper (The Automation Pipeline)
├── inference.py         # Modified inference entry script
├── preprocess.py        # Lip tracking coordinate script
└── README.md
```

## 👥 Contributors & Acknowledgements

● **Muhammad Kaif** (Team Lead, System & Memory Pipeline Engineering) ● Built upon the foundational open-source architectures of [AV2AV (Choi et al.)](https://github.com/choijeongsoo/av2av), AV-HuBERT, and Fairseq.