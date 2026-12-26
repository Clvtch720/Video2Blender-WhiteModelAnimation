# Video2Blender AI — starter pipeline

This is a local starter scaffold for turning a single-person source video into:
- a pose-data JSON file,
- a procedural red humanoid animation and corridor scene in Blender,
- a rendered right-side MP4,
- a split-screen MP4 with the untouched source on the left,
- an editable `.blend` project.

## Important scope

This is an MVP, not a one-click production-grade motion-capture system. MediaPipe's monocular pose estimate is approximate, especially for depth, occluded limbs, fast movement and turns. The Blender script creates a simple procedural mannequin (not a photorealistic character) and uses pose landmarks to animate it. Plan to refine camera matching, IK, contacts and acting after the first successful render.

The uploaded reference clip is already a split-screen example. Put the actual left-only source footage in `input/source_left.mp4` before running this pipeline.

## Requirements

- Windows 10/11 or Linux
- Python 3.10 or 3.11 recommended
- Blender 5.3 installed and available as `blender` on PATH, or set `BLENDER_EXE`
- FFmpeg available on PATH

Install Python dependencies:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Download a MediaPipe Pose Landmarker model (`pose_landmarker_full.task`) from the official MediaPipe documentation and save it to `models/pose_landmarker_full.task`. The model is not bundled in this archive.

## Run

1. Copy your left-only footage to `input/source_left.mp4`.
2. Confirm `BLENDER_EXE` in `run_pipeline.py` if Blender is not on PATH.
3. Run:

```bash
python run_pipeline.py
```

Outputs:
- `output/right_animation.mp4`
- `output/Video2Blender_Project.blend`
- `output/final_split_screen.mp4`

## First-run settings

The pipeline defaults to 24 FPS and 1920x1080. Blender renders the right panel at 960x540 for a fast preview. Set `RENDER_SCALE = 1.0` in `run_pipeline.py` for 1920x1080 right-panel rendering (then the compositor scales it to fit the final layout).

## Next upgrades

1. Camera solve / perspective matching from the source plate.
2. Temporal smoothing and confidence-aware landmark interpolation.
3. Rigify or custom IK retargeting with foot/hand contacts.
4. Shot segmentation and per-shot camera / lighting changes.
5. AI-assisted action classification and procedural secondary motion.


### Blender 5.3 rendering compatibility
The Blender scene is rendered as numbered PNG frames because `scene.render.image_settings.file_format` does not accept `FFMPEG` in this Blender build. The pipeline then uses your configured FFmpeg executable to encode `output/reconstruction_3d.mp4` (H.264). Intermediate frames are kept in `output/reconstruction_frames/`.
