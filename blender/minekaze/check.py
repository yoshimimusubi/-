"""Numeric QA: IK reach, stance-foot skating, floor penetration, walk-loop closure."""
import bpy,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import animate as A
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'minekaze.blend'))
sc=bpy.context.scene; rig=bpy.data.objects['MINEKAZE_rig']; pb=rig.pose.bones; ik=skate=0; low=9; plant=9; prev={}; pist=9
paws=[o for o in bpy.data.objects if o.parent_type=='BONE' and o.parent_bone.startswith('paw_')]
P=[b.name[4:] for b in pb if b.name.startswith('cyl_')]
for f in range(1,241):
    sc.frame_set(f); phi=A.progress(f); down=0
    for k in A.PH:
        e=(pb['lower_'+k].tail-pb['goal_'+k].head).length
        if e>ik: ik,wi=e,(f,k)
        w=pb['foot_'+k].head.copy(); st=A.foot(phi,k)[1]==0; down+=st
        if st and prev.get(k): skate=max(skate,(w-prev[k]).length)
        prev[k]=w if st else None
    plant=min(plant,down)
    if f%4==0: low=min(low,min((o.matrix_world@v.co).z for o in paws for v in o.data.vertices))
    for n in P:
        L=(pb['A_'+n].head-pb['B_'+n].head).length/(rig.data.bones['A_'+n].head_local-rig.data.bones['B_'+n].head_local).length
        if f==1: globals().setdefault('R',{})
        a,b=R.get(n,(9,0)); R[n]=(min(a,L),max(b,L))
print(f'IK max gap {ik*1000:.2f} mm at {wi} | stance skate {skate*1000:.3f} mm/frame | lowest paw z {low*1000:.1f} mm | min feet down {plant}')
print('piston stroke ratio beyond .585-1.23:',{n:(round(a,2),round(b,2)) for n,(a,b) in R.items() if a<.585 or b>1.23})
rig.animation_data.action=bpy.data.actions['Walk_Cycle']; rig.animation_data.action_slot=bpy.data.actions['Walk_Cycle'].slots[0]
def snap(f): sc.frame_set(f); return [b.matrix.copy() for b in pb]
a,b=snap(1),snap(A.CYC+1); print('loop closure max',max((x.translation-y.translation).length for x,y in zip(a,b)))
