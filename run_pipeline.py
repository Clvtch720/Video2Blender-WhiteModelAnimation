from pathlib import Path
import json, os, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'input' / 'source_left.mp4'
MODEL = ROOT / 'models' / 'pose_landmarker_full.task'
POSE_JSON = ROOT / 'motion_data' / 'pose_animation.json'
BLENDER_SCRIPT = ROOT / 'scripts' / 'build_scene.py'
OUTPUT = ROOT / 'output'
BLENDER_EXE = os.environ.get('BLENDER_EXE', 'blender')
FPS = 24
RENDER_SCALE = 0.5  # 0.5 = 960x540 preview; 1.0 = 1920x1080


def run(cmd):
    print('\n>>', ' '.join(map(str, cmd)), flush=True)
    subprocess.run(list(map(str, cmd)), check=True, cwd=ROOT)


def main():
    OUTPUT.mkdir(exist_ok=True)
    if not INPUT.exists():
        raise SystemExit(f'Missing source video: {INPUT}\nPut your left-only footage there and run again.')
    if not MODEL.exists():
        raise SystemExit(f'Missing MediaPipe model: {MODEL}\nDownload pose_landmarker_full.task and place it in models/. See README.md.')
    if shutil.which(BLENDER_EXE) is None and not Path(BLENDER_EXE).exists():
        raise SystemExit('Blender executable not found. Add Blender to PATH or set BLENDER_EXE.')

    run([sys.executable, ROOT/'scripts'/'extract_pose.py', '--video', INPUT, '--model', MODEL, '--output', POSE_JSON, '--fps', FPS])
    blend = OUTPUT/'Video2Blender_Project.blend'
    right = OUTPUT/'right_animation.mp4'
    run([BLENDER_EXE, '-b', '-t', '6', '--python', BLENDER_SCRIPT, '--', '--pose', POSE_JSON, '--blend', blend, '--video', right, '--fps', FPS, '--scale', RENDER_SCALE])
    run([sys.executable, ROOT/'scripts'/'compose_split.py', '--left', INPUT, '--right', right, '--output', OUTPUT/'final_split_screen.mp4'])
    print('\nFinished:')
    print('  ', blend)
    print('  ', right)
    print('  ', OUTPUT/'final_split_screen.mp4')

if __name__ == '__main__':
    main()
