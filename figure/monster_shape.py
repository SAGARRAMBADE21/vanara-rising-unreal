"""The skeletons of the two monsters, the ghoul and the undead, and which point hangs on which bone.
Used by figure/monster_bones.py and figure/monster_moves.py, not run by itself.

Both are the owner's sculptures, one piece each. Places are parts of the height: x to its left, y forward, z up. They were
measured on the models. The pose of the sculpture is the rest pose, so they keep their crouch in every movement."""
import numpy as np

GHOUL = dict(
    tall=168.0, middle=(.035, -.04),
    joints={"root": (None, (.035, -.04, 0)), "pelvis": ("root", (.035, -.085, .575)), "spine_01": ("pelvis", (.030, -.085, .665)), "spine_02": ("spine_01", (.005, -.045, .755)), "spine_03": ("spine_02", (-.020, .005, .840)),
            "neck": ("spine_03", (-.035, .095, .885)), "head": ("neck", (-.050, .165, .885)), "jaw": ("head", (-.055, .228, .846)),
            "arm_l": ("spine_03", (.105, .060, .895)), "forearm_l": ("arm_l", (.262, .020, .838)), "hand_l": ("forearm_l", (.315, .200, .715)), "fingers_l": ("hand_l", (.303, .268, .655)),
            "arm_r": ("spine_03", (-.175, .035, .850)), "forearm_r": ("arm_r", (-.262, .050, .590)), "hand_r": ("forearm_r", (-.360, .125, .405)), "fingers_r": ("hand_r", (-.370, .165, .335)),
            "thigh_l": ("pelvis", (.090, -.050, .560)), "shin_l": ("thigh_l", (.155, .165, .455)), "foot_l": ("shin_l", (.277, .185, .115)), "toes_l": ("foot_l", (.300, .285, .035)),
            "thigh_r": ("pelvis", (-.050, -.080, .560)), "shin_r": ("thigh_r", (-.235, -.045, .330)), "foot_r": ("shin_r", (-.165, -.310, .125)), "toes_r": ("foot_r", (-.235, -.275, .040)),
            "front_01": ("pelvis", (.0, .030, .520)), "front_02": ("front_01", (.0, .015, .390)), "front_03": ("front_02", (.040, .012, .260)),
            "back_01": ("pelvis", (.020, -.170, .520)), "back_02": ("back_01", (.030, -.170, .410)), "back_03": ("back_02", (.040, -.180, .310)),
            "chain_l1": ("hand_l", (.355, .165, .745)), "chain_l2": ("chain_l1", (.385, .166, .655)), "chain_r1": ("hand_r", (-.300, .140, .410)), "chain_r2": ("chain_r1", (-.268, .150, .345))},
    ends={"head": (-.070, .245, .905), "jaw": (-.060, .275, .790), "fingers_l": (.310, .330, .565), "fingers_r": (-.390, .200, .190), "toes_l": (.303, .365, .010), "toes_r": (-.290, -.215, .010),
          "front_03": (.062, .010, .100), "back_03": (.045, -.185, .190), "chain_l2": (.405, .162, .555), "chain_r2": (-.235, .155, .280)},
    thick={"pelvis": .125, "spine_01": .115, "spine_02": .125, "spine_03": .120, "neck": .070, "head": .085, "arm": .062, "forearm": .050, "hand": .055, "fingers": .055,
           "thigh": .085, "shin": .058, "foot": .050, "toes": .055, "front": .060, "back": .065, "chain": .016},
    heel={"l": (.290, .140, .030), "r": (-.130, -.350, .070)}, cloth=(.555, .470), bite=44.5)
