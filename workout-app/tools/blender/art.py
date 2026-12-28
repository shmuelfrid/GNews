"""Still artwork for the app (img/art/*.webp), rendered with the Kalos mannequin.
python art.py [--ids hero,goal-tone] [--out ../../img/art] [--scale 1] [--samples N] [--sheet FILE]
--sheet writes a check sheet with every picture on plum and on lilac."""
import argparse, math, os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from PIL import Image
import figure as fg, render as rd
from figure import merge

# ------------------------------------------------------------ poses
A_POSE = dict(root=dict(pos=(0, .88)), legs=dict(at=(0, .115, 0), yaw=12), arms={'raise': 2, 'out': 19, 'elbow': 9})
BODY = dict(root=dict(pos=(0, .876)), chest=-3, neck=-2, leg_l=dict(at=(.05, .125, 0), yaw=16), leg_r=dict(at=(-.02, -.10, 0), yaw=8),
            arms={'raise': 0, 'out': 22, 'elbow': 14})
def hips(z, y=.172, x=.015):
    """hand on hip; z = height of the hip centre"""
    return dict(at=(x, y, z+.055), pole=(-.55, 1, .1), palm=(-.12, -1, -.12), fingers=(.80, -.12, -.55), grip='relax')


RUN = dict(air=True, root=dict(pos=(0, 0, .95), pitch=9), neck=-6, chest=(0, 0, -10),
           leg_l={'raise': 92, 'knee': 108, 'ankle': 8}, leg_r={'raise': -24, 'knee': 16, 'ankle': 42, 'toes': 0},
           arm_r={'raise': 48, 'out': 8, 'elbow': 98, 'grip': 'fist'}, arm_l={'raise': -46, 'out': 12, 'elbow': 88, 'grip': 'fist'})
LUNGE = dict(root=dict(pos=(0, .50), pitch=3), chest=-4, leg_l=dict(at=(.42, .09, 0)),
             leg_r=dict(at=(-.42, -.09, 0), pivot='toe', pitch=50, pole=(.5, 0, -1)), arms=hips(.50, x=.02))
FLEX = merge(BODY, legs=dict(at=(0, .16, 0), yaw=20), root=dict(pos=(0, .865)), chest=-6,
             arms=dict(upper=(.08, 1, .16), fore=(.10, -.36, 1), grip='fist'))
HANDSTAND = dict(air=True, root=dict(pos=(0, 0, 1.005), pitch=178), chest=-3, neck=-16, shrug=.6,
                 arms=dict(at=(0, .19, 0), pole=(0, 1, 0)), leg_l={'raise': 38, 'knee': 4, 'ankle': 34}, leg_r={'raise': -34, 'knee': 28, 'ankle': 34})
STRETCH = dict(root=dict(pin=('knee_r', (-.34, -.09, .055)), pitch=-4), spine=-20, chest=-22, neck=-18,
               leg_l=dict(at=(.46, .09, 0)), leg_r=dict(thigh=(-.62, 0, -.8), shin=(-1, 0, .02), ankle=62), arms={'raise': 172, 'out': 7, 'elbow': 6})
STRONG = merge(FLEX, arm_r=fg.mirror_limb(hips(.865, .19)), arm_l=dict(upper=(.08, 1, .16), fore=(.10, -.36, 1), grip='fist'), chest=(-5, 0, 0))
STRONG.pop('arms')
TONED = merge(BODY, arm_r=fg.mirror_limb(hips(.876)), arm_l={'raise': 2, 'out': 18, 'elbow': 12}); TONED.pop('arms')
DEFINED = merge(BODY, arms=hips(.862), legs=dict(at=(0, .17, 0), yaw=18), root=dict(pos=(0, .862)), chest=-6)
COMFY = merge(BODY, chest=(-4, 3, 0), neck=(-3, 5, 0), arms=dict(upper=(.02, .38, -1), fore=(.34, .42, -.85), palm=(.9, -.3, .35), fingers=(.32, .45, -.8), grip='relax'))
LSIT = dict(air=True, root=dict(pos=(0, 0, .555), pitch=-4), chest=3, neck=-2, arms=dict(at=(.02, .215, .42), grip='grip', fingers=(0, 0, -1), palm=(0, -1, 0), pole=(-1, .3, 0)),
            legs={'raise': 94, 'out': 0, 'knee': 0, 'ankle': 38})
