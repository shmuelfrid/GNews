"""Legs, glutes and quadruped/supine core: 14 exercises. See README.md for the pose API."""
from figure import merge, mirror

# ---------------------------------------------------------------- shared


def hips(x, z):
    """Hands on hips, for a hip centre at (x, z)."""
    return dict(at=(x+.015, .128, z+.075), pole=(-.55, 1, .1), fingers=(.80, -.25, -.45), palm=(-.25, -1, .1))


CLASP = dict(upper=(.35, .15, -.9), fore=(.55, -.62, .5), fingers=(.35, 0, .9), palm=(0, -1, 0))   # palms together at the chest
REACH = dict(upper=(.95, .10, .05), fore=(.95, -.12, .12))                              # counterbalance reach
STAND = dict(legs=dict(at=(0, .10, 0)), root=dict(pos=(0, .88)), arms={'raise': 4, 'out': 11, 'elbow': 16})


def rep(down, up, camera, prop=None, move=.8, h0=.2, h1=.35, **kw):
    return dict(camera=camera, prop=prop, loop='pingpong', frames=[dict(pose=down, hold=h0, move=move), dict(pose=up, hold=h1)], **kw)


# ---------------------------------------------------------------- squats
SQ_TOP = merge(STAND, legs=dict(at=(0, .15, 0), yaw=16, pole=(1, .35, 0)), root=dict(pos=(0, .872)))
SQ_LOW = merge(SQ_TOP, root=dict(pos=(-.27, .47), pitch=38), spine=-6, chest=-4, neck=-20, arms=REACH)

CH_TOP = merge(STAND, legs=dict(at=(0, .13, 0), yaw=10, pole=(1, .2, 0)), root=dict(pos=(-.01, .875)))
CH_LOW = merge(CH_TOP, root=dict(pos=(-.40, .56), pitch=38), spine=-4, chest=-3, neck=-20, arms=REACH)

SUMO_TOP = dict(root=dict(pos=(0, .81)), legs=dict(at=(0, .40, 0), yaw=42, pole=(.7, .7, 0)), arms=CLASP)
SUMO_LOW = merge(SUMO_TOP, root=dict(pos=(-.10, .49), pitch=16), spine=-3, neck=-9)

J_LOW = dict(root=dict(pos=(-.25, .50), pitch=42), spine=-5, neck=-22, legs=dict(at=(.105, .14, 0), pivot='toe', pitch=0, yaw=8, pole=(1, .2, 0)),
             arms={'raise': -35, 'out': 10, 'elbow': 12})
J_OFF = merge(J_LOW, root=dict(pos=(.07, .925), pitch=4), spine=0, neck=0, legs=dict(pitch=50), arms={'raise': 60, 'elbow': 25}, air=True)
J_AIR = merge(J_OFF, root=dict(pos=(.09, 1.12), pitch=0), legs=dict(at=(.08, .13, .19), pitch=62), arms={'raise': 125, 'elbow': 20})

# ---------------------------------------------------------------- lunges
RL_TOP = dict(root=dict(pos=(0, .88)), arms=hips(0, .88), leg_l=dict(at=(0, .09, 0), yaw=2),
              leg_r=dict(at=(.105, -.09, 0), pivot='toe', pitch=0, yaw=2, pole=(1, 0, 0)))
RL_MID = merge(RL_TOP, root=dict(pos=(-.10, .82), pitch=6), arms=hips(-.10, .82), leg_r=dict(at=(-.32, -.09, .09), pitch=35, pole=(1, 0, -.3)))
RL_LOW = merge(RL_TOP, root=dict(pos=(-.42, .50), pitch=8), neck=-4, arms=hips(-.42, .50), leg_r=dict(at=(-.84, -.09, 0), pitch=52, pole=(.5, 0, -1)))

SS_TOP = dict(root=dict(pos=(-.40, .75), pitch=4), arms=CLASP, leg_l=dict(at=(0, .10, 0), yaw=2),
              leg_r=dict(at=(-.84, -.10, 0), pivot='toe', pitch=48, yaw=2, pole=(1, 0, -.8)))
SS_LOW = merge(SS_TOP, root=dict(pos=(-.42, .50), pitch=8), neck=-4, leg_r=dict(pitch=55, pole=(.5, 0, -1)))

# ---------------------------------------------------------------- wall sit, calf raise
WS_A = dict(root=dict(pos=(-.30, .48)), neck=5, legs=dict(at=(.115, .11, 0), yaw=3, pole=(1, .05, .3)), arms=dict(at=(-.06, .125, .543), pole=(-.6, .8, 0)))
WS_B = merge(WS_A, chest=-3, neck=2, shrug=.18)

CR_LOW = dict(root=dict(pos=(.02, .8845)), legs=dict(at=(.105, .09, 0), pivot='toe', pitch=0, yaw=4, pole=(1, .05, 0)), arms=hips(.02, .8845))
CR_MID = merge(CR_LOW, root=dict(pos=(.06, .920)), arms=hips(.06, .920), legs=dict(pitch=25))
CR_TOP = merge(CR_LOW, root=dict(pos=(.10, .937)), arms=hips(.10, .937), legs=dict(pitch=50))

