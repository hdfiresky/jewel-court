"""Read-only scene diagnostics. blender -b -P forge/check_contact.py -- file out A [B] --frames 1 9"""
import argparse,json,sys
from pathlib import Path
import bpy
if not __package__:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    __package__=Path(__file__).parent.name
from . import contact as C,studio as S,diagnose as X,view

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('asset')
    p.add_argument('out',type=Path)
    p.add_argument('objects',nargs='+')
    p.add_argument('--action')
    p.add_argument('--frames',type=int,nargs='+',default=[1])
    p.add_argument('--gap',type=float,default=0)
    p.add_argument('--side',choices=['auto','normal','unsigned'],default='auto')
    p.add_argument('--reverse',action='store_true')
    p.add_argument('--crossings-only',action='store_true')
    p.add_argument('--config',type=Path,help='JSON with regions and/or exclude')
    p.add_argument('--az',type=float,default=30)
    p.add_argument('--el',type=float,default=15)
    p.add_argument('--size',type=int,default=600)
    p.add_argument('--section',type=float,nargs=3)
    p.add_argument('--only-hits',action='store_true')
    args=p.parse_args(argv)
    S.load(args.asset)
    if args.action:S.play(args.action)
    if len(args.objects)>2:p.error('give one mesh for self-check or two for pair')
    pair=tuple(bpy.context.scene.objects[n] for n in args.objects)
    options=json.loads(args.config.read_text()) if args.config else {}
    args.out.mkdir(exist_ok=True,parents=True)
    cfg=S.setup('diagnostic',denoise='guided')
    rows=[]
    images=[]
    viewbox=None
    section=(int(args.section[0]),*args.section[1:]) if args.section else None
    for frame in args.frames:
        S.at(frame)
        r=C.inspect(*pair,side=args.side,gap=args.gap,reverse=args.reverse,proximity=not args.crossings_only,
                    coplanar=not args.crossings_only,**options)
        if r.get('extent') and not viewbox:
            viewbox=X.focus(r,size=(args.size,args.size),az=args.az,el=args.el,minimum=.0001)
        rows.append(r)
    cam=viewbox or S.frame(pair,frames=args.frames,az=args.az,el=args.el,size=(args.size,args.size))
    results=[]
    for r in rows:
        f=int(r['frame'])
        S.at(f)
        path=args.out/f'contact_{f}.png'
        X.panel(path,cam,cfg,report=r,objects=pair,xray=True,wire=True,section=section,only_hits=args.only_hits,alpha=55)
        results.append(dict(frame=f,image=path.name,excluded=r['excluded'],**C.summary(r)))
        images.append((f'Frame {f}   /   {len(r["contacts"])} pairs',path))
    view.sheet(args.out/'sheet.png',images,min(3,len(rows)))
    (args.out/'results.json').write_text(json.dumps(results,indent=2))

if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
