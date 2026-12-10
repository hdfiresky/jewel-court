"""Guide-driven mesh locks and fitted scalp tools. Guide coordinates in mesh space."""
import bpy,json,math
from mathutils import Vector,Matrix
from . import geom,contact,motion
from .face import retouch

def scalp(head,fraction=.30,up=(0,0,1),mask=None):
    if mask is not None:return set(mask)
    n=Vector(up).normalized()
    heights=[(head.matrix_world@v.co).dot(n) for v in head.data.vertices]
    z=max(heights)-fraction*(max(heights)-min(heights))
    return {i for i,h in enumerate(heights) if h>=z}

def hairline(head,ids):
    """Vertex IDs on the selected side of the mask boundary."""
    ids=set(ids)
    return {i for e in head.data.edges if len(ids.intersection(e.vertices))==1 for i in e.vertices if i in ids}

def project(head,guide,offset=.002,region=None):
    b=contact.Surface(head,evaluated=False,**(region or {}))
    def fitted(p):
        q,n,_,_=b.bvh.find_nearest(Vector(p))
        return list(q+offset*n)
    return [fitted(p) for p in guide]

def cap(head,ids,mat,offset=.002,name='Scalp'):
    ids=sorted(ids)
    index={i:j for j,i in enumerate(ids)}
    N=head.matrix_world.to_3x3().inverted().transposed()
    vs=[head.data.vertices[i] for i in ids]
    ps=[head.matrix_world@v.co+(N@v.normal).normalized()*offset for v in vs]
    faces=[p for p in head.data.polygons if all(i in index for i in p.vertices)]
    uv=head.data.uv_layers.active
    return geom.mesh(name,ps,[[index[i] for i in p.vertices] for p in faces],mat,
                     [[tuple(uv.data[j].uv) for j in p.loop_indices] for p in faces] if uv else None)

def coverage(head,ids,parts,reach=.025):
    """Ray from evaluated scalp along transformed normal. Misses are review candidates."""
    e=head.evaluated_get(bpy.context.evaluated_depsgraph_get())
    N=e.matrix_world.to_3x3().inverted().transposed()
    trees=[contact.Surface(o) for o in parts if not o.hide_render]
    gaps=[]
    hits={}
    for i in sorted(ids):
        v=e.data.vertices[i]
        p=e.matrix_world@v.co
        n=(N@v.normal).normalized()
        found=[]
        for t in trees:
            q,_,j,d=t.bvh.ray_cast(p,n,reach)
            if j is not None:found.append((d,t.name,t.faces[j]))
        if found:hits[i]=min(found)
        else:gaps.append(i)
    return dict(object=head.name,reach=reach,hits=hits,gaps=gaps,
                covered=len(hits)/max(1,len(hits)+len(gaps)),heat={i:1 if i not in hits else .12 for i in ids})