# ---------------------------------------------------------------- bridges
BR_UP = dict(root=dict(pos=(0, .325), pitch=-118), chest=8, neck=25, legs=dict(at=(.42, .10, 0), yaw=4, pole=(.3, .05, 1)),
             arms=dict(at=(.10, .24, 0), pole=(0, 1, .05)))
BR_DOWN = merge(BR_UP, root=dict(pos=(0, .128), pitch=-92), chest=0, neck=6)
SB_UP = merge(BR_UP, leg_l=dict(thigh=(.92, 0, .39), shin=(.92, 0, .39), ankle=8), leg_r=dict(at=(.42, -.07, 0), yaw=2, pole=(.3, 0, 1)))
SB_DOWN = merge(BR_DOWN, leg_l=dict(thigh=(.74, 0, .67), shin=(.74, 0, .67), ankle=8), leg_r=dict(at=(.42, -.07, 0), yaw=2, pole=(.3, 0, 1)))

# ---------------------------------------------------------------- on all fours
QUAD = dict(root=dict(pos=(-.03, .47), pitch=82.5), neck=-5, legs=dict(thigh=(0, 0, -1), shin=(-1, 0, 0), ankle=60),
            arms=dict(at=(.435, .16, 0), pole=(-.8, .6, 0)))
KICK = merge(QUAD, leg_r=dict(thigh=(-1, 0, .06), shin=(-.08, 0, 1), ankle=0))
HYD = merge(QUAD, leg_r=dict(thigh=(0, -.95, -.22), shin=(-1, -.05, 0), ankle=35))
BIRD = merge(QUAD, leg_l=dict(thigh=(-1, 0, .04), shin=(-1, 0, .04), ankle=15), arm_r=dict(upper=(1, 0, .10), fore=(1, 0, .10), palm=(0, 1, 0)))

# ---------------------------------------------------------------- dead bug
BUG = dict(root=dict(pos=(0, .125), pitch=-91), neck=7, legs=dict(thigh=(.05, 0, 1), shin=(1, 0, 0), ankle=0),
           arms=dict(upper=(0, 0, 1), fore=(0, 0, 1), palm=(0, -1, 0)))
BUG_A = merge(BUG, leg_l=dict(thigh=(1, 0, .14), shin=(1, 0, .06), ankle=8), arm_r=dict(upper=(-1, 0, .16), fore=(-1, 0, .10), palm=(0, 1, 0)))


def alternate(mid, a, camera, **kw):
    return dict(camera=camera, prop='mat', loop='cycle', still=1, fps=7.5, frames=[
        dict(pose=mid, hold=.1, move=.65), dict(pose=a, hold=.45, move=.65), dict(pose=mid, hold=.1, move=.65), dict(pose=mirror(a), hold=.45, move=.65)], **kw)


FLOOR = dict(type='mat', pos=(-.12, 0))
EXERCISES = {
    'chair-squat': rep(CH_TOP, CH_LOW, -62, dict(type='chair', pos=(-.51, 0))),
    'squat': rep(SQ_TOP, SQ_LOW, 'three-quarter'),
    'sumo-squat': rep(SUMO_TOP, SUMO_LOW, -28),
    'reverse-lunge': dict(camera=-66, loop='pingpong', frames=[dict(pose=RL_TOP, hold=.25, move=.45, ease='in'), dict(pose=RL_MID, move=.55, ease='out'), dict(pose=RL_LOW, hold=.3)]),
    'split-squat': rep(SS_TOP, SS_LOW, -66),
    'wall-sit': rep(WS_A, WS_B, -62, dict(type='wall', x=-.42, height=1.6), move=1.5, h0=.1, h1=.1, fps=5, still=0),
    'jump-squat': dict(camera=-55, loop='pingpong', fps=14, frames=[dict(pose=J_LOW, hold=.3, move=.36, ease='in'), dict(pose=J_OFF, move=.28, ease='out'), dict(pose=J_AIR, hold=.04)]),
    'calf-raise': dict(camera=-78, loop='pingpong', frames=[dict(pose=CR_LOW, hold=.25, move=.4, ease='in'), dict(pose=CR_MID, move=.4, ease='out'), dict(pose=CR_TOP, hold=.5)]),
    'glute-bridge': rep(BR_DOWN, BR_UP, -76, FLOOR, h1=.5),
    'single-leg-bridge': rep(SB_DOWN, SB_UP, -76, FLOOR, h1=.5),
    'donkey-kick': rep(QUAD, KICK, 'side', 'mat'),
    'fire-hydrant': rep(QUAD, HYD, -36, 'mat', elevation=14),
    'dead-bug': alternate(BUG, BUG_A, -68, elevation=16),
    'bird-dog': alternate(QUAD, BIRD, -68),
}
