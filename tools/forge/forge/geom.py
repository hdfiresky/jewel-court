"""Coordinates in object space unless stated. Return native Blender data."""
import bpy,bmesh,math
from mathutils import Vector
from math import sin,cos,tau

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def active(o):
    if bpy.context.object and bpy.context.object.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active=o
    return o

def mesh(name,verts,faces,mat=None,uv=None,smooth=True):
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    if mat:m.materials.append(mat)
    if smooth:m.polygons.foreach_set('use_smooth',[True]*len(faces))
    if uv is not None:
        layer=m.uv_layers.new()
        for p,row in zip(m.polygons,uv,strict=True):
            for i,a in zip(p.loop_indices,row,strict=True):layer.data[i].uv=a
    return o

def grid(name,rows,mat=None,wrap=False,cap=False,flip=False):
    """Rows bottom to top, each running counterclockwise as seen from above."""
    n=len(rows[0]); h=len(rows); w=n if wrap else n-1
    assert all(len(r)==n for r in rows)
    faces=[];uv=[]
    for j in range(h-1):
        for i in range(w):
            a=j*n+i;b=j*n+(i+1)%n
            faces.append([a,b,b+n,a+n])
            uv.append([(x/w,y/(h-1)) for x,y in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]])
    if cap:
        for j in [0,h-1]:
            ids=list(range(n)) if j else list(reversed(range(n)))
            faces.append([j*n+i for i in ids]);uv.append([(.5+.48*cos(tau*i/n),.5+.48*sin(tau*i/n)) for i in ids])
    if flip:faces=[row[::-1] for row in faces];uv=[row[::-1] for row in uv]
    return mesh(name,[p for r in rows for p in r],faces,mat,uv)

def rings(name,profiles,mat,n=48,warp=None,cap=True):
    rows=[]
    for j,(z,x,y,a,b) in enumerate(profiles):
        row=[]
        for i in range(n):
            t=tau*(i/n-.5);p=(x+a*sin(t),y-b*cos(t),z)
            row.append(warp(p,t,j) if warp else p)
        rows.append(row)
    return grid(name,rows,mat,True,cap)

def surface(name,fn,nu,nv,mat=None,wrap=False,flip=False):
    return grid(name,[[fn(i/nu,j/nv) for i in range(nu+1-int(wrap))] for j in range(nv+1)],mat,wrap,flip=flip)

