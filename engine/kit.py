"""입체 장면 공용 도구(블렌더 4.5, Cycles). 한 편이 한 영상처럼 보이게 색·빛·카메라·재질을 여기서만 정한다. 고치려면 총괄에게.
화면 규칙(1080x1920): 위 16~24% 고정 제목, 58~64% 자막, 아래 35%는 배경만. 피사체 중심은 세로 41%, 크기는 폭의 55~85%.
cam()의 target이 자동으로 세로 41%에 온다. 단위: 1 = 대략 피사체 크기."""
import bpy, math, random
from mathutils import Vector, noise
import animator as A
NAVY, WARM, CYAN, AMBER = (0.006, 0.012, 0.035), (1.0, 0.72, 0.52), (0.25, 0.75, 1.0), (1.0, 0.42, 0.08)
PAL = dict(skin=(0.80, 0.42, 0.30), muscle=(0.52, 0.035, 0.03), blood=(0.55, 0.01, 0.015), bone=(0.86, 0.76, 0.60), membrane=(0.85, 0.55, 0.50), canal=(0.72, 0.28, 0.22), wave=(1.0, 0.42, 0.08))
SCREEN_Y = 0.41

def mat(name, color, rough=0.35, sss=0.0, sss_r=(1, .25, .12), sss_scale=0.08, coat=0.0, emit=0.0, alpha=1.0, trans=0.0, ior=1.4, bump=0.0, bump_scale=8.0, var=0.0, metallic=0.0):
    """bump: 표면 잔굴곡 세기, var: 색 얼룩 정도(0~1). 매끈한 플라스틱 티를 없애려면 둘 다 조금씩 준다."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = (*color, 1); I['Roughness'].default_value = rough; I['IOR'].default_value = ior; I['Metallic'].default_value = metallic
    I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = sss_r; I['Subsurface Scale'].default_value = sss_scale
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = 0.12; I['Alpha'].default_value = alpha; I['Transmission Weight'].default_value = trans
    if emit: I['Emission Color'].default_value = (*color, 1); I['Emission Strength'].default_value = emit
    if bump or var:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump_scale; n.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        if bump: bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.03; nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], I['Normal'])
        if var:
            r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .72
            r.color_ramp.elements[0].color = (*[c * (1 - .55 * var) for c in color], 1); r.color_ramp.elements[1].color = (*[min(1, c * (1 + .45 * var)) for c in color], 1)
            nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], I['Base Color'])
    return m

def stage(key=900, rim=1100, fill=120, fog=0.0, bg=NAVY, key_col=WARM, rim_col=CYAN):
    """기본 무대: 짙은 남색 + 왼쪽 위 따뜻한 큰 빛 + 뒤쪽 하늘색 테두리 빛. 카메라는 -Y 쪽에서 +Y를 본다."""
    s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    def area(n, loc, e, size, col, tgt=(0, 0, 0)):
        L = bpy.data.lights.new(n, 'AREA'); L.energy = e; L.size = size; L.color = col; o = bpy.data.objects.new(n, L); s.collection.objects.link(o)
        o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    r = dict(key=area('key', (-4, -5, 5), key, 3, key_col), rim=area('rim', (4, 5, 3), rim, 2.5, rim_col), rim2=area('rim2', (-5, 4, -1), rim * .5, 2, rim_col), fill=area('fill', (4, -6, -1), fill, 5, (.8, .85, 1)))
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = 0.0
    s.cycles.max_bounces = 8; s.cycles.diffuse_bounces = 3; s.cycles.glossy_bounces = 3; s.cycles.transmission_bounces = 6; s.cycles.transparent_max_bounces = 12; s.cycles.volume_bounces = 0; s.cycles.adaptive_threshold = 0.03; s.cycles.caustics_reflective = False; s.cycles.caustics_refractive = False; s.cycles.sample_clamp_indirect = 4
    c = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', c); s.collection.objects.link(co); s.camera = co; r['cam'] = co
    return r

def cam(loc, target=(0, 0, 0), lens=50, fstop=None, focus=None, roll=0.0, t=0.0, hand=0.004):
    """카메라 놓기. target이 화면 세로 41%에 온다. hand = 아주 작은 손떨림, fstop을 주면 앞뒤가 흐려진다."""
    o = bpy.context.scene.camera; L, T = Vector(loc), Vector(target)
    if hand: k = (T - L).length * hand; L = L + Vector((noise.noise((t * .9, 1, 0)), noise.noise((t * .8, 5, 0)), noise.noise((t * 1.0, 9, 0)))) * k
    q = (T - L).to_track_quat('-Z', 'Y'); o.location = L; o.rotation_euler = q.to_euler()
    if roll: o.rotation_euler.rotate_axis('Z', roll)
    c = o.data; c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.shift_y = -(0.5 - SCREEN_Y) ; c.clip_start = 0.001
    c.dof.use_dof = fstop is not None
    if fstop: c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus if focus is not None else target) - L).length

def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(name, verts, faces, m=None, smooth=True):
    d = bpy.data.meshes.new(name); d.from_pydata(verts, [], faces); d.update(); o = link(bpy.data.objects.new(name, d))
    if m: d.materials.append(m)
    if smooth: d.shade_smooth()
    return o
def tube(name, pts, radii, m=None, cyc=False, res=12):
    """점들을 잇는 매끈한 관(힘줄·혈관·섬유·손가락 뼈대). radii: 점마다 굵기."""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1.0; c.bevel_resolution = 6; c.resolution_u = res; c.use_fill_caps = True
    sp = c.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.order_u = min(4, len(pts)); sp.use_endpoint_u = True; sp.use_cyclic_u = cyc
    for p, x, r in zip(sp.points, pts, radii if hasattr(radii, '__len__') else [radii] * len(pts)): p.co = (*x, 1); p.radius = r
    o = link(bpy.data.objects.new(name, c))
    if m: c.materials.append(m)
    return o
def blob(name, balls, m=None, res=0.05, thr=0.6):
    """말랑한 덩어리 합치기(메타볼). balls: [(x,y,z,반지름), ...] → 살·연골 모양 잡기."""
    d = bpy.data.metaballs.new(name); d.resolution = res; d.render_resolution = res; d.threshold = thr
    for x, y, z, r in balls: e = d.elements.new(); e.co = (x, y, z); e.radius = r
    o = link(bpy.data.objects.new(name, d))
    if m: d.materials.append(m)
    return o
def ring(name, R, r, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    """떨림 물결 고리. 움직일 때 위치·크기·재질 밝기를 바꾼다."""
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=12, location=loc, rotation=rot); o = bpy.context.object; o.name = name; o.data.materials.append(m); o.data.shade_smooth(); return o
def subsurf(o, n=2): x = o.modifiers.new('ss', 'SUBSURF'); x.levels = 0; x.render_levels = n; return o
def displace(o, strength, scale, seed=0, kind='CLOUDS'):
    t = bpy.data.textures.new('d%d' % seed, kind); t.noise_scale = scale; x = o.modifiers.new('dp', 'DISPLACE'); x.texture = t; x.strength = strength; x.mid_level = .5; return o
def set_emit(m, v): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v
def buzz(t, amp, hz=25, k=0): return amp * math.sin(2 * math.pi * hz * t + k * 2.4) * (0.7 + 0.3 * math.sin(7.3 * t + k))
