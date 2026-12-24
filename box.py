import bpy, os, sys
os.makedirs('out', exist_ok=True)
print('blender', bpy.app.version_string, 'python', sys.version.split()[0])
try:
    import numpy; print('numpy', numpy.__version__)
except Exception as e: print('no numpy', e)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=1)
b = bpy.context.object.modifiers.new('b', 'BEVEL'); b.width = .05; b.segments = 3
bpy.ops.export_scene.gltf(filepath='out/box.glb', export_format='GLB', export_apply=True)
print('exported', os.path.getsize('out/box.glb'))
try:
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 8; s.cycles.use_denoising = False; bpy.context.view_layer.cycles.use_denoising = False; s.render.resolution_x = 320; s.render.resolution_y = 240
    bpy.ops.object.camera_add(location=(3, -3, 2), rotation=(1.1, 0, .785)); s.camera = bpy.context.object
    bpy.ops.object.light_add(type='SUN', rotation=(.5, .3, 0)); s.render.filepath = os.path.abspath('out/box.png'); bpy.ops.render.render(write_still=True); print('render ok')
except Exception as e: print('render fail', e)
