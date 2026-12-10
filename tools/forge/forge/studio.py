"""Cycles stills, locked framing, action selection and reusable master frames. Blender 4.3."""
import bpy,math,json,time,subprocess,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from PIL import Image,ImageFilter
from . import view,io3d,geom

PRESETS={'diagnostic':dict(size=(512,512),samples=4,aa=1,denoise=False),
         'preview':dict(size=(800,960),samples=14,aa=1,denoise='median'),
         'showcase':dict(size=(1536,1920),samples=64,aa=1,denoise='median')}

def load(path):
    if Path(path).suffix.lower()!='.blend':geom.clear()
    io3d.load(path)
    return inventory()

def clips():
    """Named track -> owners and strips, as created by Blender 4.3 glTF import."""
    result={}
    for obj in [*bpy.context.scene.objects,*bpy.data.shape_keys]:
        if not obj.animation_data:continue
        for track in obj.animation_data.nla_tracks:
            result.setdefault(track.name,[]).append((obj,track))
    return result

def play_clip(name):
    """Select a whole imported clip across objects and morphs. Retain strip timing."""
    groups=clips()
    if name not in groups:raise KeyError(name)
    targets={o for o,t in groups[name]}
    related={o for tracks in groups.values() for o,t in tracks}
    for owner in related:
        ad=owner.animation_data
        ad.action=None
        ad.use_nla=True
        for track in ad.nla_tracks:
            track.is_solo=False
            track.mute=track.name!=name
        if owner not in targets and isinstance(owner,bpy.types.Key):
            for key in list(owner.key_blocks)[1:]:key.value=0
    bpy.context.view_layer.update()
    strips=[st for o,t in groups[name] for st in t.strips]
    return [min(st.frame_start for st in strips),max(st.frame_end for st in strips)]

def inventory():
    s=bpy.context.scene
    return dict(clips={k:[o.name for o,t in v] for k,v in clips().items()},objects={o.name:o.type for o in s.objects},armatures={o.name:list(o.data.bones.keys()) for o in s.objects if o.type=='ARMATURE'},
                actions={a.name:dict(range=list(a.frame_range),owner=a.id_root) for a in bpy.data.actions},
                active={x.name:x.animation_data.action.name for x in [*s.objects,*bpy.data.shape_keys] if x.animation_data and x.animation_data.action},
                fps=s.render.fps/s.render.fps_base)

def play(name,owner=None):
    """Explicit owner for ambiguous assets. Grouped mechanical actions can be left active."""
    if not owner and name in clips():return play_clip(name)
    a=bpy.data.actions[name]
    if owner is None:
        candidates=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' and
                    any('pose.bones' in c.data_path for c in a.fcurves)]
        if len(candidates)!=1:raise ValueError('specify owner object or Key datablock')
        owner=candidates[0]
    owner.animation_data_create().action=a
    bpy.context.view_layer.update()
    return list(a.frame_range)

def playback():
    result=inventory()['active']
    for name,rows in clips().items():
        for o,track in rows:
            if not track.mute and o.animation_data.use_nla:
                result['NLA.'+o.name+'.'+name]=[st.action.name for st in track.strips if st.action]
    return result

def at(f):
    bpy.context.scene.frame_set(math.floor(f),subframe=f-math.floor(f))

def points(objects=None,region=None):
    dg=bpy.context.evaluated_depsgraph_get()
    for o in (objects if objects is not None else bpy.context.scene.objects):
        if o.hide_render or o.type not in {'MESH','CURVE','FONT','SURFACE','VOLUME'}:continue
        e=o.evaluated_get(dg)
        if region is not None:
            if o.name not in region:continue
            for i in region[o.name]:yield e.matrix_world@e.data.vertices[i].co
        else:
            for v in e.bound_box:yield e.matrix_world@Vector(v)

def frame(objects=None,region=None,frames=None,az=0,el=0,size=(512,512),persp=0,pad=1.12,orbit=False,xyz=None):
    """Vertical span from projected evaluated bounds. xyz is an optional world point cloud."""
    s=bpy.context.scene
    old=s.frame_current+s.frame_subframe
    pts=list(map(Vector,xyz)) if xyz is not None else []
    if xyz is None:
        try:
            for f in frames if frames is not None else [old]:
                at(f)
                pts.extend(points(objects,region))
        finally:at(old)
    if not pts:raise ValueError('empty camera target')
    a,b=map(math.radians,(az,el))
    d=Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
    R=(-d).to_track_quat('-Z','Y').to_matrix()
    v=[R.transposed()@p for p in pts]
    lo,hi=[Vector(list(map(fn,zip(*v)))) for fn in (min,max)]
    c=(hi+lo)*.5
    ratio=size[1]/size[0]
    if orbit:
        radius=max((p-c).length for p in v)
        span=radius*(2*max(ratio,1)*pad+24/(persp or 1) if persp else 2*max(ratio,1)*pad)
    else:
        span=max(2*max(abs(p.x-c.x)*ratio,abs(p.y-c.y))*pad+((p.z-c.z)*24/persp if persp else 0) for p in v)
    return dict(center=list(R@c),span=max(span,1e-4),size=size,az=az,el=el,persp=persp)

