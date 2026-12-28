"""Mobility, cardio and plank loops. See README.md for the pose API."""
import math
import numpy as np
from figure import merge, mirror, solve, _ik, HIP_Y

STAND = dict(legs=dict(at=(0, .10, 0)), root=dict(pos=(0, .88)), arms={'raise': 4, 'out': 11, 'elbow': 16})


def ring(n): return [2*math.pi*i/n for i in range(n)]


# ---- arm circles: backward circles, slightly outside the shoulder plane
def _circle(t):
    f, u = math.cos(t), math.sin(t)
    d = (f*.95 if f > 0 else f*.55, .42+.45*max(0, -f), u)
    return merge(STAND, arms=dict(upper=d, fore=(d[0]+.06, d[1]-.04, d[2]+.02)), chest=-2)


ARM_CIRCLES = [dict(pose=_circle(t-math.pi/2), move=.18, ease="linear") for t in ring(18)]


# ---- hip circles: pelvis travels, feet and head stay
def _hips(t):
    x, y = .085*math.cos(t), .10*math.sin(t)
    legs = {f'leg_{s}': dict(at=(0, g*.15, 0), yaw=10, pole=(1, g*.2, 0)) for s, g in (('l', 1), ('r', -1))}
    arms = {f'arm_{s}': dict(at=(x+.015, y+g*.142, .945), palm=(0, -g, -.12), fingers=(.75, -g*.12, -.5), pole=(-.45, g, .1), grip='relax')
            for s, g in (('l', 1), ('r', -1))}
    return dict(root=dict(pos=(x, y, .855), pitch=-math.degrees(math.atan2(x, .5)), roll=math.degrees(math.atan2(y, .5))),
                chest=(8*math.cos(t), 9*math.sin(t), 0), **legs, **arms)


HIP_CIRCLES = [dict(pose=_hips(t), move=.18, ease="linear") for t in ring(18)]

# ---- hands-and-knees
QUAD = dict(root=dict(pitch=84, pin=('knee_l', (-.03, .09, .055))), neck=-8, legs=dict(thigh=(0, 0, -1), shin=(-1, 0, 0), ankle=70),
            arms=dict(at=(.435, .16, 0), pole=(-.8, .5, 0)))
CAT = merge(QUAD, root=dict(pitch=47), spine=56, chest=18, neck=30, legs=dict(thigh=(.02, 0, -1)))
COW = merge(QUAD, root=dict(pitch=105), spine=-26, chest=-16, neck=-34, legs=dict(thigh=(-.02, 0, -1)))

CHILD_IN = dict(root=dict(pitch=84, pin=('knee_l', (-.03, .19, .055))), neck=-4, legs=dict(thigh=(0, .108, -.40), shin=(-1, -.36, 0), ankle=78),
                arms=dict(at=(.56, .17, 0), pole=(-.5, .8, .1)))
CHILD = merge(CHILD_IN, root=dict(pitch=82), spine=22, chest=5, neck=-8, legs=dict(thigh=(.355, .108, -.17)))

# ---- cobra
PRONE = dict(root=dict(pos=(-.35, .115), pitch=90), neck=-14, legs=dict(thigh=(-1, .05, -.05), shin=(-1, .02, -.03), ankle=76),
             arms=dict(at=(-.02, .21, 0), pole=(-.7, .25, 1)))
COBRA = merge(PRONE, root=dict(pitch=80), spine=-34, chest=-22, neck=-12, arms=dict(pole=(-1, .3, .25)))

# ---- standing fold
FOLD = merge(STAND, root=dict(pos=(-.09, .84), pitch=112), spine=30, chest=12, neck=22,
             legs=dict(pole=(1, .1, 0)), arms=dict(at=(.095, .165, .10), palm=(-.75, -.6, -.1), fingers=(.12, -.05, -1), pole=(.1, 1, .1), grip='relax'))