def _rows(points,widths,axis=(1,0,0),depth=.24,steps=7,n=16,twist=0,card=False,
          profile=None,curvature=1,volume=1,flow=(0,0,0),taper=0):
    if len(points)!=len(widths) or len(points)<2 or steps<1:raise ValueError('one half width per control point')
    shape=profile or ([(-1,0),(-.55,.78),(0,1),(.55,.78),(1,0)] if card else
                       [(math.cos(a),math.sin(a)*(1-.24*math.cos(2*a))) for a in (math.tau*i/n for i in range(n))])
    path=geom.sample(points,steps)
    for j,q in enumerate(path):
        i=min(j//steps,len(points)-2)
        t=j/steps-i
        line=Vector(points[i]).lerp(Vector(points[i+1]),t)
        path[j]=line.lerp(q,curvature)+Vector(flow)*(j/(len(path)-1))**2
    rows=[]
    x=Vector(axis)
    prev=None
    for j,p in enumerate(path):
        tangent=(path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
        if not tangent.length:raise ValueError('coincident guide stations')
        if prev is not None:x=prev.rotation_difference(tangent)@x
        y=tangent.cross(x)
        if y.length<1e-7:y=tangent.orthogonal()
        x=y.cross(tangent).normalized()
        prev=tangent
        ratio=j/(len(path)-1)
        u=Matrix.Rotation(twist*ratio,3,tangent)@x
        v=tangent.cross(u)
        i=min(j//steps,len(points)-2)
        t=j/steps-i
        t=t*t*(3-2*t)
        w=max(1e-7,(widths[i]*(1-t)+widths[i+1]*t)*volume*(1-taper*ratio))
        rows.append([p+w*(a*u+b*depth*v) for a,b in shape])
    return rows

def lock(name,points,widths,mat,section='main',**kw):
    config=dict(points=list(map(list,points)),widths=list(widths),**kw)
    rows=_rows(**config)
    closed=not config.get('card',False)
    o=geom.grid(name,rows,mat,closed,closed)
    o['guide']=json.dumps(config)
    o['section']=section
    return o

def revise(o,**kw):
    """Edit a single guide with fixed topology, retaining UVs, modifiers and relative keys."""
    old=json.loads(o['guide'])
    new=old|kw
    rows=_rows(**new)
    if len(rows)!=len(_rows(**old)) or len(rows)*len(rows[0])!=len(o.data.vertices) or old.get('card',False)!=new.get('card',False):
        raise ValueError('topology change: create a replacement lock')
    R=o.matrix_world.to_3x3()
    ds={i:R@(p-v.co) for i,(v,p) in enumerate(zip(o.data.vertices,(p for row in rows for p in row)))}
    report=contact.change(o,ds,max(Vector(v).length for v in ds.values())+1e-6)
    o['guide']=json.dumps(new)
    return report

def switch(active,alternatives):
    """Reversible replacement in the working scene. Export visible meshes only."""
    for o in alternatives:
        o.hide_render=True
        o.hide_set(True)
    for o in active:
        o.hide_render=False
        o.hide_set(False)

def bind(o,rig,chain):
    """Smooth two-bone weights along the guide, or rigid attachment to one bone."""
    if not chain or any(k not in rig.data.bones for k in chain):raise ValueError(chain)
    if len(chain)==1:return motion.skin(o,rig,chain[0])
    rows=_rows(**json.loads(o['guide']))
    motion.skin(o,rig,chain[0])
    for j,row in enumerate(rows):
        u=j*(len(chain)-1)/(len(rows)-1)
        i=min(int(u),len(chain)-2)
        motion.weights(o,range(j*len(row),(j+1)*len(row)),{chain[i]:1-(u-i),chain[i+1]:u-i})
    return o

def sway(o,amplitude,frames,phase=0):
    """Additive secondary motion with pinned root. amplitude in world units."""
    from .face import morph,animate
    frames=list(frames)
    guide=json.loads(o['guide'])
    rows=_rows(**guide)
    for label,sign in [('DriftLeft',1),('DriftRight',-1)]:
        ds={v.index:Vector(amplitude)*(sign*((v.index//len(rows[0]))/(len(rows)-1))**2) for v in o.data.vertices}
        morph(o,label,ds)
        animate(o,{label:[(f,max(0,sign*math.sin(math.tau*(f-frames[0])/(frames[-1]-frames[0])+phase))) for f in frames]})

def clear_scalp(lock,head,gap=.001,limit=.025,steps=3):
    """Conform the underside to an outward-oriented scalp in rest space.
    Preserve station shape with a shared radial push plus a bounded per-vertex residual.
    Re-run after revising the underlying guide. Returns a proposal, in world units.
    """
    guide=json.loads(lock['guide'])
    rows=_rows(**guide)
    tree=contact.Surface(head,evaluated=False).bvh
    width=len(rows[0])
    origin=[lock.matrix_world@v.co for v in lock.data.vertices]
    pts=[v.copy() for v in origin]
    for _ in range(steps):
        for j in range(len(rows)):
            block=range(j*width,(j+1)*width)
            corrections={}
            for i in block:
                q,n,k,d=tree.find_nearest(pts[i])
                sd=(pts[i]-q).dot(n)
                if sd<gap:corrections[i]=n*(gap-sd)
            if not corrections:continue
            common=max(corrections.values(),key=lambda v:v.length)*.3
            for i in block:
                pts[i]+=common+corrections.get(i,Vector())*.74
    out={}
    for i,(p,q) in enumerate(zip(pts,origin)):
        d=p-q
        if d.length>0:out[i]=d if d.length<=limit else d.normalized()*limit
    return out