def setup(preset='diagnostic',scale=None,angle=0,exposure=0,power=1,lights=True,**overrides):
    """Run in a working preview scene. Creates its own camera. Does not save the scene."""
    cfg=PRESETS[preset]|overrides
    s=bpy.context.scene
    if not s.camera or not s.camera.get('forge_preview'):
        s.camera=bpy.data.objects.new('ForgePreview',bpy.data.cameras.new('ForgePreview'))
        s.collection.objects.link(s.camera)
        s.camera['forge_preview']=True
    s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
    s.render.use_border=False
    s.render.use_compositing=False
    s.render.use_sequencer=False
    if lights:
        pts=list(points())
        lo,hi=[Vector(list(map(fn,zip(*pts)))) for fn in (min,max)]
        scale=scale or max(max(hi-lo)/1.83,.001)
        for o in s.objects:
            if o.type=='LIGHT':o.hide_render=True
        s.world=bpy.data.worlds.new('ForgeAmbient')
        view.studio(scale,angle)
        for i in range(4):
            l=bpy.data.objects['Studio.%d'%i]
            l.hide_render=False
            l.location+=(hi+lo)*.5-Vector((0,0,.915*scale))
            l.data.energy*=power
    s.render.engine='CYCLES'
    s.cycles.use_denoising=cfg['denoise'] in (True,'cycles')
    s.cycles.use_animated_seed=False
    s.cycles.seed=11
    s.render.film_transparent=True
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.view_settings.exposure=exposure
    s.render.image_settings.compression=15
    return dict(preset=preset,angle=angle,scale=scale,power=power,lights=lights,exposure=exposure,**cfg)

def guided(im,radius=3,noise=13):
    """Spatial smoothing using the local luminance variance. No generative detail."""
    import numpy as np
    rgb=im.convert('RGB')
    guide=np.asarray(rgb.convert('L'),dtype=np.float32)
    def mean(a):
        k=2*radius+1
        for axis in (0,1):
            pad=[(0,0)]*a.ndim
            pad[axis]=(radius+1,radius)
            b=np.pad(a,pad,mode='reflect').cumsum(axis=axis,dtype=np.float64)
            a=(b[k:]-b[:-k] if axis==0 else b[:,k:]-b[:,:-k])/k
        return a
    var=np.maximum(0,mean(guide*guide)-mean(guide)**2)
    weight=var/(var+noise**2)
    colors=np.asarray(rgb,dtype=np.float32)
    result=mean(weight)[:,:,None]*colors+mean((1-weight)[:,:,None]*mean(colors))
    out=Image.fromarray(np.uint8(np.clip(result+.5,0,255)))
    if im.mode=='RGBA':out.putalpha(im.getchannel('A'))
    return out

def still(path,cam,cfg,*,only=None,hidden=(),background='gradient',position=None,meta=True):
    path=Path(path).resolve()
    path.parent.mkdir(exist_ok=True,parents=True)
    s=bpy.context.scene
    t=time.monotonic()
    size=tuple(map(int,cam.get('size',cfg['size'])))
    aa=int(cfg['aa'])
    if aa<1:raise ValueError('aa must be >= 1')
    c=view.camera(**(cam|dict(size=tuple(n*aa for n in size))))
    if position is not None:
        c.location=position
        c.rotation_euler=(Vector(cam['center'])-c.location).to_track_quat('-Z','Y').to_euler()
    s.cycles.samples=cfg['samples']
    s.render.filepath=str(path)
    saved={}
    try:
        for o in s.objects:
            if o.type in {'MESH','CURVE','SURFACE','FONT','VOLUME'} and (o in hidden or only is not None and o not in only):
                saved[o]=o.hide_render
                o.hide_render=True
        bpy.ops.render.render(write_still=True)
        im=Image.open(path).convert('RGBA')
        if background=='gradient':im=view.backdrop(im)
        elif background is not None:
            base=Image.new('RGB',im.size,background)
            base.paste(im,mask=im.getchannel('A'))
            im=base
        if cfg['denoise']=='median':
            im=Image.blend(im,im.filter(ImageFilter.MedianFilter(3)),.68)
        if cfg['denoise']=='guided':
            im=guided(Image.blend(im,im.filter(ImageFilter.MedianFilter(3)),.62))
        if aa>1:im=im.resize(size,Image.Resampling.LANCZOS)
        im.save(path,compress_level=2)
        s.render.resolution_x,s.render.resolution_y=size
        if meta:
            info=dict(camera=cam|dict(size=size),position=position,settings=cfg,image=path.name,
                      matrix_world=list(map(list,c.matrix_world)),seconds=time.monotonic()-t,background=background,
                      frame=s.frame_current+s.frame_subframe,hidden=[o.name for o in s.objects if o.hide_render],
                      actions=playback())
            path.with_suffix('.json').write_text(json.dumps(info,indent=2))
        return im
    finally:
        for o,h in saved.items():o.hide_render=h

