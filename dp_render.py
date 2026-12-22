"""SONG=노래경로(확장자 없이) EP=장면모듈 python3 dp_render.py out.mp4 [프레임,...]
장면 모듈에 ENGINE3 = True 가 있으면 2세대(3D 도트, dp3_core)로 그림."""
import os, sys, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'episodes_code'))
frames = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
m = importlib.import_module(os.environ['EP'])
if getattr(m, 'ENGINE3', False):
    import dp3_core as core
else:
    import dp_core as core
if os.environ.get('DP_LANG'):   # 다국어판: 글자만 번역표로 바꿈(그림·박자 그대로)
    sys.path.insert(0, os.path.join(HERE, 'dot-principle')); import i18n; i18n.apply(m, core, os.environ['DP_LANG'])
core.render(os.environ['EP'], os.environ['SONG'], sys.argv[1], frames)
