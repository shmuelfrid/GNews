"""Render exercise loops of the Kalos mannequin. See README.md.
render.py --poses poses_x.py --ids a,b --out DIR [--preview] [--samples N] [--size 480]"""
import argparse, importlib.util, io, math, os, sys, tempfile, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from skimage.filters import gaussian
from scipy.ndimage import distance_transform_edt
from PIL import Image, ImageChops
import figure as fg

def lin(hexs):
    c = [int(hexs[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c) + (1,)

SKIN, TANK, LEGG, BAND = '#b97553', '#ff5c7c', '#80569f', '#64407f'
HAIR, SHOE, SOLE = '#5a2350', '#fbf7fb', '#ff8d9f'
PROP, PROP2, MAT = '#cdb8ee', '#ffcaa8', '#b79be0'


# ------------------------------------------------------------ scene
def principled(name, col, rough=.55, sheen=0, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = .35
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .35
    return m, b


def seam_mix(nt, attr, lo, hi, a, b):
    """colour a below lo, b above hi, by vertex attribute"""
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = attr
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    nt.links.new(at.outputs['Fac'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(mr.outputs[0], mx.inputs['Factor'])
    for sock, v in ((mx.inputs[6], a), (mx.inputs[7], b)):
        if isinstance(v, str): sock.default_value = lin(v)
        else: nt.links.new(v, sock)
    return mx.outputs[2]


def setup(samples, size, thr):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_prefilter = 'NONE'; cy.denoising_quality = 'FAST'; cy.max_bounces = 2; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.transmission_bounces = 0
    cy.use_adaptive_sampling = False; cy.filter_width = 1.9; cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 4; cy.seed = 3; cy.use_animated_seed = False
    if thr: sc.render.threads_mode = 'FIXED'; sc.render.threads = thr
    sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = size; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.compression = 5
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = lin('#f3e6ff'); w.node_tree.nodes['Background'].inputs[1].default_value = .56
    mats = {}
    m, b = principled('body', SKIN, .52, .15); nt = m.node_tree
    c = seam_mix(nt, 'top', -.0008, .0008, SKIN, TANK)
    legc = seam_mix(nt, 'band', .032, .0335, BAND, LEGG)
    c = seam_mix(nt, 'leg', -.0008, .0008, c, legc); nt.links.new(c, b.inputs['Base Color']); mats['body'] = m
    mats['hair'], _ = principled('hair', HAIR, .42, .2, .15)
    m, b = principled('shoes', SHOE, .5); nt = m.node_tree
    nt.links.new(seam_mix(nt, 'sole', .0195, .021, SOLE, SHOE), b.inputs['Base Color']); mats['shoes'] = m
    mats['prop'], _ = principled('prop', PROP, .6); mats['prop2'], _ = principled('prop2', PROP2, .6); mats['mat'], _ = principled('mat', MAT, .85)
    bpy.ops.mesh.primitive_plane_add(size=14); fl = bpy.context.object; fl.name = 'floor'; fl.is_shadow_catcher = True
    fl.data.materials.append(mats['prop']); fl.visible_diffuse = False; fl.visible_glossy = False
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam, mats


def aim(o, eye, target):
    o.location = eye; o.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


AZ = {'side': -90, 'three-quarter': -48, 'front': 0, 'back': 180, 'back-three-quarter': -130}


def camera(cam, ex, pts, lights, sc):
    """Fit all joints of the whole loop; the light rig follows the camera so every clip is lit alike."""
    az = AZ[ex.get('camera', 'side')] if isinstance(ex.get('camera', 'side'), str) else ex['camera']
    a, e = math.radians(az), math.radians(ex.get('elevation', 10)); out = np.array([math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e)])
    right = np.array([-math.sin(a), math.cos(a), 0]); up = np.cross(out, right)
    u, v = pts@right, pts@up; pad = .085
    lo, hi = np.array([u.min(), v.min()])-pad, np.array([u.max(), v.max()])+pad; mid = (lo+hi)/2; ext = max((hi-lo).max(), 1.5)
    ext = ext*1.05/ex.get('zoom', 1)
    centre = right*mid[0]+up*(mid[1])+out*float((pts@out).mean())
    if ex.get('target') is not None: centre = np.array(ex['target'], float)
    d = 6.5; aim(cam, centre+out*d, centre); cam.data.lens_unit = 'FOV'; cam.data.angle = 2*math.atan(ext/2/d)
    for l in lights: bpy.data.objects.remove(l)
    res = []
    for name, off, energy, size, col in (('key', (-1.2, 3.1, 1.7), 150, 1.9, '#fff6ee'), ('fill', (2.8, .7, 2.2), 45, 2.6, '#ffd9c4'),
                                         ('rimL', (-2.2, 1.5, -2.4), 62, 1.3, '#e9d4ff'), ('rimR', (2.3, 1.6, -2.2), 75, 1.3, '#ffe0ea')):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; L.color = lin(col)[:3]; L.use_shadow = name == 'key'; o = bpy.data.objects.new(name, L)
        sc.collection.objects.link(o); c = centre.copy(); c[2] = max(.6, min(1.0, c[2]))
        aim(o, tuple(c+right*off[0]+fg.Z*off[1]+np.array([math.cos(a), math.sin(a), 0])*off[2]), tuple(c)); res.append(o)
    return res


# ------------------------------------------------------------ geometry
def put(name, mat, v, f, attrs):
    old = bpy.data.objects.get(name); me = bpy.data.meshes.new(name); n = len(f)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(3*n)
    me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, 3*n, 3, dtype=np.int32)); me.update(calc_edges=True)
    me.shade_smooth()
    for k, a in attrs.items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a.astype(np.float32))
    me.materials.append(mat)
    if old: om = old.data; old.data = me; bpy.data.meshes.remove(om)
    else: bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


def box(c, size, mat, bev=.015, yaw=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(0, 0, yaw)); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = o.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = 4; bpy.ops.object.shade_smooth(); o.data.materials.append(mat); o.name = 'prop'; return o


def rod(a, b, r, mat):
    a, b = Vector(a), Vector(b); bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b-a).length, location=(a+b)/2, vertices=32)
    o = bpy.context.object; o.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.shade_auto_smooth()
    o.data.materials.append(mat); o.name = 'prop'; return o


