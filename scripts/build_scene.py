# Run by Blender: blender -b --python build_scene.py -- [args]
import bpy, json, math, sys, argparse
from mathutils import Vector


def args_after_dashes():
    argv = sys.argv
    argv = argv[argv.index('--')+1:] if '--' in argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--pose', required=True); p.add_argument('--blend', required=True)
    p.add_argument('--video', required=True); p.add_argument('--fps', type=int, default=24)
    p.add_argument('--scale', type=float, default=0.5)
    return p.parse_args(argv)


def material(name, color, metallic=0.0, roughness=0.65):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1)
    m.use_nodes = True; bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Metallic'].default_value = metallic; bs.inputs['Roughness'].default_value = roughness
    return m


def cube(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat); return o


def cylinder_between(name, a, b, radius, mat):
    mid=(a+b)*0.5; direction=b-a; length=max(direction.length, 0.001)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=length, location=mid)
    o=bpy.context.object; o.name=name; o.rotation_mode='QUATERNION'; o.rotation_quaternion=direction.to_track_quat('Z','Y')
    o.data.materials.append(mat); return o


def make_corridor():
    wall=material('Cool grey corridor', (0.20,0.27,0.31)); floor=material('Polished floor', (0.10,0.14,0.17), roughness=0.28)
    dark=material('Door frames', (0.025,0.04,0.05)); light=material('Ceiling light', (0.75,0.88,1.0), roughness=0.2)
    cube('Floor',(0,4,-0.12),(5,24,0.24),floor); cube('Ceiling',(0,4,3.6),(5,24,0.18),wall)
    cube('Left wall',(-2.5,4,1.8),(0.16,24,3.6),wall); cube('Right wall',(2.5,4,1.8),(0.16,24,3.6),wall)
    for y in range(-5,16,3):
        for x in (-2.39,2.39):
            cube(f'Door frame {x} {y}',(x,y,1.35),(0.08,1.0,2.7),dark)
            cube(f'Door panel {x} {y}',(x*0.98,y,1.35),(0.06,0.88,2.55),wall)
        cube(f'Ceiling panel {y}',(0,y,3.48),(0.8,0.65,0.035),light)
    return light


def make_character():
    red=material('Signal red', (0.72,0.012,0.025), metallic=0.12, roughness=0.3)
    white=material('Face and chest markings', (0.88,0.91,0.93), roughness=0.35)
    # Segments are animated by moving/rotating/scaling between detected joint positions.
    def sphere(name, radius, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=radius, location=(0,0,0)); o=bpy.context.object; o.name=name; o.data.materials.append(mat); return o
    head=sphere('Red mannequin head',0.22,red)
    face=cube('White face band',(0,0,0),(0.30,0.035,0.10),white)
    torso=cube('Red torso',(0,0,0),(0.42,0.22,0.62),red)
    chest=cube('White chest stripe',(0,0,0),(0.30,0.235,0.13),white)
    parts={'head':head,'torso':torso,'face':face,'chest':chest}
    for n in ['upper_arm_l','lower_arm_l','upper_arm_r','lower_arm_r','upper_leg_l','lower_leg_l','upper_leg_r','lower_leg_r']:
        parts[n]=cube(n,(0,0,0),(0.15,0.15,0.4),red)
    return parts


def set_segment(obj, a, b, width, frame):
    a=Vector(a); b=Vector(b); d=b-a; mid=(a+b)*0.5
    obj.location=mid; obj.rotation_mode='QUATERNION'; obj.rotation_quaternion=d.to_track_quat('Z','Y')
    obj.scale=(width,width,max(d.length/0.4,0.05))
    obj.keyframe_insert('location',frame=frame); obj.keyframe_insert('rotation_quaternion',frame=frame); obj.keyframe_insert('scale',frame=frame)


