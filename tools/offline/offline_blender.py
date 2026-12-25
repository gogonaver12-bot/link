"""Blender entrypoint adapted from the project's previous render/run.py.
Uses original scene setup/pose only; fails at the first broken frame, supports resume.
"""
import bpy, importlib, json, os, sys
from pathlib import Path
job=json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text(encoding="utf-8"))
root=Path(job["root"]);out=Path(job["out"]);ep=job["ep"]
sys.path[:0]=[str(root/"scenes"),str(root/"engine")]
tl=json.loads((root/"scenes"/f"{ep}.json").read_text(encoding="utf-8"))
shots=tl["shots"];mod=importlib.import_module(ep);cur=None
for f in job["frames"]:
    k=next(i for i,(a,b) in enumerate(shots) if a<=f<b)
    if cur!=k:
        bpy.ops.wm.read_factory_settings(use_empty=True);mod.setup(k);cur=k
    scene=bpy.context.scene
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=job["samples"];scene.cycles.use_adaptive_sampling=True;scene.cycles.use_denoising=job["denoise"]
    scene.render.resolution_x=job["width"];scene.render.resolution_y=job["height"];scene.render.resolution_percentage=100
    scene.render.use_persistent_data=True;scene.render.image_settings.file_format="PNG"
    scene.frame_set(f-shots[k][0]);mod.pose(k,f-shots[k][0],shots[k][1]-shots[k][0],tl["fps"]);bpy.context.view_layer.update()
    tmp=out/f"{f:05d}.tmp.png";scene.render.filepath=str(tmp);bpy.ops.render.render(write_still=True)
    os.replace(tmp,out/f"{f:05d}.png")
    print("OK",f,flush=True)
