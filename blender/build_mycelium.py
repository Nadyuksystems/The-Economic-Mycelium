"""Build the Economic Mycelium neural-network visualisation in Blender.

Run from Blender (or the MCP bridge):

    import runpy
    runpy.run_path(r"C:\\The Economic Mycelium Project\\blender\\build_mycelium.py")

Everything is procedural and idempotent: re-running rebuilds the scene from
mycelium_graph.py. Geometry is baked into a handful of joined meshes carrying
per-vertex colour attributes, so the whole graph renders as ~5 objects.

Attributes written to every mesh:
    "stress" FLOAT_COLOR POINT -> RGB = stress colour, A = emission scalar
    "flow"   FLOAT_COLOR POINT -> R = arc position, G = propagation distance,
                                  B = transmission weight, A = 1

Engine: EEVEE Next. Bloom is done in the compositor (EEVEE lost its bloom pass
in 4.2), which also gives us the terminal-CRT dispersion.
"""

from __future__ import annotations

import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Quaternion, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    r"C:\The Economic Mycelium Project\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import mycelium_graph as MG  # noqa: E402

try:
    import importlib
    importlib.reload(MG)
except Exception:
    pass


# ==========================================================================
# configuration
# ==========================================================================

CFG = dict(
    resolution=(2560, 1440),
    samples=96,
    frames=240,
    animate=True,
    orbit_degrees=16.0,
    labels=True,
    label_min_importance=0.60,
    volumetrics=True,
    out_dir=os.path.join(os.path.dirname(HERE), "renders", "mycelium"),
)

RING_MAIN = 8
SEG_MAIN = 16
RING_CAP = 4
SEG_CAP = 11

R_NODE = 0.048          # base node radius
R_NODE_GAIN = 0.125     # importance -> extra radius
R_FIL = 0.0105          # base filament radius
R_FIL_GAIN = 0.0225     # weight -> extra radius
R_CAP = 0.0090          # capillary radius

HALO_SCALE = 2.35
PULSE_K = 2.6           # wave repeats across the propagation depth
PULSE_SHARP = 14.0


# ==========================================================================
# scene teardown
# ==========================================================================

def wipe():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for db in (bpy.data.meshes, bpy.data.materials, bpy.data.curves,
               bpy.data.lights, bpy.data.cameras, bpy.data.node_groups,
               bpy.data.worlds):
        for item in list(db):
            if item.users == 0:
                db.remove(item)
    try:
        for _ in range(3):
            bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True,
                                           do_recursive=True)
    except Exception:
        pass


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


# ==========================================================================
# geometry primitives
# ==========================================================================

