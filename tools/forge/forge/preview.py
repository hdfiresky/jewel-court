"""Run with blender -b --python-exit-code 1 -P forge/preview.py -- asset output [options]."""
import argparse,json,sys,bpy
from pathlib import Path
if not __package__:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    __package__=Path(__file__).parent.name
from . import studio as S

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('asset')
    p.add_argument('out',type=Path)
    p.add_argument('--list',action='store_true')
    p.add_argument('--preset',choices=list(S.PRESETS),default='diagnostic')
    p.add_argument('--size',type=int,nargs=2)
    p.add_argument('--samples',type=int)
    p.add_argument('--aa',type=int)
    p.add_argument('--denoise',choices=['none','median','guided','cycles'])
    p.add_argument('--power',type=float,default=1)
    p.add_argument('--exposure',type=float,default=0)
    p.add_argument('--background',default='gradient')
    p.add_argument('--action')
    p.add_argument('--owner')
    p.add_argument('--key-owner')
    p.add_argument('--range',nargs=2,type=float,metavar=('START','END_EXCLUSIVE'))
    p.add_argument('--angles',nargs='+',type=float,default=[0])
    p.add_argument('--elevation',type=float,default=4)
    p.add_argument('--lens',type=float,default=0)
    p.add_argument('--objects',nargs='+')
    p.add_argument('--frame',type=float,default=1)
    p.add_argument('--turn',type=int,help='orbit frame count')
    p.add_argument('--fps',type=float,default=30)
    p.add_argument('--seconds',type=float)
    p.add_argument('--formats',nargs='+',choices=['mp4','gif','png'],default=['mp4'])
    p.add_argument('--resume')
    p.add_argument('--crf',type=int,default=17)
    p.add_argument('--gif-side',type=int,default=1080)
    p.add_argument('--gif-fps',type=int,default=24)
    a=p.parse_args(argv)
    a.out.mkdir(exist_ok=True,parents=True)
    info=S.load(a.asset)
    (a.out/'inventory.json').write_text(json.dumps(info,indent=2))
    if a.list:
        print(json.dumps(info,indent=2))
        return
    s=bpy.context.scene
    source=a.range
    if a.action:
        owner=bpy.data.shape_keys[a.key_owner] if a.key_owner else s.objects[a.owner] if a.owner else None
        bounds=S.play(a.action,owner)
        source=source or bounds
    S.at(a.frame)
    if a.objects:
        for o in s.objects:
            if o.type in {'MESH','CURVE','FONT','SURFACE'} and o.name not in a.objects:o.hide_render=True
    cfg=S.setup(a.preset,**{k:getattr(a,k) for k in ('power','exposure','aa','samples','denoise','size') if getattr(a,k)!=None})
    frames=S.timing(*source,a.fps,a.seconds) if source else [a.frame]*(a.turn or 1)
    cam=S.frame(size=cfg['size'],az=a.angles[0],el=a.elevation,persp=a.lens,
                frames=sorted(set(frames)),orbit=bool(a.turn) or len(a.angles)>1)
    bg=None if a.background=='transparent' else a.background
    if source or a.turn:
        S.sequence(a.out,frames,cam,cfg,a.fps,360 if a.turn else 0,formats=[f for f in a.formats if f!='png'],
                   resume=a.resume,background=bg,crf=a.crf,gif_side=a.gif_side,gif_fps=a.gif_fps)
    else:S.views(a.out,cam,cfg,a.angles,background=bg)

if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
