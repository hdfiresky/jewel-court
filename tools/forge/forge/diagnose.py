"""Shared diagnostic layers on evaluated geometry. Pixel origin at upper left."""
import json,bpy,math
from pathlib import Path
from mathutils import Vector
from PIL import Image,ImageDraw,ImageOps
from . import view,studio,contact

def focus(report,size=(640,640),margin=1.7,minimum=.01,**kw):
    if not report['extent']:raise ValueError('no findings, reuse the pre-edit camera')
    from itertools import product
    cam=studio.frame(xyz=product(*zip(*report['extent'])),size=size,pad=margin,**kw)
    cam['span']=max(cam['span'],minimum)
    return cam

def ramp(t):
    t=max(0,min(t,1))
    return (int(36+219*min(1,2*t)),int(225-175*max(0,2*t-1)),int(250-215*min(1,2*t)))

def _clip(poly,axis,at,sign):
    pts=[]
    for j,p in enumerate(poly):
        q=poly[j-1]
        a,b=sign*(p[axis]-at),sign*(q[axis]-at)
        if (a>=0)!=(b>=0):pts.append(p.lerp(q,a/(a-b)))
        if a>=0:pts.append(p)
    return pts

def panel(path,cam,cfg,*,objects=None,report=None,heat=None,landmarks=None,vertices=None,
          wire=False,normals=False,xray=False,section=None,regions=None,mirror=False,
          material=True,only_hits=False,alpha=95,lines=True):
    """heat/vertices/regions keyed by object name, values are vertex->0..1, vertex IDs, face IDs.
    section=(world axis index,position,sign kept). X-ray layers are projected, intentionally unoccluded."""
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    s=bpy.context.scene
    names=set(report['objects']) if report else None
    objs=list(objects) if objects is not None else [o for o in s.objects if o.type=='MESH' and not o.hide_render and (not names or o.name in names)]
    if report and abs(report['frame']-s.frame_current-s.frame_subframe)>1e-5:raise ValueError('set scene to report frame')
    if material and not section and not only_hits and not regions:
        im=studio.still(path,cam,cfg,only=objs,meta=False)
        if xray:im=Image.blend(im,Image.new('RGB',im.size,'#121d31'),.63)
    else:
        view.camera(**cam)
        im=Image.new('RGB',cam['size'],'#101b2c')
    dg=bpy.context.evaluated_depsgraph_get()
    d=ImageDraw.Draw(im,'RGBA')
    W,H=im.size
    M=s.camera.calc_matrix_camera(dg,x=W,y=H)@s.camera.matrix_world.inverted()
    def project(p):
        v=M@Vector((*p,1.))
        k=1/(v.w if abs(v.w)>1e-8 else 1e-8)
        return ((1+v.x*k)*W/2,(1-v.y*k)*H/2)
    hits={}
    marks={o.name:set((vertices or {}).get(o.name,())) for o in objs}
    heat={k:dict(v) for k,v in (heat or {}).items()}
    if report:
        for h in report['contacts']:
            for key in ('a','b'):
                r=h[key]
                hits.setdefault(r['object'],set()).add(r['face'])
                marks.setdefault(r['object'],set()).update(r['vertices'])
        for group in report['samples']:
            worst=max([1e-9]+[q['shortfall'] for q in group['issues']])
            for q in group['issues']:
                heat.setdefault(group['source'],{})[q['vertex']]=q['shortfall']/worst
    meta=dict(image=path.name,camera=cam,frame=s.frame_current+s.frame_subframe,section=section,objects={},mirror=mirror,
              measurements=contact.summary(report) if report else None,landmarks={},xray=xray,wire=wire)
    draws=[]
    dots=[]
    for index,o in enumerate(objs):
        e=o.evaluated_get(dg)
        color=[(86,187,234),(248,175,89),(156,126,231),(80,212,160)][index%4]
        pts=[e.matrix_world@v.co for v in e.data.vertices]
        pixels=list(map(project,pts))
        values=heat.get(o.name,{})
        marked=marks.get(o.name,set())
        pick=hits.get(o.name,set())
        selected=set((regions or {}).get(o.name,()))
        info=meta['objects'][o.name]=dict(faces=sorted(pick),vertices={},values=values,region=sorted(selected),color=color)
        if wire or xray or section or regions or only_hits or not material or pick or values:
            for p in e.data.polygons:
                ix=p.index
                if only_hits and ix not in pick or regions and ix not in selected:continue
                ids=list(p.vertices)
                poly=[pixels[i] for i in ids]
                if max(x for x,y in poly)<0 or min(x for x,y in poly)>W or max(y for x,y in poly)<0 or min(y for x,y in poly)>H:continue
                if section:
                    poly=list(map(project,_clip([pts[i] for i in ids],*section)))
                    if len(poly)<3:continue
                strength=max((values.get(i,0) for i in ids),default=0)
                fill=(*color,alpha if xray else 180) if (section or not material or regions or only_hits) else None
                if strength:fill=(*ramp(strength),170)
                if ix in pick:fill=(255,58,78,150)
                stroke=(*color,alpha) if wire or xray or section else None
                if fill or stroke:draws.append((ix in pick,strength,poly,fill,stroke))
        N=e.matrix_world.to_3x3().inverted_safe().transposed()
        for i in sorted(marked):
            x,y=pixels[i]
            info['vertices'][i]=dict(world=list(pts[i]),pixel=[x,y])
            if 0<=x<W and 0<=y<H:
                end=project(pts[i]+(N@e.data.vertices[i].normal).normalized()*.05*cam['span']) if normals else None
                dots.append((x,y,end,i))
    for _,_,poly,fill,stroke in sorted(draws,key=lambda r:r[:2]):d.polygon(poly,fill=fill,outline=stroke)
    for x,y,end,i in dots:
        if end:d.line([(x,y),end],fill='#83ffee',width=2)
        d.ellipse((x-2,y-2,x+2,y+2),'#ffdd7a')
        if len(dots)<=20:d.text((x+3,y),str(i),'#ffffff',font=view.font(12),stroke_width=1,stroke_fill='black')
    if report and lines:
        for h in report['contacts']:
            pp=list(map(project,h['points']))
            d.line(pp,'#ffe358',3)
    for j,(name,p) in enumerate((landmarks or {}).items()):
        x,y=project(p)
        meta['landmarks'][name]=dict(pixel=[x,y],world=list(p))
        d.ellipse((x-4,y-4,x+4,y+4),'#42ffeb','#111926')
        d.text((x+6,y-15),name,font=view.font(13),fill='white',stroke_width=2,stroke_fill='#0d1928')
    if mirror:
        im.paste(ImageOps.mirror(im).crop((W//2,0,W,H)),(W//2,0))
        ImageDraw.Draw(im).line([(W//2,0),(W//2,H)],'#6ce5dd')
    im.save(path)
    if report:
        meta['contact_file']=path.stem+'.contact.json'
        (path.parent/meta['contact_file']).write_text(json.dumps(report))
    path.with_suffix('.json').write_text(json.dumps(meta))
    return im

def pick(path,x,y):
    """Use with the same loaded geometry and actions. Resolve nearest visible evaluated triangle."""
    info=json.loads(Path(path).with_suffix('.json').read_text())
    studio.at(info['frame'])
    c=view.camera(**info['camera'])
    if info.get('position') is not None:
        from mathutils import Matrix
        c.matrix_world=Matrix(info['matrix_world'])
        bpy.context.view_layer.update()
    if info.get('mirror') and x>=info['camera']['size'][0]/2:x=info['camera']['size'][0]-1-x
    p,d=view.ray(x,y)
    best=None
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.name in info.get('hidden',[]) or 'objects' in info and o.name not in info['objects']:continue
        ids=info.get('objects',{}).get(o.name,{}).get('region')
        a=contact.Surface(o,faces=ids or None)
        h,n,j,dist=a.bvh.ray_cast(p,d)
        if j is not None and (not best or dist<best['distance']):
            best=a.record(j)|dict(world=list(h),normal=list(n),distance=dist)
    return best
