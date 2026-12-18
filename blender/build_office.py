"""Ufficio Creator: ufficio e personaggi costruiti da zero in Blender (bpy headless).

Uso: python build_office.py [--render] [--out cartella]
Produce: office.glb (ambiente), characters.glb (14 personaggi con giunture animabili),
         e con --render: hero.png (render Cycles) + icon.png.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
random.seed(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
OFFICE = bpy.data.collections.new("office"); SC.collection.children.link(OFFICE)
CHARS = bpy.data.collections.new("characters"); SC.collection.children.link(CHARS)
CUR = [OFFICE]

COL = {
    "dir": "#F5B942", "str": "#8B6CFF", "scr": "#4F8BFF", "mon": "#FF6B4A", "col": "#FF4FA3",
    "aud": "#2EC4B6", "cop": "#FFD23F", "seo": "#3DDC84", "cpy": "#E5484D", "sho": "#00C2FF",
    "dis": "#A78BFA", "ana": "#5EEAD4", "spo": "#F59E0B", "tu": "#FFFFFF",
}


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)


def mix(h1, h2, t):
    a = [int(h1.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(h2.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(a[i] * (1 - t) + b[i] * t):02x}" for i in range(3))


_M = {}


def mat(name, color="#cccccc", rough=0.6, metal=0.0, emit=None, strength=1.0, tex=None, alpha=1.0, trans=0.0):
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if tex:
        im = bpy.data.images.load(os.path.join(TEX, tex))
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im
        nt.links.new(tn.outputs["Color"], b.inputs["Base Color"])
        if emit:
            nt.links.new(tn.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = strength
    elif emit:
        b.inputs["Emission Color"].default_value = srgb(emit)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            m.blend_method = "BLEND"
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    _M[name] = m
    return m


def link(o, parent=None):
    for c in o.users_collection:
        c.objects.unlink(o)
    CUR[0].objects.link(o)
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rz=0.0, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    e.location = tuple(loc) + (0,) * (3 - len(loc))
    e.rotation_euler = (0, 0, rz)
    return link(e, parent)


def finish(o, m, parent, bevel=0.0, smooth=False, subsurf=0, segs=3):
    if m:
        o.data.materials.append(m)
    if bevel:
        bm = o.modifiers.new("bevel", "BEVEL"); bm.width = bevel; bm.segments = segs; bm.limit_method = "ANGLE"
    if subsurf:
        s = o.modifiers.new("sub", "SUBSURF"); s.levels = subsurf; s.render_levels = subsurf
    if smooth or subsurf:
        for p in o.data.polygons:
            p.use_smooth = True
    return link(o, parent)


def box(name, size, loc, m=None, parent=None, bevel=0.015, rz=0.0, rx=0.0, ry=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(rx, ry, rz))
    o = bpy.context.active_object; o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, m, parent, bevel=bevel)


def cyl(name, r, depth, loc, m=None, parent=None, verts=24, rx=0.0, ry=0.0, rz=0.0, bevel=0.0, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=loc, rotation=(rx, ry, rz))
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, vertices=verts, location=loc, rotation=(rx, ry, rz))
    o = bpy.context.active_object; o.name = name
    return finish(o, m, parent, bevel=bevel, smooth=True)


def sph(name, r, loc, m=None, parent=None, scale=(1, 1, 1), seg=24, ring=12, subsurf=0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=ring, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, m, parent, smooth=True, subsurf=subsurf)


def torus(name, R, r, loc, m=None, parent=None, rx=0.0, ry=0.0, rz=0.0, maj=32, mino=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=maj, minor_segments=mino,
                                     location=loc, rotation=(rx, ry, rz))
    o = bpy.context.active_object; o.name = name
    return finish(o, m, parent, smooth=True)


def plane(name, size, loc, m=None, parent=None, rx=0.0, ry=0.0, rz=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(rx, ry, rz))
    o = bpy.context.active_object; o.name = name
    o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, m, parent)


def text(name, body, loc, size, m, parent=None, rx=math.pi / 2, rz=0.0, extrude=0.02, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align
    f = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
    if os.path.exists(f):
        cu.font = bpy.data.fonts.load(f)
    o = bpy.data.objects.new(name, cu)
    o.location = loc; o.rotation_euler = (rx, 0, rz)
    o.data.materials.append(m)
    link(o, parent)
    # converto in mesh per l'export
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o.select_set(False)
    return o


# --------------------------------------------------------------------- materiali
M = dict(
    floor=mat("floor_wood", "#6b4a33", 0.55),
    floor2=mat("floor_tile", "#2a2d35", 0.8),
    wall=mat("wall", "#e9e4dc", 0.9),
    wall_dark=mat("wall_dark", "#2b2f3a", 0.85),
    brick=mat("brick", "#9a5a44", 0.9),
    trim=mat("trim", "#1d2028", 0.5),
    desk=mat("desk_oak", "#c89b6d", 0.45),
    desk_white=mat("desk_white", "#f2f0ec", 0.4),
    metal=mat("metal_black", "#1b1d22", 0.35, 0.8),
    alu=mat("alu", "#c7ccd4", 0.3, 0.9),
    chair=mat("chair", "#262a33", 0.6),
    plastic=mat("plastic_white", "#f4f4f2", 0.35),
    screen_bezel=mat("bezel", "#111318", 0.3),
    glass=mat("glass", "#bcd9ff", 0.05, alpha=0.18),
    plant=mat("plant", "#3f8f4f", 0.7), plant2=mat("plant2", "#2f6f3c", 0.7),
    pot=mat("pot", "#d8d2c6", 0.8), soil=mat("soil", "#3b2a1e", 1),
    sofa=mat("sofa", "#3e4a6b", 0.9), cushion=mat("cushion", "#d98e4a", 0.9),
    book=[mat(f"book{i}", c, 0.8) for i, c in enumerate(["#c0392b", "#2c3e50", "#e1b12c", "#16a085", "#8e44ad", "#d35400", "#ecf0f1"])],
    foam=mat("foam", "#2b2f3a", 1.0),
    paper=mat("paper", "#fbfaf6", 0.9),
    window=mat("window_night", "#20345e", 0.2, emit="#2a4a88", strength=0.6),
    city=mat("city_lights", "#ffcc77", 0.5, emit="#ffcc77", strength=3),
    lamp=mat("lamp_glow", "#fff1d6", 0.5, emit="#ffe2b0", strength=8),
    led_warm=mat("led_warm", "#ffd9a0", 0.5, emit="#ffd9a0", strength=5),
    coffee=mat("coffee_red", "#b83a2f", 0.35, 0.3),
    rubber=mat("rubber", "#121316", 0.9),
)


def dept_mat(k, t=0.0):
    return mat(f"accent_{k}_{t}", mix(COL[k], "#1a1c22", t), 0.5)


def neon(k, s=6):
    return mat(f"neon_{k}", COL[k], 0.4, emit=COL[k], strength=s)


def screen(k):
    return mat(f"screen_{k}", "#ffffff", 0.25, emit=True, strength=1.6, tex=f"screen_{k}.png")


# --------------------------------------------------------------------- arredi
def plant(name, loc, parent=None, h=1.0, big=False):
    g = empty(name, loc, parent=parent)
    cyl(name + "_pot", 0.22 if big else 0.16, 0.34 if big else 0.26, (0, 0, 0.17 if big else 0.13), M["pot"], g, r2=0.17 if big else 0.12)
    cyl(name + "_soil", 0.2 if big else 0.14, 0.02, (0, 0, 0.33 if big else 0.25), M["soil"], g)
    for i in range(7 if big else 5):
        a = i * 2.4
        rr = 0.12 + random.random() * 0.1
        sph(f"{name}_leaf{i}", 0.16 * h, (math.cos(a) * rr, math.sin(a) * rr, (0.5 if big else 0.38) + i * 0.1 * h),
            M["plant"] if i % 2 else M["plant2"], g, scale=(1, 0.6, 1.4), seg=10, ring=6)
    return g


def chair(name, loc, rz, parent, accent):
    g = empty(name, loc, rz, parent)
    cyl(name + "_base", 0.28, 0.04, (0, 0, 0.06), M["metal"], g, verts=5)
    cyl(name + "_pole", 0.03, 0.34, (0, 0, 0.25), M["alu"], g)
    box(name + "_seat", (0.48, 0.46, 0.08), (0, 0, 0.44), M["chair"], g, bevel=0.03)
    box(name + "_back", (0.46, 0.07, 0.5), (0, 0.24, 0.78), M["chair"], g, bevel=0.03)
    box(name + "_stripe", (0.47, 0.075, 0.05), (0, 0.24, 0.95), accent, g, bevel=0.01)
    return g


def monitor(name, loc, parent, k, w=0.62, h=0.36, rz=0.0, tilt=0.0, scr=None):
    g = empty(name, loc, rz, parent)
    box(name + "_foot", (0.22, 0.16, 0.015), (0, 0.04, 0.008), M["alu"], g)
    box(name + "_neck", (0.04, 0.03, 0.22), (0, 0.06, 0.11), M["alu"], g)
    box(name + "_body", (w, 0.03, h), (0, 0.03, 0.2 + h / 2), M["screen_bezel"], g, bevel=0.008, rx=tilt)
    p = plane(name + "_screen", (w - 0.03, h - 0.03), (0, 0.014, 0.2 + h / 2), scr or screen(k), g, rx=math.pi / 2 + tilt, rz=math.pi)
    box(name + "_glowline", (w * 0.6, 0.005, 0.01), (0, 0.047, 0.2 + 0.02), neon(k, 3), g, bevel=0)
    return g


def desk(name, loc, rz, k, parent=None, dual=False, white=False, lamp=True):
    """Scrivania: il personaggio siede a +Y e guarda verso -Y."""
    g = empty(name, loc, rz, parent)
    top = M["desk_white"] if white else M["desk"]
    box(name + "_top", (1.6, 0.8, 0.05), (0, 0, 0.7), top, g, bevel=0.012)
    for sx in (-0.74, 0.74):
        box(name + f"_leg{sx}", (0.05, 0.7, 0.68), (sx, 0, 0.34), M["metal"], g, bevel=0.005)
    box(name + "_modesty", (1.4, 0.02, 0.3), (0, -0.34, 0.5), dept_mat(k, 0.35), g, bevel=0.005)
    if dual:
        monitor(name + "_monL", (-0.36, -0.22, 0.725), g, k, rz=-0.18)
        monitor(name + "_monR", (0.36, -0.22, 0.725), g, k, rz=0.18)
    else:
        monitor(name + "_mon", (0, -0.2, 0.725), g, k, w=0.78, h=0.44)
    box(name + "_kb", (0.44, 0.14, 0.02), (0, 0.12, 0.735), M["plastic"], g, bevel=0.006)
    box(name + "_mouse", (0.06, 0.1, 0.025), (0.34, 0.14, 0.738), M["plastic"], g, bevel=0.01)
    cyl(name + "_mug", 0.04, 0.09, (-0.55, 0.15, 0.77), dept_mat(k), g)
    if lamp:
        cyl(name + "_lampbase", 0.07, 0.02, (0.66, -0.25, 0.735), M["metal"], g)
        box(name + "_lamparm", (0.02, 0.02, 0.4), (0.66, -0.25, 0.94), M["metal"], g, rx=0.3)
        cyl(name + "_lamphead", 0.08, 0.1, (0.66, -0.2, 1.12), M["metal"], g, r2=0.04, rx=-0.4)
        cyl(name + "_lampbulb", 0.06, 0.01, (0.66, -0.21, 1.07), M["lamp"], g, rx=-0.4)
    chair(name + "_chair", (0, 0.62, 0), math.pi, g, dept_mat(k))
    a = empty(f"anchor_{k}", (0, 0.62, 0), 0, g)  # posto del personaggio (guarda verso -Y locale)
    return g


def rug(name, size, loc, k, parent=None, rz=0.0):
    box(name, (size[0], size[1], 0.012), (loc[0], loc[1], 0.006), dept_mat(k, 0.72), parent, bevel=0.004, rz=rz)
    box(name + "_edge", (size[0] + 0.06, size[1] + 0.06, 0.006), (loc[0], loc[1], 0.003), neon(k, 0.6), parent, bevel=0, rz=rz)


def sign(name, label, loc, k, parent=None, rz=0.0, h=2.15):
    """Insegna sospesa del reparto: pannello + linea neon."""
    g = empty(name, loc, rz, parent)
    cyl(name + "_pole", 0.015, h - 0.35, (0, 0, (h - 0.35) / 2), M["metal"], g)
    box(name + "_panel", (0.9, 0.05, 0.3), (0, 0, h), M["trim"], g, bevel=0.02)
    box(name + "_neon", (0.92, 0.055, 0.025), (0, 0, h - 0.16), neon(k, 8), g, bevel=0.01)
    text(name + "_txt", label, (0, -0.03, h - 0.06), 0.13, neon(k, 4), g, extrude=0.004)
    text(name + "_txtb", label, (0, 0.03, h - 0.06), 0.13, neon(k, 4), g, extrude=0.004, rz=math.pi)
    return g


def bookshelf(name, loc, rz, parent=None, w=1.4, h=1.9):
    g = empty(name, loc, rz, parent)
    box(name + "_frame", (w, 0.34, 0.04), (0, 0, h), M["desk"], g)
    for s in range(5):
        z = 0.1 + s * (h - 0.1) / 4.5
        box(f"{name}_sh{s}", (w, 0.34, 0.03), (0, 0, z), M["desk"], g)
        x = -w / 2 + 0.06
        while x < w / 2 - 0.1 and s < 4:
            bw = 0.03 + random.random() * 0.04; bh = 0.22 + random.random() * 0.1
            box(f"{name}_b{s}_{x:.2f}", (bw, 0.24, bh), (x, 0, z + 0.015 + bh / 2), random.choice(M["book"]), g, bevel=0.003)
            x += bw + 0.008
            if random.random() < 0.08:
                x += 0.15
    for sx in (-w / 2, w / 2):
        box(f"{name}_side{sx}", (0.04, 0.34, h), (sx, 0, h / 2), M["desk"], g)
    return g


def acoustic_panel(name, loc, rz, k, parent=None, w=0.6, h=0.9):
    g = empty(name, loc, rz, parent)
    box(name + "_p", (w, 0.08, h), (0, 0, 0), M["foam"], g, bevel=0.02)
    for i in range(4):
        for j in range(6):
            box(f"{name}_w{i}{j}", (w / 4 - 0.02, 0.04, h / 6 - 0.02), (-w / 2 + w / 8 + i * w / 4, -0.05, -h / 2 + h / 12 + j * h / 6),
                dept_mat(k, 0.55) if (i + j) % 2 else M["foam"], g, bevel=0.008)
    return g


# --------------------------------------------------------------------- stanza
W, D, H = 30.0, 20.0, 3.4   # x da -15 a 15, y da -10 a 10
box("floor", (W, D, 0.2), (0, 0, -0.1), M["floor"], bevel=0.0)
# assi del parquet (righe sottili)
plank = mat("plank_line", "#4f3624", 0.6)
for i in range(-9, 10):
    box(f"plank{i}", (W, 0.012, 0.004), (0, i * 1.0, 0.001), plank, bevel=0)
box("wall_back", (W, 0.3, H), (0, D / 2 + 0.15, H / 2), M["wall"], bevel=0.0)
box("wall_left", (0.3, D, H), (-W / 2 - 0.15, 0, H / 2), M["brick"], bevel=0.0)
box("skirting_b", (W, 0.04, 0.12), (0, D / 2 - 0.02, 0.06), M["trim"], bevel=0)
box("skirting_l", (0.04, D, 0.12), (-W / 2 + 0.02, 0, 0.06), M["trim"], bevel=0)
# mattoni a vista sul muro sinistro (righe)
mortar = mat("mortar", "#c9b8a6", 0.95)
for j in range(1, 14):
    box(f"mortar{j}", (0.02, D, 0.012), (-W / 2 + 0.005, 0, j * 0.24), mortar, bevel=0)
# finestre ad arco sul muro sinistro, con la citta' di notte
for i, y in enumerate([-6.5, -1.5, 3.5]):
    box(f"win{i}", (0.06, 2.6, 2.2), (-W / 2 + 0.02, y, 1.75), M["trim"], bevel=0.01)
    plane(f"winglass{i}", (2.4, 2.0), (-W / 2 + 0.06, y, 1.75), M["window"], ry=math.pi / 2)
    for b in range(9):
        hh = 0.3 + random.random() * 0.9
        box(f"bld{i}_{b}", (0.01, 0.22, hh), (-W / 2 + 0.07, y - 1.1 + b * 0.26, 0.75 + hh / 2), mat("bld", "#0e1424", 0.9), bevel=0)
        for wv in range(int(hh / 0.15)):
            if random.random() < 0.5:
                box(f"bw{i}_{b}_{wv}", (0.008, 0.05, 0.05), (-W / 2 + 0.08, y - 1.1 + b * 0.26 + random.uniform(-0.06, 0.06), 0.82 + wv * 0.15),
                    M["city"], bevel=0)
    box(f"winbar{i}", (0.07, 0.05, 2.2), (-W / 2 + 0.07, y, 1.75), M["trim"], bevel=0)
    box(f"winbarh{i}", (0.07, 2.6, 0.05), (-W / 2 + 0.07, y, 1.75), M["trim"], bevel=0)
# colonne
for x in (-5.0, 5.0):
    box(f"pillar{x}", (0.45, 0.45, H), (x, D / 2 - 0.25, H / 2), M["wall_dark"], bevel=0.01)

# insegna principale al neon
logo = empty("logo", (0, D / 2 - 0.02, 3.0))
box("logo_panel", (5.2, 0.06, 0.72), (0, 0, 0), M["wall_dark"], logo, bevel=0.03)
text("logo_txt", "UFFICIO CREATOR", (0, -0.05, -0.1), 0.4, mat("neon_logo", "#ffffff", 0.3, emit="#ffe9c2", strength=10), logo, extrude=0.02)
box("logo_line", (4.6, 0.04, 0.03), (0, -0.05, -0.25), neon("mon", 10), logo, bevel=0.01)

# --------------------------------------------------------------------- reparti
ZONES = {}


def zone(k, loc, rz=0.0):
    z = empty(f"zone_{k}", loc, rz)
    ZONES[k] = z
    return z


# fila in fondo: Strategia, Script, Copertine, Titoli/SEO, Analytics
z = zone("str", (-11.0, 6.4)); rug("rug_str", (3.4, 3.0), (0, 0), "str", z)
desk("desk_str", (0, 0), 0, "str", z)
wb = empty("whiteboard", (0, 2.75, 0), 0, z)
box("wb_board", (2.8, 0.05, 1.3), (0, 0, 1.75), M["desk_white"], wb, bevel=0.01)
box("wb_frame", (2.86, 0.04, 1.36), (0, 0.02, 1.75), M["alu"], wb, bevel=0.005)
for i in range(14):
    c = random.choice(["#ffd23f", "#ff8fb1", "#8be9fd", "#b8f28b", "#c3a6ff"])
    box(f"sticky{i}", (0.16, 0.01, 0.16), (-1.2 + (i % 7) * 0.38 + random.uniform(-0.05, 0.05), -0.03, 2.1 - (i // 7) * 0.4 + random.uniform(-0.05, 0.05)),
        mat(f"sticky_{c}", c, 0.9), wb, bevel=0, ry=random.uniform(-0.15, 0.15))
for i in range(3):
    box(f"wb_line{i}", (random.uniform(0.6, 1.6), 0.01, 0.02), (-0.4, -0.03, 1.4 - i * 0.12), neon("str", 1), wb, bevel=0)
sign("sign_str", "STRATEGIA", (-1.5, -1.0, 0), "str", z)

z = zone("scr", (-5.6, 6.4)); rug("rug_scr", (3.4, 3.0), (0, 0), "scr", z)
desk("desk_scr", (0, 0), 0, "scr", z)
bookshelf("shelf_scr", (0, 2.95, 0), 0, z, w=2.2)
plant("plant_scr", (1.4, 1.6, 0), z, big=True)
sign("sign_scr", "SCRIPT", (-1.5, -1.0, 0), "scr", z)

z = zone("cop", (-0.2, 6.4)); rug("rug_cop", (3.4, 3.0), (0, 0), "cop", z)
desk("desk_cop", (0, 0), 0, "cop", z, dual=True, white=True)
tw = empty("thumbwall", (0, 3.05, 0), 0, z)
for i in range(6):
    x, y = -1.5 + (i % 3) * 1.5, 2.15 - (i // 3) * 0.85
    box(f"tframe{i}", (1.3, 0.04, 0.76), (x, 0, y), M["trim"], tw, bevel=0.01)
    plane(f"tpic{i}", (1.22, 0.69), (x, -0.025, y), mat(f"thumbpic{i}", "#ffffff", 0.4, emit=True, strength=0.7, tex=f"thumb_{i % 6}.jpg"), tw, rx=math.pi / 2)
sign("sign_cop", "COPERTINE", (-1.5, -1.0, 0), "cop", z)

z = zone("seo", (5.4, 6.4)); rug("rug_seo", (3.4, 3.0), (0, 0), "seo", z)
desk("desk_seo", (0, 0), 0, "seo", z)
plant("plant_seo", (-1.3, 2.4, 0), z, big=True)
box("seo_board", (2.0, 0.05, 1.0), (0.2, 3.0, 1.9), M["trim"], z, bevel=0.02)
plane("seo_board_scr", (1.9, 0.9), (0.2, 2.97, 1.9), screen("seo"), z, rx=math.pi / 2)
sign("sign_seo", "TITOLI · SEO", (-1.5, -1.0, 0), "seo", z)

z = zone("ana", (11.0, 6.4)); rug("rug_ana", (3.6, 3.0), (0, 0), "ana", z)
desk("desk_ana", (0, 0), 0, "ana", z, dual=True)
box("ana_wall", (3.2, 0.08, 1.7), (0, 3.0, 1.85), M["screen_bezel"], z, bevel=0.02)
plane("ana_wall_scr", (3.1, 1.55), (0, 2.955, 1.85), screen("wall_ana"), z, rx=math.pi / 2)
box("ana_rack", (0.6, 0.6, 1.8), (1.9, 1.4, 0.9), M["metal"], z, bevel=0.01)
for i in range(10):
    box(f"rack_led{i}", (0.4, 0.01, 0.02), (1.9, 1.09, 0.2 + i * 0.16), neon("ana", 4 if i % 3 else 1), z, bevel=0)
sign("sign_ana", "ANALYTICS", (-1.6, -1.0, 0), "ana", z)

# fila centrale: Montaggio, Colore, Audio, Short
z = zone("mon", (-8.2, 1.4)); rug("rug_mon", (3.6, 3.0), (0, 0), "mon", z)
desk("desk_mon", (0, 0), 0, "mon", z, dual=True)
box("mon_speakerL", (0.14, 0.16, 0.24), (-0.78, -0.2, 0.85), M["metal"], z, bevel=0.01)
plant("plant_mon", (1.5, 1.2, 0), z)
sign("sign_mon", "MONTAGGIO", (-1.6, -1.0, 0), "mon", z)

z = zone("col", (-3.6, 1.4)); rug("rug_col", (3.4, 3.0), (0, 0), "col", z)
desk("desk_col", (0, 0), 0, "col", z, lamp=False)
monitor("col_ref", (1.0, -0.5, 0.0), z, "col", w=1.1, h=0.62, rz=0.25)
box("col_ref_stand", (0.3, 0.3, 0.72), (1.0, -0.47, 0.36), M["metal"], z)
for i, sx in enumerate((-1.75, 1.75)):
    box(f"col_partition{i}", (0.06, 2.4, 1.6), (sx, 0.2, 0.8), M["wall_dark"], z, bevel=0.01)
cyl("col_panel_lamp", 0.3, 0.02, (-1.0, 1.2, 1.55), neon("col", 2), z, rx=math.pi / 2)
sign("sign_col", "COLORE", (-1.5, -1.0, 0), "col", z)

z = zone("aud", (1.0, 1.4)); rug("rug_aud", (3.4, 3.0), (0, 0), "aud", z)
desk("desk_aud", (0, 0), 0, "aud", z)
box("aud_mixer", (0.5, 0.3, 0.05), (-0.45, 0.05, 0.75), M["metal"], z, bevel=0.01)
for i in range(8):
    box(f"fader{i}", (0.02, 0.06, 0.02), (-0.65 + i * 0.055, 0.05 + random.uniform(-0.06, 0.06), 0.785), neon("aud", 2), z, bevel=0)
for sx in (-0.75, 0.75):
    box(f"aud_spk{sx}", (0.18, 0.2, 0.3), (sx, -0.25, 0.88), M["metal"], z, bevel=0.015)
    cyl(f"aud_cone{sx}", 0.06, 0.01, (sx, -0.36, 0.84), M["alu"], z, rx=math.pi / 2)
for i, x in enumerate((-1.2, -0.4, 0.4, 1.2)):
    acoustic_panel(f"aud_panel{i}", (x, 1.65, 1.6), 0, "aud", z)
cyl("aud_mic_stand", 0.015, 1.3, (1.3, 0.2, 0.65), M["metal"], z)
cyl("aud_mic", 0.045, 0.16, (1.3, 0.1, 1.33), M["alu"], z, rx=1.2)
sign("sign_aud", "AUDIO", (-1.5, -1.0, 0), "aud", z)

z = zone("sho", (5.6, 1.4)); rug("rug_sho", (3.4, 3.0), (0, 0), "sho", z)
desk("desk_sho", (0, 0), 0, "sho", z, lamp=False)
for i, x in enumerate((-1.1, 1.1)):
    ph = empty(f"sho_phone{i}", (x, -0.3, 0.725), 0, z)
    box(f"sho_phone_body{i}", (0.2, 0.02, 0.38), (0, 0, 0.3), M["screen_bezel"], ph, bevel=0.02)
    plane(f"sho_phone_scr{i}", (0.18, 0.35), (0, 0.012, 0.3), screen("sho"), ph, rx=math.pi / 2, rz=math.pi)
    box(f"sho_phone_stand{i}", (0.04, 0.04, 0.12), (0, 0.02, 0.06), M["alu"], ph)
cyl("sho_ring", 0.0, 0.0, (0, 0, 0), None, z) if False else None
torus("sho_ringlight", 0.28, 0.025, (1.4, 1.2, 1.5), neon("sho", 5), z, rx=math.pi / 2)
cyl("sho_ring_pole", 0.015, 1.25, (1.4, 1.22, 0.62), M["metal"], z)
sign("sign_sho", "SHORT", (-1.5, -1.0, 0), "sho", z)

# fila davanti: Copyright, Distribuzione, Sponsorship
z = zone("cpy", (-7.0, -3.6)); rug("rug_cpy", (3.4, 3.0), (0, 0), "cpy", z)
desk("desk_cpy", (0, 0), 0, "cpy", z)
sf = empty("safe", (1.3, 1.1, 0), 0.6, z)
box("safe_body", (0.6, 0.55, 0.75), (0, 0, 0.375), M["metal"], sf, bevel=0.02)
cyl("safe_dial", 0.08, 0.03, (0, -0.28, 0.45), M["alu"], sf, rx=math.pi / 2)
box("safe_led", (0.3, 0.01, 0.03), (0, -0.28, 0.65), neon("cpy", 4), sf, bevel=0)
sign("sign_cpy", "COPYRIGHT", (-1.5, -1.0, 0), "cpy", z)

z = zone("dis", (-2.2, -3.6)); rug("rug_dis", (3.4, 3.0), (0, 0), "dis", z)
desk("desk_dis", (0, 0), 0, "dis", z)
cb = empty("calboard", (1.2, 1.3, 0), 0.0, z)
box("cal_board", (1.4, 0.05, 1.0), (0, 0, 1.4), M["desk_white"], cb, bevel=0.01)
cyl("cal_leg1", 0.02, 1.9, (-0.6, 0.05, 0.95), M["alu"], cb); cyl("cal_leg2", 0.02, 1.9, (0.6, 0.05, 0.95), M["alu"], cb)
plane("cal_scr", (1.3, 0.9), (0, -0.03, 1.4), screen("dis"), cb, rx=math.pi / 2)
sign("sign_dis", "DISTRIBUZIONE", (-1.5, -1.0, 0), "dis", z)

z = zone("spo", (3.0, -3.6)); rug("rug_spo", (3.6, 3.0), (0, 0), "spo", z)
desk("desk_spo", (0, 0.4), 0, "spo", z, white=True)
cyl("spo_table", 0.55, 0.04, (0.2, -1.0, 0.72), M["desk_white"], z)
cyl("spo_table_leg", 0.04, 0.7, (0.2, -1.0, 0.36), M["metal"], z)
cyl("spo_table_base", 0.3, 0.03, (0.2, -1.0, 0.02), M["metal"], z)
chair("spo_guest1", (-0.6, -1.0, 0), -math.pi / 2, z, dept_mat("spo"))
chair("spo_guest2", (1.0, -1.0, 0), math.pi / 2, z, dept_mat("spo"))
box("spo_contract", (0.25, 0.32, 0.005), (0.2, -1.0, 0.745), M["paper"], z, bevel=0)
sign("sign_spo", "SPONSORSHIP", (-1.6, 0.2, 0), "spo", z)

# ufficio del Direttore: vetro, scrivania grande, divano
z = zone("dir", (10.6, -4.2))
box("dir_floor", (6.4, 5.2, 0.03), (0, 0, 0.015), M["floor2"], z, bevel=0)
for name, size, loc in [("dir_glass_back", (6.4, 0.04, 2.6), (0, 2.6, 1.3)), ("dir_glass_left", (0.04, 5.2, 2.6), (-3.2, 0, 1.3))]:
    box(name, size, loc, M["glass"], z, bevel=0)
    box(name + "_top", (size[0] + 0.02, size[1] + 0.02, 0.06), (loc[0], loc[1], 2.6), M["metal"], z, bevel=0)
    box(name + "_bot", (size[0] + 0.02, size[1] + 0.02, 0.06), (loc[0], loc[1], 0.03), M["metal"], z, bevel=0)
box("dir_glass_left_door_gap", (0.06, 1.0, 2.62), (-3.2, -1.4, 1.3), M["floor2"], z, bevel=0) if False else None
for i in range(5):
    box(f"dir_mullion{i}", (0.05, 0.05, 2.6), (-3.2 + i * 1.6, 2.6, 1.3), M["metal"], z, bevel=0)
dd = desk("desk_dir", (0.4, 0.6), 0, "dir", z, dual=True)
box("dir_desk_ext", (0.8, 0.7, 0.05), (1.6, 0.4, 0.7), M["desk"], z, bevel=0.012)
box("dir_desk_ext_leg", (0.05, 0.6, 0.68), (1.95, 0.4, 0.34), M["metal"], z, bevel=0.005)
monitor("dir_board", (0.4, 2.45, 0.95), z, "dir", w=2.4, h=1.1)
box("dir_sofa", (2.2, 0.9, 0.42), (-1.6, -1.6, 0.21), M["sofa"], z, bevel=0.06)
box("dir_sofa_back", (2.2, 0.25, 0.5), (-1.6, -2.0, 0.6), M["sofa"], z, bevel=0.06)
for i in range(2):
    box(f"dir_cushion{i}", (0.4, 0.15, 0.35), (-2.2 + i * 1.2, -1.85, 0.62), M["cushion"], z, bevel=0.06, rx=-0.2)
plant("plant_dir", (2.7, 2.1, 0), z, big=True, h=1.3)
plant("plant_dir2", (-2.8, 2.1, 0), z, big=True)
box("dir_award", (0.25, 0.05, 0.35), (1.6, 0.5, 0.9), mat("silver_button", "#d9dde3", 0.15, 1.0), z, bevel=0.02)
sign("sign_dir", "DIRETTORE", (-2.6, -0.4, 0), "dir", z)

# set del creator: fondale, camera, ring light, luci
z = zone("tu", (-11.2, -5.0))
bpy.ops.mesh.primitive_cylinder_add(radius=2.2, depth=2.6, vertices=48, end_fill_type="NOTHING", location=(0, 0, 0))
_bd = bpy.context.active_object; _bd.name = "set_backdrop"
_bm = bmesh.new(); _bm.from_mesh(_bd.data)
bmesh.ops.delete(_bm, geom=[v for v in _bm.verts if v.co.y < 0.3], context="VERTS")
_bm.to_mesh(_bd.data); _bm.free()
_bd.location = (0, -0.6, 1.3)
_s = _bd.modifiers.new("t", "SOLIDIFY"); _s.thickness = 0.04
finish(_bd, mat("backdrop", "#2f3550", 0.95), z, smooth=True)
box("set_floorsweep", (3.6, 2.4, 0.02), (0, 0.6, 0.01), mat("backdrop", "#2f3550", 0.95), z, bevel=0)
box("set_backdrop_cut", (5.0, 3.0, 2.7), (0, 0.2, 1.3), None, z) if False else None
stool = empty("stool", (0, 0.2, 0), 0, z)
cyl("stool_seat", 0.22, 0.06, (0, 0, 0.62), M["chair"], stool)
for a in range(3):
    cyl(f"stool_leg{a}", 0.02, 0.62, (math.cos(a * 2.09) * 0.15, math.sin(a * 2.09) * 0.15, 0.31), M["metal"], stool)
empty("anchor_tu", (0, 0.2, 0.0), 0, z)
cam = empty("camera_rig", (0, -2.0, 0), 0, z)
for a in range(3):
    cyl(f"tripod_leg{a}", 0.015, 1.4, (math.cos(a * 2.09) * 0.2, math.sin(a * 2.09) * 0.2, 0.65), M["metal"], cam,
        rx=math.sin(a * 2.09) * 0.25, ry=-math.cos(a * 2.09) * 0.25)
box("cam_body", (0.22, 0.14, 0.16), (0, 0, 1.4), M["metal"], cam, bevel=0.015)
cyl("cam_lens", 0.06, 0.16, (0, 0.14, 1.4), M["rubber"], cam, rx=math.pi / 2)
box("cam_rec", (0.02, 0.01, 0.02), (0.08, 0.075, 1.46), mat("rec", "#ff2d2d", 0.4, emit="#ff2d2d", strength=8), cam, bevel=0)
torus("set_ringlight", 0.32, 0.03, (0.9, -1.2, 1.5), M["lamp"], z, rx=math.pi / 2, rz=0.5)
cyl("set_ring_pole", 0.015, 1.3, (0.9, -1.2, 0.65), M["metal"], z)
for sx in (-1.6, 1.8):
    cyl(f"softbox_pole{sx}", 0.015, 1.7, (sx, -0.5, 0.85), M["metal"], z)
    box(f"softbox{sx}", (0.55, 0.3, 0.55), (sx, -0.45, 1.85), M["metal"], z, bevel=0.01, rz=-0.6 if sx < 0 else 0.6)
    plane(f"softbox_face{sx}", (0.5, 0.5), (sx + (0.09 if sx < 0 else -0.09), -0.3, 1.85), M["lamp"], z, rx=math.pi / 2, rz=math.pi - (0.6 if sx < 0 else -0.6))
# mountain bike sul set (il canale parla di MTB)
bike = empty("bike", (-1.4, 1.2, 0), 0.3, z)
tire = mat("tire", "#15161a", 0.9)
for wx in (-0.55, 0.55):
    torus(f"bike_wheel{wx}", 0.34, 0.045, (wx, 0, 0.36), tire, bike, rx=math.pi / 2, maj=40)
    torus(f"bike_rim{wx}", 0.3, 0.012, (wx, 0, 0.36), M["alu"], bike, rx=math.pi / 2, maj=40)
frame = neon("mon", 1.2)
for (a, b) in [((-0.55, 0.36), (-0.05, 0.36)), ((-0.05, 0.36), (0.32, 0.78)), ((-0.55, 0.36), (-0.15, 0.82)),
               ((-0.15, 0.82), (0.32, 0.78)), ((-0.05, 0.36), (-0.15, 0.82)), ((0.32, 0.78), (0.55, 0.36))]:
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); ln = math.dist(a, b); ang = math.atan2(b[1] - a[1], b[0] - a[0])
    cyl(f"bike_tube{a}{b}", 0.025, ln, (mid[0], 0, mid[1]), frame, bike, ry=math.pi / 2 - ang)
box("bike_saddle", (0.22, 0.08, 0.04), (-0.18, 0, 0.88), M["rubber"], bike, bevel=0.015)
box("bike_bar", (0.05, 0.6, 0.04), (0.36, 0, 0.86), M["rubber"], bike, bevel=0.01)
sign("sign_tu", "SET · TU", (1.7, 1.4, 0), "tu", z)

# angolo caffe' e relax a sinistra
z = zone("lounge", (-12.8, 0.6))
box("coffee_counter", (0.8, 2.4, 0.95), (0, 0, 0.475), M["desk_white"], z, bevel=0.02)
box("coffee_machine", (0.4, 0.38, 0.5), (0.05, -0.5, 1.2), M["coffee"], z, bevel=0.03)
box("coffee_fridge", (0.7, 0.7, 1.8), (0, 1.7, 0.9), M["plastic"], z, bevel=0.03)
for i in range(3):
    cyl(f"cup{i}", 0.04, 0.09, (0.1, 0.1 + i * 0.15, 1.0), M["plastic"], z)
plant("plant_lounge", (0.2, -1.6, 0), z, big=True, h=1.4)
box("lounge_sofa", (0.9, 2.4, 0.42), (1.9, 0.2, 0.21), M["sofa"], z, bevel=0.06)
box("lounge_sofa_back", (0.25, 2.4, 0.5), (1.55, 0.2, 0.6), M["sofa"], z, bevel=0.06)
box("lounge_table", (0.8, 1.0, 0.05), (3.0, 0.2, 0.4), M["desk"], z, bevel=0.01)
for sx, sy in ((2.7, -0.2), (3.3, -0.2), (2.7, 0.6), (3.3, 0.6)):
    cyl(f"lt_leg{sx}{sy}", 0.02, 0.4, (sx, sy, 0.2), M["metal"], z)
empty("anchor_coffee", (1.0, -0.5, 0), -math.pi / 2, z)

# piante e lampade sparse
for i, (x, y) in enumerate([(-14.2, 9.2), (14.0, 9.0), (-14.2, -9.0), (7.0, -1.2), (-0.5, -1.0), (13.8, 2.8), (-5.0, -7.5), (3.5, -8.0)]):
    plant(f"plant_g{i}", (x, y, 0), big=True, h=1.2 if i % 2 else 1.0)
for i, (x, y) in enumerate([(-13.5, 3.2), (8.0, 3.6), (-8.6, -7.0)]):
    fl = empty(f"floorlamp{i}", (x, y, 0))
    cyl(f"fl_base{i}", 0.18, 0.03, (0, 0, 0.015), M["metal"], fl)
    cyl(f"fl_pole{i}", 0.015, 1.6, (0, 0, 0.8), M["metal"], fl)
    cyl(f"fl_shade{i}", 0.22, 0.3, (0, 0, 1.7), mat("shade", "#efe3cc", 0.9), fl, r2=0.15)
    cyl(f"fl_bulb{i}", 0.1, 0.02, (0, 0, 1.56), M["lamp"], fl)

# percorso del Direttore (empty "visit_<k>" davanti a ogni postazione)
for k, z in ZONES.items():
    if k in ("lounge",):
        continue
    v = empty(f"visit_{k}", (0.95, 1.25, 0) if k != "tu" else (0.9, -0.6, 0), 0, z)


# --------------------------------------------------------------------- personaggi
SKIN = {"a": "#f6d5be", "b": "#e9b896", "c": "#c98e67", "d": "#9a6446", "e": "#6b4430"}
PEOPLE = {
    # id: (nome, pelle, capelli stile, colore capelli, maglia, pantaloni, accessori, extra)
    "dir": ("Marco", "c", "short", "#2a1b14", "#1e2a44", "#2b2d35", ["glasses", "tie"], "blazer"),
    "str": ("Leo", "a", "curly", "#6b3f22", "#8b6cff", "#2b3550", [], "hoodie"),
    "scr": ("Giulia", "a", "bun", "#b4432b", "#4f8bff", "#2a2d35", ["glasses"], "sweater"),
    "mon": ("Tommaso", "b", "short", "#17120f", "#ff6b4a", "#2e3440", ["headphones"], "tee"),
    "col": ("Chiara", "d", "beanie", "#17120f", "#1b1d22", "#343a4a", [], "tee"),
    "aud": ("Dario", "e", "bald", "#17120f", "#5b6375", "#22252d", ["headphones", "beard"], "hoodie"),
    "cop": ("Sofia", "a", "long", "#e3c27a", "#ffd23f", "#2a3550", [], "tee"),
    "seo": ("Luca", "c", "cap", "#2a1b14", "#f2f0ec", "#3a4a3e", [], "tee"),
    "cpy": ("Elena", "b", "bob", "#17120f", "#e5484d", "#22252d", [], "blazer"),
    "sho": ("Nico", "b", "spiky", "#2a6cff", "#00c2ff", "#262a33", [], "hoodie"),
    "dis": ("Marta", "e", "curly", "#17120f", "#a78bfa", "#2a2d35", [], "sweater"),
    "ana": ("Paolo", "a", "short", "#9aa0a8", "#5eead4", "#2b2f3a", ["glasses"], "sweater"),
    "spo": ("Irene", "c", "bun", "#4a2c1c", "#f59e0b", "#22252d", [], "blazer"),
    "tu": ("Tu", "b", "short", "#3a2618", "#15161a", "#262a33", ["cap_back"], "hoodie"),
}


def part(name, parent, joint, build):
    """Crea un pezzo del corpo con l'origine nella giuntura."""
    o = build()
    o.name = name
    o.location = joint
    return link(o, parent)