def icosphere_template(subdiv=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [[l.vert.index for l in f.loops] for f in bm.faces]
    bm.free()
    return verts, faces


class MeshBuilder:
    """Accumulates verts / faces / per-vertex attributes, then bakes a mesh."""

    def __init__(self, name):
        self.name = name
        self.v = []
        self.f = []
        self.stress = []
        self.flow = []

    def add_sphere(self, tmpl, center, radius, col, flow):
        tv, tf = tmpl
        base = len(self.v)
        cx, cy, cz = center
        for p in tv:
            self.v.append((cx + p.x * radius, cy + p.y * radius, cz + p.z * radius))
            self.stress.append(col)
            self.flow.append(flow)
        for face in tf:
            self.f.append([base + i for i in face])

    def add_tube(self, pts, radii, cols, flows, ring=8):
        n = len(pts)
        if n < 2:
            return
        base = len(self.v)

        tangents = []
        for i in range(n):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == n - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            if t.length < 1e-9:
                t = Vector((0, 0, 1))
            tangents.append(t.normalized())

        ref = Vector((0, 0, 1))
        if abs(tangents[0].dot(ref)) > 0.95:
            ref = Vector((1, 0, 0))
        normal = tangents[0].cross(ref).normalized()

        for i in range(n):
            if i > 0:
                q = tangents[i - 1].rotation_difference(tangents[i])
                normal = (q @ normal).normalized()
            binormal = tangents[i].cross(normal).normalized()
            r = radii[i]
            for j in range(ring):
                a = 2.0 * math.pi * j / ring
                off = normal * (math.cos(a) * r) + binormal * (math.sin(a) * r)
                p = pts[i] + off
                self.v.append((p.x, p.y, p.z))
                self.stress.append(cols[i])
                self.flow.append(flows[i])

        for i in range(n - 1):
            a0 = base + i * ring
            a1 = base + (i + 1) * ring
            for j in range(ring):
                k = (j + 1) % ring
                self.f.append([a0 + j, a0 + k, a1 + k, a1 + j])

    def bake(self, coll, material):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        me.validate(verbose=False)

        for attr_name, data in (("stress", self.stress), ("flow", self.flow)):
            at = me.color_attributes.new(name=attr_name, type='FLOAT_COLOR',
                                         domain='POINT')
            flat = []
            for c in data:
                flat.extend(c)
            at.data.foreach_set("color", flat)

        me.shade_smooth()
        ob = bpy.data.objects.new(self.name, me)
        ob.data.materials.append(material)
        coll.objects.link(ob)
        return ob


# ==========================================================================
# materials
# ==========================================================================

def _sock(node, name, value):
    """Set an input socket or a property, whichever this Blender exposes."""
    try:
        node.inputs[name].default_value = value
        return True
    except (KeyError, TypeError, AttributeError):
        pass
    for prop in (name.lower().replace(" ", "_"), name):
        if hasattr(node, prop):
            try:
                setattr(node, prop, value)
                return True
            except Exception:
                pass
    return False


def action_fcurves(ad):
    """F-curves of an animated ID, across Blender's legacy and slotted Actions.

    Blender 5.x replaced Action.fcurves with layers -> strips -> channelbags
    keyed by the owner's action slot."""
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    slot = getattr(ad, "action_slot", None)
    for layer in getattr(act, "layers", []):
        for strip in getattr(layer, "strips", []):
            cbs = []
            if slot is not None and hasattr(strip, "channelbag"):
                try:
                    cb = strip.channelbag(slot)
                except Exception:
                    cb = None
                if cb:
                    cbs.append(cb)
            if not cbs:
                cbs = list(getattr(strip, "channelbags", []))
            for cb in cbs:
                out.extend(getattr(cb, "fcurves", []))
    return out


def _time_node(nt, x=-1900, y=0):
    """A Value node animated 0 -> depth over the frame range: the pulse clock."""
    t = nt.nodes.new("ShaderNodeValue")
    t.location = (x, y)
    t.label = "T"
    t.name = "MyceliumTime"
    if not CFG["animate"]:
        t.outputs[0].default_value = 0.0
        return t
    span = PULSE_K * 3.0
    t.outputs[0].default_value = 0.0
    t.outputs[0].keyframe_insert("default_value", frame=1)
    t.outputs[0].default_value = span
    t.outputs[0].keyframe_insert("default_value", frame=CFG["frames"] + 1)
    for fc in action_fcurves(nt.animation_data):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
        try:
            m = fc.modifiers.new('CYCLES')
            m.mode_before = 'REPEAT_OFFSET'
            m.mode_after = 'REPEAT_OFFSET'
        except Exception:
            pass
    return t


def emissive_material(name, base_strength, pulse_gain, roughness=0.35,
                      surface_tint=0.04):
    """Attribute-driven emissive shader with a propagation pulse."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (260, 0)
    _sock(bsdf, "Roughness", roughness)
    _sock(bsdf, "Metallic", 0.0)
    _sock(bsdf, "Specular IOR Level", 0.2)

    a_stress = nt.nodes.new("ShaderNodeAttribute")
    a_stress.location = (-1600, 320); a_stress.attribute_name = "stress"
    a_flow = nt.nodes.new("ShaderNodeAttribute")
    a_flow.location = (-1600, -320); a_flow.attribute_name = "flow"

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-1400, -320); sep.mode = 'RGB'
    nt.links.new(a_flow.outputs["Color"], sep.inputs["Color"])

    t = _time_node(nt, -1900, -120)

    def m(op, x, y, a=None, b=None, label=""):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op; n.location = (x, y); n.label = label
        if a is not None:
            if hasattr(a, "default_value") or hasattr(a, "node"):
                nt.links.new(a, n.inputs[0])
            else:
                n.inputs[0].default_value = a
        if b is not None:
            if hasattr(b, "default_value") or hasattr(b, "node"):
                nt.links.new(b, n.inputs[1])
            else:
                n.inputs[1].default_value = b
        return n

    # wave position = propagation distance * K - time
    n1 = m('MULTIPLY', -1200, -240, sep.outputs["Green"], PULSE_K, "dist*K")
    n2 = m('SUBTRACT', -1040, -240, n1.outputs[0], t.outputs[0], "-time")
    n3 = m('FRACT',    -880, -240, n2.outputs[0], None, "wrap")
    n4 = m('SUBTRACT', -720, -240, 1.0, n3.outputs[0], "invert")
    n5 = m('POWER',    -560, -240, n4.outputs[0], PULSE_SHARP, "sharpen")
    n6 = m('MULTIPLY', -400, -240, n5.outputs[0], sep.outputs["Blue"], "*weight")
    pulse = m('MULTIPLY', -240, -240, n6.outputs[0], pulse_gain, "gain")

    # emission strength = alpha*base + alpha*pulse
    s1 = m('MULTIPLY', -400, 120, a_stress.outputs["Alpha"], base_strength, "base")
    s2 = m('MULTIPLY', -240, 20, a_stress.outputs["Alpha"], pulse.outputs[0], "pulsed")
    s3 = m('ADD',      -60, 60, s1.outputs[0], s2.outputs[0], "total")
    nt.links.new(s3.outputs[0], bsdf.inputs["Emission Strength"])

    # emission colour blows out toward white at the pulse peak
    white = m('MINIMUM', -400, -420, pulse.outputs[0], 0.55, "clamp")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.location = (0, -180); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
    nt.links.new(white.outputs[0], mix.inputs["Factor"])
    nt.links.new(a_stress.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (1.0, 0.96, 0.90, 1.0)
    nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])

    dim = nt.nodes.new("ShaderNodeMix")
    dim.location = (0, 320); dim.data_type = 'RGBA'; dim.blend_type = 'MIX'
    dim.inputs["Factor"].default_value = surface_tint
    dim.inputs[6].default_value = (0.005, 0.012, 0.016, 1.0)
    nt.links.new(a_stress.outputs["Color"], dim.inputs[7])
    nt.links.new(dim.outputs[2], bsdf.inputs["Base Color"])

    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def halo_material(name):
    """Fresnel-gated transparent glow shell around each node."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    mixsh = nt.nodes.new("ShaderNodeMixShader"); mixsh.location = (300, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent"); transp.location = (100, 120)
    emit = nt.nodes.new("ShaderNodeEmission"); emit.location = (100, -140)

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.location = (-700, -160); attr.attribute_name = "stress"
    nt.links.new(attr.outputs["Color"], emit.inputs["Color"])

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.location = (-700, 200)
    lw.inputs["Blend"].default_value = 0.06

    inv = nt.nodes.new("ShaderNodeMath"); inv.location = (-520, 200)
    inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    pw = nt.nodes.new("ShaderNodeMath"); pw.location = (-360, 200)
    pw.operation = 'POWER'; pw.inputs[1].default_value = 3.4
    nt.links.new(inv.outputs[0], pw.inputs[0])

    fac = nt.nodes.new("ShaderNodeMath"); fac.location = (-200, 200)
    fac.operation = 'MULTIPLY'
    nt.links.new(pw.outputs[0], fac.inputs[0])
    nt.links.new(attr.outputs["Alpha"], fac.inputs[1])

    gain = nt.nodes.new("ShaderNodeMath"); gain.location = (-40, 260)
    gain.operation = 'MULTIPLY'; gain.inputs[1].default_value = 0.55
    nt.links.new(fac.outputs[0], gain.inputs[0])
    nt.links.new(gain.outputs[0], mixsh.inputs[0])

    est = nt.nodes.new("ShaderNodeMath"); est.location = (-40, -300)
    est.operation = 'MULTIPLY'; est.inputs[1].default_value = 5.5
    nt.links.new(attr.outputs["Alpha"], est.inputs[0])
    nt.links.new(est.outputs[0], emit.inputs["Strength"])

    nt.links.new(transp.outputs[0], mixsh.inputs[1])
    nt.links.new(emit.outputs[0], mixsh.inputs[2])
    nt.links.new(mixsh.outputs[0], out.inputs[0])

    for prop, val in (("surface_render_method", 'BLENDED'),
                      ("use_backface_culling", False),
                      ("use_transparent_shadow", False),
                      ("blend_method", 'BLEND'),
                      ("shadow_method", 'NONE')):
        try:
            setattr(mat, prop, val)
        except Exception:
            pass
    return mat


