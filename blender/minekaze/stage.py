"""Studio: concrete floor, softboxes, tracking camera."""
import bpy, math
from mathutils import Vector as V
def setup():
    sc = bpy.context.scene
    me = bpy.data.meshes.new('floor'); n_=96            # seamless cyclorama: disc + swept wall
    prof=[(17,0)]+[(17+5*math.sin(a),5-5*math.cos(a)) for a in [i*math.pi/24 for i in range(1,13)]]+[(22,16)]
    vs=[(r*math.cos(i*math.tau/n_),r*math.sin(i*math.tau/n_),z) for r,z in prof for i in range(n_)]
    fs=[tuple(range(n_))]+[(j*n_+i,j*n_+(i+1)%n_,(j+1)*n_+(i+1)%n_,(j+1)*n_+i) for j in range(len(prof)-1) for i in range(n_)]
    me.from_pydata(vs,[],fs); me.polygons.foreach_set('use_smooth',[False]+[True]*(len(fs)-1)); fl = bpy.data.objects.new('floor',me); sc.collection.objects.link(fl)
    m = bpy.data.materials.new('concrete'); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; b=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    tc=n.new('ShaderNodeTexCoord')
    def nz(s,d):
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=s; t.inputs['Detail'].default_value=d; l.new(tc.outputs['Object'],t.inputs['Vector']); return t
    def rp(t,a,z,lo,hi):
        r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=a; r.inputs[2].default_value=z; r.inputs[3].default_value=lo; r.inputs[4].default_value=hi; l.new(t.outputs[0],r.inputs[0]); return r
    c=n.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].color=(.035,.038,.042,1); c.color_ramp.elements[1].color=(.105,.108,.11,1)
    c.color_ramp.elements[0].position=.3; c.color_ramp.elements[1].position=.72
    l.new(nz(.9,12).outputs[0],c.inputs[0]); 
    br=n.new('ShaderNodeTexBrick'); br.offset=0; br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=3; br.inputs['Row Height'].default_value=3; br.inputs['Mortar Size'].default_value=.012
    for k,v in (('Color1',(1,1,1,1)),('Color2',(.86,.86,.86,1)),('Mortar',(.12,.12,.12,1))): br.inputs[k].default_value=v
    l.new(tc.outputs['Object'],br.inputs['Vector'])
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; ci=[i for i in x.inputs if i.type=='RGBA']
    l.new(c.outputs[0],ci[0]); l.new(br.outputs[0],ci[1]); 
    ln=n.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; l.new(tc.outputs['Object'],ln.inputs[0])      # fade detail to flat grey
    fr=n.new('ShaderNodeMapRange'); fr.interpolation_type='SMOOTHSTEP'; fr.inputs[1].default_value=6; fr.inputs[2].default_value=15; l.new(ln.outputs['Value'],fr.inputs[0])
    y=n.new('ShaderNodeMix'); y.data_type='RGBA'; l.new(fr.outputs[0],y.inputs[0]); yi=[i for i in y.inputs if i.type=='RGBA']
    l.new(next(o for o in x.outputs if o.type=='RGBA'),yi[0]); yi[1].default_value=(.06,.066,.073,1); l.new(next(o for o in y.outputs if o.type=='RGBA'),b.inputs['Base Color'])
    ad=n.new('ShaderNodeMath'); ad.use_clamp=True; l.new(rp(nz(.55,8),.42,.6,.18,.5).outputs[0],ad.inputs[0]); l.new(fr.outputs[0],ad.inputs[1]); l.new(ad.outputs[0],b.inputs['Roughness'])
    bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; bp.inputs['Distance'].default_value=.01; l.new(nz(28,6).outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal'])
    me.materials.append(m)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND')
    bg.inputs[0].default_value=(.045,.055,.07,1); bg.inputs[1].default_value=1.
    piv=bpy.data.objects.new('stage_pivot',None); sc.collection.objects.link(piv)
    def area(name,loc,to,size,power,col):
        d=bpy.data.lights.new(name,'AREA'); d.shape='RECTANGLE'; d.size,d.size_y=size; d.energy=power; d.color=col
        o=bpy.data.objects.new(name,d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.parent=piv; o.visible_camera=False
    area('key',(4.5,6.5,7),(0,0,1.7),(4,3),1500,(1,.95,.88)); area('fill',(6,-7,3.5),(0,0,1.7),(4,4),420,(.72,.85,1))
    area('rim',(-7,-3.5,5.5),(0,0,2),(1.6,5),1500,(.62,.82,1)); area('top',(0,0,8.5),(0,0,0),(7,1.6),700,(1,1,1)); area('front',(9,1,3),(1,0,2),(1.2,3.5),260,(1,1,1))
    for i in range(6):                               # wash on the backdrop
        a=i*math.tau/6; area(f'wash{i}',(11*math.cos(a),11*math.sin(a),9.5),(20*math.cos(a),20*math.sin(a),2.5),(7,2),420,(.45,.68,.85))
    t=bpy.data.objects.new('cam_target',None); sc.collection.objects.link(t); t.location=(.35,0,1.75)
    cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); sc.collection.objects.link(cam); sc.camera=cam; cam.location=(6.6,6.2,2.3); cd.lens=50
    c=cam.constraints.new('TRACK_TO'); c.target=t; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
    cd.dof.use_dof=True; cd.dof.focus_object=t; cd.dof.aperture_fstop=4
    r=sc.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y=1280,720; r.fps=24; sc.cycles.samples=48; sc.cycles.use_denoising=True
    sc.cycles.max_bounces=6; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=.03; r.use_persistent_data=True
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.35
