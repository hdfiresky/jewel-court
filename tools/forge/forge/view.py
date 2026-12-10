"""Render and inspect evaluated scenes. Screen origin top left, angles in degrees."""
import bpy,math,json,tempfile
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from .tags import Registry

def font(n):
    try:return ImageFont.truetype('DejaVuSans.ttf',n)
    except OSError:return ImageFont.load_default(size=n)

def studio(scale=1,angle=0):
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.use_denoising=False;s.cycles.max_bounces=4
    s.cycles.transparent_max_bounces=8;s.render.film_transparent=True;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.world=s.world or bpy.data.worlds.new('Ambient');s.world.color=(.32,.34,.41)
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    if not s.camera:
        d=bpy.data.cameras.new('Inspection');s.camera=bpy.data.objects.new('Inspection',d);s.collection.objects.link(s.camera)
    for i,(pos,power,size,c) in enumerate([((-2,-3,4),245,3.5,(1,.88,.8)),((3,-2,2),135,3,(.74,.84,1)),((1,2.5,3),325,2.5,(1,.83,.87)),((-3,1,1.7),115,2,(.6,.77,1))]):
        name='Studio.%d'%i;o=bpy.data.objects.get(name)
        if not o:
            o=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));s.collection.objects.link(o)
        o.location=Matrix.Rotation(math.radians(angle),3,'Z')@Vector(pos)*scale
        o.rotation_euler=(Vector((0,0,.7*scale))-o.location).to_track_quat('-Z','Y').to_euler()
        o.data.energy=power*scale**2;o.data.shape='RECTANGLE';o.data.size=size*scale;o.data.size_y=size*scale*.48;o.data.color=c
    return s.camera

def camera(center,span,az=0,el=0,size=(480,640),persp=0):
    s=bpy.context.scene;c=s.camera or studio()
    s.render.resolution_x,s.render.resolution_y=size;c.data.sensor_fit='VERTICAL'
    a,b=map(math.radians,(az,el));v=Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
    c.data.type='PERSP' if persp else 'ORTHO';c.data.ortho_scale=span
    c.data.lens=persp or 50;c.data.sensor_height=24;c.data.clip_start=.001;c.data.clip_end=max(100,span*100)
    c.location=Vector(center)+v*(span*persp/24 if persp else max(3,span*3))
    c.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();return c

def project(p):
    s=bpy.context.scene;v=world_to_camera_view(s,s.camera,Vector(p))
    return (v.x*s.render.resolution_x,(1-v.y)*s.render.resolution_y,v.z)

def ray(x,y):
    s=bpy.context.scene;c=s.camera;f=c.data.view_frame(scene=s);u=x/s.render.resolution_x;v=y/s.render.resolution_y
    p=Vector((min(q.x for q in f)+u*(max(q.x for q in f)-min(q.x for q in f)),max(q.y for q in f)-v*(max(q.y for q in f)-min(q.y for q in f)),f[0].z))
    if c.data.type=='ORTHO':return c.matrix_world@Vector((p.x,p.y,0)),c.matrix_world.to_3x3()@Vector((0,0,-1))
    return c.location.copy(),(c.matrix_world.to_3x3()@p).normalized()

def triangulate(view1,p1,view2,p2):
    from mathutils.geometry import intersect_line_line
    camera(**view1);a,b=ray(*p1);camera(**view2);c,d=ray(*p2)
    hit=intersect_line_line(a,a+b,c,c+d)
    if not hit:raise ValueError('parallel cameras')
    return (hit[0]+hit[1])*.5,(hit[0]-hit[1]).length

def pick(x,y):
    from .paint import locate
    s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();ok,p,n,i,o,m=s.ray_cast(dg,*ray(x,y))
    if not ok:return None
    e=o.evaluated_get(dg);f=e.data.polygons[i]
    return dict(object=o.name,face=i,world=list(p),normal=list(n),vertices=list(f.vertices),uv=locate(e,p,i) if e.data.uv_layers else [])

def bounds(objects):
    pts=[o.matrix_world@Vector(p) for o in objects if o.type in {'MESH','CURVE','ARMATURE'} for p in o.bound_box]
    if not pts:raise ValueError('no geometry')
    lo,hi=[Vector(map(fn,zip(*pts))) for fn in (min,max)]
    return list((lo+hi)*.5),list(hi-lo)

