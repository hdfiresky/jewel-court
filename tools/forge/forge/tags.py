"""Persistent semantic registry. JSON sidecar is a snapshot, scene holds live state."""
import bpy,uuid,json,hashlib
from pathlib import Path
from array import array
KEY='forge_id'
def uid(x):
    if KEY not in x:x[KEY]=uuid.uuid4().hex
    return x[KEY]

def signature(m):
    h=hashlib.sha256()
    for seq,prop,n in [(m.edges,'vertices',2),(m.loops,'vertex_index',1),(m.polygons,'loop_total',1)]:
        buf=array('i',[0])*(len(seq)*n);seq.foreach_get(prop,buf);h.update(buf)
    return [len(m.vertices),len(m.edges),len(m.polygons),h.hexdigest()]

def bind(x,kind=None,ids=None,**extra):
    kind=kind or {bpy.types.Material:'material',bpy.types.Image:'texture',bpy.types.Action:'animation'}.get(type(x),'object')
    b=dict(kind=kind,uid=uid(x),name=x.name,**extra)
    if kind in ('vertices','faces','edges','uv'):
        b.update(ids=sorted(set(ids)),topology=signature(x.data),mesh=uid(x.data))
        if kind=='uv':b.setdefault('layer',x.data.uv_layers.active.name)
    if kind=='bone':b['bone_uid']=uid(x.data.bones[b['bone']])
    return b

def resolve(b):
    k=b['kind'];pool=getattr(bpy.data,dict(texture='images',material='materials',animation='actions').get(k,'objects'))
    matches=[x for x in pool if x.get(KEY)==b['uid']]
    if len(matches)!=1:raise ValueError('missing or duplicated ID: '+b['name'])
    x=matches[0];b['name']=x.name
    if 'topology' in b:
        m=x.data
        if m.get(KEY)!=b['mesh'] or signature(m)!=b['topology']:raise ValueError('topology changed, rebind '+x.name)
        seq=getattr(m,dict(faces='polygons',uv='loops').get(k,k))
        if not b['ids'] or min(b['ids'])<0 or max(b['ids'])>=len(seq):raise ValueError('bad region indices')
        if k=='uv' and b['layer'] not in m.uv_layers:raise ValueError('missing UV layer')
    if k=='bone':
        bones=[a for a in x.data.bones if a.get(KEY)==b['bone_uid']]
        if len(bones)!=1:raise ValueError('missing or ambiguous bone')
        b['bone']=bones[0].name
    return x

class Registry:
    def __init__(self,scene=None):
        self.scene=scene or bpy.context.scene
        self.data=json.loads(self.scene.get('forge_json','{"version":1,"tags":{},"groups":{}}'))
        self.tags=self.data['tags'];self.groups=self.data['groups']
    def save(self,path=None):
        s=json.dumps(self.data,ensure_ascii=False,indent=2);self.scene['forge_json']=s
        if path:Path(path).write_text(s,encoding='utf8')
        return self
    def bulk(self,rows):
        for name,desc,bindings in rows:
            if name in self.groups:raise KeyError(name)
            self.tags[name]=dict(id=self.tags.get(name,{}).get('id',uuid.uuid4().hex),description=desc,bindings=bindings)
        return self.save()
    def group(self,name,tags):
        if name in self.tags or set(tags)-self.tags.keys():raise KeyError(name)
        self.groups[name]=list(dict.fromkeys(tags));return self.save()
    def search(self,q=''):
        return {n:t for n,t in self.tags.items() if q.casefold() in (n+' '+t['description']).casefold()}
    def rename(self,a,b):
        if b in self.tags or b in self.groups:raise KeyError(b)
        if a in self.groups:self.groups[b]=self.groups.pop(a)
        else:
            self.tags[b]=self.tags.pop(a)
            for g,v in self.groups.items():self.groups[g]=[b if t==a else t for t in v]
        return self.save()
    def remove(self,a):
        if a in self.groups:del self.groups[a]
        else:
            del self.tags[a]
            for v in self.groups.values():
                if a in v:v.remove(a)
        return self.save()
    def refs(self,name):
        return [(resolve(b),b) for t in self.groups.get(name,[name]) for b in self.tags[t]['bindings']]
    def validate(self):
        errors=[]
        for t in self.tags:
            for b in self.tags[t]['bindings']:
                try:resolve(b)
                except Exception as e:errors.append([t,str(e)])
        for g,v in self.groups.items():
            if set(v)-self.tags.keys():errors.append([g,'unknown tag'])
        return errors
    def objects(self,name):
        result=set()
        for x,b in self.refs(name):
            if isinstance(x,bpy.types.Object):result.add(x);continue
            for o in self.scene.objects:
                if b['kind']=='animation':
                    a=o.animation_data
                    if a and (a.action==x or any(s.action==x for t in a.nla_tracks for s in t.strips)):result.add(o)
                for slot in o.material_slots:
                    m=slot.material
                    if m==x or (m and m.use_nodes and any(getattr(n,'image',None)==x for n in m.node_tree.nodes)):result.add(o)
        return result
    def select(self,name,isolate=False):
        objects=self.objects(name)
        for o in self.scene.objects:
            if isolate:o.hide_set(o not in objects)
            o.select_set(o in objects)
        for o,b in self.refs(name):
            if b['kind']=='bone':o.data.bones[b['bone']].select=True
            if 'ids' in b:
                ids=set(b['ids']);k=b['kind']
                if k=='uv':
                    for i,a in enumerate(o.data.uv_layers[b['layer']].data):a.select=i in ids
                else:
                    for v in getattr(o.data,'polygons' if k=='faces' else k):v.select=v.index in ids
        return objects
