# Video2Blender AI — Multi-person MVP (Blender 5.3 / FFmpeg 9.1)

This MVP detects and tracks multiple people, extracts 2D body landmarks, assigns a stable color to each tracker ID, and creates one independent procedural mannequin per track in Blender. It stacks the original video above the 3D render, matching the example layout.

## Your installed software

- **Blender 5.3:** supported by this package's compatibility selection for the available Eevee engine. Set `BLENDER_EXE` if `blender` is not on PATH.
- **FFmpeg 9.1 Essentials:** suitable. Add its `bin` folder to PATH, or set `FFMPEG_EXE` to the full path of `ffmpeg.exe`.
- **GPU:** RTX 5060 8GB. Use a CUDA-enabled PyTorch build with Blackwell (`sm_120`) support. A current PyTorch CUDA 12.8-or-newer wheel is a suitable starting point; use the official PyTorch installation selector if a newer wheel is available.
- **Python:** Python 3.11 64-bit is recommended for this MVP.

## Windows setup

Open PowerShell in the extracted `Video2Blender_AI` folder.

### 1. Create environment

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

### 2. Install CUDA-enabled PyTorch

For an RTX 5060, install a current CUDA-enabled PyTorch wheel that supports Blackwell. For example, the CUDA 12.8 wheel index is:

```powershell
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
```

Verify CUDA is visible:

```powershell
python -c "import torch; print('torch',torch.__version__,'cuda',torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU fallback')"
```

If this reports `False`, resolve the PyTorch/CUDA installation before running detection; otherwise Ultralytics will run on CPU and be much slower.

### 3. Install project dependencies

```powershell
python -m pip install -r requirements_multi_person.txt
```

### 4. Configure Blender and FFmpeg

If both executables are already on PATH, no extra configuration is needed. Otherwise set the paths for the current PowerShell session (edit these examples to match your installation):

```powershell
$env:BLENDER_EXE = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$env:FFMPEG_EXE = "C:\ffmpeg\bin\ffmpeg.exe"
```

For FFmpeg Essentials, point to the `ffmpeg.exe` inside its extracted `bin` folder. Confirm both tools:

```powershell
& $env:BLENDER_EXE --version
& $env:FFMPEG_EXE -version
```

### 5. Add the source video and run

Copy the **original live-action-only video** to `input\source.mp4`, then run:

```powershell
python run_multi_person.py
```

First run downloads `yolo11n-pose.pt`; after the weights are cached, inference can be performed offline. For fully offline operation, set `YOLO_POSE_MODEL` to the local weights path:

```powershell
$env:YOLO_POSE_MODEL = ".\models\yolo11n-pose.pt"
```

## Outputs

- `output\Video2Blender_MultiPerson.blend`
- `output\reconstruction_3d.mp4`
- `output\final_stacked.mp4`
- `motion_data\multi_person_tracks.json`

## What this MVP actually reconstructs

- YOLO11n-Pose detects people and estimates COCO-17 **2D** body landmarks.
- ByteTrack assigns frame-to-frame track IDs; each ID gets a stable palette color while that ID remains active.
- Blender creates separate color-coded procedural mannequin parts for each tracked person and animates them from normalized image-space joints.
- The original video is stacked above the Blender render, with original audio retained.

This is a validation MVP, **not** full 3D motion capture or scene reconstruction. It does not yet recover accurate body depth, realistic anatomy, occluded joints, hand articulation, foot contacts, object interactions, camera motion, or a detailed matching environment. ByteTrack IDs can change after long occlusions or exits/re-entries; stable color follows the tracker ID, not guaranteed real-world identity.

## RTX 5060 / 8GB starting settings

- `yolo11n-pose.pt`, image size 640, inference sampling 12 FPS.
- Run inference before Blender rendering; do not load all future models simultaneously.
- Keep Blender preview scale at 0.5 initially; increase only after validating memory and render time.
- If GPU memory is tight, reduce `--imgsz` to 512 or use CPU for detection (slower).

## Known compatibility notes

- Blender engine selection checks the engine identifiers exposed by the installed build rather than assuming a single Eevee enum name.
- Animation keyframes use Blender's default Bezier interpolation; the script avoids direct legacy `Action.fcurves` traversal.
- FFmpeg executable can be selected through `FFMPEG_EXE`, which supports portable Essentials builds.
- The project was statically reviewed for these compatibility changes, but a full Blender 5.3 render must still be tested on your Windows machine.


## Troubleshooting: `reconstruction_3d.mp4` is missing

If FFmpeg reports that `output/reconstruction_3d.mp4` does not exist, the failure is
in the Blender generation stage, not the final stacking stage. This patched version:

- passes `--python-exit-code 1` to Blender so Python exceptions are not silently
  treated as a successful Blender process;
- writes Blender output to `output/blender_render.log`;
- removes any stale MP4 before starting a new render;
- checks that both the `.blend` project and MP4 render exist before running FFmpeg;
- prints the Blender log tail if the Blender stage fails.

After running `python run_multi_person.py`, if Blender fails, open
`output/blender_render.log` and inspect the first Python traceback/error. Do not
run the composition script until `output/reconstruction_3d.mp4` exists.


### Blender 5.3 rendering compatibility
The Blender scene is rendered as numbered PNG frames because `scene.render.image_settings.file_format` does not accept `FFMPEG` in this Blender build. The pipeline then uses your configured FFmpeg executable to encode `output/reconstruction_3d.mp4` (H.264). Intermediate frames are kept in `output/reconstruction_frames/`.


## Character generator update

The Blender generator now uses smooth, rounded UV-sphere-based body segments with
proportional torso/pelvis/head shapes, plus small hands and feet. This avoids the
previous hard-edged cylinder-and-joint-marker appearance. It is still a **stylized
2.5D pose-driven mannequin**, not a fitted SMPL/SMPL-X body and not true 3D motion
capture: the pose landmarks are projected onto a camera-facing plane, and monocular
depth, realistic anatomy, clothing, occlusion recovery, and scene reconstruction
remain future milestones. Validate this visual update on a short clip before
increasing render resolution or adding further AI models.
