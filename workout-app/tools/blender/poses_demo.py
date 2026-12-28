"""Five worked examples (also shown in README.md)."""
from figure import merge

STAND = dict(legs=dict(at=(0, .10, 0)), root=dict(pos=(0, .88)), arms={'raise': 4, 'out': 11, 'elbow': 16})

SQUAT = merge(STAND, root=dict(pos=(-.27, .47), pitch=38), spine=-6, chest=-4, neck=-20,
              legs=dict(at=(0, .15, 0), yaw=16, pole=(1, .35, 0)),
              arms=dict(upper=(.95, .10, .05), fore=(.95, -.12, .12)))

PUSH_TOP = dict(root=dict(pitch=72, pin=('ball_l', (-.92, .07, 0))), neck=4,
                legs={'raise': 0, 'out': 0, 'knee': 0, 'foot': dict(pitch=68, yaw=0)},
                arms=dict(at=(.44, .20, 0), pole=(-.8, .6, .1)))

BRIDGE_UP = dict(root=dict(pos=(0, .315), pitch=-118), chest=8, neck=25,
                 legs=dict(at=(.44, .10, 0), yaw=4, pole=(.3, .05, 1)),
                 arms=dict(at=(.10, .24, 0), pole=(0, 1, .05)))
BRIDGE_DOWN = merge(BRIDGE_UP, root=dict(pos=(0, .128), pitch=-92), chest=0, neck=6)

HANG = dict(root=dict(pos=(0, 0, 1.045), pitch=2), air=True,
            arms=dict(at=(0, .20, 2.12), grip='grip', pole=(.3, 1, 0)),
            legs={'raise': -4, 'knee': 12, 'ankle': 28})

EXERCISES = {
    'stand': dict(camera='three-quarter', frames=[dict(pose=STAND)]),
    'squat': dict(camera='three-quarter', loop='pingpong', frames=[dict(pose=STAND, hold=.2, move=.8), dict(pose=SQUAT, hold=.3)]),
    'push-up-top': dict(camera='side', prop='mat', frames=[dict(pose=PUSH_TOP)]),
    'glute-bridge': dict(camera='side', prop='mat', loop='pingpong', frames=[dict(pose=BRIDGE_DOWN, hold=.2, move=.8), dict(pose=BRIDGE_UP, hold=.5)]),
    'dead-hang': dict(camera='three-quarter', prop=dict(type='bar', x=0, height=2.12), frames=[dict(pose=HANG)]),
}
