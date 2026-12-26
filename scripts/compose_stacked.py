"""Stack source footage above the Blender render using FFmpeg."""
import argparse, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--source',required=True)
p.add_argument('--render',required=True)
p.add_argument('--output',required=True)
p.add_argument('--ffmpeg',default='ffmpeg')
a=p.parse_args()
# Match the examples: live action on top, 3D reconstruction on bottom.
filter_complex='[0:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2,setsar=1[top];[1:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2,setsar=1[bottom];[top][bottom]vstack=inputs=2[outv]'
cmd=[a.ffmpeg,'-y','-i',a.source,'-i',a.render,'-filter_complex',filter_complex,'-map','[outv]','-map','0:a?','-c:v','libx264','-crf','18','-preset','medium','-c:a','aac','-shortest',a.output]
subprocess.run(cmd,check=True)
print('Wrote',a.output)
