scenes/<이름>.py: setup(k) 장면 k의 물체·재질·빛 만들기, pose(k, f, n, fps) 프레임 f(0~n-1)의 자세·카메라. 프레임이 여러 기계로 흩어지니 앞 프레임 기억 금지(시간만 보고 계산).
scenes/<이름>.json: {"fps":30,"shots":[[시작,끝],...]} 이어 붙인 프레임 번호.
render/request.json: {"ep":"<이름>","tag":"<소문자>","mode":"preview|final","shards":1~16,"w":540,"h":960,"samples":32,"frames":[[a,b,step]]} → 푸시하면 video-studio-out-<tag> 가지에 결과(preview=jpg들, final=clean.mp4).
