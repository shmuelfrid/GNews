# Kalos mannequin: pose and render reference

```
PY=/path/to/python-with-bpy     # needs bpy, numpy, scipy, scikit-image, pillow
$PY render.py --poses poses_x.py --ids a,b --out DIR --preview   # contact sheet DIR/preview-*.png, ~1 s per pose. LOOK AT IT, fix WARN lines
$PY render.py --poses poses_x.py --ids a,b --out ../../img/ex     # <id>.webp loop + <id>-still.webp, ~2 s per unique frame (4 free cores)
```
Options: `--still-only`, `--samples`, `--size`, `--threads N`, `--quality`, `--bg '#32133a'` (preview background). Omit `--ids` for all.
A preview row shows start / halfway / end for 2 keys, or the first 4 keys. Check the halfway picture too: that is where limbs clip.

## File format
`poses_x.py` defines `EXERCISES`; helpers come from `figure`:
```python
from figure import merge, mirror
EXERCISES = {'squat': dict(
    camera='three-quarter',      # 'side' | 'three-quarter' | 'front' | 'back' | 'back-three-quarter' | azimuth in degrees (-90 = side, 0 = front)
    prop='mat',                  # name, dict with options, or a list of them
    loop='pingpong',             # A->B->...->B->A  |  'cycle': last key flows back to the first (alternating sides)
    frames=[dict(pose=STAND, hold=.2, move=.8), dict(pose=SQUAT, hold=.3)],
    fps=10, still=-1, zoom=1, target=None, elevation=10)}
```
- `move` = seconds to the NEXT key (default .8), `hold` = extra seconds on this key (free: costs no frames), `ease` = 'inout' (default) | 'linear' | 'in' | 'out'.
- Unique rendered frames = sum of `move * fps`, +1 for pingpong. Aim for about 9 (pingpong) or 12 to 14 (cycle); lower `fps` to 8 for long loops.
- `still` = index of the key used for the still (default: last key). A single-key exercise gives only a still, so give a hold such as plank two keys (e.g. a 1 cm breathing change in `chest`/root).
- The camera frames the whole loop automatically. `zoom` > 1 is closer; `target=(x,y,z)` overrides the centre.
- `merge(pose, **changes)` copies a pose with changes: root/limb dicts merge; a limb given in a different mode, or a non-dict, replaces. `arms=`/`legs=` in a merge discards previous single-side entries. `mirror(pose)` swaps left and right.

## World
Metres, Z up, floor z=0. She faces **+X**, her LEFT is **+Y**. The side camera sees +X on the right of the picture, and her **right** side (-Y) is nearest.
Hip height standing .885, thigh .415, shin .395, upper arm .27, forearm .235, shoulder about .44 above the hip centre, head top about .82 above it, leg reach (hip to floor under the ankle) max .885, shoulder to palm max about .55.
Joint height when a part rests on the floor: knee .055, elbow .035, supine pelvis .125, prone pelvis .115.

## Pose dict (all keys optional)
| key | meaning |
|---|---|
| `root` | `pos=(x,z)` or `(x,y,z)` of the hip centre; `pitch` (+ leans/falls forward: 90 = prone, head to +X; -90 = supine, head to -X, feet to +X), `yaw` (+ turns to her left), `roll`. Or, instead of angles, `up=(vector hips to head)`, `front=(vector the belly faces)`. |
| `root.pin` | `('joint', (x,y,z))`: slides the whole body so this joint lands exactly there (`pos` then ignored). Only for joints of limbs in ANGLES or DIRECTIONS mode: `knee_l elbow_l ball_l heel_l toe_l ankle_l wrist_l hip_l shoulder_l` (and `_r`), `neck head chest waist`. |
| `spine`, `chest`, `neck` | degrees forward bend (- = arch back), or `(forward, side bend to her left, twist to her left)` |
| `arms`, `legs` | both sides, written for the LEFT (+Y); mirrored automatically for the right |
| `arm_l arm_r leg_l leg_r` | one side; overrides `arms`/`legs`. Here vectors are plain world coordinates (right side has -y) |
| `shrug` | 0..1 raises shoulders. (Shoulder blades already follow the arms.) |
| `air` | True silences the floating warning (jumps, hangs) |

Every limb uses ONE of three modes, chosen by the keys you write:

**1. Target (IK): the hand/foot stays exactly put. Use for anything planted.**
- leg `at=(x,y,z)` point on the sole directly under the ankle; `pitch` + lifts the heel; `yaw` + turns toes out (default 6); `pole` = direction the KNEE points; `pivot='flat'`. With `pivot='toe'`, `at` is the ball of the foot (10.5 cm ahead of the ankle), it stays down while `pitch` raises the heel and the toes bend. `'heel'` likewise around the heel.
- arm `at` = contact point under the palm (with `grip='grip'`: the CENTRE of the bar); `pole` = direction the ELBOW points; `fingers`, `palm` = direction the fingers point / the palm faces. Defaults: palm down, fingers +X; for grip: fingers up, palm +X (overhand). Wall: `fingers=(0,0,1), palm=(1,0,0)`. `grip` = 'flat' | 'grip' | 'relax' | 'fist'.
- Never let `pole` be parallel to the limb.

