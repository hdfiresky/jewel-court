"""Independent deterministic contact regression."""
import sys,bpy,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from forge import contact as C,diagnose as X,geom as G,studio as S,view,io3d,paint
G.clear()
O=D/'validation'/'contact'
O.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
stone=paint.material('clay','729cbe')
amber=paint.material('shell','ec984b')
a=G.box('Block',(0,0,0),(2,2,2),stone)
b=G.box('Insert',(.96,-.17,.1),(.54,.88,.72),amber)
stud=G.box('Mount',(-.98,0,0),(.4,.42,.36),amber)
fold=G.mesh('Fold',[(2,-1,0),(4,-1,0),(3,1,0),(3,-.5,-.7),(3,.64,.6),(3,.7,-.5)],[(0,1,2),(3,4,5)],stone)
body=G.box('Form',(6,0,0),(2,2,1),stone)
cloth=G.surface('Fabric',lambda u,v:(6+1.6*(u-.5),1.6*(v-.5),.39+.72*((u-.5)**2+(v-.5)**2)),16,16,amber)
slider=G.box('Slide',(9,0,0),(.5,.6,.8),amber)
track=G.box('Track',(9,0,0),(1,1,1),stone)
for f,x in [(1,7.95),(9,8.57),(17,7.95)]:
    slider.location.x=x
    slider.keyframe_insert('location',frame=f)
s.frame_set(1)
cfg=S.setup()
io3d.save(O/'fixture.blend')
def test(o,t):return C.inspect(o,t,gap=.025 if o!=t else 0)
assert C.inspect(stud,a)['contacts']
ignored=C.inspect(stud,a,exclude=[('Block','Mount')])
assert ignored['excluded'] and not ignored['contacts']
assert C.inspect(stud,a,ignore=lambda x,y:True,proximity=False)['ignored']
guard=[tuple(v.co) for v in stud.data.vertices]
inner=G.box('Inside',(0,0,0),(.2,.2,.2),None)
contained=C.inspect(a,inner,reverse=True)
assert contained['samples'][1]['contained'] and not contained['contacts']
inner.location.x=1.11
bpy.context.view_layer.update()
near=C.inspect(inner,a,gap=.02)
assert not near['contacts'] and len(near['samples'][0]['issues'])==4
bpy.data.objects.remove(inner,do_unlink=True)
rows=[]
data=dict(excluded=ignored,contained=contained,near=near)
def verify(o,t,ids,deltas,limit,az,el):
    start=test(o,t)
    print(o.name,C.summary(start),flush=True)
    assert start['counts'].get('cross',0)>0 and start['contacts'][0]['a']['vertices']
    if o==t:assert {start['contacts'][0][k]['face'] for k in ('a','b')}=={0,1}
    cam=X.focus(start,(512,384),1.65,az=az,el=el,minimum=1.4)
    def draw(r,name):
        im=X.panel(O/(o.name+name+'.png'),cam,cfg,report=r,wire=True,xray=True,alpha=63)
        rows.append((o.name+' / '+name+'    '+str(len(r['contacts']))+' triangle pairs',im))
    draw(start,'before')
    original=[tuple(v.co) for v in o.data.vertices]
    def checks():return [test(o,t)]
    preview=C.trial(o,deltas,ids,limit,checks)
    assert original==[tuple(v.co) for v in o.data.vertices]
    result=C.trial(o,deltas,ids,limit,checks,commit=True)
    data[o.name]=result
    end=test(o,t)
    print('result',result['committed'],C.summary(end),len(result['introduced']),flush=True)
    assert result['committed'] and not end['contacts'] and not any(g['issues'] for g in end['samples'])
    assert result['edit']['maximum']<=limit+1e-6
    assert all(original[v.index]==tuple(v.co) for v in o.data.vertices if v.index not in ids)
    draw(end,'after')
    if o==cloth:
        X.panel(O/'cut.png',cam,cfg,report=end,section=(1,0,1),wire=True)
        X.panel(O/'influence.png',cam,cfg,objects=[cloth],heat={o.name:{i:d[2]/.15 for i,d in deltas.items()}})
ids=[v.index for v in b.data.vertices if v.co.x<0]
verify(b,a,ids,{i:(.35,0,0) for i in ids},.35,39,19)
verify(fold,fold,[3,4,5],{i:(0,0,.85) for i in range(6)},.88,44,32)
ds=C.fit(cloth,body,range(len(cloth.data.vertices)),.035)
verify(cloth,body,list(ds),ds,.15,23,19)
assert [tuple(v.co) for v in stud.data.vertices]==guard
def animation():return list(C.timeline([(slider,track)],[1,9,17]))
data['animation_before']=animation()
assert [bool(q['reports'][0]['contacts']) for q in data['animation_before']]==[False,True,False]
s.frame_set(9)
h=data['animation_before'][1]['reports'][0]
cam=X.focus(h,az=22,el=18,minimum=1.6)
X.panel(O/'frame9.png',cam,cfg,report=h,xray=True)
slider.location.x=8.12
slider.keyframe_insert('location',frame=9)
data['animation_after']=animation()
assert not any(q['reports'][0]['contacts'] for q in data['animation_after'])
assert s.frame_current==9
s.frame_set(1)
# Roll back a new defect against another monitored component.
bad=C.trial(b,{i:(-.1,0,0) for i in ids},ids,.1,lambda:[C.inspect(b,a)],commit=True)
assert bad['introduced'] and not bad['committed'] and not C.inspect(b,a)['contacts']
data['rollback']=bad
io3d.save(O/'corrected.blend')
view.sheet(O/'pairs.png',rows,2)
(O/'tests.json').write_text(json.dumps(data,indent=2))
print('PASS contact')