def backdrop(im):
    w,h=im.size;g=Image.new('RGB',(1,h))
    for y in range(h):
        a=y/h;g.putpixel((0,y),(int(24+44*a),int(29+46*a),int(45+47*a)))
    bg=g.resize((w,h));bg.paste(im,(0,0),im.getchannel('A'));return bg

def render(path,samples=5):
    s=bpy.context.scene;s.cycles.samples=samples;s.render.filepath=str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)
    im=backdrop(Image.open(path).convert('RGBA'));im.save(path);return im

def overlay(im,mode,objects,limit=120):
    d=ImageDraw.Draw(im,'RGBA');records=[];s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        e=o.evaluated_get(dg);m=e.matrix_world
        if mode=='rig' and e.type=='ARMATURE':
            for b in e.pose.bones:
                a,c=[project(m@p)[:2] for p in (b.head,b.tail)]
                d.line([a,c],fill='#102036',width=6);d.line([a,c],fill='#6dffdb',width=3)
                d.ellipse((a[0]-3,a[1]-3,a[0]+3,a[1]+3),fill='#ffba55')
                records.append([o.name,b.name,a,c])
        if e.type!='MESH' or mode not in ('vertices','topology','normals'):continue
        pts=[project(m@v.co) for v in e.data.vertices]
        if mode=='topology':
            for edge in e.data.edges:
                a,b=[pts[i][:2] for i in edge.vertices];d.line([a,b],(91,237,255,95))
        for i,(x,y,z) in enumerate(pts):
            if not(0<=x<im.width and 0<=y<im.height and z>0):continue
            if mode=='normals':
                if i%max(1,len(pts)//500)==0:
                    v=e.data.vertices[i];end=project(m@(v.co+v.normal*s.camera.data.ortho_scale*.025));d.line([(x,y),end[:2]],'#80ffd8',2)
            if mode=='vertices':
                records.append(dict(object=o.name,index=i,pixel=[x,y],world=list(m@e.data.vertices[i].co),depth=z))
                if len(records)<=limit:
                    d.ellipse((x-2,y-2,x+2,y+2),fill='#ffcf60');d.text((x+3,y),str(i),font=font(11),fill='white',stroke_width=1,stroke_fill='black')
    return records

def debugmat(mode):
    from .paint import material
    mat=material('Inspection '+mode,'FF6938' if mode=='highlight' else '9AAAC0',rough=.65)
    t=mat.node_tree;p=t.nodes.get('Principled BSDF')
    if mode=='wire':
        w=t.nodes.new('ShaderNodeWireframe');w.use_pixel_size=True;w.inputs[0].default_value=1
        mix=t.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.6,.68,.72,1);mix.inputs[2].default_value=(.01,.02,.04,1)
        t.links.new(w.outputs[0],mix.inputs[0]);t.links.new(mix.outputs[0],p.inputs[0])
    if mode=='weight':
        a=t.nodes.new('ShaderNodeVertexColor');a.layer_name='ForgeWeights';t.links.new(a.outputs[0],p.inputs[0])
    return mat