def main():
    args=args_after_dashes(); data=json.load(open(args.pose,encoding='utf-8'))
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.context.scene.render.engine='BLENDER_EEVEE_NEXT'
    bpy.context.scene.render.resolution_x=int(1920*args.scale); bpy.context.scene.render.resolution_y=int(1080*args.scale)
    bpy.context.scene.render.resolution_percentage=100; bpy.context.scene.render.fps=args.fps
    bpy.context.scene.render.image_settings.file_format='FFMPEG'; bpy.context.scene.render.ffmpeg.format='MPEG4'; bpy.context.scene.render.ffmpeg.codec='H264'
    bpy.context.scene.view_settings.view_transform='AgX'
    make_corridor(); parts=make_character()
    # Camera sees the corridor and character from a slightly elevated frontal angle.
    bpy.ops.object.camera_add(location=(0,-7,2.4)); cam=bpy.context.object; cam.name='Right panel camera'
    target=Vector((0,3,1.45)); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=42
    bpy.context.scene.camera=cam
    bpy.ops.object.light_add(type='AREA', location=(0,-1,3.2)); key=bpy.context.object; key.data.energy=650; key.data.shape='RECTANGLE'; key.data.size=4; key.data.size_y=2
    key.rotation_euler=(math.radians(20),0,0)
    bpy.ops.object.light_add(type='AREA', location=(0,4,2.9)); fill=bpy.context.object; fill.data.energy=350; fill.data.color=(0.55,0.72,1.0); fill.data.size=5
    # Map MediaPipe's 33 landmarks into a camera-facing character coordinate system.
    # Landmark indices: nose 0, shoulders 11/12, elbows 13/14, wrists 15/16,
    # hips 23/24, knees 25/26, ankles 27/28.
    pairs={'upper_arm_l':(11,13),'lower_arm_l':(13,15),'upper_arm_r':(12,14),'lower_arm_r':(14,16),
           'upper_leg_l':(23,25),'lower_leg_l':(25,27),'upper_leg_r':(24,26),'lower_leg_r':(26,28)}
    def point(lm):
        # Use image coordinates for stable screen-space retargeting; depth is deliberately subdued.
        return (-(lm['image_x']-0.5)*2.2, -0.05, (1.0-lm['image_y'])*2.6+0.35)
    frames=data['frames']; scene=bpy.context.scene; scene.frame_start=1; scene.frame_end=max(1,len(frames))
    for i, sample in enumerate(frames):
        lm=sample.get('landmarks')
        if not lm or len(lm)<29: continue
        f=i+1
        def mid(i1,i2): return (Vector(point(lm[i1]))+Vector(point(lm[i2])))*0.5
        shoulder=mid(11,12); hip=mid(23,24); nose=Vector(point(lm[0]))
        torso=parts['torso']; torso.location=(hip+shoulder)*0.5; torso.keyframe_insert('location',frame=f)
        torso.rotation_euler[1]=math.atan2((shoulder-hip).x,max((shoulder-hip).z,0.001)); torso.keyframe_insert('rotation_euler',frame=f)
        parts['chest'].location=torso.location; parts['chest'].rotation_euler=torso.rotation_euler; parts['chest'].keyframe_insert('location',frame=f); parts['chest'].keyframe_insert('rotation_euler',frame=f)
        parts['head'].location=nose+Vector((0,0,0.20)); parts['head'].keyframe_insert('location',frame=f)
        parts['face'].location=nose+Vector((0,-0.12,0.20)); parts['face'].keyframe_insert('location',frame=f)
        for name,(a,b) in pairs.items():
            set_segment(parts[name],point(lm[a]),point(lm[b]),0.09 if 'arm' in name else 0.11,f)
    # Smooth interpolation for a less mechanical preview.
    for obj in bpy.data.objects:
        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation='BEZIER'
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=args.blend)
    scene.render.filepath=args.video
    bpy.ops.render.render(animation=True)
    print('Saved blend:',args.blend)

if __name__=='__main__': main()