HINGE = merge(STAND, root=dict(pos=(-.12, .855), pitch=66), spine=4, neck=-4, legs=dict(pole=(1, .1, 0)), arms=dict(upper=(.32, .10, -1), fore=(.30, .02, -1)))
REACH = merge(STAND, arms=dict(upper=(.12, .22, 1), fore=(.08, .10, 1)), chest=-3)

# ---- half kneeling hip flexor stretch
HANDS = lambda x, z: {f'arm_{s}': dict(at=(x+.02, g*.142, z), palm=(0, -g, -.12), fingers=(.75, -g*.12, -.5), pole=(-.45, g, .1), grip='relax') for s, g in (('l', 1), ('r', -1))}
_kn = (-.25, -.09, .055)
KNEEL = dict(root=dict(pitch=2, pin=('knee_r', _kn)), leg_r=dict(thigh=(0, 0, -1), shin=(-1, 0, 0), ankle=70),
             leg_l=dict(at=(.27, .10, 0), yaw=4), **HANDS(-.25, .555))
_u = (-.62, 0, -.80)
LUNGED = merge(KNEEL, root=dict(pitch=-3), leg_r=dict(thigh=_u), chest=2, **HANDS(-.25+.415*.612, .055+.415*.79+.085))


# ---- butterfly: feet fixed sole to sole, knees fall open
def _fly(pitch, kz, spine=0):
    hip, ank = np.array([-.05, HIP_Y, .118]), np.array([.25, .083, .062])
    kn, _, _ = _ik(hip, ank, .415, .395, (.25, 1, kz), [], 'k')
    return dict(root=dict(pos=(-.05, .118), pitch=pitch), spine=spine, neck=-4, legs=dict(thigh=tuple(kn-hip), shin=tuple(ank-kn), ankle=0),
                arms=dict(at=(.275, .075, .115), pole=(-.5, 1, -.1), palm=(-.1, -.35, -1), fingers=(.8, -.5, -.35), grip='relax'))


FLY_UP, FLY_OPEN = _fly(8, .30), _fly(20, .10, 10)

# ---- cardio, standing
_run = lambda f, k: {'arm_l': {'raise': -f*.75, 'out': 10, 'elbow': k, 'twist': 8, 'grip': 'fist'}, 'arm_r': {'raise': f, 'out': 10, 'elbow': k, 'twist': 8, 'grip': 'fist'}}
MARCH = dict(root=dict(pos=(0, .88), pitch=1), leg_l=dict(at=(.37, .09, .40), pitch=8, yaw=0), leg_r=dict(at=(0, -.08, 0)), **_run(48, 82))
MARCH_MID = dict(root=dict(pos=(0, .88)), legs=dict(at=(0, .08, 0)), **_run(0, 60))
HIGH = dict(root=dict(pos=(.0, .925), pitch=3), leg_l=dict(at=(.47, .09, .52), pivot='toe', pitch=10, yaw=0),
            leg_r=dict(at=(.09, -.08, 0), pivot='toe', pitch=28, yaw=0), **_run(52, 98))
HIGH_MID = dict(root=dict(pos=(0, .955), pitch=3), air=True, leg_l=dict(at=(.18, .085, .17), pivot='toe', pitch=30, yaw=0),
                leg_r=dict(at=(.12, -.085, .13), pivot='toe', pitch=34, yaw=0), **_run(0, 98))
JACK_IN = dict(root=dict(pos=(0, .872)), legs=dict(at=(0, .085, 0), yaw=8, pole=(1, .15, 0)), arms=dict(upper=(.02, .22, -1), fore=(.08, .08, -1)))
JACK_AIR = dict(root=dict(pos=(0, .92)), air=True, legs=dict(at=(0, .25, .065), pitch=22, yaw=12, pole=(1, .3, 0)), arms=dict(upper=(.05, 1, .02), fore=(.08, 1, .12)))
JACK_OUT = dict(root=dict(pos=(0, .80)), legs=dict(at=(0, .40, 0), yaw=18, pole=(1, .5, 0)), arms=dict(upper=(.05, .55, 1), fore=(.05, -.05, 1)))