def panel(path,center,span,az=0,el=0,size=(480,640),persp=0,mode='textured',tag=None,isolate=False,frame=None,samples=5,weight='',label=None):
    path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
    s=bpy.context.scene;old=s.frame_current;reg=Registry()
    if frame is not None:s.frame_set(frame)
    cam=dict(center=list(center),span=span,az=az,el=el,size=list(size),persp=persp);c=camera(**cam)
    objs=reg.objects(tag) if tag else set(s.objects)
    saved=[];hidden=[];temp=[];records=[]
    try:
        for o in list(s.objects):
            if o.type not in {'CURVE','MESH','SURFACE','FONT'}:continue
            if isolate and o not in objs:hidden.append((o,o.hide_render));o.hide_render=True;continue
            if o.type!='MESH':continue
            refs=[b for x,b in reg.refs(tag) if x==o and 'ids' in b] if tag and o in objs else []
            if mode in ('solid','wire','weight','highlight') or (refs and isolate):
                orig=o.data;o.data=orig.copy();saved.append((o,orig))
                m=o.data
                if mode=='weight':
                    g=o.vertex_groups.get(weight);a=m.color_attributes.new(name='ForgeWeights',type='FLOAT_COLOR',domain='POINT')
                    for v in m.vertices:
                        w=next((q.weight for q in v.groups if g and q.group==g.index),0)
                        a.data[v.index].color=(w*w,4*w*(1-w),(1-w)**2,1)
                if mode in ('solid','wire','weight','highlight'):
                    typ='solid' if mode=='highlight' and o not in objs else mode
                    mat=debugmat(typ);temp.append(mat)
                    if not (refs and mode=='highlight'):
                        m.materials.clear();m.materials.append(mat)
                    else:
                        m.materials.append(mat)
                if refs:
                    keep=set()
                    for b in refs:
                        ids=set(b['ids']);k=b['kind']
                        for p in m.polygons:
                            if (k=='faces' and p.index in ids) or (k=='vertices' and ids.intersection(p.vertices)) or (k=='uv' and ids.intersection(p.loop_indices)) or (k=='edges' and any(m.loops[i].edge_index in ids for i in p.loop_indices)):keep.add(p.index)
                    if mode=='highlight':
                        for i in keep:m.polygons[i].material_index=len(m.materials)-1
                    if isolate:
                        import bmesh
                        from .geom import edit
                        edit(o,lambda bm:bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in keep],context='FACES'))
        im=render(path,samples)
        if mode in ('rig','vertices','normals','topology'):
            records=overlay(im,mode,sorted(objs,key=lambda o:o.name));im.save(path)
        meta=dict(actions={a.name:a.animation_data.action.name for a in s.objects if a.animation_data and a.animation_data.action},camera=cam,matrix_world=[list(r) for r in c.matrix_world],frame=s.frame_current,mode=mode,tag=tag,isolate=isolate,weight=weight,label=label or path.stem,records=records)
        path.with_suffix('.json').write_text(json.dumps(meta));return im
    finally:
        for o,m in saved:tmp=o.data;o.data=m;bpy.data.meshes.remove(tmp)
        for m in temp:bpy.data.materials.remove(m)
        for o,h in hidden:o.hide_render=h
        s.frame_set(old)

def detail(source,dst,factor=2,rect=None,**changes):
    """Rerender from saved panel. Optional x,y,w,h crop via camera shift-free retarget on the focal plane."""
    data=json.loads(Path(source).with_suffix('.json').read_text());cam=data['camera'];w,h=cam['size']
    if rect:
        x,y,rw,rh=rect;M=Matrix(data['matrix_world']).to_3x3()
        cam['center']=list(Vector(cam['center'])+M@Vector((x+rw/2-w/2,h/2-y-rh/2,0))*(cam['span']/h))
        cam['span']*=rh/h
        if cam['persp']:cam['persp']*=h/rh
        w,h=rw,rh
    cam['size']=(int(w*factor),int(h*factor))
    old=[]
    try:
        for name,clip in data.get('actions',{}).items():
            obj=bpy.data.objects[name];ad=obj.animation_data_create();old.append((ad,ad.action));ad.action=bpy.data.actions[clip]
        return panel(dst,**(cam|{k:data[k] for k in ['mode','tag','isolate','weight','frame']}|changes))
    finally:
        for ad,a in old:ad.action=a
        bpy.context.view_layer.update()

def sheet(path,items,cols=3,cell=None):
    """items = [(panel reference, image path or PIL image), ...]."""
    imgs=[(n,Image.open(p).convert('RGB') if isinstance(p,(str,Path)) else p) for n,p in items]
    w,h=cell or (max(i.width for _,i in imgs),max(i.height for _,i in imgs))
    gap=6;bar=32;out=Image.new('RGB',((w+gap)*cols+gap,(h+bar+gap)*math.ceil(len(items)/cols)+gap),'#0e1421');d=ImageDraw.Draw(out)
    for i,(n,im) in enumerate(imgs):
        x=gap+i%cols*(w+gap);y=gap+i//cols*(h+bar+gap);im=im.copy();im.thumbnail((w,h))
        out.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2));d.text((x+8,y+h+6),n,font=font(max(11,min(16,int(w/max(len(n),1)*1.6)))),fill='#b6e7ee')
    out.save(path);return out

def sequence(folder,name,frames,cols=4,**kw):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);items=[];s=bpy.context.scene;fps=s.render.fps/s.render.fps_base
    frames=list(frames)
    for f in frames:
        ref=f'{name}_{f:03}';im=panel(folder/(ref+'.png'),frame=f,**kw)
        items.append((f'{ref}   {(f-s.frame_start)/fps:.2f}s',im))
    sheet(folder/(name+'.png'),items,cols)
    times=[max(20,round(1000*(b-a)/fps)) for a,b in zip(frames,frames[1:])] or [100]
    imgs=[i for _,i in items];imgs[0].save(folder/(name+'.gif'),save_all=True,append_images=imgs[1:],duration=times+[times[-1]],loop=0,disposal=2)