def mk_sphere(r, center, scale=(1, 1, 1), seg=28, ring=14):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=ring, location=(0, 0, 0))
    o = bpy.context.active_object
    o.data.transform(Matrix.Diagonal((*scale, 1)))
    o.data.transform(Matrix.Translation(center))
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def mk_box(size, center, bevel=0.05, segs=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.active_object
    o.data.transform(Matrix.Diagonal((*size, 1)))
    o.data.transform(Matrix.Translation(center))
    b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = segs
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def mk_cyl(r, depth, center, verts=20, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=(0, 0, 0))
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, vertices=verts, location=(0, 0, 0))
    o = bpy.context.active_object
    o.data.transform(Matrix.Translation(center))
    b = o.modifiers.new("bevel", "BEVEL"); b.width = min(r, 0.03) * 0.6; b.segments = 3; b.limit_method = "ANGLE"
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def hair_cap(r, center, cut_z, tilt=0.55, scale=(1, 1, 1)):
    """Calotta di capelli: sfera tagliata da un piano inclinato (piu' bassa dietro)."""
    o = mk_sphere(r, (0, 0, 0), scale, seg=32, ring=16)
    bm = bmesh.new(); bm.from_mesh(o.data)
    n = Vector((0, tilt, 1)).normalized()  # dietro (+Y) piu' basso
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, cut_z), plane_no=n, clear_inner=True)
    bm.to_mesh(o.data); bm.free()
    o.data.transform(Matrix.Translation(center))
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.02
    return o