DEF = dict(chair=dict(pos=(0, 0), yaw=0, height=.45, width=.44, depth=.42), wall=dict(x=.5, width=.95, height=1.95),
           bar=dict(x=0, height=2.05, width=1.15, posts=True), table=dict(pos=(0, 0), height=.74, width=.95, depth=.62),
           mat=dict(pos=(0, 0), length=1.78, width=.66), step=dict(pos=(0, 0), height=.15, width=.6, depth=.35))


def norm_props(p):
    if not p or p == 'none': return []
    if not isinstance(p, list): p = [p]
    return [{'type': q, **DEF[q]} if isinstance(q, str) else {**{'type': q['type']}, **DEF[q['type']], **q} for q in p]


def make_props(props, M):
    """Builds props; returns points that must stay in frame."""
    pts = []; bpy.data.objects['floor'].location.z = 0
    for p in props:
        t = p['type']; n0 = set(bpy.data.objects)
        if t == 'mat':
            x, y = p['pos']; box((x, y, -.006), (p['length'], p['width'], .012), M['mat'], .004); bpy.data.objects['floor'].location.z = -.0122; pts += [(x+i*(p['length']/2-.06), y+j*p['width']/2, 0) for i in (-1, 1) for j in (-1, 1)]; continue
        if t == 'wall':
            s = 1 if p['x'] >= 0 else -1; box((p['x']+s*.035, 0, p['height']/2), (.07, p['width'], p['height']), M['prop'], .02)
            pts += [(p['x']+s*.07, 0, 0), (p['x']+s*.07, 0, min(p['height'], 1.6))]; continue
        if t == 'bar':
            x, h, w = p['x'], p['height'], p['width']/2; rod((x, -w, h), (x, w, h), fg.BAR_R, M['prop2'])
            if p['posts']:
                for sg in (-1, 1):
                    rod((x, sg*w, 0), (x, sg*w, h+.03), .022, M['prop']); box((x, sg*w, .015), (.36, .07, .03), M['prop'], .012)
            pts += [(x+i*.12, j*(w-.03), z) for i in (-1, 1) for j in (-1, 1) for z in (0, h)]; continue
        x, y = p['pos']; h, w, d = p['height'], p['width'], p['depth']; objs = []
        if t == 'step': objs.append(box((0, 0, h/2), (d, w, h), M['prop'], .02))
        else:
            objs.append(box((0, 0, h-.02), (d, w, .04), M['prop'], .018))
            for sx in (-1, 1):
                for sy in (-1, 1): objs.append(rod((sx*(d/2-.04), sy*(w/2-.04), 0), (sx*(d/2-.05), sy*(w/2-.05), h-.03), .017, M['prop2']))
        if t == 'chair':   # faces +X: backrest on its -X side
            for sy in (-1, 1): objs.append(rod((-d/2+.03, sy*(w/2-.05), h-.03), (-d/2-.03, sy*(w/2-.05), h+.40), .016, M['prop2']))
            objs.append(box((-d/2-.018, 0, h+.32), (.03, w-.02, .17), M['prop'], .014)); pts += [(x, y, h+.42)] if abs(p['yaw']) < 1 else []
        c, s = math.cos(math.radians(p['yaw'])), math.sin(math.radians(p['yaw'])); Rm = np.array([[c, -s], [s, c]])
        bpy.context.view_layer.update()
        from mathutils import Matrix
        T = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(p['yaw']), 4, 'Z')
        for o in objs: o.matrix_world = T @ o.matrix_world
        bk = .44 if t == 'chair' else 0
        for a in (-d/2-(.05 if bk else 0), d/2):
            q = Rm @ np.array([a, 0]); pts += [(x+q[0], y+q[1], 0), (x+q[0], y+q[1], h+(bk if a < 0 else 0))]
    return pts