def label_material():
    mat = bpy.data.materials.new("MAT_Mycelium_Label")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission"); emit.location = (-200, 0)
    emit.inputs["Color"].default_value = (0.42, 0.86, 0.86, 1.0)
    emit.inputs["Strength"].default_value = 3.4
    nt.links.new(emit.outputs[0], out.inputs[0])
    return mat


# ==========================================================================
# scene construction
# ==========================================================================

def build_network(g, colls, mats, maxhop):
    tmpl = icosphere_template(2)
    tmpl_lo = icosphere_template(1)
    rng = random.Random(MG.SEED + 31)

    nb = MeshBuilder("SM_Mycelium_Nodes")
    hb = MeshBuilder("SM_Mycelium_Halos")
    fb = MeshBuilder("SM_Mycelium_Filaments")
    cb = MeshBuilder("SM_Mycelium_Capillaries")

    def flow_of(hop, arc=0.0, weight=0.6):
        d = (hop + arc) / float(maxhop + 1)
        return (arc, min(d, 1.0), weight, 1.0)

    # ---- nodes + halos ------------------------------------------------
    for n in g.nodes.values():
        col = MG.stress_color(n.stress)
        emis = 1.6 + 5.4 * (n.stress / 100.0) ** 2.0 + 2.2 * n.importance
        r = R_NODE + R_NODE_GAIN * n.importance
        fl = flow_of(max(n.hop, 0), 0.0, 0.55 + 0.45 * n.importance)
        nb.add_sphere(tmpl, n.pos, r, (col[0], col[1], col[2], emis), fl)
        hb.add_sphere(tmpl, n.pos, r * HALO_SCALE,
                      (col[0], col[1], col[2], emis * 0.16), fl)

    # ---- transmission filaments ---------------------------------------
    for e in g.edges:
        a, b = g.nodes[e.src], g.nodes[e.dst]
        p0, p1 = Vector(a.pos), Vector(b.pos)
        span = (p1 - p0).length
        if span < 1e-5:
            continue

        # organic arc: perpendicular offset + slight downward sag
        d = (p1 - p0).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        perp = d.cross(ref).normalized()
        h = rng.uniform(-0.5, 0.5)
        ctrl = (p0 + p1) * 0.5 + perp * (span * 0.16 * h) - Vector((0, 0, span * 0.05))
        wob = perp * (span * 0.030)
        wob2 = d.cross(perp).normalized() * (span * 0.024)
        ph = rng.uniform(0, math.tau)

        cs, cf, pts, radii = [], [], [], []
        ca = MG.stress_color(a.stress)
        cbv = MG.stress_color(b.stress)
        hop_a, hop_b = max(a.hop, 0), max(b.hop, 0)
        emis_a = 1.2 + 4.4 * (a.stress / 100.0) ** 2.2
        emis_b = 1.2 + 4.4 * (b.stress / 100.0) ** 2.2

        for i in range(SEG_MAIN):
            t = i / (SEG_MAIN - 1)
            u = 1.0 - t
            p = p0 * (u * u) + ctrl * (2 * u * t) + p1 * (t * t)
            s = math.sin(t * math.pi)
            p = p + wob * math.sin(t * 6.0 + ph) * s + wob2 * math.sin(t * 4.3 + ph * 1.7) * s
            pts.append(p)

            base_r = R_FIL + R_FIL_GAIN * e.weight
            radii.append(base_r * (0.68 + 0.32 * math.sin(t * math.pi) ** 0.4))

            col = tuple(ca[j] + (cbv[j] - ca[j]) * t for j in range(3))
            emis = (emis_a + (emis_b - emis_a) * t) * (0.55 + 0.75 * e.weight)
            cs.append((col[0], col[1], col[2], emis))

            hop = hop_a + (hop_b - hop_a) * t
            cf.append(flow_of(hop, t, e.weight))

        fb.add_tube(pts, radii, cs, cf, RING_MAIN)

    # ---- capillary web -------------------------------------------------
    for (sp, ep, s0, s1, w, hop) in MG.capillaries(g):
        p0, p1 = Vector(sp), Vector(ep)
        span = (p1 - p0).length
        if span < 1e-5:
            continue
        d = (p1 - p0).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        perp = d.cross(ref).normalized()
        perp2 = d.cross(perp).normalized()
        ph = rng.uniform(0, math.tau)
        amp = span * rng.uniform(0.05, 0.13)

        c0, c1 = MG.stress_color(s0), MG.stress_color(s1)
        pts, radii, cs, cf = [], [], [], []
        for i in range(SEG_CAP):
            t = i / (SEG_CAP - 1)
            p = p0 + (p1 - p0) * t
            s = math.sin(t * math.pi)
            p = p + perp * (amp * math.sin(t * 3.1 + ph) * s) \
                  + perp2 * (amp * 0.7 * math.sin(t * 2.3 + ph * 2.1) * s)
            pts.append(p)
            radii.append(R_CAP * (1.0 - 0.85 * t))
            col = tuple(c0[j] + (c1[j] - c0[j]) * t for j in range(3))
            emis = (0.55 + 2.0 * ((s0 * (1 - t) + s1 * t) / 100.0) ** 2.4) * (1.0 - 0.45 * t)
            cs.append((col[0], col[1], col[2], emis))
            cf.append(flow_of(max(hop, 0), t, w))
        cb.add_tube(pts, radii, cs, cf, RING_CAP)

    objs = [
        cb.bake(colls["cap"], mats["capillary"]),
        fb.bake(colls["fil"], mats["filament"]),
        nb.bake(colls["node"], mats["node"]),
        hb.bake(colls["node"], mats["halo"]),
    ]
    return objs


