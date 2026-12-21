"""Gridolu-Jellys in 3D (Blender, Cycles) – Standbilder und später der Film.

Aufruf (Blender als Python-Modul, `pip install bpy`):
    python3 Tools/video/jelly3d/szene.py <nahaufnahme|insel|gruppe> <ausgabe.png> [--samples 64] [--scale 100]
"""

import argparse
import math
import random
import sys

import bpy
from mathutils import Vector

# Farben wie in der App (Theme.swift).
INK = (0.106, 0.075, 0.251)
COLORS = {
    "coral": (1.000, 0.420, 0.290),
    "sun": (1.000, 0.784, 0.239),
    "mint": (0.239, 0.839, 0.639),
    "sky": (0.298, 0.490, 1.000),
    "violet": (0.706, 0.420, 1.000),
    "pink": (1.000, 0.561, 0.780),
}


def srgb(c):
    """sRGB → linear (Blender rechnet linear)."""
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------- Materialien ----------

def mat_gummy(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["Subsurface Weight"].default_value = 0.55
    b.inputs["Subsurface Radius"].default_value = (0.9, 0.6, 0.45)
    b.inputs["Subsurface Scale"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Specular IOR Level"].default_value = 0.6
    return m


def mat_simple(name, color, rough=0.4, emit=0.0, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = srgb(color)
        b.inputs["Emission Strength"].default_value = emit
    return m


def mat_water():
    m = bpy.data.materials.new("Wasser")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb((0.20, 0.62, 0.86))
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Coat Weight"].default_value = 0.6
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def link(obj):
    bpy.context.collection.objects.link(obj)


def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


# ---------- Jelly ----------

def jelly(name, color, loc=(0, 0, 0), rot_z=0.0, size=1.0, mood="happy", squash=1.0, look=(0.0, 0.0)):
    """Jelly wie in der App: weicher Gummi-Würfel, große Augen mit Glanzpunkt, kleiner Mund."""
    root = bpy.data.objects.new(name, None)
    link(root)
    root["eyes"] = []
    eyes = []

    bpy.ops.mesh.primitive_cube_add(size=1.0)
    body = bpy.context.object
    body.name = name + "-Körper"
    body.scale = (1.0, 0.92, 0.9 * squash)
    bev = body.modifiers.new("Rund", "BEVEL")
    bev.width = 0.3
    bev.segments = 10
    bev.limit_method = "NONE"
    sub = body.modifiers.new("Weich", "SUBSURF")
    sub.levels = sub.render_levels = 2
    smooth(body)
    body.data.materials.append(mat_gummy(name + "-Gummi", color))
    body.location = (0, 0, 0.45 * squash)
    body.parent = root

    white = mat_simple("Augenweiß", (1, 1, 1), rough=0.25)
    black = mat_simple("Pupille", INK, rough=0.15)
    shine = mat_simple("Glanz", (1, 1, 1), emit=4.0)
    face_y = -0.46
    eye_z = 0.52 * squash
    for side in (-1, 1):
        x = side * 0.19
        if mood == "sleepy":
            bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.14, rotation=(0, math.pi / 2, 0),
                                                location=(x, face_y - 0.005, eye_z))
            lid = bpy.context.object
            lid.data.materials.append(black)
            lid.parent = root
            continue
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, segments=48, ring_count=24, location=(x, face_y + 0.02, eye_z))
        eye = bpy.context.object
        eye.scale = (1, 0.55, 1)
        smooth(eye)
        eye.data.materials.append(white)
        eye.parent = root
        eyes.append(eye)
        px, pz = x + look[0] * 0.035, eye_z + look[1] * 0.035
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, segments=32, ring_count=16, location=(px, face_y - 0.035, pz))
        pupil = bpy.context.object
        pupil.scale = (1, 0.5, 1)
        smooth(pupil)
        pupil.data.materials.append(black)
        pupil.parent = root
        eyes.append(pupil)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(px - 0.022, face_y - 0.065, pz + 0.025))
        glint = bpy.context.object
        smooth(glint)
        glint.data.materials.append(shine)
        glint.parent = root
        eyes.append(glint)

    # Mund: kleiner Bogen (bei „yay“ offen und breiter).
    curve = bpy.data.curves.new(name + "-Mund", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.022 if mood != "yay" else 0.03
    curve.bevel_resolution = 6
    spline = curve.splines.new("BEZIER")
    w = 0.09 if mood != "yay" else 0.13
    dip = 0.045 if mood in ("happy", "yay") else 0.0
    spline.bezier_points.add(2)
    pts = [(-w, 0, 0.0), (0, 0, -dip), (w, 0, 0.0)]
    for p, co in zip(spline.bezier_points, pts):
        p.co = co
        p.handle_left_type = p.handle_right_type = "AUTO"
    mouth = bpy.data.objects.new(name + "-Mund", curve)
    link(mouth)
    mouth.location = (0, face_y - 0.01, 0.30 * squash)
    mouth.data.materials.append(black)
    mouth.parent = root

    # Bäckchen
    blush = mat_simple("Bäckchen", (1.0, 0.45, 0.55), rough=0.6)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(side * 0.31, face_y + 0.035, 0.34 * squash))
        c = bpy.context.object
        c.scale = (1.3, 0.2, 0.7)
        smooth(c)
        c.data.materials.append(blush)
        c.parent = root

    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    root.scale = (size, size, size)
    EYES[root.name] = eyes
    return root