UNDEAD = dict(
    tall=238.0, middle=(.0, -.035),
    joints={"root": (None, (.0, -.035, 0)), "pelvis": ("root", (.0, -.045, .555)), "spine_01": ("pelvis", (.0, -.050, .635)), "spine_02": ("spine_01", (.0, -.005, .720)), "spine_03": ("spine_02", (.0, .035, .800)),
            "neck": ("spine_03", (.020, .120, .835)), "head": ("neck", (.035, .185, .835)), "jaw": ("head", (.045, .220, .7975)),
            "arm_l": ("spine_03", (.195, .025, .800)), "forearm_l": ("arm_l", (.258, -.030, .610)), "hand_l": ("forearm_l", (.315, .020, .395)), "fingers_l": ("hand_l", (.305, .050, .300)),
            "arm_r": ("spine_03", (-.195, .040, .795)), "forearm_r": ("arm_r", (-.262, .050, .615)), "hand_r": ("forearm_r", (-.318, .103, .450)), "fingers_r": ("hand_r", (-.300, .120, .375)),
            "thigh_l": ("pelvis", (.090, -.045, .545)), "shin_l": ("thigh_l", (.155, -.040, .345)), "foot_l": ("shin_l", (.207, -.213, .110)), "toes_l": ("foot_l", (.235, -.110, .035)),
            "thigh_r": ("pelvis", (-.085, -.020, .545)), "shin_r": ("thigh_r", (-.145, .120, .350)), "foot_r": ("shin_r", (-.197, .078, .110)), "toes_r": ("foot_r", (-.230, .180, .035)),
            "front_01": ("pelvis", (.015, .060, .500)), "front_02": ("front_01", (.020, .045, .385)), "front_03": ("front_02", (.022, .038, .270)),
            "back_01": ("pelvis", (.0, -.165, .500)), "back_02": ("back_01", (.010, -.150, .390)), "back_03": ("back_02", (.010, -.145, .290)),
            "chain_l1": ("hand_l", (.388, .020, .415)), "chain_l2": ("chain_l1", (.397, .013, .330)), "chain_r1": ("hand_r", (-.384, .110, .435)), "chain_r2": ("chain_r1", (-.396, .113, .370))},
    ends={"head": (.045, .250, .835), "jaw": (.050, .255, .735), "fingers_l": (.300, .060, .215), "fingers_r": (-.290, .120, .300), "toes_l": (.250, -.050, .015), "toes_r": (-.250, .240, .015),
          "front_03": (.016, .035, .130), "back_03": (.005, -.140, .170), "chain_l2": (.397, .012, .245), "chain_r2": (-.397, .114, .300)},
    thick={"pelvis": .150, "spine_01": .140, "spine_02": .165, "spine_03": .165, "neck": .085, "head": .080, "arm": .085, "forearm": .078, "hand": .070, "fingers": .072,
           "thigh": .100, "shin": .075, "foot": .060, "toes": .065, "front": .070, "back": .080, "chain": .022},
    heel={"l": (.215, -.270, .020), "r": (-.205, .025, .020)}, cloth=(.545, .455), bite=37.0,
    armpit=.72, hem=.40)                                                       # below these heights the sculpture has the arms grown onto the sides, and the cloth onto the calves
MONSTERS = {"Ghoul": GHOUL, "Undead": UNDEAD}
LIMBS = {"trunk": ["pelvis", "spine_01", "spine_02", "spine_03", "neck", "head"], "jaw": ["jaw"], "arm_l": ["arm_l", "forearm_l", "hand_l", "fingers_l"], "arm_r": ["arm_r", "forearm_r", "hand_r", "fingers_r"],
         "leg_l": ["thigh_l", "shin_l", "foot_l", "toes_l"], "leg_r": ["thigh_r", "shin_r", "foot_r", "toes_r"], "front": ["front_01", "front_02", "front_03"], "back": ["back_01", "back_02", "back_03"],
         "chain_l": ["chain_l1", "chain_l2"], "chain_r": ["chain_r1", "chain_r2"]}
NAMES = list(GHOUL["joints"])
PARENT = np.array([-1 if p is None else NAMES.index(p) for p, _ in GHOUL["joints"].values()])
step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, "f8") - a) / (b - a), 0, 1))


def joints(m):
    """Places of all joints and of the far end of every bone, the trunk over the middle of the ground."""
    shift = np.array([*m["middle"], 0])
    at = np.array([p for _, p in m["joints"].values()]) - shift
    end = at.copy()
    for limb in LIMBS.values():
        for a, b in zip(limb, limb[1:]):
            end[NAMES.index(a)] = at[NAMES.index(b)]
    for n, p in m["ends"].items():
        end[NAMES.index(n)] = np.array(p) - shift
    return at, end