CALM = dict(root=dict(pos=(0, .125), pitch=0), chest=-2, neck=2, leg_l=dict(thigh=(.72, .72, -.10), shin=(-.20, -.97, -.05), ankle=36),
            leg_r=dict(thigh=(.78, -.66, -.10), shin=(.24, .97, -.05), ankle=36),
            arms=dict(upper=(.32, .42, -1), fore=(.80, .42, -.62), palm=(0, 0, 1), fingers=(.9, .3, -.1)))
JUMP = dict(air=True, root=dict(pos=(0, 0, 1.06), pitch=-4), chest=-9, neck=-10,
            arm_l=dict(upper=(.05, .62, 1), fore=(.05, .32, 1), grip='flat'), arm_r=dict(upper=(.05, -.62, 1), fore=(.05, -.32, 1), grip='flat'),
            leg_l={'raise': 48, 'out': 10, 'knee': 98, 'ankle': 32}, leg_r={'raise': -12, 'out': 8, 'knee': 22, 'ankle': 40})
RINGS = dict(air=True, root=dict(pos=(0, .02, 1.06), roll=-9, pitch=2), chest=(-6, -6, 0), neck=(8, 2, 14),
             arm_l=dict(at=(0, .20, 2.13), grip='grip', pole=(.2, 1, 0)), arm_r={'raise': -4, 'out': 66, 'elbow': 14},
             leg_l={'raise': 62, 'knee': 98, 'ankle': 34}, leg_r={'raise': -14, 'knee': 24, 'ankle': 40})

# ------------------------------------------------------------ props
CORAL, LILAC, APRICOT = '#ff5c7c', '#c9a6ff', '#ffb27d'


def parallettes():
    for y in (-.215, .215):
        rd.rod((-.16, y, .42), (.20, y, .42), fg.BAR_R, MATS['prop2'])
        for x in (-.12, .16):
            rd.rod((x, y, 0), (x, y, .42), .015, MATS['prop']); rd.box((x, y, .012), (.05, .26, .024), MATS['prop'], .01)


def rings():
    for y, x in ((.20, 0), (-.26, -.10)):
        z = 2.13 if y > 0 else 2.0
        bpy.ops.mesh.primitive_torus_add(location=(x, y, z+.105), rotation=(math.pi/2, 0, math.pi/2), major_radius=.105, minor_radius=fg.BAR_R*.95, major_segments=96, minor_segments=32)
        o = bpy.context.object; o.name = 'prop'; o.data.materials.append(MATS['prop2']); bpy.ops.object.shade_smooth()
        rd.box((x, y, z+.2+2), (.032, .010, 4), MATS['prop'], .003)


def confetti():
    rng = np.random.default_rng(11); mats = [rd.principled('confetti', c, .45)[0] for c in (CORAL, LILAC, APRICOT)]
    spots = [(-.66, 2.05), (-.20, 2.26), (.06, 2.20), (.30, 2.30), (.68, 2.0), (-.60, 1.55), (.61, 1.50), (-.44, 1.22), (.50, 1.14), (-.60, .92),
             (.62, .80), (-.34, .66), (.34, .60), (-.47, 1.74), (.44, 1.70), (-.56, .52), (.52, .42)]
    a = math.radians(-22); right = np.array([-math.sin(a), math.cos(a), 0]); out = np.array([math.cos(a), math.sin(a), 0])
    for i, (u, z) in enumerate(spots):
        c = right*u + out*rng.uniform(-.25, .1) + fg.Z*z; r = rng.uniform(0, 6.3, 3); k = i % 4; f = rng.uniform(1.3, 1.9)
        if k == 0: bpy.ops.mesh.primitive_uv_sphere_add(radius=.022*f, location=c, segments=32, ring_count=16)
        elif k == 1: bpy.ops.mesh.primitive_torus_add(major_radius=.028*f, minor_radius=.010*f, location=c, rotation=r, major_segments=40, minor_segments=16)
        elif k == 2: bpy.ops.mesh.primitive_cylinder_add(radius=.029*f, depth=.016, location=c, rotation=r, vertices=40)
        else: rd.box(c, (.075*f, .026*f, .016), mats[i % 3], .005); bpy.context.object.rotation_euler = r; continue
        o = bpy.context.object; o.name = 'prop'; o.data.materials.append(mats[i % 3])
        bpy.ops.object.shade_smooth() if k < 2 else bpy.ops.object.shade_auto_smooth()


