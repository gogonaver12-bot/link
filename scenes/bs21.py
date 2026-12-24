"""bs21 장면 배정. 장면 번호 → 만든 사람의 모듈(bs21_e1/e2/e3). 각 모듈은 SETUP={k: fn()}, POSE={k: fn(f, n, fps)}."""
import importlib
OWN = {0: 'e1', 3: 'e1', 4: 'e1', 9: 'e1', 14: 'e1', 5: 'e2', 6: 'e2', 7: 'e2', 8: 'e2', 13: 'e2', 1: 'e3', 2: 'e3', 10: 'e3', 11: 'e3', 12: 'e3'}
def M(k): return importlib.import_module('bs21_' + OWN[k])
def setup(k): M(k).SETUP[k]()
def pose(k, f, n, fps): M(k).POSE[k](f, n, fps)