def build_core(g, coll, mat, bn_id):
    """Radial burst marking the stress bottleneck."""
    n = g.nodes[bn_id]
    rng = random.Random(MG.SEED + 99)
    mb = MeshBuilder("SM_Mycelium_Bottleneck")
    tmpl = icosphere_template(2)
    hot = MG.stress_color(100.0)
    col = (hot[0], hot[1], hot[2], 7.5)
    fl = (0.0, max(n.hop, 0) / 6.0, 1.0, 1.0)

    mb.add_sphere(tmpl, n.pos, 0.150, col, fl)

    origin = Vector(n.pos)
    for _ in range(54):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) * 0.55))
        if d.length < 1e-6:
            continue
        d.normalize()
        ln = rng.uniform(0.45, 1.45)
        pts, radii, cs, cf = [], [], [], []
        for i in range(6):
            t = i / 5.0
            pts.append(origin + d * (ln * t) + Vector((0, 0, 0)))
            radii.append(0.021 * (1.0 - t) ** 1.4 + 0.0014)
            cs.append((hot[0], hot[1], hot[2], 6.5 * (1.0 - t * 0.75)))
            cf.append((t, max(n.hop, 0) / 6.0, 1.0, 1.0))
        mb.add_tube(pts, radii, cs, cf, 5)

    return mb.bake(coll, mat), n.pos


