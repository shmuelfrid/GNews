"""Upper body and core holds: push-up family, dips, rows, hangs, prone back work, side plank, hollow hold."""
from figure import merge, mirror

# ---------------------------------------------------------------- push-ups (body is one straight line turning about the toes)
def plank(pitch, ball_x, hands, foot=68, neck=2, out=0, pole=(-.8, .55, .1), **arm):
    return dict(root=dict(pitch=pitch, pin=('ball_l', (ball_x, .07, 0))), neck=neck,
                legs={'raise': 0, 'out': out, 'knee': 0, 'foot': dict(pitch=foot, yaw=0)},
                arms=dict(at=hands, pole=pole, **arm))

PUSH_UP = plank(72, -.92, (.35, .21, 0))
PUSH_DOWN = plank(86, -.92, (.35, .21, 0), neck=-6)

INC_UP = plank(51, -.60, (.60, .20, .45), foot=35)
INC_DOWN = plank(64, -.60, (.60, .20, .45), foot=38, neck=-6)

_wall = dict(fingers=(0, 0, 1), palm=(1, 0, 0))
WALL_UP = plank(15, -.40, (.34, .20, 1.22), foot=0, pole=(-.4, .6, -.8), **_wall)
WALL_DOWN = plank(27, -.40, (.34, .20, 1.22), foot=8, neck=-8, pole=(-.4, .6, -.8), **_wall)

def knee_push(pitch, neck):          # shins stay lifted at the same world angle
    return dict(root=dict(pitch=pitch, pin=('knee_l', (-.47, .08, .055))), neck=neck,
                legs={'raise': 0, 'out': 0, 'knee': 112-pitch, 'ankle': 25},
                arms=dict(at=(.31, .21, 0), pole=(-.8, .55, .1)))
KNEE_UP, KNEE_DOWN = knee_push(58.5, 2), knee_push(80, -6)

PIKE_UP = dict(root=dict(pos=(-.10, .79), pitch=135), neck=6,
               legs=dict(at=(-.55, .09, 0), pivot='toe', pitch=45, yaw=2, pole=(1, 0, -.3)),
               arms=dict(at=(.42, .22, 0), pole=(-.6, .7, .3)))
PIKE_DOWN = merge(PIKE_UP, root=dict(pos=(.03, .69), pitch=139), neck=4, legs=dict(pitch=52))

# ---------------------------------------------------------------- shoulder taps (wide feet, still hips)
TAP0 = plank(72, -.92, (.33, .17, 0), out=9)
TAP1 = merge(TAP0, arm_l=dict(at=(.33, .17, 0), pole=(-.8, .55, .1)),
             arm_r=dict(at=(.30, -.10, .15), fingers=(.15, .35, -1), palm=(-1, .1, 0), pole=(-.6, -.8, 0), grip='relax'))
TAP2 = merge(TAP1, arm_r=dict(at=(.255, .055, .415), fingers=(.1, 1, .15), palm=(0, -.1, 1), pole=(-.3, -.5, -1), grip='relax'))
_tapL = [mirror(TAP1), mirror(TAP2)]

# ---------------------------------------------------------------- chair dip
DIP_UP = dict(root=dict(pos=(.15, .53), pitch=-10), neck=6, legs=dict(at=(.72, .10, 0), yaw=5, pole=(.4, 0, 1)),
              arms=dict(at=(-.03, .185, .45), pole=(-1, .12, .1)))
DIP_DOWN = merge(DIP_UP, root=dict(pos=(.17, .365), pitch=-8))

# ---------------------------------------------------------------- prone back work
PRONE = dict(root=dict(pos=(-.05, .100), pitch=90), neck=-6, legs={'raise': 2, 'out': 3, 'knee': 0, 'ankle': 72},
             arms=dict(upper=(1, .22, -.10), fore=(1, .04, -.13), palm=(0, 0, -1), grip='flat'))
SUPERMAN = merge(PRONE, spine=-13, chest=-11, neck=-4, legs={'raise': -12, 'ankle': 60},
                 arms=dict(upper=(1, .22, .32), fore=(1, .04, .32)))
_sa = merge(PRONE, spine=-8, chest=-10, neck=0, legs={'raise': 0})
ANGEL_A = merge(_sa, arms=dict(upper=(1, .30, .12), fore=(1, .10, .06)))
ANGEL_B = merge(_sa, arms=dict(upper=(.05, 1, .10), fore=(.10, 1, .02)))
ANGEL_C = merge(_sa, spine=-10, chest=-13, arms=dict(upper=(-1, .42, .02), fore=(-1, .10, -.02)))

# ---------------------------------------------------------------- table row (feet flat, knees bent, shoulders-hips-knees in one line)
ROW_DOWN = dict(root=dict(pos=(-.059, .338), pitch=-108.5), neck=24, legs=dict(at=(.335, .10, 0), yaw=4, pole=(.3, 0, 1)),
                arms=dict(at=(-.37, .20, .72), grip='grip', pole=(-.1, .5, -1)))
