"""Build a simple multi-person, color-coded 3D mannequin scene in Blender.
Run: blender -b --python build_multi_scene.py -- --motion data.json --blend out.blend --video right.mp4
"""
import bpy, json, sys, argparse, math, subprocess
from mathutils import Vector

COCO = {
    'nose':0, 'left_eye':1, 'right_eye':2, 'left_ear':3, 'right_ear':4,
    'left_shoulder':5, 'right_shoulder':6, 'left_elbow':7, 'right_elbow':8,
    'left_wrist':9, 'right_wrist':10, 'left_hip':11, 'right_hip':12,
    'left_knee':13, 'right_knee':14, 'left_ankle':15, 'right_ankle':16,
}
BONES = [('left_shoulder','left_elbow'),('left_elbow','left_wrist'),
         ('right_shoulder','right_elbow'),('right_elbow','right_wrist'),
         ('left_hip','left_knee'),('left_knee','left_ankle'),
         ('right_hip','right_knee'),('right_knee','right_ankle'),
         ('left_shoulder','right_shoulder'),('left_hip','right_hip')]

def cli():
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    p=argparse.ArgumentParser(); p.add_argument('--motion',required=True); p.add_argument('--blend',required=True)
    p.add_argument('--video',required=True); p.add_argument('--fps',type=int,default=24)
    p.add_argument('--ffmpeg', default='ffmpeg', help='Path to FFmpeg executable')
    p.add_argument('--scale',type=float,default=0.5); return p.parse_args(argv)

def mat(name, rgb, rough=0.72):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*rgb,1); bs.inputs['Roughness'].default_value=rough
    return m

def segment(name, color_mat, radius=0.075):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.0, depth=1, location=(0,0,0))
    o=bpy.context.object; o.name=name; o.data.materials.append(color_mat); return o

def sphere(name, color_mat, radius=0.10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=radius, location=(0,0,0))
    o=bpy.context.object; o.name=name; o.data.materials.append(color_mat); return o

def set_between(obj, a, b, radius_scale, frame):
    a=Vector(a); b=Vector(b); d=b-a
    obj.location=(a+b)*0.5; obj.rotation_mode='QUATERNION'
    if d.length>1e-5: obj.rotation_quaternion=d.to_track_quat('Z','Y')
    obj.scale=(radius_scale,radius_scale,max(d.length,0.015))
    obj.keyframe_insert('location',frame=frame); obj.keyframe_insert('rotation_quaternion',frame=frame); obj.keyframe_insert('scale',frame=frame)

def screen_point(p, width=9.5, height=5.6):
    # Screen-space reconstruction: normalized image x/y mapped to the camera-facing X/Z plane.
    return ((p[0]-0.5)*width, 0.0, (0.5-p[1])*height)