def build_labels(g, coll, mat, cam):
    made = []
    for n in g.nodes.values():
        if n.importance < CFG["label_min_importance"]:
            continue
        cu = bpy.data.curves.new(f"TXT_{n.id}", type='FONT')
        cu.body = n.label.upper()
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        cu.size = 0.145 + 0.075 * n.importance
        cu.materials.append(mat)
        ob = bpy.data.objects.new(f"TXT_{n.id}", cu)
        r = R_NODE + R_NODE_GAIN * n.importance
        ob.location = (n.pos[0], n.pos[1], n.pos[2] + r * HALO_SCALE + 0.22)
        con = ob.constraints.new('COPY_ROTATION')
        con.target = cam
        con.mix_mode = 'REPLACE'
        con.owner_space = 'WORLD'
        con.target_space = 'WORLD'
        coll.objects.link(ob)
        made.append(ob)
    return made


# ==========================================================================
# lighting / world / camera / render
# ==========================================================================

def build_world():
    w = bpy.data.worlds.new("WLD_Mycelium")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (400, 0)

    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (150, 150)
    bg.inputs["Color"].default_value = (0.0018, 0.0055, 0.0072, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs["Surface"])

    if CFG["volumetrics"]:
        vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.location = (150, -220)
        _sock(vol, "Color", (0.020, 0.085, 0.105, 1.0))
        _sock(vol, "Density", 0.005)   # depth cue only: Principled Volume absorbs,
        #                              and anything higher crushes the whole image
        _sock(vol, "Anisotropy", 0.35)
        _sock(vol, "Emission Strength", 0.0)
        try:
            nt.links.new(vol.outputs[0], out.inputs["Volume"])
        except Exception:
            pass
    return w


