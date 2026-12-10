"""Topology-independent face fields. Rest world space, X lateral, -Y front, Z up.
For rotated heads supply explicit anchors and a local-to-world basis to landmarks().
"""
import math,bpy
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
from . import contact,geom

# Approximate X and height in head fractions, radii as fractions of width and height.
FEATURES={'nose':(0,.31,.12,.115),'lips':(0,.20,.20,.065),'chin':(0,.055,.22,.085)}
for label,params in dict(eye=(.205,.455,.15,.065),lid=(.205,.485,.15,.042),
        brow=(.215,.54,.17,.05),cheek=(.28,.35,.17,.11),jaw=(.315,.17,.16,.15),
        ear=(.475,.385,.105,.13)).items():
    for k,s in [('L',1),('R',-1)]:FEATURES[label+'.'+k]=(s*params[0],*params[1:])

def landmarks(o,explicit=None,ids=None,basis=None,template=None):
    """Fit a normalized feature template to the front skin. Override with vertex IDs or world points.
    Return snapped vertex IDs, world coordinates and default field radii. Inspect before editing."""
    basis=basis or Matrix.Identity(4)
    inv=basis.inverted()
    points={i:inv@(o.matrix_world@o.data.vertices[i].co) for i in (ids if ids is not None else range(len(o.data.vertices)))}
    lo,hi=map(Vector,contact.bounds(points.values()))
    w,dep,h=hi-lo
    mid=(lo+hi)/2
    if min(w,h)<=0:raise ValueError('need a 3D head selection in the supplied basis')
    result={}
    explicit=explicit or {}
    tree=KDTree(len(points))
    for i,p in points.items():tree.insert(p,i)
    tree.balance()
    spec=(template or FEATURES).copy()
    for name in explicit:spec.setdefault(name,(0,0,.1,.1))
    for name,(x,z,rx,rz) in spec.items():
        q=explicit.get(name)
        if q is not None:
            i=q if isinstance(q,int) else tree.find(inv@Vector(q))[1]
            if i not in points:raise ValueError('landmark outside selection')
        else:
            target=Vector((mid.x+x*w,mid.y if name.startswith('ear') else lo.y,lo.z+z*h))
            # Preserve projected location while preferring anterior vertices.
            def cost(i):
                a,b,c=points[i]-target
                return a*a+c*c+.024*b*b
            i=min(points,key=cost)
            if name=='nose':
                candidates=[j for j,p in points.items() if abs(p.x-mid.x)<.07*w and abs(p.z-target.z)<.07*h]
                if candidates:i=min(candidates,key=lambda j:points[j].y)
        result[name]=dict(vertex=i,world=list(basis@points[i]),radii=[rx*w,max(.16*dep,.09*w),rz*h],
                          method='explicit' if q is not None else 'surface estimate')
    return result

def field(o,center,radii,ids=None,power=1,core=0,basis=None):
    if min(radii)<=0 or not 0<=core<1 or power<=0:raise ValueError('invalid field')
    inv=basis.to_3x3().inverted() if basis is not None else Matrix.Identity(3)
    center=Vector(center)
    out={}
    for i in ids if ids is not None else range(len(o.data.vertices)):
        v=inv@(o.matrix_world@o.data.vertices[i].co-center)
        t=math.sqrt(sum((x/r)**2 for x,r in zip(v,radii)))
        if t<1:
            t=max(0,(t-core)/(1-core))
            out[i]=((1-t)**2*(1+2*t))**power
    return out

def deform(o,weights,offset=(0,0,0),pivot=(0,0,0),scale=(1,1,1),fn=None):
    """Return world-space deltas. fn(position,index) may implement arbitrary feature motions."""
    out={}
    for i,w in weights.items():
        p=o.matrix_world@o.data.vertices[i].co
        d=Vector(fn(p,i)) if fn else Vector(offset)+Vector([(x-c)*(s-1) for x,c,s in zip(p,pivot,scale)])
        out[i]=d*w
    return out

def adjust(o,anchor,limit,offset=(0,0,0),scale=(1,1,1),**field_args):
    weights=field(o,anchor['world'],anchor['radii'],**field_args)
    return contact.change(o,deform(o,weights,offset,anchor['world'],scale),limit)|dict(anchor=anchor,influence=weights)