def oval(name,loc,size,mat,n=32,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=n,ring_count=max(8,n//2),location=loc)
    o=bpy.context.object;o.name=name;o.scale=size;o.rotation_euler=rot
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    if mat:o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    return o

def mod(o,kind,apply=False,**props):
    m=o.modifiers.new(kind.title(),kind)
    for k,v in props.items():setattr(m,k,v)
    if apply:
        active(o);bpy.ops.object.modifier_apply(modifier=m.name)
    return o

def box(name,loc,dims,mat,bevel=0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object
    o.name=name;o.scale=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler=rot
    if mat:o.data.materials.append(mat)
    if bevel:mod(o,'BEVEL',True,width=bevel,segments=3,harden_normals=True)
    return o

def path(name,points,r,mat=None,radii=None,res=3,cyclic=False,convert=True,bezier=True):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=res
    c.bevel_depth=r;c.bevel_resolution=2;c.use_fill_caps=not cyclic
    s=c.splines.new('BEZIER' if bezier else 'POLY');s.use_cyclic_u=cyclic
    ps=s.bezier_points if bezier else s.points;ps.add(len(points)-1)
    for i,p in enumerate(ps):
        if bezier:
            p.co=points[i];p.handle_left_type=p.handle_right_type='AUTO'
        else:p.co=(*points[i],1)
        if radii is not None:p.radius=radii[i]
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o)
    if mat:c.materials.append(mat)
    if convert:
        active(o);bpy.ops.object.convert(target='MESH')
    return o

def sample(points,steps=5):
    p=[Vector(v) for v in points];out=[]
    for i in range(len(p)-1):
        a,b,c,d=p[max(0,i-1)],p[i],p[i+1],p[min(len(p)-1,i+2)]
        for k in range(steps):
            t=k/steps
            out.append((2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)*.5)
    return out+[p[-1]]

def strand(name,points,widths,mat,axis=(1,0,0),depth=.32,steps=5,n=10,card=False):
    """Parallel-transported tapered lock or open UV ribbon."""
    pp=sample(points,steps);rows=[];x=Vector(axis)
    for j,p in enumerate(pp):
        t=(pp[min(j+1,len(pp)-1)]-pp[max(0,j-1)]).normalized()
        y=t.cross(x)
        if y.length<1e-6:y=t.orthogonal()
        y.normalize();x=y.cross(t).normalized()
        i=min(j//steps,len(widths)-2);u=j/steps-i;w=widths[i]*(1-u)+widths[i+1]*u
        rows.append([p+w*(a*x+depth*y*(1-a*a)) for a in (-1,0,1)] if card else
                    [p+w*(x*cos(tau*k/n)+y*depth*sin(tau*k/n)) for k in range(n)])
    return grid(name,rows,mat,not card,not card)

def edit(o,fn):
    """Callback gets BMesh. Commit only on success."""
    bm=bmesh.new()
    try:
        bm.from_mesh(o.data)
        for seq in (bm.verts,bm.edges,bm.faces):seq.ensure_lookup_table()
        result=fn(bm);bm.normal_update();bm.to_mesh(o.data);o.data.update();return result
    finally:bm.free()

def sculpt(o,center,radius,delta,ids=None):
    c=Vector(center);d=Vector(delta)
    for v in o.data.vertices:
        if ids is None or v.index in ids:
            u=max(0,1-(v.co-c).length/radius);v.co+=d*(u*u*(3-2*u))
    o.data.update()

def extrude(o,ids,delta):
    def op(b):
        vs=bmesh.ops.extrude_face_region(b,geom=[b.faces[i] for i in ids])['geom']
        bmesh.ops.translate(b,verts=[v for v in vs if isinstance(v,bmesh.types.BMVert)],vec=Vector(delta))
    edit(o,op)

def bevel_edges(o,ids,width,segments=3):
    edit(o,lambda b:bmesh.ops.bevel(b,geom=[b.edges[i] for i in ids],offset=width,segments=segments,affect='EDGES'))

def repair(o,tol=1e-6):
    def op(b):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=tol)
        bmesh.ops.dissolve_degenerate(b,edges=list(b.edges),dist=tol)
        bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    edit(o,op)

def topology(o):
    b=bmesh.new();b.from_mesh(o.data)
    r=dict(boundary=sum(e.is_boundary for e in b.edges),nonmanifold=sum(not e.is_manifold for e in b.edges),
           loose=sum(not v.link_faces for v in b.verts),tiny=sum(f.calc_area()<1e-12 for f in b.faces),ngons=sum(len(f.verts)>4 for f in b.faces))
    b.free();return r

def fit(o,target,offset=.002,group='',apply=False):
    return mod(o,'SHRINKWRAP',apply,target=target,offset=offset,vertex_group=group,wrap_mode='ABOVE_SURFACE')

def boolean(o,cutter,operation='DIFFERENCE',apply=True):
    return mod(o,'BOOLEAN',apply,object=cutter,operation=operation,solver='EXACT')

def remesh(o,size):
    active(o);o.data.remesh_voxel_size=size;bpy.ops.object.voxel_remesh();return o

def mirror(o,axis=0,apply=False):
    return mod(o,'MIRROR',apply,use_axis=[i==axis for i in range(3)],use_clip=True)

def proportions(o,ids,origin,scale):
    c=Vector(origin)
    for i in ids:
        v=o.data.vertices[i];v.co=c+Vector([a*b for a,b in zip(v.co-c,scale)])
    o.data.update()

def join(objects,name):
    active(objects[0])
    for o in objects:o.select_set(True)
    if len(objects)>1:bpy.ops.object.join()
    o=bpy.context.object;o.name=name;return o