# ---- planks
_high = dict(root=dict(pitch=71, pin=('ball_l', (-.92, .07, 0))), neck=4, legs={'raise': 0, 'out': 0, 'knee': 0, 'foot': dict(pitch=68, yaw=0)},
             arms=dict(at=(.345, .19, 0), pole=(-.8, .6, .1)))
_s = solve(_high); _hip = _s.j['pelvis']
_toe = dict(at=(-.92, .075, 0), pivot='toe', pitch=66, yaw=0, pole=(.2, .05, -1))
CLIMB_TOP = dict(root=dict(pos=(_hip[0]-.005, _hip[2]-.004), pitch=71.5), neck=2, legs=_toe, arms=dict(at=(.345, .19, 0), pole=(-.8, .6, .1)))
CLIMB = merge(CLIMB_TOP, spine=6, leg_l=dict(thigh=(.87, .10, -.49), shin=(-.98, -.08, -.02), ankle=48), leg_r=dict(_toe, at=(-.92, -.075, 0), pole=(.2, -.05, -1)))
CLIMB_MID = merge(CLIMB, root=dict(pos=(_hip[0]-.008, _hip[2]+.025), pitch=74.5), spine=3, leg_l=dict(thigh=(.10, .50, -.72), shin=(-.96, -.22, .10), ankle=48))
PLANK = dict(root=dict(pitch=81.2, pin=('ball_l', (-.92, .07, 0))), neck=8, legs={'raise': 0, 'out': 0, 'knee': 0, 'foot': dict(pitch=72, yaw=0)},
             arms=dict(upper=(.03, .02, -1), fore=(1, -.12, 0), palm=(0, -.25, -1), fingers=(1, -.1, 0), grip='flat'))
PLANK_IN = merge(PLANK, spine=-.5, chest=2, neck=6)


# ---- inchworm: toes planted, hands walk one at a time
def _worm(x, z, pitch, spine, neck, heel, l, r, lz=0, rz=0):
    return dict(root=dict(pos=(x, z), pitch=pitch), spine=spine, chest=spine*.4, neck=neck,
                legs=dict(at=(0, .085, 0), pivot='toe', pitch=heel, yaw=0, pole=(1, .05, -.3)),
                arm_l=dict(at=(l, .18, lz), pole=(-.6, 1, .2)), arm_r=dict(at=(r, -.18, rz), pole=(-.6, -1, .2)))


_px, _pz = _hip[0]+.92, _hip[2]
W0 = dict(root=dict(pos=(-.105, .88)), legs=dict(at=(0, .085, 0), pivot='toe', pitch=0, yaw=0), arms={'raise': 4, 'out': 11, 'elbow': 16})
W1 = _worm(-.10, .83, 116, 34, 14, 0, .27, .27)
W2 = _worm(.12, .86, 137, 12, 6, 14, .62, .27)
W3 = _worm(.35, .80, 131, 4, 2, 32, .62, .98)
W4 = _worm(.65, .50, 91, 0, 1, 58, 1.265, .98)
W5 = _worm(_px, _pz, 71, 0, 4, 68, 1.265, 1.265)


def _lift(a, b, hand):
    """halfway key with the travelling hand off the floor"""
    from figure import _lerp
    m = _lerp(a, b, .5); k = 'arm_'+hand; m[k]['at'] = (*m[k]['at'][:2], .07); return m


WH = merge(W0, root=dict(pos=(-.21, .855), pitch=64), spine=6, legs=dict(pole=(1, .05, 0)), arms=dict(upper=(.25, .10, -1), fore=(.25, .02, -1)))
INCH = [dict(pose=W0, hold=.2, move=.6, ease='in'), dict(pose=WH, move=.4, ease='out'), dict(pose=W1, move=.13)]
for a, b, h in ((W1, W2, 'l'), (W2, W3, 'r'), (W3, W4, 'l'), (W4, W5, 'r')):
    INCH += [dict(pose=_lift(a, b, h), move=.13), dict(pose=b, move=.13)]