ROW_UP = merge(ROW_DOWN, root=dict(pos=(-.079, .497), pitch=-86.3), neck=8)

# ---------------------------------------------------------------- bar
HANG = dict(root=dict(pos=(0, 0, 1.012), pitch=2), air=True, shrug=1, neck=4,
            arms=dict(at=(0, .20, 2.12), grip='grip', pole=(.3, 1, 0)), legs={'raise': -4, 'knee': 12, 'ankle': 28})
HANG_ACTIVE = merge(HANG, root=dict(pos=(-.01, 0, 1.042), pitch=0), shrug=0, neck=0)
PULL0 = merge(HANG_ACTIVE, root=dict(pos=(-.01, 0, 1.055)), arms=dict(at=(0, .25, 2.12), pole=(.1, 1, -.4)))
PULL1 = merge(PULL0, root=dict(pos=(-.09, 0, 1.54), pitch=-9), chest=-6, neck=-8, arms=dict(pole=(-.1, .8, -1)),
              legs={'raise': -2, 'knee': 28})

# ---------------------------------------------------------------- core holds
SIDE_A = dict(root=dict(up=(.968, 0, .25), front=(0, -1, 0), pin=('elbow_l', (.45, 0, .042))),
              arm_l=dict(upper=(-.05, 0, -1), fore=(0, -1, .03), palm=(0, 0, -1), fingers=(0, -1, 0)),
              arm_r=dict(upper=(-.10, -.05, 1), fore=(-.06, 0, 1)), legs={'raise': 0, 'out': 0, 'knee': 0},
              leg_r={'raise': 0, 'out': -6, 'knee': 0})
SIDE_B = merge(SIDE_A, chest=(-2, 0, 0), arm_r=dict(upper=(.06, -.05, 1), fore=(.06, 0, 1)))

HOLLOW_A = dict(root=dict(pos=(.05, .126), pitch=-92), spine=13, chest=12, neck=12,
                legs={'raise': 20, 'out': 0, 'knee': 0, 'ankle': 55}, arms={'raise': 165, 'out': 6, 'elbow': 4})
HOLLOW_B = merge(HOLLOW_A, legs={'raise': 14}, arms={'raise': 173})


def rep(a, b, camera='side', prop='mat', move=.9, hold_a=.2, hold_b=.35, **kw):
    if prop == 'mat': kw.setdefault('zoom', .94)
    return dict(camera=camera, prop=prop, loop='pingpong', frames=[dict(pose=a, hold=hold_a, move=move), dict(pose=b, hold=hold_b)], **kw)

BAR = dict(type='bar', x=0, height=2.12)
EXERCISES = {
    'wall-push-up': rep(WALL_UP, WALL_DOWN, prop=dict(type='wall', x=.34, height=1.72), zoom=.94),
    'incline-push-up': rep(INC_UP, INC_DOWN, prop=dict(type='step', yaw=0, pos=(.72, 0), height=.45, width=.80, depth=.40)),
    'knee-push-up': rep(KNEE_UP, KNEE_DOWN),
    'push-up': rep(PUSH_UP, PUSH_DOWN),
    'pike-push-up': rep(PIKE_UP, PIKE_DOWN),
    'chair-dip': rep(DIP_UP, DIP_DOWN, camera=-68, prop=dict(type='chair', pos=(-.20, 0))),
    'shoulder-tap': dict(camera=-36, zoom=.94, prop='mat', loop='cycle', still=2, frames=[
        dict(pose=TAP0, hold=.15, move=.2, ease='in'), dict(pose=TAP1, move=.2, ease='out'), dict(pose=TAP2, hold=.3, move=.2, ease='in'), dict(pose=TAP1, move=.2, ease='out'),
        dict(pose=TAP0, hold=.15, move=.2, ease='in'), dict(pose=_tapL[0], move=.2, ease='out'), dict(pose=_tapL[1], hold=.3, move=.2, ease='in'), dict(pose=_tapL[0], move=.2, ease='out')]),
    'superman': rep(PRONE, SUPERMAN, hold_b=.8),
    'reverse-snow-angel': dict(camera=-62, elevation=38, zoom=.94, prop='mat', loop='pingpong', still=1, fps=7, frames=[
        dict(pose=ANGEL_A, hold=.2, move=.7, ease='in'), dict(pose=ANGEL_B, move=.7, ease='out'), dict(pose=ANGEL_C, hold=.35)]),
    'table-row': rep(ROW_DOWN, ROW_UP, elevation=5, prop=dict(type='table', yaw=0, pos=(-.06, 0))),
    'dead-hang': rep(HANG, HANG_ACTIVE, camera='three-quarter', prop=BAR, move=.6, hold_a=.6, hold_b=1.6),
    'pull-up': rep(PULL0, PULL1, camera='back-three-quarter', prop=BAR, move=1.0),
    'side-plank': rep(SIDE_A, SIDE_B, move=.6, hold_a=.7, hold_b=.7),
    'hollow-hold': rep(HOLLOW_A, HOLLOW_B, move=.6, hold_a=.7, hold_b=1.0),
}
