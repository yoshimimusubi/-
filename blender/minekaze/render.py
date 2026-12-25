"""python render.py -- OUTDIR START STEP [WIDTH SAMPLES THREADS]  : resumable frame render (skips existing PNGs)"""
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; st,step=int(a[1]),int(a[2]); w=int(a[3]) if len(a)>3 else 960; smp=int(a[4]) if len(a)>4 else 10
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'minekaze.blend'))
sc=bpy.context.scene; r=sc.render; r.resolution_x,r.resolution_y=w,w*9//16; sc.cycles.samples=smp; sc.cycles.max_bounces=4; sc.cycles.use_light_tree=False; sc.cycles.denoising_prefilter='FAST'; sc.cycles.denoising_quality='BALANCED'
if len(a)>5: r.threads_mode='FIXED'; r.threads=int(a[5])
for f in range(st,sc.frame_end+1,step):
    p=f'{out}/{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); r.filepath=p; bpy.ops.render.render(write_still=True)
