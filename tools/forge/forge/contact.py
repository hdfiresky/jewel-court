"""Evaluated triangle diagnostics in world space. No edit is implicit."""
from collections import Counter, defaultdict
from itertools import combinations
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def islands(o):
    """Connected vertex sets, largest first. Use on the evaluated object for evaluated IDs."""
    graph=[set() for _ in o.data.vertices]
    for e in o.data.edges:
        i,j=e.vertices
        graph[i].add(j)
        graph[j].add(i)
    seen=set()
    groups=[]
    for i in range(len(graph)):
        if i in seen: continue
        batch={i}
        todo=[i]
        while todo:
            for n in graph[todo.pop()]-batch:
                batch.add(n)
                todo.append(n)
        groups.append(batch)
        seen.update(batch)
    return sorted(groups,key=len,reverse=True)

class Surface:
    def __init__(self,o,faces=None,vertices=None,omit=(),evaluated=True,eps=1e-7):
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()) if evaluated else o
        self.name=o.name
        m=e.data
        m.calc_loop_triangles()
        self.p=[e.matrix_world@v.co for v in m.vertices]
        self.ids=[]
        self.faces=[]
        self.tris=[]
        self.degenerate=[]
        omit=set(omit)
        faces=None if faces is None else set(faces)
        vertices=None if vertices is None else set(vertices)
        for t in m.loop_triangles:
            f=t.polygon_index
            if f in omit or (faces is not None and f not in faces): continue
            v=tuple(t.vertices)
            if vertices is not None and not vertices.issuperset(v): continue
            if t.area<=0:
                self.degenerate.append(t.index)
                continue
            self.tris.append(v)
            self.ids.append(t.index)
            self.faces.append(f)
        if not self.tris: raise ValueError(o.name+' no usable triangles in selection')
        self.used={i for tri in self.tris for i in tri}
        self.bvh=BVHTree.FromPolygons(self.p,self.tris,all_triangles=True,epsilon=eps)
        edges=Counter(tuple(sorted((u,v))) for t in self.tris for u,v in zip(t,t[1:]+t[:1]))
        self.closed=all(n==2 for n in edges.values())
        self.low,self.high=bounds(self.p[i] for i in self.used)

    def record(self,i):
        return dict(object=self.name,triangle=self.ids[i],face=self.faces[i],vertices=self.tris[i])

    def inside(self,p,eps):
        if any(x<a-eps or x>b+eps for x,a,b in zip(p,self.low,self.high)): return False
        # Vote across non-axis-aligned rays to reduce edge/vertex ambiguities.
        votes=0
        for d in ((1,.327,.123),(-.225,1,.472),(.481,-.739,1)):
            d=Vector(d).normalized()
            q=p.copy()
            n=0
            while n<256:
                h,_,i,_=self.bvh.ray_cast(q,d)
                if i is None: break
                n+=1
                q=h+d*max(8*eps,2e-7*max(1,h.length))
            votes+=n%2
            if votes==2:return True
        return False

def bounds(points):
    xyz=list(zip(*points))
    return [list(map(fn,xyz)) for fn in (min,max)]

def _cut(a,dist,eps):
    q=[p for p,d in zip(a,dist) if abs(d)<=eps]
    for i,d in enumerate(dist):
        e=dist[i-1]
        if min(d,e)<-eps and max(d,e)>eps:
            q.append(a[i].lerp(a[i-1],d/(d-e)))
    return q