# ------------------------------------------------------------ timeline
def ease(t, kind):
    return {'linear': t, 'out': 1-(1-t)**2, 'in': t*t}.get(kind, t*t*(3-2*t))


def timeline(ex):
    """-> unique poses, and the shown sequence [(index, ms)]"""
    K = ex['frames']; keys = [fg.normalise(k['pose']) for k in K]; fps = ex.get('fps', 10); cyc = ex.get('loop', 'pingpong') == 'cycle'
    n = len(K); segs = [(i, (i+1) % n) for i in range(n if cyc and n > 1 else n-1)]
    poses, seq, keyidx = [], [], []
    for i, j in segs:
        mv = K[i].get('move', .8); m = max(1, round(mv*fps)); keyidx.append(len(poses))
        for q in range(m):
            poses.append(fg.interpolate(keys[i], keys[j], ease(q/m, K[i].get('ease')))); seq.append([len(poses)-1, mv*1000/m+(K[i].get('hold', 0)*1000 if q == 0 else 0)])
    if not cyc or n == 1:
        poses.append(keys[-1]); keyidx.append(len(poses)-1)
        last = K[-1].get('hold', 0)*1000+(seq[-1][1] if seq else 1000)
        back = [[i, t] for i, t in seq[1:]][::-1]
        for b in back:   # holds on middle keys apply once per pass
            pass
        seq = seq+[[len(poses)-1, last]]+back
    return poses, [(i, int(round(t))) for i, t in seq], keyidx, keys


