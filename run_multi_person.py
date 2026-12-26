from pathlib import Path
import os, shutil, subprocess, sys
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'input'/'source.mp4'; MOTION=ROOT/'motion_data'/'multi_person_tracks.json'; OUT=ROOT/'output'
BLENDER=os.environ.get('BLENDER_EXE','blender')
FFMPEG=os.environ.get('FFMPEG_EXE','ffmpeg')
MODEL=os.environ.get('YOLO_POSE_MODEL','yolo11n-pose.pt')

def run(cmd):
    print('\n>', ' '.join(map(str,cmd)),flush=True); subprocess.run(list(map(str,cmd)),cwd=ROOT,check=True)

def main():
    OUT.mkdir(exist_ok=True); (ROOT/'motion_data').mkdir(exist_ok=True)
    if not SOURCE.exists(): raise SystemExit(f'Put your source video at: {SOURCE}')
    if shutil.which(BLENDER) is None and not Path(BLENDER).exists(): raise SystemExit('Blender executable not found. Add Blender to PATH or set BLENDER_EXE to the full path of blender.exe.')
    if shutil.which(FFMPEG) is None and not Path(FFMPEG).exists(): raise SystemExit('FFmpeg not found. Add the FFmpeg 9.1 bin folder to PATH or set FFMPEG_EXE to the full path of ffmpeg.exe.')
    run([sys.executable,ROOT/'scripts'/'detect_track_people.py','--video',SOURCE,'--output',MOTION,'--model',MODEL,'--sample-fps','12','--imgsz','640'])
    blend=OUT/'Video2Blender_MultiPerson.blend'; render=OUT/'reconstruction_3d.mp4'
    run([BLENDER,'-b','-t','6','--python',ROOT/'scripts'/'build_multi_scene.py','--','--motion',MOTION,'--blend',blend,'--video',render,'--fps','24','--scale','1.0'])
    run([sys.executable,ROOT/'scripts'/'compose_stacked.py','--source',SOURCE,'--render',render,'--output',OUT/'final_stacked.mp4','--ffmpeg',FFMPEG])
    print('\nFinished:'); print(blend); print(render); print(OUT/'final_stacked.mp4')
if __name__=='__main__': main()
