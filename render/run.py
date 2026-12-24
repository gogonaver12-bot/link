"""블렌더 안에서 실행. request.json: {ep, tag, mode: preview|final, shards, w, h, samples, frames: [[a,b,step],...] 또는 [n,...]}
scenes/<ep>.py 는 setup(shot_index) 와 pose(shot_index, frame) 을 가진다. scenes/<ep>.json 은 {fps, shots:[[시작프레임, 끝프레임(미포함)],...]}."""
import bpy, json, os, sys, time, traceback, importlib
R = json.load(open('render/request.json')); S = int(os.environ['SHARD']); sys.path[:0] = [os.path.abspath('scenes'), os.path.abspath('engine')]
TL = json.load(open(f"scenes/{R['ep']}.json")); SH = TL['shots']
fr = []
for x in R.get('frames') or [[0, SH[-1][1], 1]]: fr += list(range(*x)) if isinstance(x, list) else [x]
# 무거운 장면이 한 기계에 몰리지 않게: 장면별로 잘게 나눠 번갈아 맡김
mine = fr[S::R['shards']] if R['mode'] == 'preview' else [f for i, f in enumerate(fr) if (i // 6) % R['shards'] == S]
mod = importlib.import_module(R['ep']); os.makedirs('frames', exist_ok=True)
cur = None; bad = 0
for f in mine:
    k = next(i for i, (a, b) in enumerate(SH) if a <= f < b)
    try:
        if k != cur: bpy.ops.wm.read_factory_settings(use_empty=True); mod.setup(k); cur = k
        s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = R['samples']; s.cycles.use_adaptive_sampling = True
        s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.render.resolution_x = R['w']; s.render.resolution_y = R['h']; s.render.resolution_percentage = 100
        s.render.use_persistent_data = True
        s.render.image_settings.file_format = 'PNG'; s.frame_set(f - SH[k][0]); mod.pose(k, f - SH[k][0], SH[k][1] - SH[k][0], TL['fps'])
        bpy.context.view_layer.update(); s.render.filepath = os.path.abspath(f'frames/{f:05d}.png'); t = time.time(); bpy.ops.render.render(write_still=True); print('OK', f, 'shot', k, round(time.time() - t, 1), 's', flush=True)
    except Exception: bad += 1; print('ERR shot', k, 'frame', f); traceback.print_exc(); cur = None
    if bad > 6: sys.exit(1)