def build_lights(coll, center):
    specs = [
        ("LGT_Key",  (7.5, -6.0, 5.5),  (0.35, 0.85, 1.0), 260.0, 6.0),
        ("LGT_Fill", (-8.0, -3.0, -2.0), (1.0, 0.55, 0.30), 140.0, 8.0),
        ("LGT_Rim",  (-2.0, 9.0, 4.0),  (0.55, 0.95, 0.90), 200.0, 7.0),
    ]
    out = []
    for name, loc, col, power, size in specs:
        ld = bpy.data.lights.new(name, type='AREA')
        ld.color = col
        ld.energy = power
        ld.size = size
        ob = bpy.data.objects.new(name, ld)
        ob.location = loc
        con = ob.constraints.new('TRACK_TO')
        emp = bpy.data.objects.new(f"EMPTY_{name}_Target", None)
        emp.location = center
        emp.empty_display_size = 0.2
        coll.objects.link(emp)
        con.target = emp
        con.track_axis = 'TRACK_NEGATIVE_Z'
        con.up_axis = 'UP_Y'
        coll.objects.link(ob)
        out.append(ob)
    return out


def principal_axes(points):
    """PCA of the node cloud. Returns axes ordered by decreasing spread.

    Framing along the thinnest axis puts the widest spread on screen X and the
    second widest on screen Y, which fills a 16:9 frame far better than any
    hand-picked camera angle."""
    import numpy as np
    P = np.array([[p.x, p.y, p.z] for p in points], dtype=float)
    P -= P.mean(axis=0)
    cov = np.cov(P, rowvar=False)
    vals, vecs = np.linalg.eigh(cov)
    order = np.argsort(vals)[::-1]
    return [Vector(vecs[:, i].tolist()).normalized() for i in order]


def build_camera(g, coll, focus_pos):
    pts = [Vector(n.pos) for n in g.nodes.values()]
    center = sum(pts, Vector()) / len(pts)
    radius = max((p - center).length for p in pts)

    cd = bpy.data.cameras.new("CAM_Mycelium")
    cd.lens = 42.0
    cd.clip_start = 0.05
    cd.clip_end = 400.0
    cam = bpy.data.objects.new("CAM_Mycelium", cd)
    coll.objects.link(cam)

    a_max, a_mid, a_min = principal_axes(pts)

    # tilt off the dead-on axis so the graph reads as a volume, not a poster
    tilt = Quaternion(a_max, math.radians(21.0))
    view = (tilt @ a_min).normalized()
    yaw = Quaternion(a_mid, math.radians(13.0))
    view = (yaw @ view).normalized()

    cam_x = (a_max - view * a_max.dot(view)).normalized()
    cam_y = view.cross(cam_x).normalized()
    if cam_y.z < 0.0:
        cam_x, cam_y = -cam_x, -cam_y

    rx, ry = CFG["resolution"]
    tan_h = 0.5 * cd.sensor_width / cd.lens
    tan_v = tan_h * (ry / float(rx))

    fit = []
    for n in g.nodes.values():
        r = R_NODE + R_NODE_GAIN * n.importance
        pad = r * HALO_SCALE
        lbl = 0.34 if n.importance >= CFG["label_min_importance"] else 0.0
        p = Vector(n.pos) - center
        for dv in (cam_x * pad, -cam_x * pad,
                   cam_y * (pad + lbl), -cam_y * pad):
            fit.append(p + dv)

    dist = 1.0
    for v in fit:
        along = v.dot(view)
        dist = max(dist,
                   along + abs(v.dot(cam_x)) / tan_h,
                   along + abs(v.dot(cam_y)) / tan_v)
    dist *= 1.14

    loc = center + view * dist
    cam.matrix_world = Matrix((
        (cam_x.x, cam_y.x, view.x, loc.x),
        (cam_x.y, cam_y.y, view.y, loc.y),
        (cam_x.z, cam_y.z, view.z, loc.z),
        (0.0, 0.0, 0.0, 1.0),
    ))

    tgt = bpy.data.objects.new("EMPTY_CamTarget", None)
    tgt.location = center
    tgt.empty_display_size = 0.3
    coll.objects.link(tgt)

    cd.dof.use_dof = True
    focus = bpy.data.objects.new("EMPTY_Focus", None)
    focus.location = focus_pos
    focus.empty_display_size = 0.25
    coll.objects.link(focus)
    cd.dof.focus_object = focus
    cd.dof.aperture_fstop = 2.8
    cd.dof.aperture_blades = 6

    rig = None
    if CFG["animate"] and CFG["orbit_degrees"] > 0.0:
        rig = bpy.data.objects.new("EMPTY_CamRig", None)
        rig.location = center
        rig.empty_display_size = 0.5
        coll.objects.link(rig)
        world_before = cam.matrix_world.copy()
        cam.parent = rig
        cam.matrix_parent_inverse = rig.matrix_world.inverted()
        cam.matrix_world = world_before
        amp = math.radians(CFG["orbit_degrees"])
        rig.rotation_euler = (0.0, 0.0, -amp * 0.5)
        rig.keyframe_insert("rotation_euler", frame=1)
        rig.rotation_euler = (0.0, 0.0, amp * 0.5)
        rig.keyframe_insert("rotation_euler", frame=CFG["frames"] + 1)
        for fc in action_fcurves(rig.animation_data):
            for kp in fc.keyframe_points:
                kp.interpolation = 'SINE'
                kp.easing = 'EASE_IN_OUT'

    return cam, center, radius, rig


