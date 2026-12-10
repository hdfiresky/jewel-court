"""Run from Blender background. Indexing replaces the open scene, never saves inputs."""
import sys,json,hashlib,os,traceback
from pathlib import Path
if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    __package__=Path(__file__).parent.name
from . import io3d,geom
from .tags import Registry
import bpy
FORMATS={'.blend','.glb','.gltf','.obj','.fbx','.stl','.ply','.bvh'}
def snapshot():
    s=bpy.context.scene;r=Registry();items=[]
    for o in s.objects:
        row=dict(name=o.name,type=o.type,parent=o.parent.name if o.parent else None)
        if o.type=='MESH':
            m=o.data;row.update(vertices=len(m.vertices),polygons=len(m.polygons),triangles=len(m.loop_triangles),
              materials=[a.name if a else None for a in m.materials],uv=list(m.uv_layers.keys()),
              morphs=list(m.shape_keys.key_blocks.keys()) if m.shape_keys else [],topology=geom.topology(o))
        if o.type=='ARMATURE':row['bones']={b.name:b.parent.name if b.parent else None for b in o.data.bones}
        items.append(row)
    clips=[]
    for a in bpy.data.actions:
        start,end=a.frame_range
        clips.append(dict(name=a.name,range=[start,end],seconds=(end-start)*s.render.fps_base/s.render.fps,description=a.get('description',''),owners=[o.name for o in s.objects if o.animation_data and (o.animation_data.action==a or any(x.action==a for t in o.animation_data.nla_tracks for x in t.strips))]))
    return dict(objects=items,totals={k:sum(i.get(k,0) for i in items) for k in ('vertices','polygons','triangles')},
        materials=[dict(name=m.name,textures=[n.image.name for n in m.node_tree.nodes if getattr(n,'image',None)] if m.use_nodes else []) for m in bpy.data.materials if m.users],
        textures=[dict(name=i.name,dimensions=list(i.size),packed=bool(i.packed_file),path=Path(i.filepath).name) for i in bpy.data.images if i.type=='IMAGE'],
        animations=clips,registry=r.data,errors=r.validate(),fps=s.render.fps/s.render.fps_base)

def previews(out,parts=False,animations=False,limit=12):
    from . import view as V
    out=Path(out);out.mkdir(parents=True,exist_ok=True);s=bpy.context.scene;r=Registry()
    bpy.context.view_layer.update();objs=[o for o in s.objects if o.type in {'MESH','CURVE'} and not o.hide_render]
    if not objs:return []
    c,d=V.bounds(objs);span=max(.001,sum(a*a for a in d)**.5*1.1)
    V.studio(span*.5);items=[];files=[]
    for name,a in [('front',0),('side',90),('rear',180),('angle',37)]:
        items.append((name,V.panel(out/(name+'.png'),c,span,a,12 if a==37 else 0,(300,300),samples=4)))
    V.sheet(out/'overview.png',items,2);files.append('overview.png')
    if parts:
        groups=list(r.groups)
        for category,keys in [('parts',[o.name for o in objs]),('groups',groups)]:
            items=[]
            for i,name in enumerate(keys[:limit]):
                key=name
                if category=='parts':
                    key='__item_'+str(i)
                    from .tags import bind
                    r.bulk([(key,name,[bind(bpy.data.objects[name])])])
                target=[o for o in r.objects(key) if o.type in ('MESH','CURVE')]
                if not target:continue
                cen,dim=V.bounds(target);ref=f'{category}_{i:03}'
                im=V.panel(out/(ref+'.png'),cen,max(.001,sum(x*x for x in dim)**.5*1.08),28,12,(228,228),isolate=True,tag=key,samples=4)
                items.append((ref+' '+name,im));files.append(ref+'.png')
            if items:V.sheet(out/(category+'.png'),items,min(4,len(items)));files.append(category+'.png')
    if animations:
        rigs=[o for o in s.objects if o.type=='ARMATURE']
        clips=[a for a in bpy.data.actions if any(fc.data_path.startswith('pose.bones') for fc in a.fcurves)] if len(rigs)==1 else []
        for i,a in enumerate(clips or [None]):
            if a:
                rigs[0].animation_data_create().action=a;lo,hi=a.frame_range
            else:
                if not bpy.data.actions:continue
                lo,hi=s.frame_start,s.frame_end
            frames=sorted(set(round(lo+(hi-lo)*k/7) for k in range(8)))
            key=f'clip_{i:03}';V.sequence(out,key,frames,center=c,span=span,az=32,el=9,size=(224,224),samples=3)
            files.append(key+'.png')
    return files

def search(index,query):
    return {p:r for p,r in index.items() if query.casefold() in (p+' '+json.dumps(r,ensure_ascii=False)).casefold()}

