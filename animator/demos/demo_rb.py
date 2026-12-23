"""로블록스(블록sull) 애니메이터 시연: 걷기 시작·멈춤(속도 램프, 발 미끄럼 없음), 숨쉬기·시선, 불규칙 깜빡임,
놀람(움찔→펄쩍→출렁)·웃음 반응, 장면 4.8초 + 0.8초 부드러운 넘김(push).
쓰기: python3 demo_rb.py video out.mp4 1   (TOOLS=로블록스 tools 폴더, 기본 shorts-factory 가지 체크아웃)"""
import sys, os, time, subprocess, functools, numpy as np
HERE = os.getcwd()
TOOLS = os.environ.get('TOOLS', '/tmp/sf/roblox-story-shorts/tools')
sys.path.insert(0, TOOLS); os.chdir(TOOLS)
import storyscene as S
sys.path.insert(0, os.path.join(TOOLS, 'animator')); import animator as A
SC1 = {"set": "yard", "animator": True, "cast": [
    {"who": "hero", "at": [-1.5, -6], "walk_to": [0.3, 3.5], "pose": "walk", "walk_span": [0.04, 0.7], "face": "neutral", "react": [["look", 0.74], ["think", 0.9]]}],
    "cam": {"shot": "free", "eye": [6.5, 5.0, 15], "tgt": [-0.6, 3.0, 0.0], "eye2": [5.0, 4.6, 12.5], "tgt2": [0.2, 3.4, 3.0], "fov": 48}}
SC2 = {"set": "yard", "animator": True, "cast": [
    {"who": "hero", "at": [1.7, 0.6], "face_to": "leader", "pose": "stand", "face": "neutral", "react": [["surprise", 0.28], ["laugh", 0.62]]},
    {"who": "leader", "at": [-4.5, -1.5], "walk_to": [-1.8, 0.2], "pose": "walk", "walk_span": [0.0, 0.26], "face_to": "hero", "face": "smirk", "react": [["laugh", 0.45], ["nod", 0.85]]}],
    "cam": {"shot": "free", "eye": [0.6, 5.4, 16.5], "tgt": [0.0, 3.6, 0.4], "eye2": [0.3, 5.1, 14.6], "fov": 48}}
DUR = 4.8; FPS = 30
def scene_frame(sc, t): return np.asarray(S.render_frame(sc, t, DUR).convert('RGB'), np.float32)
def frame(fi, anim=True):
    T = fi / FPS; s1 = dict(SC1, animator=anim); s2 = dict(SC2, animator=anim)
    w = A.transition_weight(T, DUR, 0.8)
    if w is None: return scene_frame(s1, T) if T < DUR else scene_frame(s2, T - DUR)
    a = scene_frame(s1, T); b = scene_frame(s2, T - DUR)
    return A.transition(a, b, w, 'push') if anim else (a if T < DUR else b)
if __name__ == '__main__':
    if sys.argv[1] == 'time':
        t0 = time.time(); f = frame(int(float(sys.argv[2]) * FPS)); print(f.shape, round(time.time() - t0, 2), 's')
    if sys.argv[1] == 'video':
        from multiprocessing import Pool
        out, anim = os.path.abspath(os.path.join(HERE, sys.argv[2])) if not os.path.isabs(sys.argv[2]) else sys.argv[2], sys.argv[3] == '1'; NF = int(DUR * 2 * FPS)
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for f in pool.imap(functools.partial(frame, anim=anim), range(NF), chunksize=2): p.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); p.wait()
