"""Kalos mannequin: pose solver + procedural body mesh (signed distance fields -> marching cubes).

World: metres, Z up, floor z=0, the figure faces +X, her LEFT is +Y. See README.md for the pose API.
This module needs only numpy + scikit-image; render.py turns the result into Blender objects.
"""
import copy, math
import numpy as np
from skimage.measure import marching_cubes

V = lambda *a: np.array(a, float)
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
# ---- proportions (about 1.70 m, 7 heads) ----
THIGH, SHANK, ANKLE_H = .415, .395, .075
UPPER, FORE = .270, .235
HIP_Y, SHOULDER = .082, V(-.012, .146, .200)      # shoulder is in chest space
LUMBAR_Z, CHEST_Z, NECK_Z, HEAD_Z = .09, .24, .47, .55  # rest heights above the hip centre
BALL_X, HEEL_X = .105, -.055                      # contact points ahead of / behind the ankle
BAR_R = .018


def norm(v):
    v = np.asarray(v, float); n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); x, y, z = axis
    return np.array([[c+x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s],
                     [y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s],
                     [z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])


def sstep(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def frame_zx(z, x):
    """Matrix whose columns are local axes: z exactly, x as close as possible."""
    z = norm(z); x = np.asarray(x, float); x = x - z*(x@z)
    if np.linalg.norm(x) < 1e-5:
        alt = X if abs(z[0]) < .8 else Z
        x = alt - z*(alt@z)
    x = norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


# ============================================================ pose dictionaries
def merge(base, **over):
    """Copy of a pose with nested overrides: merge(TOP, root={'pitch': 20}, arms={...}).
    A limb given with a different control mode replaces the old limb instead of merging into it."""
    out = copy.deepcopy(base)
    for k, v in over.items():
        if k in ('arms', 'legs'):
            for s in 'lr':
                out.pop(f'{k[:-1]}_{s}', None)
        if isinstance(v, dict) and isinstance(out.get(k), dict) and not (
                k[:3] in ('arm', 'leg') and _mode(v, None) not in (None, _mode(out[k], None))):
            out[k] = {**out[k], **copy.deepcopy(v)}
        else:
            out[k] = copy.deepcopy(v)
    return out


def _my(v):
    return (v[0], -v[1], v[2])


def mirror_limb(l):
    """arms/legs are authored for the left side; angles are side-relative, vectors flip in y."""
    return {k: (_my(v) if isinstance(v, (tuple, list)) else dict(v) if isinstance(v, dict) else v) for k, v in l.items()}


def mirror(pose):
    """Swap left and right (a rep on the other side)."""
    p = {}
    for k, v in pose.items():
        if k[:4] in ('arm_', 'leg_'):
            p[k[:4] + ('r' if k[4] == 'l' else 'l')] = mirror_limb(v)
        elif k == 'root':
            r = dict(v)
            for q in ('yaw', 'roll'):
                if q in r: r[q] = -r[q]
            for q in ('pos', 'up', 'front'):
                if q in r and len(r[q]) == 3: r[q] = _my(r[q])
            if 'pin' in r:
                j = r['pin'][0]
                j = j[:-1] + {'l': 'r', 'r': 'l'}[j[-1]] if j[-2] == '_' else j
                r['pin'] = (j, _my(r['pin'][1]))
            p[k] = r
        elif k in ('spine', 'chest', 'neck') and isinstance(v, (tuple, list)):
            p[k] = (v[0], -v[1], -v[2])
        else:
            p[k] = copy.deepcopy(v)
    return p


def _mode(l, default='fk'):
    return 'ik' if 'at' in l else 'dir' if ('upper' in l or 'thigh' in l) else \
           'fk' if any(k in l for k in ('raise', 'out', 'twist', 'elbow', 'knee')) else default


ROOT = dict(pos=(0, 0, .885), pitch=0, yaw=0, roll=0)
D_ARM = dict(fk={'raise': 3, 'out': 9, 'twist': 0, 'elbow': 14, 'grip': 'relax'},
             ik=dict(at=(0, .2, 0), pole=None, grip='flat', palm=None, fingers=None),
             dir=dict(upper=(0, 0, -1), fore=(0, 0, -1), grip='relax'))
D_LEG = dict(fk={'raise': 0, 'out': 2, 'twist': 0, 'knee': 0, 'ankle': 0, 'toes': 0},
             ik=dict(at=(0, .09, 0), pole=None, pivot='flat', pitch=0, yaw=6),
             dir=dict(thigh=(0, 0, -1), shin=(0, 0, -1), ankle=0, toes=0))
KNOWN = {'root', 'spine', 'chest', 'neck', 'arms', 'legs', 'arm_l', 'arm_r', 'leg_l', 'leg_r', 'air', 'shrug'}


def normalise(pose):
    bad = set(pose) - KNOWN
    if bad: raise ValueError(f'unknown pose keys {bad}; allowed {sorted(KNOWN)}')
    p = {'root': {**ROOT, **pose.get('root', {})}, 'air': bool(pose.get('air', False)), 'shrug': pose.get('shrug', 0)}
    if len(p['root']['pos']) == 2:
        p['root']['pos'] = (p['root']['pos'][0], 0, p['root']['pos'][1])
    for k in ('spine', 'chest', 'neck'):
        v = pose.get(k, 0)
        p[k] = tuple(v) if isinstance(v, (tuple, list)) else (v, 0, 0)
    for part, dflt in (('arm', D_ARM), ('leg', D_LEG)):
        for s in 'lr':
            l = pose.get(f'{part}_{s}')
            if l is None:
                l = dict(pose.get(part+'s', {}))
                if s == 'r': l = mirror_limb(l)
            m = _mode(l)
            extra = set(l) - set(dflt[m]) - {'palm', 'fingers', 'foot'}
            if extra: raise ValueError(f'{part}_{s} ({m} mode): unknown keys {extra}; allowed {sorted(dflt[m])}')
            p[f'{part}_{s}'] = {'mode': m, **dflt[m], **l}
    return p


def _lerp(a, b, t):
    if isinstance(a, dict) and isinstance(b, dict):
        return {k: _lerp(a.get(k, b.get(k)), b.get(k, a.get(k)), t) for k in {**a, **b}}
    if isinstance(a, bool) or isinstance(a, str) or a is None or b is None:
        return a if t < .5 else b
    if isinstance(a, (tuple, list)):
        return tuple(_lerp(x, y, t) for x, y in zip(a, b))
    return a + (b-a)*t


def interpolate(p, q, t):
    """Blend two normalised poses. Limbs whose control modes differ are blended through their solved positions."""
    if t <= 0: return p
    if t >= 1: return q
    out = _lerp({k: v for k, v in p.items() if k[3:4] != '_'}, {k: v for k, v in q.items() if k[3:4] != '_'}, t)
    sp = sq = None
    for k in ('arm_l', 'arm_r', 'leg_l', 'leg_r'):
        a, b = p[k], q[k]
        if a['mode'] == b['mode'] and a.get('pivot') == b.get('pivot'):
            out[k] = _lerp(a, b, t)
        else:
            sp, sq = sp or solve(p), sq or solve(q)
            out[k] = {'mode': 'raw', **_lerp(_raw(sp, k), _raw(sq, k), t)}
    return out


def _raw(s, k):
    side = k[-1]
    e, mid, top = (('wrist', 'elbow', 'shoulder') if k[0] == 'a' else ('ankle', 'knee', 'hip'))
    a, m, b = (s.j[f'{n}_{side}'] for n in (top, mid, e))
    M = s.f[('hand_' if k[0] == 'a' else 'foot_')+side][1]
    pole = s.pole[k]
    return dict(end=tuple(b), pole=tuple(pole), x=tuple(M[:, 0]), z=tuple(M[:, 2]), toes=s.toes.get(side, 0), grip=s.grip.get(side))


# ============================================================ solver
class Solved:
    def __init__(s):
        s.j, s.f, s.pole, s.grip, s.toes, s.warn = {}, {}, {}, {}, {}, []


def _ik(a, target, l1, l2, pole, warn, name):
    d = target - a; L = np.linalg.norm(d); lim = (l1+l2)*.9995
    if L > lim:
        if L - lim > .004: warn.append(f'{name}: target out of reach by {100*(L-lim):.1f} cm (limb clamped straight; move the root closer)')
        target = a + d/L*lim; L = lim
    mn = .30*(l1+l2)
    if L < mn:
        warn.append(f'{name}: target too close ({100*L:.0f} cm); joint would fold past its limit')
        target = a + norm(d if L > 1e-6 else X)*mn; L = mn
    u = norm(target-a); pole = np.asarray(pole, float); w = pole - u*(pole@u)
    if np.linalg.norm(w) < .02:
        alt = X if abs(u[0]) < .7 else Z
        w = alt - u*(alt@u)
        warn.append(f'{name}: pole is parallel to the limb; give a pole sideways to it')
    w = norm(w); c = (l1*l1 + L*L - l2*l2)/(2*l1*L)
    return a + u*(l1*c) + w*(l1*math.sqrt(max(0, 1-c*c))), target, w


def solve(pose):
    """Pose (raw or normalised) -> Solved: joints .j, bone frames .f (origin, 3x3), warnings .warn"""
    p = pose if 'mode' in pose.get('arm_l', {}) else normalise(pose)
    r = p['root']
    if r.get('up') is not None:
        R = frame_zx(r['up'], r.get('front', X))
    else:
        R = rot(Z, r['yaw']) @ rot(Y, r['pitch']) @ rot(X, r['roll'])
    s = _solve_at(p, V(*r['pos']), R)
    if r.get('pin'):
        joint, at = r['pin']
        if joint not in s.j: raise ValueError(f'pin joint {joint!r} unknown; use one of {sorted(s.j)}')
        s = _solve_at(p, V(*r['pos']) + V(*at) - s.j[joint], R)
        if np.linalg.norm(s.j[joint] - V(*at)) > .004: s.warn.append(f'pin {joint} missed: pin only joints of FK/dir limbs, not IK ones')
    return s


def _bend(b):   # (flex forward, side bend to her left, twist to her left)
    return rot(Z, b[2]) @ rot(Y, b[0]) @ rot(X, -b[1])


def _solve_at(p, pos, R):
    s = Solved(); W = s.warn; s.j['pelvis'] = pos; s.f['pelvis'] = (pos, R)
    # the lumbar curve is shared by two joints so that the waist bends smoothly
    h1 = _bend([v*.5 for v in p['spine']]); o1 = pos + R @ V(0, 0, LUMBAR_Z); R1 = R @ h1
    o2 = o1 + R1 @ V(0, 0, CHEST_Z-LUMBAR_Z); R2 = R1 @ h1 @ _bend(p['chest'])
    nb = [v*.5 for v in p['neck']]
    o3 = o2 + R2 @ V(-.012, 0, NECK_Z-CHEST_Z); R3 = R2 @ _bend(nb)
    o4 = o3 + R3 @ V(.012, 0, HEAD_Z-NECK_Z); R4 = R3 @ _bend(nb)
    s.f.update(lumbar=(o1, R1), chest=(o2, R2), neck=(o3, R3), head=(o4, R4))
    s.j.update(waist=o1, chest=o2, neck=o3, head=o4, crown=o4+R4@V(0, 0, .26))
    for side, sg in (('l', 1), ('r', -1)):
        mir = np.diag([1., sg, 1.])
        # ---------------- arm
        a = p['arm_'+side]; m = a['mode']; rest = o2 + R2 @ (mir @ SHOULDER)
        def girdle(d):
            q = R2.T @ d; up = sstep(-.1, 1, q[2])
            return rest + R2 @ (mir @ V(.018*q[0] - .008*up, -.022*up, .05*up + .03*p['shrug']))
        hand = None
        if m == 'fk':
            B = R2 @ rot(Y, -a['raise']) @ rot(X, sg*a['out']) @ rot(Z, -sg*a['twist'])
            u = B @ -Z; f = B @ rot(Y, -a['elbow']) @ -Z; pole = -(B @ X)
            sh = girdle(u); el = sh + u*UPPER; wr = el + f*FORE
        elif m == 'dir':
            u, f = norm(a['upper']), norm(a['fore']); sh = girdle(u); el = sh+u*UPPER; wr = el+f*FORE
            pole = u-f if np.linalg.norm(u-f) > .05 else R2 @ V(-1, 0, 0)
        else:
            if m == 'raw':
                wr, pole = V(*a['end']), V(*a['pole']); hand = frame_zx(a['z'], a['x'])
            else:
                at = V(*a['at']); g = a['grip']
                if g == 'grip':
                    fi = a['fingers'] or (0, 0, 1); pa = a['palm'] or (1, 0, 0)
                else:
                    fi = a['fingers'] or tuple(rot(Z, sg*8) @ X); pa = a['palm'] or (0, 0, -1)
                hand = frame_zx(fi, pa); hx, hz = hand[:, 0], hand[:, 2]
                wr = at - hz*.088 - hx*.030 if g == 'grip' else at - hz*.045 - hx*.024
                pole = a['pole'] or tuple(R2 @ V(-1, .45*sg, -.1))
            sh = girdle(norm(wr-rest)); sh = girdle(norm(wr-sh))
            el, wr, pole = _ik(sh, wr, UPPER, FORE, pole, W, 'arm_'+side)
            u, f = norm(el-sh), norm(wr-el)
        cr = -np.asarray(pole, float)         # anterior side of the arm (elbow crease)
        FU, FF = frame_zx(u, cr), frame_zx(f, cr if abs(norm(cr) @ f) < .95 else u)
        if a.get('fingers') is not None or a.get('palm') is not None:
            hand = frame_zx(a.get('fingers') or tuple(f), a.get('palm') or (0, 0, -1))
        if hand is None:
            inward = FF[:, 1]*(-sg) if (FF[:, 1]*(-sg)) @ (R2 @ V(0, -sg, 0)) >= -.3 else -FF[:, 1]*(-sg)
            hand = frame_zx(f + .12*FF[:, 0], inward + .35*(-FF[:, 0]))
        s.j.update({'shoulder_'+side: sh, 'elbow_'+side: el, 'wrist_'+side: wr, 'fingers_'+side: wr+hand[:, 2]*.16})
        s.f.update({'upper_'+side: (sh, FU), 'fore_'+side: (el, FF), 'hand_'+side: (wr, hand)})
        s.grip[side] = a.get('grip') or 'relax'; s.pole['arm_'+side] = norm(pole)
        # ---------------- leg
        l = p['leg_'+side]; m = l['mode']; hip = pos + R @ V(0, sg*HIP_Y, 0); foot = None; toes = l.get('toes', 0)
        def world_foot(pitch, yaw): return rot(Z, sg*yaw) @ rot(Y, pitch)
        if m == 'fk':
            B = R @ rot(Y, -l['raise']) @ rot(X, sg*l['out']) @ rot(Z, sg*l['twist'])
            K = B @ rot(Y, l['knee']); u, f = B @ -Z, K @ -Z; pole = B @ X
            kn = hip+u*THIGH; an = kn+f*SHANK; foot = K @ rot(Y, l['ankle'])
        elif m == 'dir':
            u, f = norm(l['thigh']), norm(l['shin']); kn = hip+u*THIGH; an = kn+f*SHANK
            pole = u-f if np.linalg.norm(u-f) > .05 else R @ X
            pp = norm(pole - f*(pole @ f)); foot = np.stack([pp, np.cross(-f, pp), -f], 1) @ rot(Y, l['ankle'])
        else:
            if m == 'raw':
                an, pole = V(*l['end']), V(*l['pole']); foot = frame_zx(l['z'], l['x'])
            else:
                foot = world_foot(l['pitch'], l['yaw']); at = V(*l['at']); piv = l['pivot']
                off = dict(flat=V(0, 0, -ANKLE_H), toe=V(BALL_X, 0, -ANKLE_H), heel=V(HEEL_X, 0, -ANKLE_H))[piv]
                an = at - foot @ off
                if piv == 'toe': toes = max(0, min(80, l['pitch']))
                fw = foot[:, 0].copy(); fw[2] = 0; pole = l['pole'] or tuple(norm(fw) + V(0, .12*sg, 0) + .35*(R @ X))
            kn, an, pole = _ik(hip, an, THIGH, SHANK, pole, W, 'leg_'+side); u, f = norm(kn-hip), norm(an-kn)
        if l.get('foot'):
            foot = world_foot(l['foot'].get('pitch', 0), l['foot'].get('yaw', 6)); toes = l['foot'].get('toes', max(0, min(80, l['foot'].get('pitch', 0))))
        FT, FS = frame_zx(u, pole), frame_zx(f, pole if abs(norm(pole) @ f) < .95 else -u*np.sign(norm(pole) @ f))
        ball = an + foot @ V(BALL_X, 0, -ANKLE_H); TM = foot @ rot(Y, -toes)
        s.j.update({'hip_'+side: hip, 'knee_'+side: kn, 'ankle_'+side: an, 'ball_'+side: ball,
                    'heel_'+side: an+foot@V(HEEL_X, 0, -ANKLE_H), 'toe_'+side: ball+TM@V(.075, 0, 0)})
        s.f.update({'thigh_'+side: (hip, FT), 'shin_'+side: (kn, FS), 'foot_'+side: (an, foot), 'toes_'+side: (ball, TM)})
        s.pole['leg_'+side] = norm(pole); s.toes[side] = toes
        bend = math.degrees(math.acos(np.clip(u @ f, -1, 1)))
        if bend > 158: W.append(f'leg_{side}: knee folded {bend:.0f} deg (max about 155)')
    return s


# ============================================================ body: SDF primitives
# each primitive: (kind, frame name, params, blend k). 'E' ellipsoid: centre, radii[, tilt]; 'C' tapered capsule: a, b, ra, rb
FAR = .5


def _torso():
    c = CHEST_Z
    P = [('E', 'pelvis', (-.004, 0, .022), (.086, .130, .108), .0),
         ('E', 'lumbar', (.002, 0, .045), (.077, .110, .110), .09),
         ('E', 'chest', (-.002, 0, .315-c), (.088, .122, .125), .06),
         ('E', 'chest', (-.012, 0, .405-c), (.072, .125, .062), .05)]
    for g in (1, -1):
        P += [('E', 'pelvis', (-.048, g*.066, -.012), (.072, .076, .088), .06),
              ('E', 'chest', (.046, g*.052, .336-c), (.048, .060, .056), .06),
              ('C', 'chest', (-.020, g*.018, .500-c), (-.012, g*.122, .447-c), .034, .031, .055)]
    return P


HEAD = [('C', 'neck', (-.008, 0, -.045), (.010, 0, .105), .049, .042, 0),
        ('E', 'head', (-.004, 0, .152), (.096, .077, .100), .02),
        ('E', 'head', (.030, 0, .088), (.058, .056, .064), .04),
        ('E', 'head', (.062, 0, .040), (.024, .024, .021), .040),
        ('E', 'head', (.040, .030, .092), (.040, .032, .036), .03), ('E', 'head', (.040, -.030, .092), (.040, .032, .036), .03),
        ('C', 'head', (.084, 0, .136), (.0995, 0, .102), .0065, .0095, .022),
        ('E', 'head', (-.004, .077, .115), (.019, .009, .027), .008), ('E', 'head', (-.004, -.077, .115), (.019, .009, .027), .008)]


def _upper(s, g):
    u = 'upper_'+s
    return [('E', u, (0, 0, .018), (.044, .042, .060), 0),
            ('C', u, (0, 0, 0), (0, 0, UPPER), .038, .0300, .03),
            ('E', u, (.009, 0, .135), (.033, .031, .080), .02), ('E', u, (-.012, 0, .12), (.032, .031, .085), .02)]


def _fore(s, g, grip):
    f, h = 'fore_'+s, 'hand_'+s
    P = [('C', f, (0, 0, 0), (0, 0, FORE), .0300, .0195, 0), ('E', f, (.003, 0, .070), (.032, .034, .080), .03),
         ('C', h, (0, 0, -.004), (0, 0, .03), .0205, .022, .02), ('E', h, (.002, 0, .052), (.0165, .036, .043), .02)]
    if grip == 'grip':     # bar centre sits at (.030, *, .088)
        c = V(.030, 0, .088); R = BAR_R+.010
        pts = [c + R*V(-math.cos(t), 0, math.sin(t)) for t in np.radians([-15, 45, 105, 165, 215])]
        for i, y in enumerate((-.027, -.009, .009, .027)):
            for a, b in zip(pts, pts[1:]):
                P.append(('C', h, a+V(0, y, 0), b+V(0, y, 0), .0105, .010, .005))
        P += [('C', h, (.010, g*.030, .040), (.046, g*.028, .066), .012, .010, .012)]
        return P
    curl = {'flat': 0, 'relax': 26, 'fist': 85}[grip]
    for y, L in ((-.0275, .064), (-.0092, .075), (.0092, .078), (.0275, .070)):
        yy = y*g; a = V(.0, yy, .082); d = rot(Y, curl) @ Z; b = a + d*L*.52; e = b + (rot(Y, 2*curl) @ Z)*L*.48
        P += [('C', h, a, b, .0112, .0102, .010), ('C', h, b, e, .0102, .0082, .006)]
    if grip == 'fist': P.append(('C', h, (.014, g*.026, .05), (.036, g*.008, .078), .012, .010, .01))
    else: P.append(('C', h, (.004, g*.024, .026), (.010 if grip == 'flat' else .020, g*(.062 if grip == 'flat' else .046), .076), .0135, .0095, .016))
    return P


def _thigh(s, g):
    t = 'thigh_'+s
    return [('C', t, (0, 0, .0), (0, 0, THIGH), .082, .0470, 0), ('E', t, (.012, g*.004, .19), (.066, .068, .210), .04),
            ('E', t, (-.022, 0, .15), (.060, .066, .190), .04), ('E', t, (.007, 0, THIGH-.01), (.041, .040, .060), .04)]


def _shin(s, g):
    k = 'shin_'+s
    return [('C', k, (0, 0, 0), (0, 0, SHANK+.01), .0455, .029, 0), ('E', k, (-.021, 0, .115), (.044, .047, .100), .03)]


def _shoe(s, g):
    f, t = 'foot_'+s, 'toes_'+s; h = -ANKLE_H
    return [('E', f, (-.018, 0, h+.034), (.044, .034, .042), 0), ('E', f, (.035, 0, h+.034), (.072, .033, .036), .03),
            ('C', f, (-.006, 0, -.006), (-.008, 0, -.030), .037, .038, .03),
            ('E', f, (.085, -g*.002, h+.026), (.050, .040, .031), .03),
            ('E', t, (.022, -g*.003, .023), (.058, .041, .026), .028)]


class Grid:
    def __init__(g, lo, hi, h):
        g.lo, g.h = np.asarray(lo), h
        g.ax = [np.arange(lo[i], hi[i]+h, h, dtype=np.float32) for i in range(3)]
        g.shape = tuple(len(a) for a in g.ax)

    def field(g, prims, frames, margin):
        F = np.full(g.shape, FAR, np.float32)
        for pr in prims:
            kind, fr = pr[0], pr[1]; o, M = frames[fr]; k = pr[-1]
            if kind == 'E':
                c = o + M @ np.asarray(pr[2], float); r = np.asarray(pr[3], float)
                ext = np.sqrt((M*r)**2 @ np.ones(3)); lo, hi = c-ext, c+ext
            else:
                a, b = o+M@np.asarray(pr[2], float), o+M@np.asarray(pr[3], float); ra, rb = pr[4], pr[5]
                q = max(ra, rb); lo, hi = np.minimum(a, b)-q, np.maximum(a, b)+q
            sl = []
            for i in range(3):
                i0 = max(0, int((lo[i]-margin-g.lo[i])/g.h)); i1 = min(g.shape[i], int((hi[i]+margin-g.lo[i])/g.h)+2)
                sl.append(slice(i0, max(i0, i1)))
            sl = tuple(sl); x, y, z = (g.ax[i][sl[i]] for i in range(3))
            if not (len(x) and len(y) and len(z)): continue
            x, y, z = x[:, None, None], y[None, :, None], z[None, None, :]
            if kind == 'E':
                q0 = q1 = 0
                for i in range(3):
                    A = M[:, i].astype(np.float32); l = (x-c[0])*A[0]+(y-c[1])*A[1]+(z-c[2])*A[2]
                    l2 = l*l; q0 = q0 + l2*np.float32(1/r[i]**2); q1 = q1 + l2*np.float32(1/r[i]**4)
                k0 = np.sqrt(q0); d = k0*(k0-1)/np.maximum(np.sqrt(q1), 1e-4)
            else:
                ab = (b-a); L2 = max(ab@ab, 1e-9)
                px, py, pz = x-a[0], y-a[1], z-a[2]
                t = np.clip((px*ab[0]+py*ab[1]+pz*ab[2])/np.float32(L2), 0, 1)
                d = np.sqrt((px-t*ab[0])**2+(py-t*ab[1])**2+(pz-t*ab[2])**2) - (ra+(rb-ra)*t)
            F[sl] = smin(F[sl], d.astype(np.float32), k)
        return F

    def sample(g, F, p):
        q = (p-g.lo)/g.h; i = np.clip(q.astype(int), 0, np.array(g.shape)-2); f = q-i; out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1-f[:, 0])*(f[:, 1] if dy else 1-f[:, 1])*(f[:, 2] if dz else 1-f[:, 2])
                    out = out + w*F[i[:, 0]+dx, i[:, 1]+dy, i[:, 2]+dz]
        return out

    def near(g, c, r0, r1, a, b):
        x, y, z = g.ax; d = np.sqrt((x[:, None, None]-c[0])**2+(y[None, :, None]-c[1])**2+(z[None, None, :]-c[2])**2)
        return (b + (a-b)*(1-sstep(r0, r1, d))).astype(np.float32)

    def mesh(g, F):
        v, f, _, _ = marching_cubes(F, 0., spacing=(g.h,)*3)
        return v+g.lo, f[:, ::-1]


def smin(a, b, k):
    if np.isscalar(k) and k <= 0: return np.minimum(a, b)
    h = np.maximum(k-np.abs(a-b), 0)/k
    return np.minimum(a, b) - h*h*k*.25


def local(fr, p):
    return (p-fr[0]) @ fr[1]


GIRTH = dict(waist=1, belly=1, hip=1, bust=1, back=1, shoulder=1, arm=1, thigh=1, calf=1, neck=1)


def girthed(prims, g, sec):
    """Scale the cross-section of primitives (lengths stay). g: None or {**GIRTH, ...}; sec 'torso' picks by part."""
    if g is None: return prims
    out = []
    for i, p in enumerate(prims):
        p = list(p); c = p[2]
        if sec == 'torso':
            k = 'hip' if p[1] == 'pelvis' else 'waist' if p[1] == 'lumbar' else 'shoulder' if p[0] == 'C' else 'bust' if c[0] > 0 else 'back'
        else: k = sec
        w = g[k]
        if p[0] == 'E':
            r = p[3]; d = w*(g['belly'] if k == 'waist' else 1)
            p[2] = (c[0]*(w if k in ('hip', 'bust', 'thigh', 'calf') else 1) + (r[0]*(d-w) if k == 'waist' else 0), c[1]*w, c[2])
            p[3] = (r[0]*d, r[1]*w, r[2]*(1+(w-1)*.35))
        else:
            p[4] *= w
            p[5] *= 1+(w-1)*(.45 if sec in ('arm', 'thigh', 'calf') else 1)
        out.append(tuple(p))
    return out


def build(s, h=.0085, girth=None):
    """Solved pose -> {'body': (verts, faces, {'top','leg'}), 'hair':..., 'shoes':...}. Attributes are signed
    distances to the clothing seams, thresholded in the shader so that seams stay crisp.
    girth: optional {part: factor}, parts as in GIRTH (1 = the standard figure); None leaves the mesh untouched."""
    G = None if girth is None else {**GIRTH, **girth}
    fr = s.f; J = np.array(list(s.j.values())); g = Grid(J.min(0)-.20, J.max(0)+.20, h); m = .055
    T = g.field(girthed(_torso(), G, 'torso'), fr, .075); H = g.field(HEAD, fr, m)
    body = smin(T, H, .035); arm = np.full(g.shape, FAR, np.float32); leg = arm.copy()
    for sd, sg in (('l', 1), ('r', -1)):
        U = g.field(girthed(_upper(sd, sg), G, 'arm'), fr, .06); fo = _fore(sd, sg, s.grip[sd]); F = g.field(girthed(fo[:2], G, 'arm') + fo[2:], fr, .04)
        k = g.near(fr['upper_'+sd][0], .05, .14, .050, .003)
        body = np.minimum(np.minimum(body, smin(T, U, k)), smin(U, F, .022)); arm = np.minimum(arm, np.minimum(U, F))
        TH = g.field(girthed(_thigh(sd, sg), G, 'thigh'), fr, .075); S = g.field(girthed(_shin(sd, sg), G, 'calf'), fr, .045)
        k = g.near(fr['thigh_'+sd][0], .11, .22, .065, .004)
        body = np.minimum(np.minimum(body, smin(T, TH, k)), smin(TH, S, .03)); leg = np.minimum(leg, np.minimum(TH, S))
    v, f = g.mesh(body)
    dT, dA, dL, dH = (g.sample(q, v) for q in (T, arm, leg, H))
    c = local(fr['chest'], v); zl = local(fr['lumbar'], v)[:, 2] - .062
    neck = np.hypot(c[:, 1], np.minimum(c[:, 2]-.232, 0)) - np.where(c[:, 0] > 0, .066, .058)
    armhole = np.clip(dA-dT, -.05, .05)+.010
    top = np.minimum.reduce([zl, neck, armhole, dL-dT+.03, np.clip(dH-dT, -.05, .05)+.02])
    ank = np.full(len(v), 9.)
    for sd in 'lr':
        q = local(fr['shin_'+sd], v); r = np.hypot(q[:, 0], q[:, 1])
        ank = np.where((r < .075) & (q[:, 2] > SHANK*.5) & (q[:, 2] < SHANK+.05), SHANK*.90-q[:, 2], ank)
    lg = np.minimum.reduce([np.maximum(-zl, np.clip(dT-dL, -.05, .05)-.002), np.clip(dA-np.minimum(dT, dL), -.05, .05)+.004, ank])
    band = np.where((dT < dL+.02), -zl, 1.)      # distance below the waist seam (for the waistband stitch)
    # fabric sits ~3 mm proud of the skin
    e = h*.6; n = norm_rows(np.stack([g.sample(body, v+e*a)-g.sample(body, v-e*a) for a in (X, Y, Z)], 1)); puff = .0032*np.clip(np.maximum(top, lg)/.004, 0, 1)
    v = v + n*puff[:, None]
    out = {'body': (v, f, dict(top=top, leg=lg, band=band))}
    # ---- hair (own fine grid)
    o, M = fr['head']; hc = o+M@V(-.02, 0, .17); g2 = Grid(hc-.19, hc+.19, .006)
    cap = g2.field([('E', 'head', (-.009, 0, .157), (.105, .086, .107), 0), ('E', 'head', (-.045, 0, .115), (.062, .070, .075), .04)], fr, .05)
    XX = np.stack(np.meshgrid(*g2.ax, indexing='ij'), -1) - o; hx, hy, hz = (XX @ M[:, i] for i in range(3))
    cut = .80*(hx-.030)-.60*(hz-.142) + 1.6*hy*hy - .010*sstep(.03, .08, np.abs(hy))*0  # >0 is face
    cap = -smin(-cap, -cut, .012)
    bun = g2.field([('E', 'head', (-.082, 0, .262), (.046, .050, .044), 0)], fr, .06)
    out['hair'] = (*g2.mesh(smin(cap, bun, .022)), {})
    # ---- shoes
    vs, fs, sole, n0 = [], [], [], 0
    for sd, sg in (('l', 1), ('r', -1)):
        o, M = fr['foot_'+sd]; c0 = o+M@V(.045, 0, -.03); g3 = Grid(c0-.17, c0+.17, .0068)
        F = g3.field(_shoe(sd, sg), fr, .05)
        P = np.stack(np.meshgrid(*g3.ax, indexing='ij'), -1); q = (P-o) @ M; to, TM = fr['toes_'+sd]; qt = (P-to) @ TM
        w = sstep(-.015, .015, q[..., 0]-BALL_X); height = (q[..., 2]+ANKLE_H)*(1-w) + qt[..., 2]*w if s.toes[sd] < 25 else \
            np.where(q[..., 0] < BALL_X, q[..., 2]+ANKLE_H, qt[..., 2])
        F = F - .004*(1-sstep(.018, .026, height))
        F = np.maximum(F, -height)
        a, b = g3.mesh(F.astype(np.float32)); vs.append(a); fs.append(b+n0); n0 += len(a); sole.append(g3.sample(height, a))
    out['shoes'] = (np.concatenate(vs), np.concatenate(fs), dict(sole=np.concatenate(sole)))
    return out


def norm_rows(n):
    return n/np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def check(s, meshes, pose, props):
    """Warnings about the floor. Returned with the solver warnings by render.py."""
    w = list(dict.fromkeys(s.warn)); lo = {k: m[0][:, 2].min() for k, m in meshes.items()}; low = min(lo.values())
    if low < -.012:
        k = min(lo, key=lo.get); at = meshes[k][0][meshes[k][0][:, 2].argmin()]
        j = min(s.j, key=lambda n: np.linalg.norm(s.j[n]-at)); w.append(f'floor penetration {-100*low:.1f} cm near {j} at x={at[0]:.2f} y={at[1]:.2f}')
    if low > .012 and not pose.get('air') and not any(p['type'] in ('bar', 'chair', 'table') for p in props):
        w.append(f'floating: lowest point is {100*low:.1f} cm above the floor (set air=True if it is a jump)')
    for sd in 'lr':
        l = pose['leg_'+sd]
        if l['mode'] == 'ik' and .003 < l['at'][2] < .03: w.append(f'leg_{sd}: foot target hovers {100*l["at"][2]:.1f} cm over the floor')
    return w
