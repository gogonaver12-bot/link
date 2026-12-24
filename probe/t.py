import bpy, time
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=24; s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'
s.render.resolution_x=720; s.render.resolution_y=1280
o=bpy.data.objects['Cube']; m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value=0.6; b.inputs['Base Color'].default_value=(.8,.1,.1,1); o.data.materials.clear(); o.data.materials.append(m)
o.modifiers.new('s','SUBSURF').render_levels=5
for i in range(2):
    s.render.filepath=f'/tmp/f{i}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print('FRAME',i,round(time.time()-t,2),'s')
