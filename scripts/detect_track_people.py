"""Multi-person detection, tracking and 2D pose extraction with YOLO pose + ByteTrack.

The first run downloads yolo11n-pose.pt. After that, inference can run offline.
"""
import argparse, json, colorsys
from pathlib import Path
import cv2
from ultralytics import YOLO

PALETTE = [
    (0.86, 0.08, 0.08),  # red
    (0.06, 0.30, 0.88),  # blue
    (0.08, 0.62, 0.22),  # green
    (0.96, 0.62, 0.04),  # amber
    (0.58, 0.20, 0.78),  # purple
    (0.02, 0.68, 0.72),  # teal
    (0.92, 0.28, 0.55),  # pink
    (0.48, 0.48, 0.48),  # gray
]

def color_for_index(index):
    if index < len(PALETTE):
        return PALETTE[index]
    # Golden-ratio hue stepping gives additional distinguishable colors.
    h = (index * 0.61803398875) % 1.0
    return colorsys.hsv_to_rgb(h, 0.78, 0.92)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--model', default='yolo11n-pose.pt')
    ap.add_argument('--tracker', default='bytetrack.yaml')
    ap.add_argument('--imgsz', type=int, default=640)
    ap.add_argument('--conf', type=float, default=0.30)
    ap.add_argument('--device', default='')
    ap.add_argument('--sample-fps', type=float, default=12.0,
                    help='Inference sampling rate; final Blender animation is interpolated to source FPS.')
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f'Cannot open input video: {args.video}')
    source_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = total_frames / source_fps if source_fps else 0
    stride = max(1, round(source_fps / max(args.sample_fps, 1)))

    model = YOLO(args.model)
    palette_by_id = {}
    first_seen = {}
    frames = []
    frame_idx = 0
    processed = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame_idx % stride:
            frame_idx += 1
            continue
        timestamp = frame_idx / source_fps
        kwargs = dict(persist=True, tracker=args.tracker, classes=[0], conf=args.conf,
                      imgsz=args.imgsz, verbose=False)
        if args.device:
            kwargs['device'] = args.device
        result = model.track(frame, **kwargs)[0]
        people = []
        if result.boxes is not None and result.keypoints is not None:
            boxes = result.boxes
            xyxy = boxes.xyxy.cpu().numpy()
            ids = boxes.id.int().cpu().tolist() if boxes.id is not None else [None] * len(xyxy)
            kxy = result.keypoints.xy.cpu().numpy()
            kconf = result.keypoints.conf.cpu().numpy() if result.keypoints.conf is not None else None
            for j, box in enumerate(xyxy):
                track_id = ids[j]
                if track_id is None:
                    # Do not invent persistent identities when the tracker has not assigned one.
                    continue
                track_id = int(track_id)
                if track_id not in palette_by_id:
                    palette_by_id[track_id] = color_for_index(len(palette_by_id))
                    first_seen[track_id] = timestamp
                points = []
                for k, (x, y) in enumerate(kxy[j]):
                    conf = float(kconf[j][k]) if kconf is not None else 1.0
                    points.append([round(float(x / width), 6), round(float(y / height), 6), round(conf, 4)])
                people.append({
                    'track_id': track_id,
                    'color': list(palette_by_id[track_id]),
                    'bbox': [round(float(box[0]/width),6), round(float(box[1]/height),6),
                             round(float(box[2]/width),6), round(float(box[3]/height),6)],
                    'keypoints': points,
                })
        frames.append({'frame': frame_idx, 'time': round(timestamp, 6), 'people': people})
        processed += 1
        if processed % 25 == 0:
            print(f'Analyzed {processed} samples ({timestamp:.1f}s), {len(palette_by_id)} identities so far')
        frame_idx += 1

    cap.release()
    payload = {
        'schema_version': 2,
        'source': str(Path(args.video).name),
        'source_fps': source_fps,
        'sample_fps': source_fps / stride,
        'sample_stride': stride,
        'width': width, 'height': height, 'duration': duration,
        'keypoint_format': 'COCO-17 [x_normalized, y_normalized, confidence]',
        'palette_by_track_id': {str(k): list(v) for k, v in palette_by_id.items()},
        'first_seen': {str(k): v for k, v in first_seen.items()},
        'frames': frames,
    }
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    print(f'Wrote {len(frames)} frames and {len(palette_by_id)} tracked people to {out}')

if __name__ == '__main__':
    main()