def _menu(node, socket, *candidates):
    """Menu sockets (Blender 5.x) take display strings; try each candidate."""
    if socket not in node.inputs:
        return False
    for c in candidates:
        try:
            node.inputs[socket].default_value = c
            return True
        except Exception:
            continue
    return False


def build_compositor():
    """Terminal-grade glow stack.

    Blender 5.x replaced scene.node_tree with scene.compositing_node_group: a
    plain node group fed by Group Input and terminated by Group Output. The
    Composite node no longer exists, and every Glare/Lensdist parameter is an
    input socket rather than a property. Legacy path kept for 4.x.
    """
    sc = bpy.context.scene
    legacy = hasattr(sc, "node_tree") and not hasattr(sc, "compositing_node_group")

    if legacy:
        sc.use_nodes = True
        nt = sc.node_tree
        nt.nodes.clear()
        src_node = nt.nodes.new("CompositorNodeRLayers")
        src_node.location = (-900, 0)
        src = src_node.outputs["Image"]
        sink = nt.nodes.new("CompositorNodeComposite")
        sink.location = (900, 0)
        sink_in = sink.inputs[0]
    else:
        name = "CT_Mycelium"
        if name in bpy.data.node_groups:
            bpy.data.node_groups.remove(bpy.data.node_groups[name])
        nt = bpy.data.node_groups.new(name, "CompositorNodeTree")
        nt.interface.new_socket("Image", in_out='OUTPUT',
                                socket_type='NodeSocketColor')
        rl = nt.nodes.new("CompositorNodeRLayers"); rl.location = (-900, 0)
        rl.scene = sc
        gout = nt.nodes.new("NodeGroupOutput"); gout.location = (900, 0)
        src = rl.outputs["Image"]
        sink_in = gout.inputs[0]
        sc.use_nodes = True
        sc.compositing_node_group = nt

    def glare(x, kind, **vals):
        n = nt.nodes.new("CompositorNodeGlare")
        n.location = (x, 0)
        if not _menu(n, "Type", kind):
            try:
                n.glare_type = kind.upper().replace(" ", "_")
            except Exception:
                pass
        _menu(n, "Quality", "High")
        try:
            n.quality = 'HIGH'
        except Exception:
            pass
        for k, v in vals.items():
            k = k.replace("_", " ")
            if not _sock(n, k, v):
                try:
                    setattr(n, k.lower().replace(" ", "_"), v)
                except Exception:
                    pass
        return n

    # wide soft bloom -> the mycelium reads as self-luminous
    b = glare(-620, "Bloom", Threshold=0.42, Smoothness=0.65, Strength=0.85,
              Size=9.0, Saturation=1.15, Maximum=24.0)
    # long-range fog glow -> volumetric haze around the hot corridor
    f = glare(-330, "Fog Glow", Threshold=0.95, Strength=0.32, Size=8.0,
              Saturation=1.0)
    # faint anamorphic streaks off the brightest nodes
    st = glare(-40, "Streaks", Threshold=1.6, Strength=0.14, Streaks=4,
               Streaks_Angle=0.35, Fade=0.9, Iterations=3,
               Color_Modulation=0.22)

    hs = nt.nodes.new("CompositorNodeHueSat"); hs.location = (150, 0)
    _sock(hs, "Saturation", 1.16)
    _sock(hs, "Value", 1.0)

    ld = nt.nodes.new("CompositorNodeLensdist"); ld.location = (400, 0)
    _menu(ld, "Type", "Radial")
    _sock(ld, "Distortion", 0.006)
    _sock(ld, "Dispersion", 0.010)
    _sock(ld, "Fit", True)

    L = nt.links.new
    L(src, b.inputs["Image"])
    L(b.outputs["Image"], f.inputs["Image"])
    L(f.outputs["Image"], st.inputs["Image"])
    L(st.outputs["Image"], hs.inputs["Image"])
    L(hs.outputs["Image"], ld.inputs["Image"])
    L(ld.outputs["Image"], sink_in)

    if legacy:
        v = nt.nodes.new("CompositorNodeViewer"); v.location = (900, -280)
        L(ld.outputs["Image"], v.inputs[0])
    return nt