def main():
    a=cli()
    motion_path = __import__('pathlib').Path(a.motion).resolve()
    blend_path = __import__('pathlib').Path(a.blend).resolve()
    video_path = __import__('pathlib').Path(a.video).resolve()
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    video_path.parent.mkdir(parents=True, exist_ok=True)
    data=json.load(open(motion_path,encoding='utf-8'))
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    # Select Eevee using the engine identifier available in this Blender build.
    engine_items=bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items
    engine_ids={item.identifier for item in engine_items}
    scene.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engine_ids else ('BLENDER_EEVEE' if 'BLENDER_EEVEE' in engine_ids else 'CYCLES')
    scene.render.resolution_x=int(960*a.scale); scene.render.resolution_y=int(540*a.scale)
    scene.render.resolution_percentage=100; scene.render.fps=a.fps
    # Blender 5.3 image_settings.file_format supports image formats, not FFMPEG.
    # Render a PNG sequence and encode it with the external FFmpeg executable.
    scene.view_settings.view_transform='AgX'; scene.render.film_transparent=False
    bg=mat('Matte neutral gray environment',(0.43,0.43,0.46)); floor=mat('Gray floor',(0.30,0.30,0.33))
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-2.95)); bpy.context.object.name='Ground'; bpy.context.object.data.materials.append(floor)
    world=bpy.data.worlds.new('Neutral studio') if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs[0].default_value=(0.43,0.43,0.46,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=0.8
    bpy.ops.object.camera_add(location=(0,-18,0)); cam=bpy.context.object; cam.name='Reconstruction Camera'
    cam.rotation_euler=(math.radians(90),0,0); cam.data.type='ORTHO'; cam.data.ortho_scale=10.2; scene.camera=cam
    bpy.ops.object.light_add(type='AREA', location=(-4,-7,7)); key=bpy.context.object; key.data.energy=1500; key.data.shape='DISK'; key.data.size=7
    bpy.ops.object.light_add(type='AREA', location=(5,-4,2)); fill=bpy.context.object; fill.data.energy=700; fill.data.size=6

    ids=sorted({int(p['track_id']) for fr in data['frames'] for p in fr['people']})
    rigs={}
    for tid in ids:
        rgb=data['palette_by_track_id'].get(str(tid),[0.8,0.2,0.2]); cm=mat(f'Person_{tid:03d}_Color',rgb)
        rigs[tid]={'bones':{},'joints':{},'torso':segment(f'Person_{tid}_Torso',cm,0.19), 'neck':segment(f'Person_{tid}_Neck',cm,0.09), 'head':sphere(f'Person_{tid}_Head',cm,0.22)}
        for b in BONES: rigs[tid]['bones'][b]=segment(f'Person_{tid}_{b[0]}_{b[1]}',cm,0.075)
        for name in COCO: rigs[tid]['joints'][name]=sphere(f'Person_{tid}_Joint_{name}',cm,0.085)

    frames=data['frames']; stride=int(data.get('sample_stride',1)); source_fps=float(data.get('source_fps',a.fps))
    scene.frame_start=1; scene.frame_end=max(1,round(data.get('duration',len(frames)/a.fps)*a.fps))
    for fr in frames:
        frame_num=round(float(fr['time'])*a.fps)+1
        for person in fr['people']:
            tid=int(person['track_id']); rig=rigs.get(tid)
            if rig is None: continue
            pts=person['keypoints']
            # Require usable confidence for the major joints; weak points are skipped this sample.
            kp={name:pts[idx] for name,idx in COCO.items() if idx<len(pts) and pts[idx][2]>=0.18}
            worldpts={n:screen_point(v) for n,v in kp.items()}
            for name,obj in rig['joints'].items():
                if name in worldpts:
                    obj.location=worldpts[name]; obj.keyframe_insert('location',frame=frame_num)
            for bone,obj in rig['bones'].items():
                if bone[0] in worldpts and bone[1] in worldpts:
                    set_between(obj,worldpts[bone[0]],worldpts[bone[1]],0.075,frame_num)
            if 'left_shoulder' in worldpts and 'right_shoulder' in worldpts and 'left_hip' in worldpts and 'right_hip' in worldpts:
                sh=(Vector(worldpts['left_shoulder'])+Vector(worldpts['right_shoulder']))*0.5
                hp=(Vector(worldpts['left_hip'])+Vector(worldpts['right_hip']))*0.5
                set_between(rig['torso'],hp,sh,0.19,frame_num)
                if 'nose' in worldpts:
                    nose=Vector(worldpts['nose']); neck=(sh+nose)*0.5
                    set_between(rig['neck'],sh,neck,0.09,frame_num)
                    rig['head'].location=nose+Vector((0,0,0.10)); rig['head'].keyframe_insert('location',frame=frame_num)
    # Keyframes use Blender's default Bezier interpolation. Avoid direct Action.fcurves
    # traversal so this script remains compatible with newer layered Action APIs.
    scene.frame_set(1)
    scene.render.filepath = str(video_path)
    scene.render.use_file_extension = True
    # Blender 5.3: render numbered PNG frames, then encode them with FFmpeg.
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    frame_dir = video_path.parent / 'reconstruction_frames'
    frame_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale frames so a previous, longer render cannot contaminate this output.
    for old_frame in frame_dir.glob('frame_*.png'):
        old_frame.unlink()
    frame_pattern = frame_dir / 'frame_'
    scene.render.filepath = str(frame_pattern)
    scene.render.use_file_extension = True

    # Save the editable scene before rendering so it remains available even
    # if rendering fails. Save again after rendering to preserve final settings.
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f'Rendering {scene.frame_end} PNG frames into: {frame_dir}', flush=True)
    bpy.ops.render.render(animation=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    # Encode the rendered PNG sequence into an H.264 MP4 using the user's FFmpeg.
    first_frame = frame_dir / 'frame_0001.png'
    if not first_frame.is_file():
        raise RuntimeError(
            f'Blender did not create the expected first frame: {first_frame}. '
            'Check the Blender render log.'
        )

    ffmpeg_cmd = [
        a.ffmpeg, '-y',
        '-framerate', str(a.fps),
        '-start_number', '1',
        '-i', str(frame_dir / 'frame_%04d.png'),
        '-frames:v', str(scene.frame_end),
        '-c:v', 'libx264',
        '-preset', 'medium',
        '-crf', '18',
        '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart',
        str(video_path),
    ]
    print('Encoding MP4 with FFmpeg: ' + ' '.join(ffmpeg_cmd), flush=True)
    subprocess.run(ffmpeg_cmd, check=True)

    if not video_path.is_file() or video_path.stat().st_size == 0:
        raise RuntimeError(f'FFmpeg did not create a valid MP4: {video_path}')
    print(f'Built {len(ids)} color-coded character tracks; saved {blend_path}', flush=True)
    print(f'PNG frames: {frame_dir}', flush=True)
    print(f'Render saved: {video_path} ({video_path.stat().st_size} bytes)', flush=True)

if __name__=='__main__': main()
