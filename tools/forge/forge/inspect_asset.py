"""Blender entry point. Run in a disposable background session."""
import argparse,sys,json
from pathlib import Path
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    __package__=Path(__file__).parent.name
import bpy
from . import geom,io3d,view,paint
from .tags import Registry

def main(argv):
    p=argparse.ArgumentParser()
    p.add_argument('asset');p.add_argument('output',type=Path)
    p.add_argument('--ref',type=Path);p.add_argument('--rect',nargs=4,type=int)
    p.add_argument('--scale',type=float,default=2);p.add_argument('--pick',nargs=2,type=float)
    p.add_argument('--tag');p.add_argument('--isolate',action='store_true')
    p.add_argument('--mode',choices='textured highlight solid wire normals topology rig vertices weight'.split())
    p.add_argument('--weight');p.add_argument('--action');p.add_argument('--frame',type=int);p.add_argument('--frames',nargs=3,type=int,metavar=('START','STOP','STEP'))
    p.add_argument('--view',nargs=5,type=float,metavar=('X','Y','Z','SPAN','AZ'))
    p.add_argument('--elevation',type=float,default=0);p.add_argument('--size',nargs=2,type=int,default=[600,600])
    p.add_argument('--search');p.add_argument('--uv',action='store_true')
    a=p.parse_args(argv);geom.clear();io3d.load(a.asset);s=bpy.context.scene;r=Registry()
    a.output.parent.mkdir(exist_ok=True,parents=True)
    if a.search is not None:
        a.output.write_text(json.dumps(dict(tags=r.search(a.search),groups=r.groups,errors=r.validate()),indent=2));return
    if a.uv:
        a.output.mkdir(exist_ok=True,parents=True);paint.region(r,a.tag,a.output);return
    if a.action:
        rigs=[o for o in s.objects if o.type=='ARMATURE']
        if len(rigs)!=1:raise ValueError('use Python for multiple rigs')
        rigs[0].animation_data_create().action=bpy.data.actions[a.action]
    if not s.camera:view.studio()
    if a.ref:
        data=json.loads(a.ref.with_suffix('.json').read_text());cfg=data['camera']
        if not a.action:
            for obj,clip in data.get('actions',{}).items():bpy.data.objects[obj].animation_data_create().action=bpy.data.actions[clip]
        if a.frame is None:a.frame=data['frame']
    elif a.view:cfg=dict(center=a.view[:3],span=a.view[3],az=a.view[4],el=a.elevation,size=a.size)
    else:
        bpy.context.view_layer.update();center,dims=view.bounds(r.objects(a.tag) if a.tag else s.objects)
        cfg=dict(center=center,span=max(.001,sum(x*x for x in dims)**.5*1.1),az=30,el=12,size=a.size)
    if a.frame is not None:s.frame_set(a.frame)
    if a.pick:
        view.camera(**cfg);a.output.write_text(json.dumps(view.pick(*a.pick),indent=2));return
    kw={k:v for k,v in dict(mode=a.mode,tag=a.tag,weight=a.weight).items() if v is not None}
    if a.isolate:kw['isolate']=True
    if a.frames:
        view.sequence(a.output,a.action or 'motion',range(*a.frames),**cfg,**kw)
    elif a.ref and not a.action:view.detail(a.ref,a.output,a.scale,a.rect,frame=a.frame,**kw)
    else:view.panel(a.output,**cfg,frame=a.frame,**kw)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
