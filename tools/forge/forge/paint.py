from pathlib import Path
import math,bpy,subprocess
from mathutils import Vector,geometry
from .geom import active

def color(h):
    if not isinstance(h,str):return tuple(h)
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)

def material(name,base='FFFFFF',metal=0.,rough=.45,maps=None,coat=0.,emission=0.,alpha=1.):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;p=t.nodes.get('Principled BSDF')
    c=color(base);m.diffuse_color=c
    for k,v in [('Base Color',c),('Roughness',rough),('Metallic',metal),('Coat Weight',coat),('Alpha',alpha),('Emission Strength',emission),('Emission Color',c)]:p.inputs[k].default_value=v
    for i,(slot,path) in enumerate((maps or {}).items()):
        img=bpy.data.images.load(str(Path(path).resolve()),check_existing=True)
        node=t.nodes.new('ShaderNodeTexImage');node.image=img;node.location=(-850,-300*i)
        if slot not in ('Base Color','Emission Color'):img.colorspace_settings.name='Non-Color'
        out=node.outputs[0]
        if slot=='Normal':
            nm=t.nodes.new('ShaderNodeNormalMap');nm.location=(-450,-300*i);t.links.new(out,nm.inputs['Color']);out=nm.outputs[0]
        t.links.new(out,p.inputs[slot])
    return m

def generate(path,size,fn):
    """fn(u,v) receives numpy arrays with origin at lower left. Return RGB[A] in 0..255."""
    import numpy as np
    from PIL import Image
    w,h=size;v,u=np.mgrid[0:h,0:w];a=fn((u+.5)/w,1-(v+.5)/h)
    Image.fromarray(np.clip(a,0,255).astype('uint8')).save(path);return path

def aseprite(src,dst,exe='aseprite'):
    return subprocess.run([exe,'-b',str(src),'--save-as',str(dst)],check=True)

def unwrap(o,seams=(),smart=False,margin=.012):
    active(o)
    for i in seams:o.data.edges[i].use_seam=True
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bpy.ops.mesh.select_all(action='SELECT')
        if smart:bpy.ops.uv.smart_project(island_margin=margin)
        else:bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=margin)
        bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(margin=margin,shape_method='AABB')
    finally:bpy.ops.object.mode_set(mode='OBJECT')
    return o

def islands(o):
    from bpy_extras.mesh_utils import mesh_linked_uv_islands
    return mesh_linked_uv_islands(o.data)

def transform(o,faces,offset=(0,0),scale=1,angle=0,pivot=(.5,.5)):
    from mathutils import Matrix
    uv=o.data.uv_layers.active.data;R=Matrix.Rotation(angle,2);c=Vector(pivot)
    for f in faces:
        for i in o.data.polygons[f].loop_indices:uv[i].uv=c+Vector(offset)+scale*(R@(uv[i].uv-c))

def layout(o,path,faces=None,size=1024,mask=False):
    from PIL import Image,ImageDraw
    im=Image.new('L' if mask else 'RGB',(size,size),0 if mask else '#141c2e');d=ImageDraw.Draw(im)
    uv=o.data.uv_layers.active.data
    for p in o.data.polygons:
        if faces is not None and p.index not in faces:continue
        xy=[(uv[i].uv.x*(size-1),(1-uv[i].uv.y)*(size-1)) for i in p.loop_indices]
        if mask:d.polygon(xy,fill=255)
        else:d.line(xy+xy[:1],fill='#78dbd4')
    im.save(path);return im

def region(reg,name,directory,size=1024):
    out=[]
    for o,b in reg.refs(name):
        if o.type!='MESH':continue
        ids=set(b.get('ids',[]));k=b['kind']
        faces={p.index for p in o.data.polygons if k=='object' or (k=='faces' and p.index in ids) or (k=='vertices' and ids.intersection(p.vertices)) or (k=='uv' and ids.intersection(p.loop_indices)) or (k=='edges' and any(o.data.loops[i].edge_index in ids for i in p.loop_indices))}
        for mask in [False,True]:
            path=Path(directory)/(o.name+('_mask' if mask else '_uv')+'.png');layout(o,path,faces,size,mask);out.append(str(path))
    return out

def patch(src,mask,dst,fill):
    from PIL import Image
    a=Image.open(src).convert('RGB');m=Image.open(mask).convert('L').resize(a.size)
    b=Image.new('RGB',a.size,fill) if isinstance(fill,tuple) else Image.open(fill).convert('RGB').resize(a.size)
    Image.composite(b,a,m).save(dst)

