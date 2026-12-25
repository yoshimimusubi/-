"""Lateral-sequence walk (LH-LF-RH-RF, 25% phase, duty .75: always three feet down) + stop / look / crouch / stretch."""
import bpy, math
from mathutils import Vector as V, Quaternion as Q
STRIDE, DUTY, CYC = 1.24, .75, 44
PH = dict(HL=0., FL=.75, HR=.5, FR=.25)          # touchdown order HL -> FL -> HR -> FR
CENTER = dict(H=.02, F=.14)
sm = lambda x: (lambda x: x*x*(3-2*x))(min(1, max(0, x)))
bump = lambda f,a,b,c,d: sm((f-a)/(b-a))*(1-sm((f-c)/(d-c)))
def rot(rig, name, pitch=0, yaw=0, roll=0):
    """degrees about world axes: pitch +: nose down, yaw +: left, roll about X"""
    pb = rig.pose.bones[name]; r = pb.bone.matrix_local.to_quaternion()
    w = Q((0,0,1), math.radians(yaw)) @ Q((0,1,0), math.radians(pitch)) @ Q((1,0,0), math.radians(roll))
    pb.rotation_quaternion = r.inverted() @ w @ r
def loc(rig, name, v):
    pb = rig.pose.bones[name]; pb.location = pb.bone.matrix_local.to_quaternion().inverted() @ V(v)
def foot(phi, k):
    """foot offset relative to the moving body, lift, heel roll (deg)"""
    p = (phi + PH[k]) % 1; h = STRIDE*DUTY/2
    if p < DUTY:
        u = p/DUTY; return h-2*h*u, 0., 34*sm((u-.72)/.28), 0.
    u = (p-DUTY)/(1-DUTY); e = sm(u)
    # leave with the stance slope so that the foot never skids
    toe = 42*math.sin(math.pi*min(1, u*1.12)); r = math.radians(toe)
    clear = max(0, .52*math.sin(r)-.17*(1-math.cos(r)))          # keep the toe tips above ground
    return -h+2*h*e, .15*math.sin(math.pi*u)**1.2+clear, 34*(1-sm(u/.75)), toe
def pose(rig, phi, walk=1., f=0, look=0., tilt=0., crouch=0., stretch=0., jaw=0.):
    c = lambda m, o=0.: math.cos(math.tau*(phi*m+o))
    a = walk
    px = 0
    loc(rig, 'body', (px-.10*crouch-.30*stretch, .035*a*c(1,.62), -.10-.022*a*c(2,.1)-.34*crouch-.16*stretch+.012*math.sin(f*.09)*(1-a)))
    rot(rig, 'body', 1.0*a*c(2,.3)+9*stretch, 0, 1.3*a*c(1,.62))
    rot(rig, 'chest', 1.2*a*c(2,.05)+7*stretch, 3.0*a*c(1,.12), 0); rot(rig, 'pelvis', -1.2*a*c(2,.3)+3*stretch, -3.2*a*c(1,.12), 2.2*a*c(1,.37))
    rot(rig, 'waist', 0, 0, 1*a*c(1,.4))
    rot(rig, 'neck', 5*a+2*a*c(2,.35)-13*stretch+10*crouch, look*.45-2*a*c(1,.12), 0)
    rot(rig, 'head', -4*a-2.2*a*c(2,.45)-8*stretch-14*crouch, look*.55-1.4*a*c(1,.12), tilt); rot(rig, 'jaw', jaw*20)
    for i in range(9):
        k = i+1; rot(rig, f'tail{k}', (1.6*c(2,-.06*i)*a)-3.2*stretch+2*crouch+.9*math.sin(f*.05-i*.4)*(1-a), (4.2*c(1,.1-.07*i))*a+(1-a)*3.6*math.sin(f*.075-i*.5))
    for s, S in ((1,'L'),(-1,'R')):
        tw = 16*math.exp(-((f-(150 if s>0 else 158))/3.2)**2)+12*math.exp(-((f-206)/4)**2)
        rot(rig, 'ear_'+S, 3*a*c(2,.2)+tw*.4, tw*s)
    for k in PH:
        x, z, hr, toe = foot(phi, k); sw = rig.pose.bones
        # rear legs roll about the ball; pawing during stretch
        loc(rig, 'foot_'+k, (x+CENTER[k[0]], 0, z)); rot(rig, 'foot_'+k, toe); rot(rig, 'heel_'+k, hr)
        if k[0] == 'F': rot(rig, 'scapula_'+k, -13*(x/(STRIDE*DUTY/2))+7*stretch)
def key(rig, f):
    for n in ['root','body','chest','waist','pelvis','neck','head','jaw','ear_L','ear_R']+[f'tail{i}' for i in range(1,10)]+[p+k for k in PH for p in ('foot_','heel_')]+['scapula_FL','scapula_FR']:
        b = rig.pose.bones[n]
        if n in ('root','body') or n[:4]=='foot': b.keyframe_insert('location', frame=f)
        if n!='root': b.keyframe_insert('rotation_quaternion', frame=f)
N = 240; PHI_END = 3.0                 # stops at a touchdown, so all four feet are planted
def progress(f):
    """phase: constant speed, then a smooth stop"""
    T, D = 104, 0; v = 1/CYC; f1 = PHI_END/v-24          # decel over 48 frames covers 24 frames' worth
    f0 = f+16                                             # start already walking
    if f0 <= f1: return f0*v
    u = min(1, (f0-f1)/48); return (f1+48*(u-u*u/2))*v
def bake(rig):
    sc = bpy.context.scene; rig.animation_data_create()
    act = bpy.data.actions.new('Walk_Cycle'); act.use_fake_user = True; rig.animation_data.action = act
    for f in range(CYC+1): pose(rig, f/CYC); loc(rig, 'root', (0,0,0)); key(rig, f+1)
    # in place; root carries no travel - add STRIDE m per 44 frames to walk forward
    act = bpy.data.actions.new('Showcase'); act.use_fake_user = True; rig.animation_data.action = act
    cam, tgt, piv = (bpy.data.objects[n] for n in ('cam','cam_target','stage_pivot'))
    for f in range(1, N+1):
        phi = progress(f); x = (phi-PHI_END)*STRIDE
        a = 1-sm((f-92)/28)
        look = 30*bump(f,122,136,150,164)-34*bump(f,154,170,186,200)
        pose(rig, phi, a, f, look, 9*bump(f,130,140,150,160), bump(f,186,202,206,216)*.75, 0, bump(f,208,216,226,236)*.9)
        if f > 200: rot(rig, 'neck', -9*bump(f,206,216,228,240), 0)
        loc(rig, 'root', (x,0,0)); key(rig, f)
        ang = math.radians(16+62*sm((f-1)/239)); d = 12.2-1.6*sm((f-90)/110)
        tgt.location = (x-.42+.42*sm((f-110)/80), 0, 1.62+.16*sm((f-110)/80)); cam.location = (x+.4+d*math.cos(ang)*1.0, d*math.sin(ang), 1.35+.75*sm((f-40)/150)); piv.location = (x,0,0)
        for o in (tgt,cam,piv): o.keyframe_insert('location', frame=f)
    sc.frame_start, sc.frame_end = 1, N; sc.frame_set(1)