def character(k):
    name, skin, hstyle, hcol, top, pants, acc, kind = PEOPLE[k]
    CUR[0] = CHARS
    sk = mat(f"skin_{skin}", SKIN[skin], 0.55)
    tm = mat(f"top_{k}", top, 0.75 if kind != "blazer" else 0.5)
    pm = mat(f"pants_{k}", pants, 0.8)
    hm = mat(f"hair_{k}", hcol, 0.6)
    shoe = mat("shoe", "#f4f4f2", 0.5); sole = mat("sole", "#2b2d35", 0.8)
    eye = mat("eye", "#16181d", 0.2); white = mat("eye_white", "#ffffff", 0.2, emit="#ffffff", strength=0.4)
    blush = mat("blush", "#f29a8c", 0.7)
    root = empty(f"char_{k}", (0, 0, 0))
    hips = empty(f"{k}_hips", (0, 0, 0.42), 0, root)
    # gambe
    for side, sx in (("L", 0.095), ("R", -0.095)):
        leg = part(f"{k}_leg{side}", hips, (sx, 0, 0), lambda: mk_cyl(0.078, 0.36, (0, 0, -0.18), r2=0.07))
        leg.data.materials.append(pm)
        s = part(f"{k}_shoe{side}", leg, (0, 0, -0.36), lambda: mk_box((0.13, 0.22, 0.07), (0, -0.04, -0.03), bevel=0.03))
        s.data.materials.append(shoe)
        so = part(f"{k}_sole{side}", s, (0, 0, 0), lambda: mk_box((0.135, 0.225, 0.02), (0, -0.04, -0.06), bevel=0.008))
        so.data.materials.append(sole)
    # busto
    torso = part(f"{k}_torso", hips, (0, 0, 0), lambda: mk_box((0.38, 0.25, 0.46), (0, 0, 0.23), bevel=0.11, segs=5))
    torso.data.materials.append(tm)
    belt = part(f"{k}_belt", torso, (0, 0, 0), lambda: mk_box((0.385, 0.255, 0.07), (0, 0, 0.03), bevel=0.03))
    belt.data.materials.append(pm)
    if kind == "hoodie":
        hood = part(f"{k}_hood", torso, (0, 0, 0), lambda: mk_box((0.3, 0.12, 0.14), (0, 0.11, 0.42), bevel=0.05))
        hood.data.materials.append(tm)
        pk = part(f"{k}_pocket", torso, (0, 0, 0), lambda: mk_box((0.22, 0.02, 0.1), (0, -0.125, 0.13), bevel=0.02))
        pk.data.materials.append(mat(f"top_dk_{k}", mix(top, "#000000", 0.25), 0.8))
    if kind == "blazer":
        sh = part(f"{k}_shirt", torso, (0, 0, 0), lambda: mk_box((0.12, 0.02, 0.2), (0, -0.124, 0.34), bevel=0.02))
        sh.data.materials.append(mat("shirt_white", "#f7f7f4", 0.6))
        for sx in (-0.09, 0.09):
            lp = part(f"{k}_lapel{sx}", torso, (0, 0, 0), lambda: mk_box((0.06, 0.02, 0.22), (sx, -0.128, 0.32), bevel=0.01))
            lp.data.materials.append(mat(f"top_dk_{k}", mix(top, "#000000", 0.3), 0.5))
    if kind == "sweater":
        col_ = part(f"{k}_collar", torso, (0, 0, 0), lambda: mk_cyl(0.1, 0.04, (0, 0, 0.45)))
        col_.data.materials.append(mat(f"top_dk_{k}", mix(top, "#000000", 0.25), 0.8))
    if "tie" in acc:
        t = part(f"{k}_tie", torso, (0, 0, 0), lambda: mk_box((0.05, 0.02, 0.2), (0, -0.136, 0.33), bevel=0.01))
        t.data.materials.append(mat("tie_gold", COL["dir"], 0.4, 0.3))
    # braccia
    for side, sx in (("L", 0.235), ("R", -0.235)):
        arm = part(f"{k}_arm{side}", torso, (sx, 0, 0.4), lambda: mk_cyl(0.062, 0.3, (0, 0, -0.14), r2=0.055))
        arm.data.materials.append(tm)
        hand = part(f"{k}_hand{side}", arm, (0, 0, -0.32), lambda: mk_sphere(0.058, (0, 0, 0), (0.9, 0.8, 1.0), seg=16, ring=8))
        hand.data.materials.append(sk)
    # testa
    head = part(f"{k}_head", torso, (0, 0, 0.46), lambda: mk_sphere(0.27, (0, 0, 0.26), (1.0, 0.95, 0.95)))
    head.data.materials.append(sk)
    neck = part(f"{k}_neck", torso, (0, 0, 0.42), lambda: mk_cyl(0.07, 0.1, (0, 0, 0.04)))
    neck.data.materials.append(sk)
    for sx in (-0.09, 0.09):
        e = part(f"{k}_eye{sx}", head, (0, 0, 0), lambda: mk_sphere(0.034, (sx, -0.238, 0.25), (1, 0.6, 1.25), seg=16, ring=8))
        e.data.materials.append(eye)
        h = part(f"{k}_shine{sx}", head, (0, 0, 0), lambda: mk_sphere(0.011, (sx + 0.012, -0.258, 0.27), seg=8, ring=6))
        h.data.materials.append(white)
        b = part(f"{k}_blush{sx}", head, (0, 0, 0), lambda: mk_sphere(0.035, (sx * 1.55, -0.215, 0.19), (1, 0.4, 0.6), seg=12, ring=6))
        b.data.materials.append(blush)
        br = part(f"{k}_brow{sx}", head, (0, 0, 0), lambda: mk_box((0.07, 0.015, 0.016), (sx, -0.245, 0.33), bevel=0.006))
        br.data.materials.append(hm if hstyle != "bald" else mat("brow_dk", "#2a1b14", 0.6))
    def smile():
        bpy.ops.mesh.primitive_torus_add(major_radius=0.034, minor_radius=0.009, major_segments=24, minor_segments=8, location=(0, 0, 0))
        o = bpy.context.active_object
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -0.008), plane_no=(0, 0, 1), clear_outer=True)
        bm.to_mesh(o.data); bm.free()
        o.data.transform(Matrix.Translation((0, -0.247, 0.185)))
        for p in o.data.polygons: p.use_smooth = True
        return o
    m_ = part(f"{k}_mouth", head, (0, 0, 0), smile)
    m_.data.materials.append(mat("mouth", "#7a2e2e", 0.5))
    for sx in (-0.265, 0.265):
        ear = part(f"{k}_ear{sx}", head, (0, 0, 0), lambda: mk_sphere(0.045, (sx, 0.0, 0.24), (0.5, 0.8, 1), seg=12, ring=8))
        ear.data.materials.append(sk)
    # capelli
    def add(n, fn, m):
        o = part(f"{k}_{n}", head, (0, 0, 0), fn); o.data.materials.append(m); return o
    if hstyle in ("short", "long", "bun", "cap", "bob", "spiky", "curly"):
        add("hair", lambda: hair_cap(0.29, (0, 0.012, 0.26), 0.07, 0.55, (1.0, 0.97, 0.98)), hm)
    if hstyle == "long":
        add("hairback", lambda: mk_box((0.5, 0.14, 0.5), (0, 0.17, 0.12), bevel=0.06), hm)
    if hstyle == "bob":
        add("hairbob", lambda: mk_box((0.6, 0.42, 0.22), (0, 0.06, 0.14), bevel=0.09), hm)
        bpy.data.objects[f"{k}_hairbob"].modifiers.new("cut", "BEVEL")
    if hstyle == "bun":
        add("bun", lambda: mk_sphere(0.11, (0, 0.17, 0.5)), hm)
    if hstyle == "curly":
        for i in range(16):
            a = i * 2.4; rr = 0.1 + (i % 4) * 0.045
            add(f"curl{i}", lambda a=a, rr=rr: mk_sphere(0.08, (math.cos(a) * rr, 0.04 + math.sin(a) * rr * 0.9, 0.45 + (i % 3) * 0.02), seg=10, ring=6), hm)
    if hstyle == "spiky":
        for i in range(7):
            a = -0.9 + i * 0.3
            add(f"spike{i}", lambda a=a: mk_cyl(0.06, 0.16, (math.sin(a) * 0.2, 0.02, 0.5 + math.cos(a) * 0.04), verts=8, r2=0.0), hm)
    if hstyle == "cap":
        cm = mat(f"cap_{k}", COL["seo"], 0.6)
        add("cap", lambda: hair_cap(0.3, (0, 0.0, 0.28), 0.1, 0.0), cm)
        add("brim", lambda: mk_box((0.3, 0.2, 0.025), (0, -0.3, 0.38), bevel=0.01), cm)
    if "cap_back" in acc:
        cm = mat("cap_tu", "#1d2028", 0.6)
        add("cap", lambda: hair_cap(0.3, (0, 0.0, 0.28), 0.1, 0.0), cm)
        add("brim", lambda: mk_box((0.26, 0.18, 0.025), (0, 0.3, 0.36), bevel=0.01), cm)
        add("caplogo", lambda: mk_box((0.08, 0.01, 0.05), (0, -0.29, 0.42), bevel=0.004), neon("mon", 2))
    if hstyle == "beanie":
        bm_ = mat(f"beanie_{k}", COL["col"], 0.9)
        add("beanie", lambda: hair_cap(0.305, (0, 0.0, 0.27), 0.12, 0.1, (1, 1, 1.08)), bm_)
        add("beanie_fold", lambda: mk_cyl(0.295, 0.08, (0, 0.0, 0.33)), bm_)
        add("pompom", lambda: mk_sphere(0.07, (0, 0.0, 0.62), seg=12, ring=8), bm_)
    if "beard" in acc:
        def beard():
            o = mk_sphere(0.282, (0, 0, 0), (1.0, 0.97, 0.95), seg=32, ring=16)
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -0.09), plane_no=(0, 0.35, 1), clear_outer=True)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0.06, 0), plane_no=(0, 1, 0), clear_outer=True)
            bm.to_mesh(o.data); bm.free()
            o.data.transform(Matrix.Translation((0, 0, 0.255)))
            sol = o.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.025
            return o
        add("beard", beard, mat("beard", "#2a1b14", 0.8))
    if "glasses" in acc:
        gm = mat("glasses", "#15161a", 0.3)
        for sx in (-0.09, 0.09):
            add(f"lens{sx}", lambda sx=sx: (lambda o: (o.data.transform(Matrix.Rotation(math.pi / 2, 4, "X")), o)[1])(mk_cyl(0.058, 0.012, (0, 0, 0), verts=24)), gm)
            o = bpy.data.objects[f"{k}_lens{sx}"]; o.location = (sx, -0.27, 0.255)
            o.modifiers.clear(); sol = o.modifiers.new("w", "WIREFRAME"); sol.thickness = 0.012
        add("bridge", lambda: mk_box((0.06, 0.01, 0.01), (0, -0.27, 0.265), bevel=0.003), gm)
    if "headphones" in acc:
        hp = neon(k, 1.5) if k != "aud" else mat("hp_teal", COL["aud"], 0.4)
        add("hp_band", lambda: (lambda o: o)(mk_box((0.6, 0.05, 0.05), (0, 0.0, 0.56), bevel=0.02)), mat("hp_black", "#15161a", 0.4))
        for sx in (-0.29, 0.29):
            add(f"hp_cup{sx}", lambda sx=sx: (lambda o: (o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y")), o.data.transform(Matrix.Translation((sx, 0, 0.26))), o)[2])(mk_cyl(0.085, 0.07, (0, 0, 0))), hp)
            add(f"hp_post{sx}", lambda sx=sx: mk_box((0.03, 0.04, 0.3), (sx * 1.03, 0, 0.42), bevel=0.01), mat("hp_black", "#15161a", 0.4))
    CUR[0] = OFFICE
    return root


chars = {k: character(k) for k in PEOPLE}
# in fila per l'export (le posizioni vere le decide l'app)
for i, (k, r) in enumerate(chars.items()):
    r.location = (-6 + i * 0.9, -12, 0)


# --------------------------------------------------------------------- export
def apply_all_modifiers(coll):
    for o in coll.all_objects:
        if o.type == "MESH" and o.modifiers:
            bpy.context.view_layer.objects.active = o
            for mname in [m.name for m in o.modifiers]:
                try:
                    bpy.ops.object.modifier_apply(modifier=mname)
                except Exception as ex:
                    print("mod", o.name, mname, ex)


def export(coll, path):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in coll.all_objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_lights=False, export_cameras=False,
                              export_image_format="JPEG", export_jpeg_quality=85)
    print("export", path, os.path.getsize(path) // 1024, "KB")


export(OFFICE, os.path.join(OUT, "office.glb"))
for i, (k, r) in enumerate(chars.items()):
    r.location = (0, 0, 0)
export(CHARS, os.path.join(OUT, "characters.glb"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "ufficio.blend"))


# --------------------------------------------------------------------- render (opzionale)
def render_scene(path, res, cam_loc, look, lens=35, samples=64, ortho=None):
    world = bpy.data.worlds.new("w") if not SC.world else SC.world
    SC.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = srgb("#0b0d14")
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); SC.collection.objects.link(cam)
    cam.location = cam_loc
    d = Vector(look) - Vector(cam_loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    if ortho:
        cd.type = "ORTHO"; cd.ortho_scale = ortho
    SC.camera = cam
    SC.render.engine = "CYCLES"; SC.cycles.samples = samples; SC.cycles.use_denoising = True
    SC.cycles.device = "CPU"
    SC.render.resolution_x, SC.render.resolution_y = res
    SC.render.filepath = path
    SC.view_settings.view_transform = "AgX"
    SC.view_settings.look = "AgX - Punchy" if "AgX - Punchy" in [l for l in ["AgX - Punchy"]] else "None"
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


if "--render" in sys.argv:
    # luci della scena per il render
    def area(name, loc, size, energy, color="#ffe6c7", rot=(0, 0, 0)):
        ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = energy; ld.color = srgb(color)[:3]
        lo = bpy.data.objects.new(name, ld); lo.location = loc; lo.rotation_euler = rot; SC.collection.objects.link(lo)
    for x in (-10, -3.5, 3.5, 10):
        for y in (-4, 3, 7):
            area(f"ceil{x}{y}", (x, y, 4.5), 4, 380)
    area("moon", (-20, -2, 6), 8, 600, "#9fb8ff", (0, -1.2, 0))
    # personaggi al loro posto
    import mathutils
    for k, r in chars.items():
        a = bpy.data.objects.get(f"anchor_{k}")
        if not a:
            continue
        mw = a.matrix_world
        r.location = mw.translation + Vector((0, 0, 0.05 if k != "tu" else 0.22))
        r.rotation_euler = (0, 0, mw.to_euler().z)
        for side in "LR":
            bpy.data.objects[f"{k}_leg{side}"].rotation_euler = (math.radians(-80), 0, 0)
            if k != "tu":
                bpy.data.objects[f"{k}_arm{side}"].rotation_euler = (math.radians(-55), 0, 0)
    out = sys.argv[sys.argv.index("--render") + 1] if len(sys.argv) > sys.argv.index("--render") + 1 and not sys.argv[sys.argv.index("--render") + 1].startswith("--") else "hero.png"
    render_scene(os.path.join(OUT, out), (int(os.environ.get("RW", 1600)), int(os.environ.get("RH", 900))), (16, -20, 15), (0, 1.5, 0), lens=30, samples=int(os.environ.get("SAMPLES", 48)))