EYES = {}


# ---------- Welt ----------

def sky(top=(0.30, 0.55, 1.0), horizon=(1.0, 0.78, 0.62), strength=0.9):
    world = bpy.data.worlds.new("Himmel")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = srgb(horizon)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = srgb(top)
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def lights():
    sun = bpy.data.lights.new("Sonne", "SUN")
    sun.energy = 3.6
    sun.angle = math.radians(6)
    sun.color = (1.0, 0.88, 0.72)
    o = bpy.data.objects.new("Sonne", sun)
    link(o)
    o.rotation_euler = (math.radians(58), 0, math.radians(-30))
    fill = bpy.data.lights.new("Aufheller", "AREA")
    fill.energy = 450
    fill.size = 6
    fill.color = (0.85, 0.9, 1.0)
    f = bpy.data.objects.new("Aufheller", fill)
    link(f)
    f.location = (3, -6, 4)
    f.rotation_euler = (math.radians(60), 0, math.radians(25))
    rim = bpy.data.lights.new("Kante", "AREA")
    rim.energy = 900
    rim.size = 3
    rim.color = (1.0, 0.75, 0.9)
    r = bpy.data.objects.new("Kante", rim)
    link(r)
    r.location = (-3, 5, 3)
    r.rotation_euler = (math.radians(-60), 0, math.radians(200))


def island(radius=5.5):
    sand = mat_simple("Sand", (0.98, 0.86, 0.62), rough=0.85)
    grass = mat_simple("Gras", (0.45, 0.82, 0.42), rough=0.7)
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=0.8, vertices=96, location=(0, 0, -0.4))
    s = bpy.context.object
    b = s.modifiers.new("Rund", "BEVEL")
    b.width = 0.35
    b.segments = 8
    smooth(s)
    s.data.materials.append(sand)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=96, ring_count=48, location=(0, 0.6, -0.02))
    g = bpy.context.object
    g.scale = (radius * 0.78, radius * 0.7, 0.18)
    smooth(g)
    nt = grass.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = srgb((0.36, 0.74, 0.36))
    ramp.color_ramp.elements[1].color = srgb((0.55, 0.88, 0.45))
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    g.data.materials.append(grass)
    shore(radius)
    clouds()
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.25))
    w = bpy.context.object
    w.data.materials.append(mat_water())