def proportions(points,pairs,unit):
    """Projected 2D or world 3D ratios, also usable on hand-marked reference pixels."""
    def dist(pair):return math.dist(points[pair[0]],points[pair[1]])
    base=dist(unit)
    if not base:raise ValueError('zero baseline')
    return {key:dist(pair)/base for key,pair in pairs.items()}

def compare(reference,model,pairs,unit):
    r,m=[proportions(p,pairs,unit) for p in (reference,model)]
    return {k:dict(reference=r[k],model=m[k],difference=m[k]-r[k]) for k in pairs}

def symmetry(o,ids=None,origin=(0,0,0),normal=(1,0,0),tolerance=.01,strength=1):
    """Reciprocal reflected closest vertices. Return correction proposal, never silently snap unmatched points."""
    origin=Vector(origin)
    n=Vector(normal).normalized()
    if n.length==0:raise ValueError('plane normal')
    def reflect(p):return p-2*(p-origin).dot(n)*n
    pts={i:o.matrix_world@o.data.vertices[i].co for i in (range(len(o.data.vertices)) if ids is None else ids)}
    tree=KDTree(len(pts))
    for i,p in pts.items():tree.insert(p,i)
    tree.balance()
    match={i:tree.find(reflect(p))[1:] for i,p in pts.items()}
    delta={}
    errors=[]
    for i,(j,d) in match.items():
        if match[j][0]!=i or d>tolerance:continue
        delta[i]=list((reflect(pts[j])-pts[i])*(.5*strength))
        errors.append(d)
    return dict(matched=len(delta),unmatched=len(pts)-len(delta),maximum=max(errors,default=0),
                rms=math.sqrt(sum(x*x for x in errors)/max(len(errors),1)),delta=delta)

def morph(o,name,delta,replace=True):
    """Set or amend a relative key without resetting other expressions."""
    if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
    keys=o.data.shape_keys.key_blocks
    k=keys.get(name) or o.shape_key_add(name=name,from_mix=False)
    if k==keys[0]:raise ValueError('reserved basis key')
    inv=o.matrix_world.to_3x3().inverted()
    if replace:
        for p,q in zip(k.data,k.relative_key.data):p.co=q.co
    for i,d in delta.items():k.data[i].co+=inv@Vector(d)
    o.data.update()
    return k

def animate(o,tracks,linear=True):
    keys=o.data.shape_keys
    for name,points in tracks.items():
        k=keys.key_blocks[name]
        for f,v in points:
            k.value=v
            k.keyframe_insert('value',frame=f)
    if linear:
        for curve in keys.animation_data.action.fcurves:
            if any(curve.data_path==keys.key_blocks[name].path_from_id('value') for name in tracks):
                for point in curve.keyframe_points:point.interpolation='LINEAR'
    return keys.animation_data.action

def lids(o,ids,seam,normal=(0,0,1),closure=1):
    """Seam is a world point or callable(position) -> world point at that horizontal station."""
    n=Vector(normal).normalized()
    return deform(o,dict.fromkeys(ids,closure),fn=lambda p,i:n*(Vector(seam(p) if callable(seam) else seam)-p).dot(n))

def gaze(o,ids,center,axis,radians):
    R=Matrix.Rotation(radians,3,Vector(axis))
    return deform(o,dict.fromkeys(ids,1),fn=lambda p,i:(R@(p-Vector(center)))-(p-Vector(center)))

def socket(o,ids,center,radius,offset=0):
    """Fit eyelid samples to an eyeball sphere."""
    return deform(o,dict.fromkeys(ids,1),fn=lambda p,i:Vector(center)+(p-Vector(center)).normalized()*(radius+offset)-p)

def retouch(o,slot,base=None,texture=None,roughness=None):
    """Private material copy, replacing only the base input. UV region masks via paint.layout/patch."""
    mat=o.data.materials[slot].copy()
    mat.use_nodes=True
    t=mat.node_tree
    shader=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    inp=shader.inputs['Base Color']
    if base is not None or texture:
        for link in list(inp.links):t.links.remove(link)
        if texture:
            n=t.nodes.new('ShaderNodeTexImage')
            n.image=bpy.data.images.load(str(texture),check_existing=True)
            t.links.new(n.outputs[0],inp)
        else:
            from .paint import color
            inp.default_value=color(base)
    if roughness is not None:shader.inputs['Roughness'].default_value=roughness
    o.data.materials[slot]=mat
    return mat

def patch(name,rows,material=None):
    """Create a UV quad lip, brow, eyelid or other surface through sampled feature contours."""
    return geom.grid(name,rows,material)
