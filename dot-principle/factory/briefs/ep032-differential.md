# 한 편 만들기 지시(하위 에이전트용 틀) — differential를 바꿔 넣어 쓴다
You are building one episode of a pixel-art (8/16-bit) "how it works" short in /mnt/project-files/new-formats/ (or the dot-principle-src checkout). Don't message anyone; your final message is a report.
TOPIC: differential — hook "코너 돌 때 바퀴는 왜 속도가 다를까?". Beat: dot-principle/beats/f-differential/beat.json (112.0 bpm, 13 bars). Series title: "자동차 속".
FILES YOU OWN (write only these): episodes_code/ep3_differential.py, dot-principle/episodes/ep032-differential/spec.json.
READ FIRST: pix3d.py, lab3d.py, dp3_core.py, dp_core.py, episodes_code/ep3_engine.py (best pattern), ep3_lock.py and ep3_watch.py (newest), episodes/ep013-engine/spec.json (spec format, song.use_shared_beat=true, song.from="beats/f-differential"), reference look /mnt/project-files/screenshots/page-2026-12-22T08-5*.png.
MUST:
1. Real proportions in mm, correct mechanism (find a real drawing/photo first). 3D at snapped orthographic angles, cutaways with clip planes.
2. Frame 0 already shows the moving cutaway (no title card). The core shows the first segment's first caption as a huge hook (≤ 8 Korean chars per line), so make that caption a short punchy question/number.
2b. SHORTS SAFE LAYOUT (core dp3_core.compose): output 1080x1920, the 270x480 scene is drawn 3x at x=135, y=SCENE_Y (default 120). YouTube hides top 12%, bottom 25%, right 12%. Captions occupy final y 230–570 (= native y 0–150 at default SCENE_Y). So all important drawing (object, labels, magnifiers, graphs, counters) must sit in native y ≈155–400. Native y > 440 is hidden. Tags: set cx.tag_xy with native y between 160 and 390. You may set module SCENE_Y (e.g. 90–150) to shift. Check with DP_MASK=1 (writes *_mask.png with hidden areas in red) — nothing important may be under red.
2d. Captions are drawn by the core in a pixel font (Galmuri, 3x): hook caption lines ≤ 8 Korean characters each (33px), other caption lines ≤ 12 characters (22px); longer lines fall back to a smaller font, so keep them short and punchy. English line short. Set NEXT_TEXT = '다음 원리: 자동변속기는 어떻게 혼자 기어를 바꿀까?' in the module (shown on the end card).
2e. Growth rules (/mnt/project-files/growth/rules.json, channel beatmachine): first frame already has sound+motion+the hook with a real sourced number if possible ('1초에 N번'); a mid-video twist; series '원리 #32' in the title (≤ 40 chars, question or number shock, topic noun first); 3–5 hashtags only; spec must also contain "pinned_comment" (덤 사실 1 + 질문 1, no links) and "next": "자동변속기는 어떻게 혼자 기어를 바꿀까?".
2f. Not mass-produced: give this episode its own camera path, its own signature on-beat action and its own SFX character (don't reuse another episode's shot list). Add to spec a "cut_sheet": list of segments with bars, camera move, transition (hard cut / match cut / sound lead-in) and the beat accent used.
2c. End card: the core draws a 'subscribe/like' pixel panel over native y 292–400 during the first 3 beats of the last bar, and the very last beat replays the opening shot (seamless loop). So finish your last caption before the last bar and keep the last bar's scene calm/readable behind the panel.
3. Every beat has a visible accent landing ON the beat (key event, star, flash). SEGMENTS bars sum exactly to 13. First segment '실제 속도'. State slow-down ratios as calcs.
4. One headline number with a source (the "send to a friend" fact), a twist caption mid-way, a strong last line.
5. Loop ending: the last bar returns to the opening shot/state so the replay is seamless.
6. draw3 stateless; no still frames.
7. Check frames: SONG=dot-principle/beats/f-differential/beat EP=ep3_differential python3 dp_render.py /tmp/differential/f.png <frames>; view PNGs and fix until it matches reference quality.
8. spec facts: source URL or "계산" + calc. Korean title/description/tags.
9. Run: python3 dot-principle/make_package.py dot-principle/episodes/ep032-differential; then python3 dot-principle/factory/check.py ep032-differential; fix until pass_all.
10. Quality max: before finishing, compare 3 of your frames side by side with the reference screenshots and list 3 concrete gaps; fix them. Re-check masks.
REPORT (<250 words): segments, captions, checks, unfinished.

EXTRA NOTES: dp3_core.py is frozen (don't edit it). make_package.py reads spec song.from, so set song.from="beats/f-differential". The CPU is shared with other renders (4 cores), so check frames sparingly and render the final package once. Also run python3 /mnt/project-files/growth/check_growth.py <video> --channel beatmachine: loop_seam must pass (≤18); set LOOP_MODE='rewind' in your module if your first segment isn't a repeating cycle. Captions with a number must be exactly true (another reviewer will check against sources); if a value is an assumption, label it.