def configure_render():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = CFG["resolution"]
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '16'
    sc.frame_start = 1
    sc.frame_end = CFG["frames"]

    ee = sc.eevee
    for attr, val in (
        ("taa_render_samples", CFG["samples"]),
        ("taa_samples", 16),
        ("use_raytracing", True),
        ("use_shadows", True),
        ("use_volumetric_shadows", True),
        ("volumetric_start", 0.1),
        ("volumetric_end", 120.0),
        ("volumetric_tile_size", '4'),
        ("volumetric_samples", 64),
        ("use_bloom", False),
        ("shadow_ray_count", 2),
        ("shadow_step_count", 6),
        ("clamp_surface_indirect", 8.0),
    ):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
    if hasattr(ee, "ray_tracing_options"):
        try:
            ee.ray_tracing_options.use_denoise = True
            ee.ray_tracing_options.screen_trace_quality = 0.5
        except Exception:
            pass

    vs = sc.view_settings
    for name in ("AgX", "Filmic", "Standard"):
        try:
            vs.view_transform = name
            break
        except Exception:
            continue
    for look in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast", "None"):
        try:
            vs.look = look
            break
        except Exception:
            continue
    vs.exposure = -0.35
    vs.gamma = 1.0

    os.makedirs(CFG["out_dir"], exist_ok=True)
    sc.render.filepath = os.path.join(CFG["out_dir"], "mycelium_")


# ==========================================================================
# entry point
# ==========================================================================

def main():
    wipe()

    g = MG.build()
    maxhop = max(n.hop for n in g.nodes.values())
    bn_id, converging = MG.bottleneck(g)

    root = collection("COL_MYCELIUM")
    colls = {
        "node": collection("COL_NODES", root),
        "fil": collection("COL_FILAMENTS", root),
        "cap": collection("COL_CAPILLARIES", root),
        "core": collection("COL_BOTTLENECK", root),
        "lbl": collection("COL_LABELS", root),
        "lgt": collection("COL_LIGHTS", root),
        "cam": collection("COL_CAMERA", root),
    }

    mats = {
        "node": emissive_material("MAT_Mycelium_Node", 0.29, 2.6, 0.28, 0.05),
        "filament": emissive_material("MAT_Mycelium_Filament", 0.31, 4.0, 0.42, 0.03),
        "capillary": emissive_material("MAT_Mycelium_Capillary", 0.44, 5.0, 0.55, 0.02),
        "core": emissive_material("MAT_Mycelium_Core", 0.46, 1.8, 0.20, 0.02),
        "halo": halo_material("MAT_Mycelium_Halo"),
        "label": label_material(),
    }

    build_network(g, colls, mats, maxhop)
    _, core_pos = build_core(g, colls["core"], mats["core"], bn_id)

    build_world()
    cam, center, radius, rig = build_camera(g, colls["cam"], core_pos)
    build_lights(colls["lgt"], center)
    if CFG["labels"]:
        build_labels(g, colls["lbl"], mats["label"], cam)

    bpy.context.scene.camera = cam
    build_compositor()
    configure_render()

    total_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    verts = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH')

    print("=" * 62)
    print(" ECONOMIC MYCELIUM :: build complete")
    print("=" * 62)
    print(f" nodes         {len(g.nodes)}   edges {len(g.edges)}   max hop {maxhop}")
    print(f" bottleneck    {bn_id} ({g.nodes[bn_id].label}) "
          f"stress {g.nodes[bn_id].stress:.0f} / {converging} converging")
    print(f" geometry      {verts:,} verts   {total_polys:,} faces")
    print(f" objects       {len(bpy.data.objects)}")
    print(f" camera        dist {(cam.matrix_world.translation - center).length:.2f} "
          f"radius {radius:.2f}")
    print(f" frames        {bpy.context.scene.frame_start}-{bpy.context.scene.frame_end}")
    print(f" output        {bpy.context.scene.render.filepath}")
    print("=" * 62)
    return g


if __name__ == "__main__" or True:
    GRAPH = main()
