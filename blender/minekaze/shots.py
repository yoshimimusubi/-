import bpy,sys,math,os
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; res=int(a[1]); smp=int(a[2])
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'minekaze.blend'))
sc=bpy.context.scene; sc.render.resolution_x,sc.render.resolution_y=res,int(res*9/16); sc.cycles.samples=smp
for spec in a[3:]:      # name:frame[:camx,camy,camz:tx,ty,tz:lens]
    p=spec.split(':'); sc.frame_set(int(p[1])); cam=sc.camera; t=bpy.data.objects['cam_target']
    if len(p)>2:
        x=bpy.data.objects['stage_pivot'].location.x
        c=[float(v) for v in p[2].split(',')]; g=[float(v) for v in p[3].split(',')]
        cam.location=(c[0]+x,c[1],c[2]); t.location=(g[0]+x,g[1],g[2]); cam.data.lens=float(p[4])
    sc.render.filepath=f'{out}/{p[0]}.png'; bpy.ops.render.render(write_still=True)