def _cross(a,b,eps):
    na,nb=[(x[1]-x[0]).cross(x[2]-x[0]).normalized() for x in (a,b)]
    da=[(p-b[0]).dot(nb) for p in a]
    db=[(p-a[0]).dot(na) for p in b]
    if any(min(d)>eps or max(d)<-eps for d in (da,db)):return
    axis=na.cross(nb)
    if axis.length<1e-6:
        # Clip coplanar polygons by all three inward half spaces.
        poly=list(a)
        for i,q in enumerate(b):
            n=nb.cross(q-b[i-1]).normalized()
            ds=[(p-q).dot(n) for p in poly]
            out=[]
            for j,p in enumerate(poly):
                d,e=ds[j],ds[j-1]
                if (d>=-eps)!=(e>=-eps):out.append(p.lerp(poly[j-1],max(0,min(1,d/(d-e)))))
                if d>=-eps:out.append(p)
            poly=out
        if len(poly)<3:return
        area=sum((p-poly[0]).cross(poly[i-1]-poly[0]).length for i,p in enumerate(poly))*.5
        if area>eps**2:return 'coplanar',poly,area
        return
    axis.normalize()
    A,B=_cut(a,da,eps),_cut(b,db,eps)
    if not A or not B:return
    lo=max([min(x,key=axis.dot) for x in (A,B)],key=axis.dot)
    hi=min([max(x,key=axis.dot) for x in (A,B)],key=axis.dot)
    if (hi-lo).dot(axis)<=eps:return
    strict=all(min(d)<-eps and max(d)>eps for d in (da,db))
    return ('cross' if strict else 'edge'),[lo,hi],0.

def samples(a,b,gap=0,side='auto',eps=1e-6):
    """A vertices vs B triangles. auto uses parity only on closed B. normal expects outward normals."""
    if side not in ('auto','normal','unsigned'):raise ValueError(side)
    low=None
    bad=[]
    for i in sorted(a.used):
        p=a.p[i]
        q,n,j,d=b.bvh.find_nearest(p)
        if low is None or d<low:low=d
        inside=(d>eps and (b.inside(p,eps) if b.closed and side=='auto' else
                            side=='normal' and (p-q).dot(n)<-eps))
        sd=-d if inside else d
        if sd<gap-eps:
            bad.append(dict(vertex=i,point=list(p),nearest=list(q),normal=list(n),signed=sd,
                            shortfall=gap-sd,target=b.record(j),kind='inside' if inside else 'clearance'))
    return dict(source=a.name,target=b.name,count=len(a.used),nearest=low,issues=bad,
                depth=max([0]+[-x['signed'] for x in bad]),inside=sum(x['kind']=='inside' for x in bad))

def _flat_candidates(a,b,eps):
    # Blender's BVH overlap omits some coplanar pairs. Query triangle bounding
    # spheres grouped by radius so one large face cannot inflate every search.
    from mathutils.kdtree import KDTree
    from math import frexp
    def index(s):
        if hasattr(s,'flat'):return s.flat
        rows=[]
        groups=defaultdict(list)
        for i,tri in enumerate(s.tris):
            p,q,r=(s.p[j] for j in tri)
            c=(p+q+r)/3
            radius=max((v-c).length for v in (p,q,r))
            rows.append((c,radius,(q-p).cross(r-p).normalized()))
            groups[frexp(radius)[1]].append(i)
        trees=[]
        for exponent,ids in groups.items():
            tree=KDTree(len(ids))
            for i in ids:tree.insert(rows[i][0],i)
            tree.balance()
            trees.append((tree,2.**exponent))
        s.flat=(rows,trees)
        return s.flat
    left,_=index(a)
    right,trees=index(b)
    for i,(p,d,n) in enumerate(left):
        for tree,r in trees:
            for q,j,distance in tree.find_range(p,d+r+eps):
                if a is b and j<=i:continue
                if distance>d+right[j][1]+eps:continue
                if abs(n.dot(right[j][2]))<.999999:continue
                if abs(n.dot(p-q))<=eps:yield i,j

