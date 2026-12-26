from pathlib import Path
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "input" / "source.mp4"
MOTION = ROOT / "motion_data" / "multi_person_tracks.json"
OUT = ROOT / "output"
BLENDER = os.environ.get("BLENDER_EXE", "blender")
FFMPEG = os.environ.get("FFMPEG_EXE", "ffmpeg")
MODEL = os.environ.get("YOLO_POSE_MODEL", "yolo11n-pose.pt")


def run(cmd, *, log_path=None):
    cmd = list(map(str, cmd))
    print("\\n>", subprocess.list2cmdline(cmd), flush=True)
    if log_path:
        with open(log_path, "w", encoding="utf-8", errors="replace") as log:
            result = subprocess.run(
                cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, text=True
            )
        if result.returncode:
            print(f"\\nStage failed. Log: {log_path}", file=sys.stderr)
            try:
                print(Path(log_path).read_text(encoding="utf-8", errors="replace")[-12000:])
            except OSError:
                pass
            raise subprocess.CalledProcessError(result.returncode, cmd)
    else:
        subprocess.run(cmd, cwd=ROOT, check=True)


def executable_exists(exe):
    return shutil.which(str(exe)) is not None or Path(exe).is_file()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    MOTION.parent.mkdir(parents=True, exist_ok=True)

    if not SOURCE.is_file():
        raise SystemExit(f"Put your source video at: {SOURCE}")
    if not executable_exists(BLENDER):
        raise SystemExit(
            "Blender executable not found. Add Blender to PATH or set "
            "BLENDER_EXE to the full path of blender.exe."
        )
    if not executable_exists(FFMPEG):
        raise SystemExit(
            "FFmpeg not found. Add its bin folder to PATH or set "
            "FFMPEG_EXE to the full path of ffmpeg.exe."
        )

    run([
        sys.executable, ROOT / "scripts" / "detect_track_people.py",
        "--video", SOURCE, "--output", MOTION, "--model", MODEL,
        "--sample-fps", "12", "--imgsz", "640"
    ])

    blend = OUT / "Video2Blender_MultiPerson.blend"
    render = OUT / "reconstruction_3d.mp4"
    blender_log = OUT / "blender_render.log"

    # Remove stale output so an old render cannot hide a failed Blender run.
    render.unlink(missing_ok=True)

    # IMPORTANT: --python-exit-code makes Blender return a failure code when
    # its Python script raises an exception. Without it, later stages can run
    # even though the .blend/render stage failed.
    run([
        BLENDER, "-b", "-t", "6", "--python-exit-code", "1",
        "--python", ROOT / "scripts" / "build_multi_scene.py",
        "--", "--motion", MOTION, "--blend", blend, "--video", render,
        "--fps", "24", "--scale", "1.0", "--ffmpeg", FFMPEG
    ], log_path=blender_log)

    if not blend.is_file():
        raise SystemExit(
            f"Blender exited without creating the project: {blend}. "
            f"See {blender_log}"
        )
    if not render.is_file() or render.stat().st_size == 0:
        raise SystemExit(
            f"Blender did not create a valid render: {render}. "
            f"See {blender_log}"
        )

    final_video = OUT / "final_stacked.mp4"
    run([
        sys.executable, ROOT / "scripts" / "compose_stacked.py",
        "--source", SOURCE, "--render", render, "--output", final_video,
        "--ffmpeg", FFMPEG
    ])

    if not final_video.is_file() or final_video.stat().st_size == 0:
        raise SystemExit(f"FFmpeg did not create the final video: {final_video}")

    print("\\nFinished successfully:")
    print(f"Blender project: {blend}")
    print(f"3D render:       {render}")
    print(f"Final video:     {final_video}")


if __name__ == "__main__":
    main()