def index(root,render=False,parts=False,animations=False,limit=12):
    root=Path(root).resolve();out=root/'catalogue';out.mkdir(exist_ok=True)
    resource_db=out/'resources.json'
    resources=json.loads(resource_db.read_text()) if resource_db.exists() else {}
    current={}
    for source in sorted(root.rglob('*')):
        if source.suffix.lower() not in {'.png','.webp','.jpg','.jpeg','.exr','.tga','.bmp','.hdr','.aseprite','.tif','.tiff'} or out in source.parents:continue
        name=source.relative_to(root).as_posix()
        st=source.stat();stamp=[st.st_size,st.st_mtime_ns]
        if resources.get(name,{}).get('stamp')==stamp:current[name]=resources[name];continue
        item=dict(stamp=stamp,description=source.stem,description_source='filename')
        try:
            from PIL import Image
            with Image.open(source) as im:item.update(size=list(im.size),mode=im.mode)
        except Exception:item['size']=None
        current[name]=item
    resource_db.write_text(json.dumps(current,indent=2))
    db=out/'assets.json';old=json.loads(db.read_text()) if db.exists() else {};data={}
    for p in sorted(root.rglob('*')):
        if p.suffix.lower() not in FORMATS or out in p.parents or not p.is_file():continue
        key=p.relative_to(root).as_posix();finger=hashlib.sha256(p.read_bytes()).hexdigest()
        flags=[render,parts,animations,limit];prev=old.get(key,{})
        if prev.get('sha256')==finger and prev.get('options')==flags and 'failure' not in prev and all((root/v).exists() for v in prev.get('previews',[])):
            data[key]=prev;print('CACHED',key);continue
        print('READ',key);row=dict(sha256=finger,options=flags,description=p.stem.replace('_',' '),description_source='inferred from filename')
        try:
            geom.clear();io3d.load(p);row.update(snapshot())
            if p.suffix.lower()=='.glb':row['container']=io3d.check(p)
            if render:
                directory=out/(p.stem+'_'+hashlib.md5(key.encode()).hexdigest()[:7])
                row['previews']=[(directory/x).relative_to(root).as_posix() for x in previews(directory,parts,animations,limit)]
            else:row['previews']=[x.relative_to(root).as_posix() for x in sorted(p.parent.glob('*.png'))]
            for a in row['animations']:
                m=p.parent/'motion'/(a['name'].split('.')[0].split('_')[0]+'.png')
                if m.exists():a['sheet']=m.relative_to(root).as_posix()
                elif (p.parent/'motion').is_dir():
                    sheets=list((p.parent/'motion').glob('*.gif'))
                    if len(sheets)==1:a['sheet']=sheets[0].with_suffix('.png').relative_to(root).as_posix()
        except Exception as e:row['failure']=repr(e);traceback.print_exc()
        data[key]=row
        tmp=out/'in_progress.json';tmp.write_text(json.dumps(data,indent=2));tmp.replace(db)
    db.write_text(json.dumps(data,indent=2))
    lines=['# Asset catalogue','','[Structured records](assets.json) · [Image resources](resources.json)','', 'Names inferred from file stems. Statistics come from loaded data. Counts include mesh instances.','']
    for p,row in data.items():
        lines+=['## ['+p+'](../'+p.replace(' ','%20')+')','']
        if 'failure' in row:lines+=[row['failure'],''];continue
        if row['errors']:lines+=['Binding warnings after import  '+', '.join(sorted(set(e[0] for e in row['errors'])))+'. See assets.json.','']
        t=row['totals'];lines+=[f"{t['vertices']:,} vertices · {t['polygons']:,} polygons · {t['triangles']:,} triangles",'',
        'Parts  '+', '.join(x['name'] for x in row['objects'] if x['type']=='MESH'),'',
        'Groups  '+(', '.join(row['registry']['groups']) or 'none'),'',
        'Actions  '+(', '.join(f"{x['name']} ({x['seconds']:.2f}s)" for x in row['animations']) or 'none'),'',
        ' '.join('['+Path(x).stem+'](../'+x.replace(' ','%20')+')' for x in row['previews']),'']
        lines+=[' '.join('['+a['name']+'](../'+a['sheet'].replace(' ','%20')+')' for a in row['animations'] if 'sheet' in a),'']
    (out/'README.md').write_text('\n'.join(lines),encoding='utf8');return data

if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser();a.add_argument('root');a.add_argument('--render',action='store_true');a.add_argument('--parts',action='store_true');a.add_argument('--animations',action='store_true');a.add_argument('--limit',type=int,default=12)
    opts=a.parse_args(sys.argv[sys.argv.index('--')+1:]);index(**vars(opts))