def views(folder,cam,cfg,angles=(0,45,90,180),**kwargs):
    return [still(Path(folder)/f'view_{a}.png',cam|dict(az=a),cfg,**kwargs) for a in angles]

def timing(start,end,fps,seconds=None):
    """Half-open source frame interval. Match the source clock unless retiming explicitly."""
    s=bpy.context.scene
    n=max(1,round((seconds or (end-start)*s.render.fps_base/s.render.fps)*fps))
    return [start+(end-start)*i/n for i in range(n)]

def encode(folder,fps,formats=('mp4','gif'),gif_side=1080,gif_fps=24,crf=17,colors=256):
    folder=Path(folder)
    n=len(list(folder.glob('master_??????.png')))
    inp=['ffmpeg','-v','error','-y','-filter_complex_threads','2','-framerate',str(fps),'-i',str(folder/'master_%06d.png')]
    w,h=Image.open(folder/'master_000000.png').size
    results={}
    for fmt in formats:
        p=folder/('preview.'+fmt)
        if fmt=='mp4':
            args=['-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-threads','6','-preset','medium','-crf',str(crf),'-pix_fmt','yuv420p','-movflags','+faststart']
        elif fmt=='gif':
            ratio=min(1,gif_side/max(w,h))
            filters=f"fps={min(fps,gif_fps)},scale={round(w*ratio)}:{round(h*ratio)}:flags=lanczos,split[a][b];[a]palettegen=max_colors={colors}:stats_mode=full:reserve_transparent=0[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
            args=['-filter_complex',filters,'-loop','0','-gifflags','+transdiff']
        else:raise ValueError(fmt)
        subprocess.run(inp+args+[str(p)],check=True)
        data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,nb_frames,avg_frame_rate,duration','-of','json',str(p)]))['streams'][0]
        if fmt=='mp4' and int(data['nb_frames'])!=n:raise ValueError('frame count')
        results[p.name]=data
    return results

def sequence(folder,frames,cam,cfg,fps=30,turn=0,motion=None,formats=('mp4','gif'),resume=None,background='gradient',**encoding):
    """motion(index, source_frame, camera_dict) returns camera dict. Change resume token after edits."""
    t=time.monotonic()
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    frames=list(frames)
    s=bpy.context.scene
    old=s.frame_current+s.frame_subframe
    spec=dict(frames=frames,cam=cam,cfg=cfg,fps=fps,turn=turn,actions=playback(),source=Path(bpy.data.filepath).name,
              background=background,revision=resume)
    fingerprint=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
    marker=folder/'fingerprint.txt'
    if marker.exists() and marker.read_text()!=fingerprint and resume:
        raise ValueError('settings changed, choose a new folder or run without resume')
    if not resume or not marker.exists():
        for p in folder.glob('master_??????.png'):p.unlink()
    marker.write_text(fingerprint)
    reused=0
    cameras=[]
    try:
        for i,f in enumerate(frames):
            c=cam|dict(az=cam.get('az',0)+turn*i/len(frames))
            if motion:c=motion(i,f,c)
            cameras.append(c)
            p=folder/f'master_{i:06}.png'
            if resume and p.exists():
                try:
                    with Image.open(p) as im:
                        if im.size!=tuple(c.get('size',cfg['size'])):raise ValueError('dimensions')
                        im.verify()
                    reused+=1
                    continue
                except (OSError,ValueError,SyntaxError):pass
            at(f)
            temp=folder/'rendering.png'
            still(temp,c,cfg,meta=False,background=background)
            temp.replace(p)
    finally:at(old)
    ix=sorted(set(round((len(frames)-1)*j/5) for j in range(6)))
    view.sheet(folder/'sheet.png',[(f'{frames[i]:.2f}',folder/f'master_{i:06}.png') for i in ix],min(3,len(ix)),(320,380))
    outputs=encode(folder,fps,formats,**encoding) if formats else {}
    report=spec|dict(outputs=outputs,count=len(frames),reused=reused,seconds=time.monotonic()-t,cameras=cameras)
    (folder/'sequence.json').write_text(json.dumps(report,indent=2))
    return report