def inspect(a,b=None,*,regions=None,exclude=(),ignore=None,gap=0,side='auto',reverse=False,coplanar=True,
            proximity=True,eps=1e-6,evaluated=True,_cache=None):
    """regions[name] = {faces, vertices, omit}. ignore takes two triangle records.
    Edge and coplanar contacts are review candidates, not proof of penetration."""
    b=a if b is None else b
    r=dict(objects=[a.name,b.name],frame=bpy.context.scene.frame_current+bpy.context.scene.frame_subframe,
           evaluated=evaluated,gap=gap,side=side,contacts=[],samples=[],excluded=False,ignored=0)
    if any(set(pair)=={a.name,b.name} for pair in exclude):
        return r|dict(excluded=True,counts={})
    cache={} if _cache is None else _cache
    def surface(o):
        if o not in cache:
            cache[o]=Surface(o,**(regions or {}).get(o.name,{}),evaluated=evaluated,eps=eps)
        return cache[o]
    A=surface(a)
    B=surface(b) if a!=b else A
    r['surfaces']={s.name:dict(closed=s.closed,triangles=len(s.ids),degenerate=s.degenerate) for s in (A,B)}
    pts=[]
    candidates=set(A.bvh.overlap(B.bvh))
    if coplanar:candidates.update(_flat_candidates(A,B,eps))
    for i,j in sorted(candidates):
        if A is B:
            if i>=j or A.faces[i]==A.faces[j] or set(A.tris[i]).intersection(A.tris[j]): continue
        left,right=A.record(i),B.record(j)
        if ignore and ignore(left,right):
            r['ignored']+=1
            continue
        hit=_cross([A.p[v] for v in A.tris[i]],[B.p[v] for v in B.tris[j]],eps)
        if hit:
            kind,p,area=hit
            span=max((x-y).length for x,y in combinations(p,2))
            pts.extend(p)
            r['contacts'].append(dict(a=left,b=right,kind=kind,points=list(map(list,p)),span=span,area=area))
    r['counts']=dict(Counter(x['kind'] for x in r['contacts']))
    r['trace_length']=sum(x['span'] for x in r['contacts'] if x['kind']=='cross')
    if A is not B and proximity:
        for x,y in ([(A,B),(B,A)] if reverse else [(A,B)]):
            z=samples(x,y,gap,side,eps)
            z['contained']=z['inside']==z['count'] and y.closed and not r['contacts'] and side=='auto'
            r['samples'].append(z)
            pts.extend(t['point'] for t in z['issues'])
    r['extent']=bounds(pts) if pts else None
    return r

def timeline(pairs,frames,**kw):
    s=bpy.context.scene
    old=s.frame_current,s.frame_subframe
    pairs=list(pairs)
    try:
        for f in frames:
            s.frame_set(int(f),subframe=f-int(f))
            cache={}
            yield dict(frame=f,reports=[inspect(*pair,_cache=cache,**kw) for pair in pairs])
    finally:s.frame_set(old[0],subframe=old[1])

def summary(r):
    return dict(counts=r['counts'],trace=r.get('trace_length',0),issues=sum(len(x['issues']) for x in r['samples']),
                depth=max([0]+[x['depth'] for x in r['samples']]),extent=r.get('extent'))

def change(o,deltas,limit,allowed=None):
    """World displacement on base mesh, preserving relative morph deltas."""
    if o.data.users!=1 or o.mode!='OBJECT' or limit<0:raise ValueError('use a single-user mesh in object mode and nonnegative limit')
    inv=o.matrix_world.to_3x3().inverted()
    allowed=set(allowed) if allowed is not None else set(deltas)
    ids=allowed.intersection(deltas)
    if any(i<0 or i>=len(o.data.vertices) for i in ids):raise IndexError('invalid vertex')
    moved={}
    for i in sorted(ids):
        d=Vector(deltas[i])
        if d.length>limit:d=d.normalized()*limit
        if d.length<1e-10:continue
        moved[i]=list(d)
        o.data.vertices[i].co+=inv@d
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:k.data[i].co+=inv@d
    o.data.update()
    bpy.context.view_layer.update()
    return dict(object=o.name,delta=moved,count=len(moved),maximum=max([0]+[Vector(d).length for d in moved.values()]))

def smooth(o,ids,strength=.35):
    ids=set(ids)
    neighbors=defaultdict(list)
    for e in o.data.edges:
        a,b=e.vertices
        if a in ids:neighbors[a].append(o.data.vertices[b].co)
        if b in ids:neighbors[b].append(o.data.vertices[a].co)
    return {i:o.matrix_world.to_3x3()@(sum(row,Vector())/len(row)-o.data.vertices[i].co)*strength
            for i,row in neighbors.items()}

