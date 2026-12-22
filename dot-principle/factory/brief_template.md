# 한 편 만들기 지시(하위 에이전트용 틀) — {ID}를 바꿔 넣어 쓴다
You are building one episode of a pixel-art (8/16-bit) "how it works" short in /mnt/project-files/new-formats/ (or the dot-principle-src checkout). Don't message anyone; your final message is a report.
TOPIC: {ID} — hook "{HOOK}". Beat: dot-principle/beats/{BEATDIR}/beat.json ({BPM} bpm, {BARS} bars). Series title: "{SERIES}".
FILES YOU OWN (write only these): episodes_code/ep3_{ID}.py, dot-principle/episodes/{EPDIR}/spec.json.
READ FIRST: pix3d.py, lab3d.py, dp3_core.py, dp_core.py, episodes_code/ep3_engine.py (best pattern), ep3_lock.py and ep3_watch.py (newest), episodes/ep013-engine/spec.json (spec format, song.use_shared_beat=true, song.from="beats/{BEATDIR}"), reference look /mnt/project-files/screenshots/page-2026-12-22T08-5*.png.
MUST:
1. Real proportions in mm, correct mechanism (find a real drawing/photo first). 3D at snapped orthographic angles, cutaways with clip planes.
2. Frame 0 already shows the moving cutaway (no title card); on-screen hook ≤ 4–6 words.
3. Every beat has a visible accent landing ON the beat (key event, star, flash). SEGMENTS bars sum exactly to {BARS}. First segment '실제 속도'. State slow-down ratios as calcs.
4. One headline number with a source (the "send to a friend" fact), a twist caption mid-way, a strong last line.
5. Loop ending: the last bar returns to the opening shot/state so the replay is seamless.
6. draw3 stateless; no still frames.
7. Check frames: SONG=dot-principle/beats/{BEATDIR}/beat EP=ep3_{ID} python3 dp_render.py /tmp/{ID}/f.png <frames>; view PNGs and fix until it matches reference quality.
8. spec facts: source URL or "계산" + calc. Korean title/description/tags.
9. Run: python3 dot-principle/make_package.py dot-principle/episodes/{EPDIR}; then python3 dot-principle/factory/check.py {EPDIR}; fix until pass_all.
REPORT (<250 words): segments, captions, checks, unfinished.