def clouds(seed=11, count=5):
    rnd = random.Random(seed)
    m = mat_simple("Wolke", (1, 1, 1), rough=0.9)
    m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.4
    for k in range(count):
        cx, cy, cz = rnd.uniform(-16, 16), rnd.uniform(38, 55), rnd.uniform(5, 9)
        for j in range(6):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(1.2, 2.2),
                                                 location=(cx + rnd.uniform(-2.5, 2.5), cy + rnd.uniform(-0.8, 0.8), cz + rnd.uniform(-0.4, 0.8)))
            o = bpy.context.object
            o.scale = (1.3, 0.8, 0.75)
            smooth(o)
            o.data.materials.append(m)


def shore(radius):
    foam = mat_simple("Schaum", (1, 1, 1), rough=0.6)
    bpy.ops.mesh.primitive_torus_add(major_radius=radius + 0.15, minor_radius=0.12, location=(0, 0, -0.24),
                                     major_segments=128, minor_segments=12)
    t = bpy.context.object
    t.scale = (1, 1, 0.35)
    smooth(t)
    t.data.materials.append(foam)
    rnd = random.Random(2)
    stone = mat_simple("Stein", (0.62, 0.6, 0.66), rough=0.7)
    for _ in range(9):
        a = rnd.uniform(0, math.tau)
        r = radius * rnd.uniform(0.8, 0.95)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.12, 0.26), location=(math.cos(a) * r, math.sin(a) * r, 0.0))
        o = bpy.context.object
        o.scale = (1.3, 1, 0.6)
        smooth(o)
        o.data.materials.append(stone)


def palm(loc, height=3.2, lean=0.25, seed=1):
    rnd = random.Random(seed)
    trunk_m = mat_simple("Stamm", (0.62, 0.42, 0.26), rough=0.8)
    leaf_m = mat_simple("Blatt", (0.22, 0.68, 0.34), rough=0.5)
    x, y, z = loc
    top = Vector((x + lean, y, z + height))
    for i in range(7):
        t = i / 7
        p = Vector((x + lean * t * t, y, z + height * t + 0.2))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2 - 0.06 * t, location=p)
        seg = bpy.context.object
        seg.scale = (1, 1, 1.6)
        smooth(seg)
        seg.data.materials.append(trunk_m)
    for k in range(7):
        a = k / 7 * math.tau + rnd.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=top + d * 0.75 + Vector((0, 0, -0.15)))
        leaf = bpy.context.object
        leaf.scale = (0.85, 0.22, 0.05)
        leaf.rotation_euler = (0, math.radians(28), a)
        smooth(leaf)
        leaf.data.materials.append(leaf_m)
    for k in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=top + Vector((0.12 * math.cos(k * 2.1), 0.12 * math.sin(k * 2.1), -0.2)))
        c = bpy.context.object
        smooth(c)
        c.data.materials.append(mat_simple("Kokos", (0.45, 0.3, 0.18)))


def confetti(center, count=60, spread=(2.4, 1.5, 2.2), seed=3):
    rnd = random.Random(seed)
    mats = [mat_simple("Konfetti" + k, c, rough=0.3, emit=0.3) for k, c in COLORS.items()]
    for i in range(count):
        p = Vector(center) + Vector((rnd.uniform(-1, 1) * spread[0], rnd.uniform(-1, 1) * spread[1], rnd.uniform(0, 1) * spread[2]))
        bpy.ops.mesh.primitive_plane_add(size=0.09, location=p,
                                         rotation=(rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)))
        o = bpy.context.object
        o.scale = (1, 0.45, 1)
        o.data.materials.append(rnd.choice(mats))


def flowers(count, radius, seed=5):
    rnd = random.Random(seed)
    petal = [mat_simple("Blüte" + k, c, rough=0.5) for k, c in (("p", COLORS["pink"]), ("s", COLORS["sun"]), ("w", (1, 1, 1)))]
    for _ in range(count):
        a, r = rnd.uniform(0, math.tau), rnd.uniform(1.2, radius)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(math.cos(a) * r, math.sin(a) * r * 0.85 + 0.4, 0.17))
        f = bpy.context.object
        f.scale = (1, 1, 0.5)
        smooth(f)
        f.data.materials.append(rnd.choice(petal))