def clean(im, edge):
    """Alpha clean-up. Shadow-only pixels (black, noisy alpha) are smoothed; silhouette pixels take the colour of the
    nearest solid pixel so there is no dark fringe on light or dark backgrounds."""
    a = np.asarray(im); al = a[..., 3].astype(np.float32); solid = a[..., 3] >= 250
    near = distance_transform_edt(~solid, return_distances=True, return_indices=True); dist, (iy, ix) = near
    fig = (a[..., 3] > 0) & (a[..., :3].max(-1) > 6) & (dist < 3.5)
    keep = (~fig).astype(np.float32); sh = gaussian(al*keep, 2.2)/np.maximum(gaussian(keep, 2.2), 1e-3)
    sh = np.where(sh < 2.5, 0, sh)
    ea = np.where(solid, 255, gaussian(np.where(fig, al, np.where(dist < 3.5, sh, al)), .55))
    out = np.empty_like(a); out[..., :3] = np.where((fig & ~solid)[..., None], a[iy, ix, :3], a[..., :3])
    out[~fig & ~solid, :3] = (26, 8, 32); out[..., 3] = np.where(fig | solid, ea, sh).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(out); im.putalpha(ImageChops.multiply(im.getchannel('A'), edge)); return im


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A('--poses', required=True); A('--ids'); A('--out', required=True); A('--preview', action='store_true')
    A('--samples', type=int, default=0); A('--size', type=int, default=0); A('--threads', type=int, default=0); A('--quality', type=int, default=80)
    A('--still-only', action='store_true'); A('--bg', default='#e6d5fa', help='preview background')
    a = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    sys.path.insert(0, os.path.dirname(os.path.abspath(a.poses)))
    sp = importlib.util.spec_from_file_location('poses', a.poses); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    ids = a.ids.split(',') if a.ids else list(mod.EXERCISES); os.makedirs(a.out, exist_ok=True)
    sc, cam, M = setup(a.samples or (8 if a.preview else 10), a.size or (240 if a.preview else 480), a.threads)
    N = sc.render.resolution_x; q = np.minimum(np.arange(N), np.arange(N)[::-1])/(N*.03); q = np.clip(q, 0, 1); q = q*q*(3-2*q)
    edge = Image.fromarray((np.minimum.outer(q, q)*255).astype(np.uint8))    # shadows melt before the border
    lights = []; tmp = tempfile.mkdtemp(); rows = []
    for id_ in ids:
        t0 = time.time(); ex = mod.EXERCISES[id_]; poses, seq, keyidx, keys = timeline(ex); props = norm_props(ex.get('prop'))
        for o in [o for o in bpy.data.objects if o.name.startswith('prop')]: bpy.data.objects.remove(o)
        pts = make_props(props, M); solved = [fg.solve(p) for p in poses]
        pts = np.array(pts + [q for s in solved for q in s.j.values()]); lights = camera(cam, ex, pts, lights, sc); warned = set(); T = [0]

        def shot(i):
            t1 = time.time(); ms = fg.build(solved[i]); T[0] += time.time()-t1
            for w in fg.check(solved[i], ms, poses[i], props):
                if w.split(':')[0][:18] not in warned: warned.add(w.split(':')[0][:18]); print(f'  WARN {id_} frame {i}: {w}', flush=True)
            for k, (v, f, at) in ms.items(): put(k, M[k], v, f, at)
            fn = f'{tmp}/{id_}{i}.png'; sc.render.filepath = fn
            with Quiet(): bpy.ops.render.render(write_still=True)
            return clean(Image.open(fn).convert('RGBA'), edge)
        still = keyidx[ex.get('still', len(keyidx)-1)]
        if a.preview:
            pick = keyidx if len(keyidx) <= 4 else keyidx[:4]
            if len(pick) == 1 and len(poses) > 1: pick = [0, len(poses)-1]
            if len(pick) == 2 and len(poses) > 2: pick = [pick[0], (pick[0]+pick[1])//2, pick[1]]
            rows.append([shot(i) for i in pick])
        else:
            imgs = {still: shot(still)}
            imgs[still].save(f'{a.out}/{id_}-still.webp', quality=88, alpha_quality=90, method=6)
            if not a.still_only and len(poses) > 1:
                for i in range(len(poses)): i in imgs or imgs.setdefault(i, shot(i))
                q, aq = a.quality, 80
                while True:
                    b = io.BytesIO(); imgs[seq[0][0]].save(b, 'WEBP', save_all=True, append_images=[imgs[i] for i, _ in seq[1:]],
                        duration=[t for _, t in seq], loop=0, quality=q, alpha_quality=aq, method=4, minimize_size=False)
                    if b.tell() <= 200*1024 or q <= 40: break
                    aq, q = 76, q-8   # never lower alpha below 71: WebP then has <= 16 alpha levels and the soft shadow turns into bands
                open(f'{a.out}/{id_}.webp', 'wb').write(b.getvalue()); print(f'  {id_}.webp {b.tell()//1024} KB, {len(poses)} rendered / {len(seq)} shown, q{q}/{aq}')
        print(f'{id_}: {time.time()-t0:.1f}s (mesh {T[0]:.1f}s)', flush=True)
    if rows:
        w = rows[0][0].width; sheet = Image.new('RGBA', (w*max(map(len, rows)), w*len(rows)), a.bg)
        for y, r in enumerate(rows):
            for x, im in enumerate(r): sheet.alpha_composite(im, (x*w, y*w))
        fn = f'{a.out}/preview-{ids[0]}{"+%d" % (len(ids)-1) if len(ids) > 1 else ""}.png'; sheet.convert('RGB').save(fn); print('preview:', fn)


class Quiet:
    """Silence Blender's C-level render log."""
    def __enter__(s): sys.stdout.flush(); s.fd = os.dup(1); n = os.open(os.devnull, os.O_WRONLY); os.dup2(n, 1); os.close(n)
    def __exit__(s, *e): os.dup2(s.fd, 1); os.close(s.fd)


if __name__ == '__main__': main()