INCH[-1]['hold'] = .5

EXERCISES = {
    'arm-circles': dict(camera='three-quarter', loop='cycle', fps=5.5, still=9, frames=ARM_CIRCLES),
    'cat-cow': dict(camera='side', prop='mat', frames=[dict(pose=CAT, hold=.5, move=1.2), dict(pose=COW, hold=.5)], fps=9, still=0),
    'hip-circles': dict(camera=-35, loop='cycle', fps=5.5, still=5, frames=HIP_CIRCLES),
    'inchworm': dict(camera='side', prop=dict(type='mat', pos=(.68, 0), length=1.9), fps=8, still=6, frames=INCH),
    'childs-pose': dict(camera=-65, elevation=16, prop='mat', frames=[dict(pose=CHILD_IN, hold=.3, move=1.3), dict(pose=CHILD, hold=1.4)], fps=8),
    'cobra': dict(camera=-65, prop=dict(type='mat', pos=(-.38, 0), length=1.9), frames=[dict(pose=PRONE, hold=.3, move=1.1), dict(pose=COBRA, hold=.8)], fps=9),
    'hamstring-fold': dict(camera=-75, frames=[dict(pose=REACH, hold=.3, move=.9, ease='in'), dict(pose=HINGE, move=.6, ease='out'), dict(pose=FOLD, hold=1.2)], fps=8),
    'hip-flexor-stretch': dict(camera=-70, prop='mat', frames=[dict(pose=KNEEL, hold=.4, move=1.1), dict(pose=LUNGED, hold=1.1)], fps=8),
    'butterfly-stretch': dict(camera=-32, elevation=16, prop='mat', frames=[dict(pose=FLY_UP, hold=.4, move=1.1), dict(pose=FLY_OPEN, hold=1.0)], fps=8),
    'march-in-place': dict(camera='three-quarter', loop='cycle', still=0, fps=10, frames=[
        dict(pose=MARCH, hold=.1, move=.35, ease='in'), dict(pose=MARCH_MID, move=.35, ease='out'),
        dict(pose=mirror(MARCH), hold=.1, move=.35, ease='in'), dict(pose=mirror(MARCH_MID), move=.35, ease='out')]),
    'jumping-jacks': dict(camera=-12, still=2, fps=12, frames=[dict(pose=JACK_IN, hold=.08, move=.25, ease='linear'), dict(pose=JACK_AIR, move=.25, ease='linear'), dict(pose=JACK_OUT, hold=.08)]),
    'high-knees': dict(camera='three-quarter', loop='cycle', still=0, fps=14, frames=[
        dict(pose=HIGH, hold=.04, move=.21, ease='in'), dict(pose=HIGH_MID, move=.21, ease='out'),
        dict(pose=mirror(HIGH), hold=.04, move=.21, ease='in'), dict(pose=mirror(HIGH_MID), move=.21, ease='out')]),
    'mountain-climber': dict(camera=-75, prop=dict(type='mat', pos=(-.22, 0), length=1.9), loop='cycle', still=0, fps=12, frames=[
        dict(pose=p, hold=.06*(p is CLIMB or i == 4), move=.16, ease=e) for i, (p, e) in enumerate(((CLIMB, 'in'), (CLIMB_MID, 'out'), (CLIMB_TOP, 'in'), (mirror(CLIMB_MID), 'out'),
            (mirror(CLIMB), 'in'), (mirror(CLIMB_MID), 'out'), (CLIMB_TOP, 'in'), (CLIMB_MID, 'out')))]),
    'plank': dict(camera=-75, prop=dict(type='mat', pos=(-.32, 0), length=1.9), frames=[dict(pose=PLANK, hold=.3, move=1.2), dict(pose=PLANK_IN, hold=.3)], fps=5, still=0),
}