# ------------------------------------------------------------ pictures
FIX = dict(target=(0, 0, .845), height=1.92)                     # shared framing for figures which are compared
P = dict(size=(480, 640), samples=48)
B = dict(P, pose=BODY, az=-20, **FIX)
ART = {
    'hero': dict(size=(1000, 1300), samples=96, pose=RINGS, az=-20, elev=-10, dist=3.6, prop=rings, light='drama', floor=False, bleed=True, h=.0055, target=(0, -.15, 1.235), height=2.16),
    'body-front': dict(size=(600, 1000), samples=48, pose=A_POSE, az=0, elev=3, target=(0, 0, .85), height=1.84, h=.007),
    'body-back': dict(size=(600, 1000), samples=48, pose=A_POSE, az=180, elev=3, target=(0, 0, .85), height=1.84, h=.007),
    'goal-lose': dict(P, pose=RUN, az=-62), 'goal-tone': dict(P, pose=LUNGE, az=-42), 'goal-strength': dict(P, pose=FLEX, az=-14),
    'goal-skills': dict(P, pose=HANDSTAND, az=-68), 'goal-mobility': dict(P, pose=STRETCH, az=-62),
    'body-slim': dict(B, girth=dict(waist=.93, hip=.91, bust=.90, back=.95, shoulder=.96, arm=.88, thigh=.86, calf=.92)),
    'body-average': dict(B, girth=dict(waist=1.07, hip=1.03, bust=1.03, back=1.02, arm=1.04, thigh=1.03, calf=1.02)),
    'body-curvy': dict(B, girth=dict(waist=1.13, hip=1.20, bust=1.24, back=1.06, arm=1.16, thigh=1.20, calf=1.10)),
    'body-full': dict(B, girth=dict(waist=1.74, belly=1.12, hip=1.46, bust=1.44, back=1.38, shoulder=1.14, arm=1.44, thigh=1.42, calf=1.25, neck=1.1)),
    'phys-toned': dict(B, pose=TONED, girth=dict(waist=.96, hip=.98, arm=.97, thigh=.96)),
    'phys-defined': dict(B, pose=DEFINED, az=18, girth=dict(waist=.92, back=1.03, shoulder=1.06, arm=1.05, thigh=1.0, calf=1.03)),
    'phys-strong': dict(B, pose=STRONG, girth=dict(waist=1.04, back=1.10, shoulder=1.16, arm=1.22, thigh=1.13, calf=1.10, hip=1.05)),
    'phys-comfortable': dict(B, pose=COMFY, girth=dict(waist=1.12, hip=1.10, bust=1.10, arm=1.10, thigh=1.10, calf=1.05)),
    'info-strength': dict(P, pose=LSIT, az=-48, elev=12, prop=parallettes), 'info-calm': dict(P, pose=CALM, az=-20, elev=12),
    'celebrate': dict(P, pose=JUMP, az=-22, elev=4, prop=confetti, floor=False),
}
RIG = dict(   # name: offset (right, up, towards camera), watts, size, colour, casts shadow
    soft=[((-1.2, 3.1, 1.7), 150, 1.9, '#fff6ee', 1), ((2.8, .7, 2.2), 45, 2.6, '#ffd9c4', 0), ((-2.2, 1.5, -2.4), 80, 1.3, '#e9d4ff', 0), ((2.3, 1.6, -2.2), 95, 1.3, '#ffe0ea', 0)],
    drama=[((-1.9, 2.2, 2.0), 105, 1.2, '#ffeadb', 1), ((2.4, -.6, 2.4), 16, 2.4, '#d9b3ff', 0), ((-1.9, 1.3, -1.7), 210, .9, '#ff9a8a', 1), ((2.0, 1.2, -1.7), 290, .9, '#ffb98a', 1), ((0, 2.6, -1.6), 90, 1.4, '#d8b8ff', 0)])


