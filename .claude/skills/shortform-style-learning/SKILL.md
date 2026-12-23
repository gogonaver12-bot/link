---
name: "shortform-style-learning"
description: "잘 된 쇼츠·릴스 스타일을 숫자로 재서 배우고, 같은 형식의 영상(3D 애니, 코드 애니메이션 포함)을 만들 때 쓴다."
---

# 잘 된 쇼츠 스타일 배우기
1. 잘 터진 영상 여러 개(예 20개)를 모은다. 감상 대신 **측정**: 컷 간격, 밝기, 채도, 화면 움직임을 숫자로 재서 규칙집을 만든다.
2. 대본: 첫 문장은 역설이나 큰 숫자, 중간에 고조·반전, 마지막 한 줄로 뒤집는다.
3. 화면은 코드로 짓는다: 3D는 three.js, 설명 영상은 Manim, 마케팅·텍스트 애니는 Remotion(React→MP4), 고급 모션은 GSAP. 스프링 프리셋(통통/부드럽게/딱딱/순서대로)을 미리 정해 둔다(game-hit-feel 스킬의 springValue/stagger 사용 가능).
4. 여러 에이전트에 나눌 때는 **일과 파일을 같이** 나눠 준다(한 파일은 한 명만 고침).
5. 완성본을 다시 측정해 규칙집 숫자와 비교한다.

사용법: 아래 코드를 `style_metrics.py`로 저장(ffmpeg, numpy, Pillow 필요). `python3 style_metrics.py 영상1.mp4 영상2.mp4 > rules.json` (fps 기본 10, 환경변수 FPS).

## 화면 배치도 같이 재기 (12-23 추가)
컷·밝기만으론 부족하다. 잘 된 영상 프레임 5~10장을 뽑아 **% 위치**로 잰다: 고정 제목 줄, 그림 띠, 자막 줄, 비워 둔 아래 영역, 강조색, 자막 덩어리 길이(단어 수·바뀌는 간격), 첫 2초에 무엇이 움직이는지(카운트업 등), 끝 화면 유도 문구. 영상 파일을 못 받으면 브라우저에서 재생하며 화면을 연달아 찍어 잰다.
기준 예(민님이 고른 정보 릴스, 좋아요 341·댓글 1K): 위 제목 2줄 고정 16~22%(핵심 숫자 주황), 그림 띠 25~56%, 큰 자막 58%(2~4단어, 0.3~0.8초마다), 영어 보조 줄 63%, 아래 35% 비움, 첫 1.5~2초 숫자 카운트업, 카드 0.2~0.3초 페이드, 목록 한 줄씩 0.06~0.1초, 남색+흰+주황+노랑, 끝에 '팔로우+댓글' 보상 유도. 숫자는 이 프로젝트 growth/rules.json의 common.ref_reel_infocard에 있고 세 공장(로블록스·도트 원리·만약에)이 읽는다.

## 코드 (`style_metrics.py`)
```python
import json, os, subprocess, sys, tempfile, glob
import numpy as np
from PIL import Image

def frames(path, fps):
    d = tempfile.mkdtemp(prefix='fs_')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fps},scale=160:-2', os.path.join(d, '%05d.png')], check=True)
    return [np.asarray(Image.open(p).convert('RGB'), dtype=np.float32) / 255 for p in sorted(glob.glob(os.path.join(d, '*.png')))]

def measure(path, fps=10):
    F = frames(path, fps); n = len(F)
    bright = [f.mean() for f in F]
    sat = [float(((f.max(2) - f.min(2)) / (f.max(2) + 1e-6)).mean()) for f in F]
    diff = [float(np.abs(F[i] - F[i-1]).mean()) for i in range(1, n)]
    thr = max(0.12, (np.median(diff) * 4) if diff else 1)
    cuts = [i for i, d in enumerate(diff, 1) if d > thr]
    motion = [d for d in diff if d <= thr]
    dur = n / fps
    return {'file': os.path.basename(path), 'seconds': round(dur, 2),
            'brightness_mean': round(float(np.mean(bright)), 3), 'saturation_mean': round(float(np.mean(sat)), 3),
            'cuts': len(cuts), 'avg_shot_seconds': round(dur / (len(cuts) + 1), 2),
            'first_cut_seconds': round(cuts[0] / fps, 2) if cuts else None,
            'motion_mean': round(float(np.mean(motion)) if motion else 0, 4)}

def rules(ms):
    k = ['brightness_mean', 'saturation_mean', 'avg_shot_seconds', 'motion_mean']
    avg = {x: round(float(np.mean([m[x] for m in ms])), 3) for x in k}
    return {'videos': ms, 'rules': {**avg,
        'say': f"컷은 평균 {avg['avg_shot_seconds']}초마다, 밝기 {avg['brightness_mean']}, 채도 {avg['saturation_mean']} 근처로 맞추기"}}

if __name__ == '__main__':
    fps = int(os.environ.get('FPS', 10))
    print(json.dumps(rules([measure(p, fps) for p in sys.argv[1:]]), ensure_ascii=False, indent=1))
```