def along(p, limb, at, end, soft):
    """Shares along one limb: the nearest place on its line decides, and around every joint two bones share."""
    line = np.array([at[NAMES.index(n)] for n in limb] + [end[NAMES.index(limb[-1])]])
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    far, place = [], []
    for a, b, s in zip(line[:-1], line[1:], long):
        d = b - a
        t = np.clip((p - a) @ d / (d @ d), 0, 1)
        far.append(np.linalg.norm(p - a - t[:, None] * d, axis=1))
        place.append(s + t * np.linalg.norm(d))
    far = np.array(far)
    near = np.exp((far.min(0) - far) / (.6 * soft))                            # two bones equally near: a place between them, no jump
    where = (near * np.array(place)).sum(0) / near.sum(0)
    w, left = np.zeros((len(p), len(limb))), np.ones(len(p))
    for k in range(len(limb) - 1):
        over = step(where, long[k + 1] - soft, long[k + 1] + soft)
        w[:, k] = left * (1 - over)
        left = left * over
    w[:, -1] = left
    return w


def weights(m, p, faces, kind=None):
    """Shares of all bones for places p, for every triangle whether it may stay, and the side of every point (0 trunk, 1 arm, 2 leg,
    3 cloth, 4 hanging chain). Where the sculpture has a fist grown onto a thigh, an arm onto the ribs or a chain of the arm onto the belly, the two are cut apart.
    kind: 1 iron chain, 2 cloth, 0 anything else, if the painter knows it (the undead)."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.csgraph import connected_components
    at, end = (v.astype("f4") for v in joints(m))
    p = p.astype("f4")
    name = lambda n: n.split("_")[0].rstrip("12")
    score = np.full((len(p), len(LIMBS)), 9.0)
    for k, limb in enumerate(LIMBS.values()):                                  # how far a point is from each limb, measured in the limb's thickness
        for n in limb:
            a, b = at[NAMES.index(n)], end[NAMES.index(n)]
            d = b - a
            t = np.clip((p - a) @ d / (d @ d), 0, 1)
            thick = m["thick"].get(n, m["thick"].get(name(n), .05))
            score[:, k] = np.minimum(score[:, k], np.linalg.norm(p - a - t[:, None] * d, axis=1) / thick)
    limbs = list(LIMBS)
    x, y, z = p.T
    top, free = m["cloth"]
    for k in (limbs.index("front"), limbs.index("back")):
        score[z > free, k] = 9
        if kind is not None:
            score[kind != 2, k] = 9
    for k in (limbs.index("chain_l"), limbs.index("chain_r")):
        below = z < at[NAMES.index(LIMBS[limbs[k]][0])][2] - .02                # under the cuff all iron is chain
        score[:, k] = np.where(score[:, k] < (1.6 if kind is None else 2.0), score[:, k] * np.where(below & (kind is not None), .25, .5), 9)
        if kind is not None:
            score[kind != 1, k] = 9
    jaw = limbs.index("jaw")
    hinge = at[NAMES.index("jaw")]
    r = np.hypot(y - hinge[1], z - hinge[2])
    down = (np.degrees(np.arctan2(hinge[2] - z, y - hinge[1])) - m["bite"] + 180) % 360 - 180      # angle under the line that runs from the hinge through the open mouth
    soft = np.where(r < .027, 14, 1.5)                                          # the skin of the cheek stretches, the lips are free
    chin = step(down, -soft, soft) * (1 - step(down, 45, 80)) * (r < .125) * (np.abs(x - hinge[0]) < .065)
    score[:, jaw] = np.where(chin > .5, .05, 9)
    if kind is not None:                                                        # cloth never belongs to a hand, and it hangs in front or behind
        cloth = (kind == 2) & (z < free)
        for n in ("arm_l", "arm_r", "trunk"):
            score[cloth, limbs.index(n)] = 9
        for n in ("leg_l", "leg_r"):
            score[cloth, limbs.index(n)] += .55
    mine = score.argmin(1)
    kinds = np.array([{"arm": 1, "chain": 1, "leg": 2, "front": 3, "back": 3}.get(n.split("_")[0], 0) for n in limbs])
    iron = np.zeros(len(p), bool) if kind is None else kind == 1
    a, b = np.r_[faces[:, 0], faces[:, 1], faces[:, 2]], np.r_[faces[:, 1], faces[:, 2], faces[:, 0]]
    hung = np.where(x > 0, *(at[NAMES.index(n)][2] - .028 for n in ("chain_l1", "chain_r1")))       # a chain is free of the hand from a little under its first link
    for _ in range(6):                                                          # arm and leg never hold together; arm and trunk do, but not through a chain
        group = kinds[mine]
        g, h = group[a], group[b]
        high = np.maximum(z[a], z[b])
        link = np.isin(mine, [limbs.index("chain_l"), limbs.index("chain_r")]) & (kind is not None)
        cut = ((g == 1) & (h > 1)) | ((g > 1) & (h == 1)) | (((g == 1) ^ (h == 1)) & (iron[a] & iron[b] | (high < m.get("armpit", 0)))) | ((g + h == 5) & (high < m.get("hem", 0))) | ((link[a] != link[b]) & (high < hung[a]))
        stays = ~cut.reshape(3, -1).any(0)
        whole = faces[stays]
        _, piece = connected_components(coo_matrix((np.ones(2 * len(whole), "i1"), (whole[:, :2].ravel(), whole[:, 1:].ravel())), shape=(len(p),) * 2), directed=False)
        loose = piece != np.bincount(piece).argmax()
        here, there = np.r_[a[cut], b[cut]], np.r_[b[cut], a[cut]]
        pick = loose[here] & ~loose[there]
        if not pick.any():
            break
        for q in np.unique(piece[here[pick]]):                                  # a piece that would hang in the air goes to the side it was cut from
            mine[piece == q] = np.bincount(mine[there[pick & (piece[here] == q)]]).argmax()
    a, b = a[~cut], b[~cut]
    graph = lambda a, b, n: coo_matrix((np.ones(2 * len(a), "f4"), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    mean = lambda near: diags((1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)).astype("f4")) @ near
    small = {jaw: limbs.index("trunk"), limbs.index("chain_l"): limbs.index("arm_l"), limbs.index("chain_r"): limbs.index("arm_r")}
    big = mine.copy()
    for k, home in small.items():
        big[mine == k] = home
    cell = (np.floor(p / .0063).astype("i8") + 512) @ [1 << 20, 1 << 10, 1]     # wide soft borders between limb and trunk, along the surface:
    inside = cell[a] == cell[b]                                                 # first over little lumps of skin of about a centimetre, which is quick
    n, lump = connected_components(graph(a[inside], b[inside], len(p)), directed=False)
    wide = mean(graph(lump[a[~inside]], lump[b[~inside]], n))
    rough = np.zeros((n, len(limbs)), "f4")
    np.add.at(rough, (lump, big), 1)
    rough /= rough.sum(1, keepdims=True)
    for _ in range(40):
        rough = .4 * rough + .6 * (wide @ rough)
    part = rough[lump]
    for k in small:
        part[:, k] = mine == k if k != jaw else chin * (big == limbs.index("trunk"))
    near = mean(graph(a, b, len(p)))
    for _ in range(25):                                                         # then over the points; the jaw and the chains keep narrow borders
        part = .3 * part + .7 * (near @ part)
    part[:, [k for k in range(len(limbs)) if k not in small]] *= 1 - part[:, list(small)].sum(1, keepdims=True)
    out = np.zeros((len(p), len(NAMES)), "f4", order="F")                       # column by column, much quicker
    for k, limb in enumerate(limbs):
        w = along(p, LIMBS[limb], at, end, .055 if limb == "trunk" else .032 if limb[:3] in ("arm", "leg") else .03)
        for j, n in enumerate(LIMBS[limb]):
            out[:, NAMES.index(n)] = w[:, j] * part[:, k]
    return np.ascontiguousarray(out / out.sum(1, keepdims=True)), stays, group + 3 * link