def fit(o,target,ids,gap,*,side='auto',snap=False,target_region=None,reach=None):
    """Propose outward movement. snap also attracts distant vertices. Use on rest meshes."""
    b=Surface(target,evaluated=False,**(target_region or {}))
    out={}
    if side=='auto' and not b.closed:raise ValueError('open surface: choose normal or unsigned explicitly')
    if side not in ('auto','normal','unsigned'):raise ValueError(side)
    for i in ids:
        p=o.matrix_world@o.data.vertices[i].co
        q,n,j,d=b.bvh.find_nearest(p)
        if reach is not None and d>reach:continue
        inside=b.inside(p,1e-6) if side=='auto' else side=='normal' and (p-q).dot(n)<0
        if not (snap or inside or d<gap):continue
        axis=n if d<1e-7 or side=='normal' else (q-p if inside else p-q).normalized()
        out[i]=q+gap*axis-p
    return out

def trial(o,delta,allowed,limit,checks,commit=False,reject_new=True):
    """checks is a zero arg callable returning fresh inspect reports. Dry-run by default.
    Check all nearby objects, including self, for rollback on newly affected triangles."""
    def defects(reports):
        hits=set()
        for r in reports:
            for h in r['contacts']:
                hits.add((r['frame'],*r['objects'],h['kind'],h['a']['triangle'],h['b']['triangle']))
            for s in r['samples']:
                for h in s['issues']:hits.add((r['frame'],s['source'],s['target'],h['kind'],h['vertex']))
        return hits
    before=list(checks())
    allowed=set(allowed)
    restore=[(data[i],data[i].co.copy()) for data in [o.data.vertices]+(
        [k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []) for i in allowed]
    keep=False
    try:
        edit=change(o,delta,limit,allowed)
        after=list(checks())
        prev,now=defects(before),defects(after)
        new=sorted(now-prev)
        keep=bool(commit and not any(r['excluded'] for r in before) and (not reject_new or not new))
        return dict(before=list(map(summary,before)),after=list(map(summary,after)),edit=edit,
                    removed=len(prev-now),introduced=new,committed=keep)
    finally:
        if not keep:
            for v,p in restore:v.co=p
            o.data.update()
            bpy.context.view_layer.update()


def open_caps(o,face_ids,*,confirm=False):
    """Explicit topology edit. Remove only verified caps, retaining their boundary edges.
    Rebind any stored face/UV indices after this operation."""
    import bmesh
    from .geom import edit
    ids=set(face_ids)
    if not confirm or not ids or o.data.users!=1 or o.data.shape_keys:
        raise ValueError('confirm on unshared mesh without morphs')
    def operation(bm):
        bm.faces.ensure_lookup_table()
        selected=[bm.faces[i] for i in ids]
        if any(len(f.verts)<4 or any(len(e.link_faces)!=2 for e in f.edges) for f in selected):
            raise ValueError('expected attached faces')
        bmesh.ops.delete(bm,geom=selected,context='FACES_ONLY')
    edit(o,operation)
    bpy.context.view_layer.update()
    return dict(object=o.name,removed_faces=sorted(ids))


def scan(objects,*,self_test=False,findings_only=True,**kwargs):
    """Single-frame broad phase. Reuse evaluated BVHs across pairs and reject disjoint bounds.
    Use explicit inspect() for full nearest distances between non-overlapping objects."""
    meshes=[o for o in objects if o.type=='MESH']
    dg=bpy.context.evaluated_depsgraph_get()
    boxes={}
    cache={}
    gap=kwargs.get('gap',0)+kwargs.get('eps',1e-6)
    for o in meshes:
        e=o.evaluated_get(dg) if kwargs.get('evaluated',True) else o
        boxes[o]=bounds(e.matrix_world@Vector(p) for p in e.bound_box)
    def candidates():
        if self_test:
            for o in meshes:yield o,o
        for a,b in combinations(meshes,2):
            if all(x<=v+gap and u<=y+gap for x,y,u,v in zip(*boxes[a],*boxes[b])):
                yield a,b
    for a,b in candidates():
        r=inspect(a,b,**({'reverse':True}|kwargs),_cache=cache)
        if not findings_only or r['contacts'] or any(g['issues'] for g in r['samples']):yield r

