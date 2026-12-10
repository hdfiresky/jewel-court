import bpy,json,struct
from pathlib import Path
def load(path):
    p=Path(path);ext=p.suffix.lower();kw=dict(filepath=str(p.resolve()))
    if ext=='.blend':bpy.ops.wm.open_mainfile(**kw,load_ui=False,use_scripts=False);return list(bpy.context.scene.objects)
    before=set(bpy.data.objects)
    if ext in ('.glb','.gltf'):kw['disable_bone_shape']=True
    {'.glb':bpy.ops.import_scene.gltf,'.gltf':bpy.ops.import_scene.gltf,'.obj':bpy.ops.wm.obj_import,'.fbx':bpy.ops.import_scene.fbx,'.ply':bpy.ops.wm.ply_import,'.stl':bpy.ops.wm.stl_import,'.bvh':bpy.ops.import_anim.bvh}[ext](**kw)
    return list(set(bpy.data.objects)-before)
def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(Path(path).resolve()),compress=True)
def export(path,**opts):
    cfg=dict(export_format='GLB',export_cameras=False,export_lights=False,export_animations=True,export_extras=True,export_yup=True,export_apply=True)
    cfg.update(opts);bpy.ops.export_scene.gltf(filepath=str(Path(path).resolve()),**cfg)
    return check(path)
def check(path):
    d=Path(path).read_bytes();magic,v,size,n,kind=struct.unpack_from('<4sIII4s',d)
    assert magic==b'glTF' and v==2 and size==len(d) and kind==b'JSON'
    j=json.loads(d[20:20+n]);assert j.get('meshes')
    assert not any('uri' in x for k in ('buffers','images') for x in j.get(k,[]))
    return {k:len(j.get(k,[])) for k in ('meshes','skins','images','materials','nodes')}|{'clips':{a.get('name',''):len(a['channels']) for a in j.get('animations',[])}}

def combine_clips(source,destination,primary,companions):
    """Merge synchronized GLB channels, e.g. separate Blender Key actions into one skeletal action.
    Keeps binary accessors intact. Reject ambiguous names, overlapping tracks and timing mismatches.
    """
    raw=Path(source).read_bytes()
    check(source)
    length=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+length])
    actions=doc['animations']
    names=[a.get('name') for a in actions]
    selected=[primary,*companions]
    if len(set(selected))!=len(selected) or any(names.count(n)!=1 for n in selected):
        raise ValueError('specify unique clip names')
    if any('extensions' in a for a in actions):raise ValueError('check animation extensions manually')
    tracks=set()
    limits=set()
    main=actions[names.index(primary)]
    for name in selected:
        a=actions[names.index(name)]
        start=len(main['samplers']) if name!=primary else 0
        for c in a['channels']:
            t=c['target']
            key=(t['node'],t['path'])
            if key in tracks:raise ValueError('conflicting channels')
            tracks.add(key)
            c['sampler']+=start
        for sampler in a['samplers']:
            times=doc['accessors'][sampler['input']]
            limits.add((times['min'][0],times['max'][0]))
        if name!=primary:
            main['samplers'].extend(a['samplers'])
            main['channels'].extend(a['channels'])
    if len(limits)!=1:raise ValueError('tracks have different time ranges')
    doc['animations']=[a for a in actions if a.get('name') not in selected[1:]]
    chunk=json.dumps(doc,separators=(',',':')).encode()
    chunk+=b' '*(-len(chunk)%4)
    tail=raw[20+length:]
    Path(destination).write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(chunk)+len(tail),len(chunk),b'JSON')+chunk+tail)
    return check(destination)

