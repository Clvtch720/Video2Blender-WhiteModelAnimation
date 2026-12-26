# Video2Blender AI — Multi-person MVP

This version replaces the original single-person MediaPipe path with **YOLO11n-Pose + ByteTrack**. It detects multiple people, tracks persistent IDs, extracts COCO-17 pose landmarks, assigns a stable distinct color per track ID, and creates one independently animated procedural mannequin per identity in Blender.

The final composition follows the supplied examples: **original live-action video on top, 3D reconstruction on the bottom**.

## What this MVP does

- Multi-person detection and pose estimation in one model (`yolo11n-pose.pt`).
- ByteTrack identity tracking (`bytetrack.yaml`).
- Stable palette assignment by track ID (not by frame detection order).
- One separate colored mannequin per tracked person.
- Blender project saved before rendering.
- Split-screen/stacked MP4 composition with the source audio retained.

## Important limitations

This is a **multi-person tracking and 2D-pose-to-3D blockout MVP**, not full scene reconstruction. YOLO pose gives 2D image-space joints; it does not recover true 3D body shape, reliable depth, foot contact, object interaction, or a camera solve. The Blender scene is a neutral gray stage, and mannequins are screen-space approximations. Track IDs can change after long occlusions or when people leave and re-enter. Color remains stable for a given tracker ID; re-identification across long disappearances is a later upgrade.

## Requirements

- Windows 10/11 or Linux
- Python 3.10 or 3.11
- Blender 4.5 LTS installed
- FFmpeg installed and available on PATH
- NVIDIA driver/CUDA-compatible PyTorch for GPU inference (Ultralytics will use CUDA when available)

Install Python dependencies:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements_multi_person.txt
```

The first run downloads `yolo11n-pose.pt` automatically. After weights are cached locally, inference can run offline. If you want to guarantee local-only execution, download the weights once, then set `YOLO_POSE_MODEL` to the local `.pt` path and disconnect from the network.

## Run

1. Put the **original live-action video** at `input/source.mp4`.
2. Make sure `blender` and `ffmpeg` are on PATH. If Blender is not, set `BLENDER_EXE` to its executable path.
3. Run:

```bash
python run_multi_person.py
```

Outputs:

- `output/Video2Blender_MultiPerson.blend`
- `output/reconstruction_3d.mp4`
- `output/final_stacked.mp4`
- `motion_data/multi_person_tracks.json`

## Hardware profile: RTX 5060 8GB / 32GB RAM

- Start with `yolo11n-pose.pt`, image size 640 and 12 inference samples/sec.
- Keep inference and Blender rendering sequential; do not load multiple large models at once.
- For faster previews, change Blender `--scale 1.0` to `--scale 0.5` in `run_multi_person.py`.
- For more accurate motion, increase `--sample-fps` to 24 after confirming VRAM and throughput.
- For crowded scenes, test `yolo11s-pose.pt` only if the nano model misses people and VRAM permits.

## Next engineering milestones

1. Persistent re-identification for IDs across long occlusions (appearance embeddings + tracker reconciliation).
2. Temporal interpolation and confidence-aware pose smoothing.
3. 3D pose lifting and IK retargeting, including foot/hand contacts.
4. Camera calibration/solve and depth-aware placement.
5. SAM 2 masks and environment/object reconstruction.
6. Shot segmentation and per-shot scene/camera generation.

Do not treat the current gray-stage render as a final reconstruction; use it to validate multi-person detection, identity continuity, color assignment and Blender export first.