def camera(loc, target, lens=50, dof=None, fstop=2.8):
    cam = bpy.data.cameras.new("Kamera")
    cam.lens = lens
    o = bpy.data.objects.new("Kamera", cam)
    link(o)
    o.location = loc
    direction = Vector(target) - Vector(loc)
    o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    if dof:
        cam.dof.use_dof = True
        cam.dof.focus_distance = (Vector(dof) - Vector(loc)).length
        cam.dof.aperture_fstop = fstop
    return o


def render_setup(samples, scale):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = scale
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.35
    sc.render.film_transparent = False


# ---------- Szenen ----------

def scene_closeup():
    sky()
    lights()
    island(radius=7)
    flowers(30, 5)
    jelly("Zuzu", COLORS["mint"], loc=(0, 0, 0.05), rot_z=math.radians(-8), mood="yay", look=(0.2, 0.3))
    jelly("Momo", COLORS["pink"], loc=(-1.6, 2.4, 0.05), rot_z=math.radians(20), size=0.9, look=(0.6, 0))
    jelly("Kiki", COLORS["sky"], loc=(1.8, 2.8, 0.05), rot_z=math.radians(-25), size=0.9, look=(-0.6, 0))
    palm((-3.5, 6, 0), seed=2)
    confetti((0, -0.3, 0.9), count=70, spread=(1.6, 0.9, 1.4))
    camera((0.0, -4.3, 1.2), (0.0, 0, 0.78), lens=50, dof=(0, -0.45, 0.55), fstop=2.4)


def scene_island():
    sky()
    lights()
    island(radius=5.5)
    flowers(45, 4.6)
    palm((-2.8, 2.2, 0), height=3.4, lean=0.4, seed=1)
    palm((2.6, 2.8, 0), height=2.8, lean=-0.35, seed=4)
    spots = [("coral", (-1.6, 0.2)), ("sun", (-0.4, 1.2)), ("mint", (0.6, -0.4)), ("sky", (1.8, 0.6)),
             ("violet", (0.4, 2.4)), ("pink", (-1.9, 2.2))]
    for i, (c, (x, y)) in enumerate(spots):
        jelly("J" + c, COLORS[c], loc=(x, y, 0.1), rot_z=math.radians(random.Random(i).uniform(-25, 25)), size=0.85,
              look=(-x * 0.2, 0.2))
    camera((0.6, -9.0, 6.4), (0, 1.0, 0.1), lens=36)


def scene_group():
    sky(top=(0.55, 0.62, 1.0), horizon=(1.0, 0.72, 0.62))
    lights()
    island(radius=7)
    flowers(25, 5, seed=9)
    ring = [("coral", -2.0, 1.0, "yay"), ("sun", -1.0, 1.7, "happy"), ("sky", 0.4, 1.9, "yay"),
            ("violet", 1.6, 1.4, "happy"), ("pink", 2.4, 0.5, "yay")]
    for c, x, y, mood in ring:
        jelly("G" + c, COLORS[c], loc=(x, y, 0.05), rot_z=math.atan2(x, 4) * 0.8, size=0.85, mood=mood,
              look=(-x * 0.25, -0.3))
    jelly("Zuzu", COLORS["mint"], loc=(0, -0.6, 0.05), size=1.05, mood="happy", squash=0.92, look=(0, 0.4))
    confetti((0, 0.8, 1.6), count=90, spread=(3, 1.5, 1.8), seed=7)
    palm((-4.5, 5, 0), seed=3)
    palm((4.2, 5.5, 0), lean=-0.3, seed=6)
    camera((0, -6.4, 3.4), (0, 0.7, 0.45), lens=32, dof=(0, -0.6, 0.5), fstop=5.0)


def key_scale(obj, frame, sx, sz):
    obj.scale = (sx, sx, sz)
    obj.keyframe_insert("scale", frame=frame)


