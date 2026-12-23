# 몸 상식 과학 쇼츠 — 편 하나 만들기 지시서(작업자용)
You build the visuals for ONE episode of a new Korean body/health-science Shorts series. Folder: /mnt/project-files/new-formats/body-science (work there). Don't message anyone; your final message is your report.

## What exists (read first)
- bs_core.py — engine (don't edit). Layout measured from a reference short: fixed 2-line title top (white / yellow), picture window y 23–66% (you draw into a 720x550 float canvas `ctx.cv`, upscaled to 1080x825), caption y≈72% (engine draws from scripts.json), black below. Line 0 = hook: engine dims your picture to 55% and puts a grey headline bar across the top third of the window → keep the hook's main subject in the lower 2/3 of the window. Last part ('share' + 'ask' lines) uses shot 'end' (or SPEC['end_shot']); engine draws a white box at window y≈520/825 (lower third) with the share line → keep the end shot's subject in the upper 2/3.
- bsx.py — drawing toolkit (don't edit; put extra helpers in your own module): bg, blur, bloom, finish, Cam/cam_push, sphere, cell, blobs (metaballs), tube (vessels/hair/nerves/muscle), bez, glow_dot, pulse_along, layer (tissue layers), label, arrow, poly, particles.
- scripts.json — your episode's lines: say (narration), cap (caption), hl, shot (shot name). Audio already exists in voice/<id>/ (male voice). Each line lasts ~1.2–2.6 s; one shot per line.
- episodes/bs01_goosebumps.py — style reference (skin cross-section, glossy medical-illustration look). Shotview tool: `python3 shotview.py <module> <shot> 0,0.5,1` → /tmp/bsv/<module>_<shot>.png (3 frames side by side, half size).

## Your file (write only this): episodes/{ID}.py with SHOTS = {name: fn} for EVERY shot name used in your episode's lines, plus 'end'.
Shot fn(ctx): draw into ctx.cv (720x550, float 0..1). ctx.u 0..1 progress in the shot, ctx.t seconds in shot, ctx.dur, ctx.T global seconds, ctx.rng (fixed per line). Typical pattern: cam = cam_push(ctx.cv, ctx.u, z0, z1, cx=(..), cy=(..)); draw world-space things with cam.p()/cam.s(); end with bloom(...) and finish(ctx.cv, ctx.rng).

## Must
1. MOVING VIDEO ONLY: every shot has continuous motion (camera push/pan AND something in the scene animating: contraction, flow, pulses, particles, growth). No still frames, no photos, no stock, no AI images, nothing copied from the reference video. Everything drawn with code.
2. Look = high-end medical/3D illustration: glossy shaded tissue, cells, vessels, soft glow, depth (foreground/background layers, blur for depth), rich but harmonious palette per scene, dark backgrounds with a warm/cool key glow. Quality as if a professional motion designer made it. Avoid flat clip-art; avoid clutter.
3. Accurate anatomy and science for what the line says (correct structure, shape, relative size, order of events). Labels only short Korean words (≤ 6 chars), 1–2 per shot max, size 28–34, never over the subject's key part. Numbers shown must match the script.
4. Each shot reads instantly in ~1.5 s: one clear subject, centered, big. Vary framing between consecutive shots (close-up / wide / different angle) so cuts feel like a real edit; reuse a shared scene function for continuity where the story stays in the same place.
5. Hook (line 0) must grab: strongest, most dramatic visual. 'end' shot: a playful, friendly animated reaction tied to the topic (e.g. a cute glossy character or the organ itself reacting, bouncing, sparkles), subject in the upper 2/3 of the window.
6. No medical advice, no treatment or cure claims in any drawn text.
7. Check yourself: for every shot run shotview at 0,0.5,1 and LOOK at the PNG; fix problems (cut-off subject, unreadable, ugly, wrong anatomy, too dark). Then render the whole episode:
   `python3 bs_core.py {ID} out/{ID}/video.mp4` (takes a few minutes; 4 CPU workers — other agents render too, be patient) and view 8+ frames from it via `python3 bs_core.py {ID} /tmp/{ID}/p.mp4 15,60,...` (writes /tmp/{ID}/p_0015.png ...). Fix and re-render until it looks great. Keep render time sane (< ~0.3 s per frame per core): use bounding boxes, avoid full-frame per-pixel loops in Python.
8. Report (< 200 words): shot list (name → what moves), anything you could not make accurate, render length in seconds, path of video.

## 새 단계 (2026-12-23, 얼굴 없는 쇼츠 작업법 7편 흡수 — growth/rules.json common.faceless_workflow)
- Topic: pick only topics whose FORMAT beat a reference channel's median by 2x+ (growth/topic_miner.py → ai-relay `topics:`), change subject/words completely. If one of ours beats our median 2x, queue 2–3 narrower follow-ups next ("double down").
- Script: 10 ideas → best by curiosity → 3 scripts A/B/C with different hook formulas → a different AI judges → keep 1 (growth/script_pick.py; write = ai-relay role:script, judge = role:judge). Hook line = stakes for the viewer + number or question; narrate in 2nd person (너/you); last 1–2 lines = clear answer, never a joke or a question.
- Edit: the picture changes (cut / new angle / punch-in) at every caption change; no single framing longer than 3.5 s, average ≤ 2.6 s. Same-place shots continue from the previous shot's last state. First 3 s = fast motion. Characters show clear emotions.
- Ranking variant (optional format): 5–7 items, shuffled order with #1 last (growth/rank_order.py), short name tag per item.
- QA: after render run `python3 /mnt/project-files/growth/check_growth.py <video.mp4> --channel <ch>`; the new qa_* fields (format, dead air > 0.6 s, peak < -0.5 dBFS, cut pace, cuts on line starts) must all be true before the episode is shown to 민님.
- Never use other creators' clips, footage or script text.

## AI 역할(12-24)
링크 메인 growth-kit ai-relay/roles.json. 사실 점검=role:facts, 계산=role:calc, 화면 평가=role:visual, 완성 영상 평가=role:video, 대본 초안=role:script, 제목·태그=role:meta. 한 역할엔 한 AI만 답하고, 한도·오류면 다음 AI로 자동 넘김(ai-relay.yml inputs ai=role:이름).
- Camera (AI 고퀄 기법 흡수): write each shot's camera as move / speed / what stays framed / end pose; pick the move by emotion (push-in = realization, pull-back = loss, parallax dolly = real space); ease with a small overshoot; add slight handheld shake or a whip-pan as a cut accent; keep one element carrying across scenes. Key text/motion to the music's strong beats.
- Sound: run narration through `python3 /mnt/project-files/growth/voice_chain.py voice in.wav out.wav` (or `mix voice music out` for ducking + mid-cut → -14 LUFS); layer impacts with `sfx` and line the loudest frame up with the strongest motion. Time captions/cuts from the rendered audio length.

## 애니메이터 단계 (12-23, 새 편부터 — 이미 만든 편·렌더 중인 편은 그대로)
민님 말 "따로 애니메이터 AI 에이전트를 좀 고용한 것처럼 제대로". 대본·장면 설계 뒤, 렌더 전에 `/mnt/project-files/animator/SKILL.md`를 읽고 움직임을 그 규칙대로 짠다(모듈 `animator.py`, 링크 메인 animator 가지).
- 정지 그림 금지(줌·팬만 한 정지 화면도 금지): 장면마다 그림 속 무언가가 계속 움직임. 카메라 이동은 `CamPath`(0.8초 이상, smootherstep), 큰 동작은 예비 동작→오버슈트→`settle`, 매달린 것·바늘·머리카락은 `follow`, 튀는 것은 `squash_stretch`.
- 캐릭터: 걷기 `walk`(속도 램프, 발 미끄럼 없음), 서 있을 때 `idle`+`gaze`, 불규칙 `blink`, 반응 `react`(surprise·laugh·sad·nod·no·flinch·cheer·think), 말할 땐 목소리 `envelope`로 입.
- 장면 속도: 참고 쇼츠 그대로(컷 평균 1.3초, 하드컷 OK). 대신 컷마다 세포·캐릭터가 움직임(튀기·흐름·깜빡임·반응). 시연: animator/demos/demo_bs.py.
- 렌더 뒤 `python3 /mnt/project-files/animator/stillcheck.py <영상> --profile body_science` 통과(✗ 구간은 고쳐 다시 렌더) → 링크 메인 growth-kit ai-relay `anim-review`(제미나이가 영상을 보고 점수, 한도면 다른 AI)로 움직임 평가 → 그다음 민님 확인.
