"""SONG=노래경로(확장자 없이) EP=장면모듈 python3 dp_render.py out.mp4 [프레임,...]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'episodes_code'))
import dp_core
frames = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
dp_core.render(os.environ['EP'], os.environ['SONG'], sys.argv[1], frames)