def scene_landing():
    """3-Sekunden-Test: Zuzu plumpst auf die Insel, quetscht sich, wackelt aus, blinzelt; die anderen hüpfen."""
    sky()
    lights()
    island(radius=7)
    flowers(30, 5)
    palm((-3.5, 6, 0), seed=2)
    palm((3.8, 6.5, 0), lean=-0.3, seed=5)
    zuzu = jelly("Zuzu", COLORS["mint"], loc=(0, 0, 0.05), mood="yay", look=(0, 0.3))
    momo = jelly("Momo", COLORS["pink"], loc=(-1.7, 2.3, 0.05), rot_z=math.radians(20), size=0.9, look=(0.6, -0.2))
    kiki = jelly("Kiki", COLORS["sky"], loc=(1.8, 2.6, 0.05), rot_z=math.radians(-25), size=0.9, look=(-0.6, -0.2))
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 90
    sc.render.fps = 30
    land = 22
    for f in range(1, 91):
        if f < land:                      # Fall (beschleunigt) mit leichter Drehung
            t = (f - 1) / (land - 1)
            zuzu.location = (0, 0, 0.05 + 4.2 * (1 - t * t))
            zuzu.rotation_euler = (0, 0, math.radians(25 * (1 - t)))
            sx, sz = 0.94, 1.1             # im Fall etwas gestreckt
        else:                             # Aufprall: gedämpfte Schwingung
            t = (f - land) / 30
            k = math.exp(-3.2 * t) * math.cos(t * 2 * math.pi * 2.2)
            zuzu.location = (0, 0, 0.05)
            zuzu.rotation_euler = (0, 0, 0)
            sz = 1 - 0.32 * k
            sx = 1 + 0.17 * k
        zuzu.keyframe_insert("location", frame=f)
        zuzu.keyframe_insert("rotation_euler", frame=f)
        key_scale(zuzu, f, sx, sz)
    # Die anderen hüpfen vor Freude (Bild 40 und 46).
    for obj, start in ((momo, 40), (kiki, 46)):
        base = obj.location.copy()
        for f in range(1, 91):
            t = (f - start) / 14
            h = 0.9 * 4 * t * (1 - t) if 0 <= t <= 1 else 0
            obj.location = base + Vector((0, 0, h))
            obj.keyframe_insert("location", frame=f)
            k = math.exp(-4 * max(0, t - 1)) * math.cos(max(0, t - 1) * 9) if t > 1 else (0.0 if t < 0 else 0)
            key_scale(obj, f, 0.9 * (1 + 0.12 * k), 0.9 * (1 - 0.2 * k))
    # Blinzeln: Zuzu bei 60, Momo bei 72.
    for name, b in (("Zuzu", 60), ("Momo", 72)):
        for e in EYES[name]:
            z0 = e.scale.z
            for f, v in ((b - 2, 1), (b, 0.08), (b + 2, 1)):
                e.scale.z = z0 * v
                e.keyframe_insert("scale", index=2, frame=f)
    # Konfetti erscheint beim Aufprall.
    confetti((0, -0.3, 0.9), count=70, spread=(1.6, 0.9, 1.4))
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("Konfetti")]:
        top = o.location.copy()
        o.scale = (0, 0, 0)
        o.keyframe_insert("scale", frame=land)
        o.scale = (1, 0.45, 1)
        o.keyframe_insert("scale", frame=land + 4)
        o.location = top - Vector((0, 0, 1.2))
        o.keyframe_insert("location", frame=land)
        o.location = top
        o.keyframe_insert("location", frame=land + 12)
        o.location = top - Vector((0, 0, 0.9))
        o.keyframe_insert("location", frame=90)
    cam = camera((0.0, -4.8, 1.35), (0.0, 0, 0.85), lens=48, dof=(0, -0.45, 0.55), fstop=2.6)
    cam.keyframe_insert("location", frame=1)
    cam.location = (0.0, -4.2, 1.2)
    cam.keyframe_insert("location", frame=90)