def shot(name, c, sc, cam, scale, samples):
    global MATS
    for o in list(bpy.data.objects):
        if o.name.startswith('prop') or o.type == 'LIGHT': bpy.data.objects.remove(o)
    MATS = rd_mats; pose = fg.normalise(c['pose']); s = fg.solve(pose); ms = fg.build(s, c.get('h', .007), c.get('girth'))
    floor = bpy.data.objects['floor']; floor.hide_render = not c.get('floor', True)
    for w in fg.check(s, ms, pose, []): print('  WARN', name, w)
    for k, (v, f, at) in ms.items(): rd.put(k, rd_mats[k], v, f, at)
    if c.get('prop'): c['prop']()
    W, H = (int(round(q*scale)) for q in c['size']); sc.render.resolution_x, sc.render.resolution_y = W, H
    a, e = math.radians(c['az']), math.radians(c.get('elev', 6)); out = np.array([math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e)])
    right = np.array([-math.sin(a), math.cos(a), 0]); up = np.cross(out, right); d = c.get('dist', 6.5)
    pts = np.concatenate([m[0] for m in ms.values()])
    if name == 'info-strength': pts = np.concatenate([pts, [(x, y, 0) for x in (-.16, .2) for y in (-.35, .35)]])
    ctr = np.array(c.get('target') or pts.mean(0), float); ht = c.get('height')
    if ht is None:                     # fit the silhouette, perspective included
        for _ in range(4):
            q = pts-ctr; z = d-q@out; u, v = q@right*d/z, q@up*d/z; ctr = ctr+right*(u.min()+u.max())/2+up*(v.min()+v.max())/2
        ht = max(np.ptp(v)*1.10, np.ptp(u)*1.13*H/W)
    if name == 'celebrate': ctr = np.array([0, 0, 1.25]); ht = 2.42
    rd.aim(cam, ctr+out*d, ctr); cam.data.sensor_fit = 'VERTICAL'; cam.data.lens_unit = 'FOV'; cam.data.angle = 2*math.atan(ht/2/d)
    l = ctr.copy(); l[2] = l[2] if c.get('light') else max(.6, min(1., l[2])); fl = np.array([math.cos(a), math.sin(a), 0])
    for i, (o3, en, size, col, sh) in enumerate(RIG[c.get('light', 'soft')]):
        L = bpy.data.lights.new(f'l{i}', 'AREA'); L.energy = en; L.size = size; L.color = rd.lin(col)[:3]; L.use_shadow = bool(sh)
        o = bpy.data.objects.new(f'l{i}', L); sc.collection.objects.link(o); rd.aim(o, tuple(l+right*o3[0]+fg.Z*o3[1]+fl*o3[2]), tuple(l))
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .30 if c.get('light') else .56
    sc.cycles.samples = samples or c['samples']; fn = f'{tempfile.gettempdir()}/art-{name}-{os.getpid()}.png'; sc.render.filepath = fn
    with rd.Quiet(): bpy.ops.render.render(write_still=True)
    im = Image.open(fn).convert('RGBA'); im.load(); os.remove(fn)
    out = np.array(rd.clean(im, Image.new('L', (W, H), 255)))
    if not c.get('bleed'):             # floor shadows (the only pixels in this colour) melt before the border
        r = [np.clip(np.minimum(np.arange(n), np.arange(n)[::-1])/(W*.22), 0, 1) for n in (H, W)]; edge = np.multiply.outer(*[q*q*(3-2*q) for q in r])
        r2 = np.minimum(1, edge/edge.max()*1.0); sh = (out[..., :3] == (26, 8, 32)).all(-1); out[..., 3] = np.where(sh, out[..., 3]*r2, out[..., 3])
    return Image.fromarray(out)


def main():
    global rd_mats
    ap = argparse.ArgumentParser(); A = ap.add_argument; here = os.path.dirname(os.path.abspath(__file__))
    A('--ids'); A('--out', default=os.path.join(here, '../../img/art')); A('--scale', type=float, default=1); A('--samples', type=int, default=0); A('--sheet')
    a = ap.parse_args(); ids = a.ids.split(',') if a.ids else list(ART); os.makedirs(a.out, exist_ok=True)
    sc, cam, rd_mats = rd.setup(48, 480, 0); sc.cycles.denoising_quality = 'HIGH'; sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; ims = []
    for i in ids:
        im = shot(i, ART[i], sc, cam, a.scale, a.samples); im.save(f'{a.out}/{i}.webp', quality=86, alpha_quality=92, method=6); ims.append(im); print(i, im.size, flush=True)
    if a.sheet:
        h = 420; t = [m.resize((round(m.width*h/m.height), h), Image.LANCZOS) for m in ims]; rows = [t[i:i+6] for i in range(0, len(t), 6)]
        sh = Image.new('RGB', (max(sum(m.width for m in r) for r in rows), 2*h*len(rows)))
        for j, r in enumerate(rows):
            for k, bg in enumerate(('#3a1238', '#e6d5fa')):
                sh.paste(bg, (0, (2*j+k)*h, sh.width, (2*j+k+1)*h)); x = 0
                for m in r: sh.paste(m, (x, (2*j+k)*h), m); x += m.width
        sh.save(a.sheet)


if __name__ == '__main__': main()
