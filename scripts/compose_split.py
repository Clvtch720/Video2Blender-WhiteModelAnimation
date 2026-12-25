import argparse, subprocess, shutil
from pathlib import Path

def main():
    p=argparse.ArgumentParser(); p.add_argument('--left',required=True); p.add_argument('--right',required=True); p.add_argument('--output',required=True); a=p.parse_args()
    ff=shutil.which('ffmpeg')
    if not ff: raise SystemExit('FFmpeg not found on PATH.')
    # Letterbox each source into a 960x540 panel and place panels side-by-side.
    vf='[0:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:black,setsar=1[L];[1:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:black,setsar=1[R];[L][R]hstack=inputs=2[v]'
    cmd=[ff,'-y','-i',a.left,'-i',a.right,'-filter_complex',vf,'-map','[v]','-map','0:a?','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-shortest','-movflags','+faststart',a.output]
    subprocess.run(cmd,check=True)
    print('Wrote',a.output)
if __name__=='__main__': main()
