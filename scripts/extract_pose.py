import argparse, json
from pathlib import Path
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True)
    ap.add_argument('--model', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--fps', type=int, default=24)
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f'Cannot open video: {args.video}')
    src_fps = cap.get(cv2.CAP_PROP_FPS) or args.fps
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total / src_fps
    base = python.BaseOptions(model_asset_path=args.model)
    options = vision.PoseLandmarkerOptions(base_options=base, running_mode=vision.RunningMode.VIDEO,
                                            num_poses=1, output_segmentation_masks=False)
    detector = vision.PoseLandmarker.create_from_options(options)
    frames = []
    frame_index = 0
    next_sample_ms = 0
    interval_ms = round(1000 / args.fps)
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        timestamp_ms = round(frame_index * 1000 / src_fps)
        frame_index += 1
        if timestamp_ms < next_sample_ms:
            continue
        next_sample_ms += interval_ms
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = detector.detect_for_video(mp_image, timestamp_ms)
        pose = None
        if result.pose_world_landmarks:
            pose = []
            world = result.pose_world_landmarks[0]
            image = result.pose_landmarks[0]
            for w, p in zip(world, image):
                pose.append({'x': float(w.x), 'y': float(w.y), 'z': float(w.z),
                             'visibility': float(getattr(p, 'visibility', 1.0)),
                             'image_x': float(p.x), 'image_y': float(p.y)})
        frames.append({'time': timestamp_ms / 1000.0, 'landmarks': pose})
        if len(frames) % 50 == 0:
            print(f'Processed {len(frames)} sampled frames...')
    cap.release()
    detector.close()
    payload = {'source': str(Path(args.video).name), 'source_fps': src_fps,
               'fps': args.fps, 'duration': duration, 'frames': frames}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(payload, indent=2), encoding='utf-8')
    print(f'Wrote {len(frames)} pose samples to {args.output}')

if __name__ == '__main__':
    main()
