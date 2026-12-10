import bpy,math
from mathutils import Vector,Matrix
from .geom import active,mod

def skeleton(name,rows):
    data=bpy.data.armatures.new(name);o=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(o);active(o);o.show_in_front=True
    bpy.ops.object.mode_set(mode='EDIT')
    for key,head,tail,parent in rows:
        b=data.edit_bones.new(key);b.head=head;b.tail=tail
        if parent:b.parent=data.edit_bones[parent]
        if abs((Vector(tail)-Vector(head)).normalized().x)<.999:b.align_roll(Vector((1,0,0)))
    bpy.ops.object.mode_set(mode='OBJECT');return o

def align(rig,bone,head,tail):
    active(rig);bpy.ops.object.mode_set(mode='EDIT')
    try:
        b=rig.data.edit_bones[bone];b.head=head;b.tail=tail
    finally:bpy.ops.object.mode_set(mode='OBJECT')

def weights(o,ids,mix):
    if not mix or min(mix.values())<0 or sum(mix.values())<=0:raise ValueError('expected positive weights')
    ids=list(ids)
    for g in o.vertex_groups:g.remove(ids)
    for name,w in mix.items():
        g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);g.add(ids,w/sum(mix.values()),'REPLACE')

def skin(o,rig,rule=None):
    if rule is None:
        active(rig);o.select_set(True);bpy.ops.object.parent_set(type='ARMATURE_AUTO');return o
    bpy.context.view_layer.update();mw=o.matrix_world.copy();o.parent=rig;o.matrix_world=mw
    buckets={}
    for v in o.data.vertices:
        mix=rule(mw@v.co) if callable(rule) else {rule:1}
        buckets.setdefault(tuple(mix.items()),[]).append(v.index)
    for items,ids in buckets.items():weights(o,ids,dict(items))
    return mod(o,'ARMATURE',object=rig)

def transfer(src,dst):
    for g in src.vertex_groups:
        if not dst.vertex_groups.get(g.name):dst.vertex_groups.new(name=g.name)
    return mod(dst,'DATA_TRANSFER',True,object=src,use_vert_data=True,data_types_verts={'VGROUP_WEIGHTS'},vert_mapping='POLYINTERP_NEAREST',layers_vgroup_select_src='ALL',layers_vgroup_select_dst='NAME')

def pivot(name,point,parts,parent=None):
    bpy.context.view_layer.update()
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o);o.location=point
    bpy.context.view_layer.update()
    for obj,p in [(o,parent)]+[(q,o) for q in parts]:
        if p:
            mw=obj.matrix_world.copy();obj.parent=p;obj.matrix_world=mw
    return o

def constrain(obj,kind,**kw):
    c=obj.constraints.new(kind)
    for k,v in kw.items():setattr(c,k,v)
    return c

def rotate(b,xyz,frame=None):
    """Rotation delta expressed in armature axes, independent of bone roll."""
    r=b.bone.matrix_local.to_3x3()
    from mathutils import Euler
    b.rotation_mode='QUATERNION';b.rotation_quaternion=(r.inverted()@Euler(xyz).to_matrix()@r).to_quaternion()
    if frame is not None:b.keyframe_insert('rotation_quaternion',frame=frame)

def spread(rig,names,down=0):
    """Set upper limbs toward horizontal or down by degrees in XZ."""
    for key,side in names.items():
        b=rig.pose.bones[key];a=math.radians(down)
        q=b.vector.rotation_difference(Vector((side*math.cos(a),0,-math.sin(a))))
        b.matrix=Matrix.Translation(b.head)@q.to_matrix().to_4x4()@Matrix.Translation(-b.head)@b.matrix
        bpy.context.view_layer.update()

def action(o,name):
    a=bpy.data.actions.new(name);a.use_fake_user=True;o.animation_data_create().action=a;return a

def retarget(src,dst,mapping,frames,name):
    """Bake rest-relative local rotations in armature coordinates. Compatible hierarchies."""
    a=action(dst,name)
    for f in frames:
        bpy.context.scene.frame_set(f)
        for k,v in mapping.items():
            p=src.pose.bones[k];r=p.bone.matrix_local.to_3x3()
            rotate(dst.pose.bones[v],(r@p.matrix_basis.to_quaternion().to_matrix()@r.inverted()).to_euler(),f)
    return a

def trajectory(obj,frames,bone=None):
    s=bpy.context.scene;old=s.frame_current;out=[]
    try:
        for f in frames:
            s.frame_set(f);m=obj.matrix_world.copy()
            if bone:m=m@obj.pose.bones[bone].matrix
            out.append(dict(frame=f,seconds=(f-s.frame_start)*s.render.fps_base/s.render.fps,position=list(m.translation),rotation=list(m.to_quaternion()),scale=list(m.to_scale())))
    finally:s.frame_set(old)
    return out

def deformation(o,frames):
    """Report worst evaluated edge stretch versus undeformed mesh. Requires constant indexing."""
    s=bpy.context.scene;old=s.frame_current;out={}
    def lengths(m):return [(m.vertices[e.vertices[0]].co-m.vertices[e.vertices[1]].co).length for e in m.edges]
    base=lengths(o.data)
    try:
        for f in frames:
            s.frame_set(f);m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            now=lengths(m);out[f]=max(((a/b,i) for i,(a,b) in enumerate(zip(now,base,strict=True)) if b>1e-8),default=None)
    finally:s.frame_set(old)
    return out