def inspect(o,res=1024):
    """UV triangle area, stretch and pixel-centre overlap estimate (single tile)."""
    import numpy as np
    m=o.data;uv=m.uv_layers.active.data;count=np.zeros((res,res),np.uint16);dens=[];ratios=[];deg=0;outside=0
    for t in m.loop_triangles:
        a,b,c=[uv[i].uv.copy()*res for i in t.loops];e=b-a;f=c-a;det=e.cross(f)
        if abs(det)<1e-8 or t.area<1e-14:deg+=1;continue
        dens.append(math.sqrt(abs(det)*.5/t.area))
        w=[o.matrix_world@m.vertices[i].co for i in t.vertices]
        lengths=[(q-p).length/max(1e-10,(w[(i+1)%3]-w[i]).length) for i,(p,q) in enumerate([(a,b),(b,c),(c,a)])]
        ratios.append(max(lengths)/max(1e-8,min(lengths)))
        x,y=zip(a,b,c);outside+=int(min(x+y)<-.001 or max(x+y)>res+.001)
        x0,x1=max(0,int(min(x))),min(res,int(max(x))+1);y0,y1=max(0,int(min(y))),min(res,int(max(y))+1)
        if x1<=x0 or y1<=y0:continue
        Y,X=np.ogrid[y0:y1,x0:x1];X=X+.50013-a.x;Y=Y+.50023-a.y
        u=(X*f.y-Y*f.x)/det;v=(Y*e.x-X*e.y)/det
        count[y0:y1,x0:x1]+=(u>=0)&(v>=0)&(u+v<1)
    return dict(resolution=res,covered_pixels=int((count>0).sum()),overlap_pixels=int((count>1).sum()),degenerate=deg,outside=outside,median_px_per_local_unit=float(np.median(dens)) if dens else None,p95_edge_ratio=float(np.percentile(ratios,95)) if ratios else None)

def locate(o,point,face=None,inverse=False):
    """World point -> UV or UV -> all world hits. Use evaluated object for poses."""
    m=o.data;uv=m.uv_layers.active.data;hits=[]
    for t in m.loop_triangles:
        if face is not None and t.polygon_index!=face:continue
        a=[o.matrix_world@m.vertices[i].co for i in t.vertices];b=[uv[i].uv.to_3d() for i in t.loops]
        if inverse:a,b=b,a
        p=Vector(point).to_3d();e=a[1]-a[0];f=a[2]-a[0];n=e.cross(f)
        if n.length<1e-12 or abs(n.normalized().dot(p-a[0]))>1e-5:continue
        u=(p-a[0]).cross(f).dot(n)/n.length_squared;v=e.cross(p-a[0]).dot(n)/n.length_squared
        if min(u,v,1-u-v)>=-1e-5:hits.append((t.polygon_index,list(b[0]+u*(b[1]-b[0])+v*(b[2]-b[0]))[:3 if inverse else 2]))
    return hits

def bake(dst,path,src=(),kind='DIFFUSE',size=1024,distance=.05):
    """Bake into a fresh image on all target slots. Supply sources for projected transfer."""
    active(dst);s=bpy.context.scene;s.render.engine='CYCLES';im=bpy.data.images.new(Path(path).stem,size,size)
    nodes=[]
    try:
        for m in set(dst.data.materials):
            m.use_nodes=True;t=m.node_tree;n=t.nodes.new('ShaderNodeTexImage');n.image=im;t.nodes.active=n;nodes.append((t,n))
        for o in src:o.select_set(True)
        opts={'pass_filter':{'COLOR'}} if kind=='DIFFUSE' else {}
        bpy.ops.object.bake(type=kind,use_selected_to_active=bool(src),cage_extrusion=distance,margin=4,**opts)
        im.filepath_raw=str(Path(path).resolve());im.file_format='PNG';im.save();return im
    finally:
        for t,n in nodes:t.nodes.remove(n)

def project_image(o,source,base,dst,faces=None,visible=True):
    """Project the active camera's RGBA plate onto UV0 of a mesh with an active UV.
    Input plate covers the complete camera gate. Visibility checked per triangle centre.
    Use an evaluated object if there are modifiers. Returns triangles painted.
    """
    from PIL import Image,ImageDraw
    from .view import project,ray
    import numpy as np
    sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    plate=Image.open(source).convert('RGBA');im=Image.open(base).convert('RGBA')
    w,h=im.size;sw,sh=plate.size;m=o.data;uv=m.uv_layers.active.data;count=0
    for tri in m.loop_triangles:
        if faces is not None and tri.polygon_index not in faces:continue
        local=[m.vertices[i].co for i in tri.vertices];world=[o.matrix_world@p for p in local]
        camera=[project(p) for p in world]
        if min(p[2] for p in camera)<=0:continue
        if visible:
            center=sum(world,Vector())/3;x,y,_=project(center)
            hit,p,_,_,obj,_=sc.ray_cast(dg,*ray(x,y))
            if not hit or obj.name!=o.name or (p-center).length>1e-4:continue
        src=np.array([(x*sw/sc.render.resolution_x,y*sh/sc.render.resolution_y) for x,y,z in camera])
        dstuv=np.array([(uv[i].uv.x*w,(1-uv[i].uv.y)*h) for i in tri.loops])
        x0,y0=np.maximum(np.floor(dstuv.min(axis=0)).astype(int),0);x1,y1=np.minimum(np.ceil(dstuv.max(axis=0)).astype(int),[w,h])
        if x1<=x0 or y1<=y0:continue
        xy=dstuv-[x0,y0]
        try:coeff=np.linalg.solve(np.column_stack([xy,np.ones(3)]),src).T.flatten()
        except np.linalg.LinAlgError:continue
        patch=plate.transform((int(x1-x0),int(y1-y0)),Image.Transform.AFFINE,coeff,Image.Resampling.BILINEAR)
        mask=Image.new('L',patch.size);ImageDraw.Draw(mask).polygon(list(map(tuple,xy)),fill=255)
        from PIL import ImageChops
        patch.putalpha(ImageChops.multiply(mask,patch.getchannel('A')))
        im.alpha_composite(patch,(int(x0),int(y0)));count+=1
    im.save(dst);return count