def bounce(obj, start, frames=14, height=0.9, base_scale=1.0):
    """Ein Freudenhüpfer ab Bild `start` (Ort und Quetschen werden ab dort neu geschlüsselt)."""
    base = obj.location.copy()
    for f in range(start - 1, start + frames + 25):
        t = (f - start) / frames
        h = height * 4 * t * (1 - t) if 0 <= t <= 1 else 0.0
        obj.location = base + Vector((0, 0, h))
        obj.keyframe_insert("location", frame=f)
        if t < 0:
            k = 0.0
        elif t <= 1:
            k = -0.25 * math.sin(math.pi * t)          # in der Luft gestreckt
        else:
            u = (f - start - frames) / 30
            k = math.exp(-4 * u) * math.cos(u * 2 * math.pi * 2.2)
        key_scale(obj, f, base_scale * (1 + 0.14 * k), base_scale * (1 - 0.24 * k))
    obj.location = base


def blink(name, frame):
    for e in EYES[name]:
        z0 = e.scale.z
        for f, v in ((frame - 2, 1), (frame, 0.08), (frame + 2, 1)):
            e.scale.z = z0 * v
            e.keyframe_insert("scale", index=2, frame=f)
        e.scale.z = z0


def look(name, frame, dx, dz=0.0, hold=0):
    """Pupillen (und Glanzpunkte) verschieben – ab `frame` in 6 Bildern."""
    for e in EYES[name]:
        if e.name.startswith("Pupille") or e.data.materials[0].name.startswith(("Pupille", "Glanz")):
            x0 = e.get("x0", e.location.x)
            z0 = e.get("z0", e.location.z)
            e["x0"], e["z0"] = x0, z0
            e.keyframe_insert("location", frame=frame)
            e.location.x, e.location.z = x0 + dx, z0 + dz
            e.keyframe_insert("location", frame=frame + 6)