**2. Directions: easiest for free limbs and kneeling.** arm `upper=(vec), fore=(vec)`; leg `thigh=(vec), shin=(vec), ankle=deg` (0 = foot square to the shin, + = pointed). World vectors, any length.

**3. Angles, relative to the torso.** arm `raise` (90 forward, 180 overhead), `out` (90 = T; `raise 0, out 160` = jumping-jack arms), `twist` (+ inward), `elbow` (0 to 150). leg `raise`, `out`, `twist` (+ outward), `knee`, `ankle` (+ pointed), `toes`.

Extras for modes 2 and 3: arm `grip`, `palm`, `fingers`; leg `foot=dict(pitch, yaw)` sets the foot in WORLD orientation (pitch 68 = up on the toes in a push-up).

Between keys all numbers are interpolated. Keep the same mode for a limb across keys when possible; if it changes, positions are blended instead (fine for free limbs).
A planted foot or hand must have the same `at` in all keys. An alternating step (`mirror`) needs an intermediate key with the moving foot lifted, otherwise it slides through the other.

## Props
`mat` (pos, length 1.78, width) · `chair` (pos, yaw, height .45, width .44, depth .42; backrest on its -X side, so she sits facing +X) · `wall` (x = its surface facing her; height; negative x = behind her) · `bar` (x, height 2.05, width, posts) · `table` (pos, yaw, height .74, width along Y, depth along X) · `step` (pos, height .15). `pos=(x,y)` is the centre. Table rows: grip the edge with `grip='grip'`, or use `dict(type='bar', height=.9)`.

## Warnings
`target out of reach by N cm`: move root closer. `target too close`: joint over-folded. `floor penetration ... near joint`: raise root. `floating`: lower root or `air=True`. Under 1.5 cm is invisible. Prop collisions are not detected: look at the preview.

## Worked examples (`poses_demo.py`)
```python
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
```

## More recipes (all tested)
```python
QUAD=dict(root=dict(pitch=90,pin=('knee_l',(-.03,.09,.055))),neck=-10,legs=dict(thigh=(0,0,-1),shin=(-1,0,0),ankle=60),arms=dict(at=(.47,.16,0),pole=(-.6,.8,0)))
DOG=merge(QUAD,leg_l=dict(thigh=(-1,0,.05),shin=(-1,0,.05),ankle=20),root=dict(pin=('knee_r',(-.03,-.09,.055))),arm_r=dict(upper=(1,0,.12),fore=(1,0,.12)),leg_r=dict(thigh=(0,0,-1),shin=(-1,0,0),ankle=60),arm_l=dict(at=(.47,.16,0),pole=(-.6,.8,0)))
SIT=dict(root=dict(pos=(-.12,.55),pitch=8),legs=dict(at=(.38,.10,0)),arms=dict(upper=(.5,.05,-1),fore=(1,-.1,-.1)))
LUNGE=dict(root=dict(pos=(0,.50),pitch=6),leg_l=dict(at=(.42,.09,0)),leg_r=dict(at=(-.42,-.09,0),pivot='toe',pitch=50,pole=(.5,0,-1)),arms={'raise':10,'out':32,'elbow':95,'twist':40})
SIDE=dict(root=dict(up=(.968,0,.25),front=(0,-1,0),pin=('elbow_l',(.45,0,.035))),arm_l=dict(upper=(-.05,0,-1),fore=(0,-1,-.03),palm=(0,0,-1),fingers=(0,-1,0)),arm_r=dict(upper=(0,-.05,1),fore=(0,0,1)),legs={'raise':0,'out':0,'knee':0})
PULL=merge(HANG,root=dict(pos=(-.08,0,1.50),pitch=-8),arms=dict(pole=(-.1,.8,-1)))
WALL = dict(root=dict(pos=(-.13,.87),pitch=12), legs=dict(at=(-.30,.09,0)),          # prop dict(type='wall', x=.48)
            arms=dict(at=(.48,.20,1.3),fingers=(0,0,1),palm=(1,0,0),pole=(-.3,.6,-.8)))
```
SIT goes with `dict(type='chair', pos=(-.15,0))`; PULL and HANG with `dict(type='bar', height=2.12)` and camera 'back-three-quarter'. In a side plank `front=(0,-1,0)` faces the camera and puts her LEFT side down.

## How it works
`figure.py` solves the joints, then builds a signed distance field from about 90 ellipsoids and tapered capsules, smooth-blended within a region but never between separate limbs, and meshes it with marching cubes (0.5 s). Clothing seams are per-vertex distances thresholded in the shader, so they stay crisp. Edit proportions at the top of `figure.py` and in `_torso/_thigh/...`; colours and lights in `render.py`.

## Still artwork
`$PY art.py [--ids hero,goal-tone] [--sheet check.png]` renders `img/art/*.webp`. Body shapes use `build(solved, girth=dict(waist=1.1, hip=1.2, ...))`; parts are listed in `figure.GIRTH`, and leaving `girth` out gives the standard figure.
