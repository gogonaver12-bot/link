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