def scene_film():
    """15-Sekunden-Film „Ein neues Jelly ist da“ (450 Bilder, 30 fps). Abspann kommt per ffmpeg."""
    sky()
    lights()
    island(radius=7)
    flowers(34, 5.2)
    palm((-3.5, 6, 0), seed=2)
    palm((3.8, 6.5, 0), lean=-0.3, seed=5)
    zuzu = jelly("Zuzu", COLORS["mint"], loc=(0, 0, 0.05), mood="yay", look=(0, 0.3))
    momo = jelly("Momo", COLORS["pink"], loc=(-1.7, 2.3, 0.05), rot_z=math.radians(20), size=0.9, look=(0.3, 0.9))
    kiki = jelly("Kiki", COLORS["sky"], loc=(1.8, 2.6, 0.05), rot_z=math.radians(-25), size=0.9, look=(-0.3, 0.9))
    sunny = jelly("Sunny", COLORS["sun"], loc=(-3.2, 4.2, 0.05), rot_z=math.radians(30), size=0.8, look=(0.6, 0.5))
    vio = jelly("Vio", COLORS["violet"], loc=(3.4, 4.6, 0.05), rot_z=math.radians(-35), size=0.8, look=(-0.6, 0.5))
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 450
    sc.render.fps = 30
    start, land = 18, 40
    for f in range(1, 451):
        if f < land:
            t = max(0.0, (f - start) / (land - start))
            zuzu.location = (0, 0, 0.05 + 6.0 * (1 - t * t))
            zuzu.rotation_euler = (0, 0, math.radians(30 * (1 - t)))
            sx, sz = 0.94, 1.1
        else:
            t = (f - land) / 30
            k = math.exp(-3.0 * t) * math.cos(t * 2 * math.pi * 2.2)
            zuzu.location = (0, 0, 0.05)
            zuzu.rotation_euler = (0, 0, 0)
            sz, sx = 1 - 0.32 * k, 1 + 0.17 * k
        if f <= land + 90 or f == 451:
            zuzu.keyframe_insert("location", frame=f)
            zuzu.keyframe_insert("rotation_euler", frame=f)
            key_scale(zuzu, f, sx, sz)
    # Die anderen schauen hoch, dann zu Zuzu und hüpfen vor Freude.
    for name, dx in (("Momo", 0.03), ("Kiki", -0.03), ("Sunny", 0.04), ("Vio", -0.04)):
        look(name, land + 2, dx, -0.03)
    bounce(momo, 70, base_scale=0.9)
    bounce(kiki, 78, base_scale=0.9)
    bounce(sunny, 86, height=0.7, base_scale=0.8)
    bounce(vio, 92, height=0.7, base_scale=0.8)
    blink("Zuzu", 112)
    look("Zuzu", 140, -0.03)
    look("Zuzu", 175, 0.03)
    look("Zuzu", 210, 0.0, 0.0)
    blink("Momo", 190)
    blink("Kiki", 232)
    bounce(zuzu, 250, height=0.8)
    bounce(momo, 262, base_scale=0.9)
    bounce(kiki, 268, base_scale=0.9)
    bounce(sunny, 274, height=0.6, base_scale=0.8)
    bounce(vio, 280, height=0.6, base_scale=0.8)
    blink("Zuzu", 330)
    # Konfetti beim Aufprall und beim Jubel.
    confetti((0, -0.3, 0.9), count=80, spread=(2.0, 1.0, 1.5))
    pieces = [o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("Konfetti")]
    for i, o in enumerate(pieces):
        top = o.location.copy()
        burst = land if i % 2 == 0 else 250
        o.scale = (0, 0, 0)
        o.keyframe_insert("scale", frame=burst)
        o.scale = (1, 0.45, 1)
        o.keyframe_insert("scale", frame=burst + 4)
        o.location = top - Vector((0, 0, 1.2))
        o.keyframe_insert("location", frame=burst)
        o.location = top
        o.keyframe_insert("location", frame=burst + 12)
        o.location = top - Vector((0, 0, 1.6))
        o.keyframe_insert("location", frame=burst + 150)
        o.rotation_euler.x += 6
        o.keyframe_insert("rotation_euler", frame=burst + 150)
    # Kamera: weit (Insel) → heran an Zuzu → langsam seitlich.
    target = bpy.data.objects.new("Ziel", None)
    link(target)
    cam = camera((0, -7.5, 3.0), (0, 1.2, 0.9), lens=40)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis, con.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    for f, loc, tgt in ((1, (0, -7.5, 3.0), (0, 1.2, 1.4)), (36, (0, -7.2, 2.6), (0, 0.6, 1.2)),
                        (120, (0, -4.6, 1.3), (0, 0, 0.8)), (240, (0.5, -4.4, 1.3), (0, 0, 0.8)),
                        (330, (0.2, -5.4, 1.8), (0, 0.8, 0.9)), (450, (-0.6, -6.6, 2.4), (0, 1.0, 1.0))):
        cam.location = loc
        cam.keyframe_insert("location", frame=f)
        target.location = tgt
        target.keyframe_insert("location", frame=f)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = zuzu
    cam.data.dof.aperture_fstop = 3.2
    for a in bpy.data.actions:
        for fc in getattr(a, "fcurves", []):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", choices=["nahaufnahme", "insel", "gruppe", "landung", "film"])
    ap.add_argument("--frames", default="", help="Film: z. B. 1-90 (rendert PNG-Folge nach out###)")
    ap.add_argument("out")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--scale", type=int, default=100)
    a = ap.parse_args(argv)
    reset()
    {"nahaufnahme": scene_closeup, "insel": scene_island, "gruppe": scene_group, "landung": scene_landing, "film": scene_film}[a.scene]()
    render_setup(a.samples, a.scale)
    sc = bpy.context.scene
    if a.frames:
        first, last = (int(x) for x in a.frames.split("-"))
        sc.frame_start, sc.frame_end = first, last
        sc.render.filepath = a.out
        sc.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(animation=True)
    else:
        sc.render.filepath = a.out
        bpy.ops.render.render(write_still=True)
    print("fertig:", a.out)
