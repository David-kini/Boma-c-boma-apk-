"""E11 : geometries par palier T0..T3 (cibles de triangles propres a chaque modele), partagees entre les 6 versions.
- feuillage/brindilles : fraction lambda des feuilles gardees (composantes connexes), agrandies pour conserver la surface (plafond, garde-fou d'extension)
- bois : petites pieces lambda**0.8, troncs/grosses pieces simplifies (quadrics) a lambda**0.5 -> les branches importantes sont gardees
- T1..T3 : maillages fusionnes par materiau (moins de draw calls). T0 garde la structure d'origine.
- alpha BLEND -> OPAQUE (aucune texture alpha : mesure E10)."""
import sys, os, json, copy, numpy as np
sys.path.insert(0, "/home/claude/V1_VEGETATION/experiences/E10_serie1_arbres/outils")
import optimiser_serie1 as O
V = "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/VEGETATION"
CIBLES = {"jacaranda_tree": [1000000, 180000, 55000, 14000], "searsia_burchellii": [150000, 60000, 25000, 9000], "searsia_lucida": [120000, 50000, 20000, 7000],
          "pachira_aquatica_01": [76914, 40000, 18000, 7000], "shrub_01": [50000, 20000, 8000, 3000], "shrub_02": [27254, 14000, 6000, 2500], "shrub_04": [27327, 13000, 5000, 2000]}
# E11b : feuilles a taille NATURELLE aux paliers proches (plafond d'agrandissement par palier) ; la reduction vient d'abord de la simplification de chaque feuille
CAPS = {0: 1.5, 1: 2.0, 2: 3.0, 3: None}
PREDEC = {"jacaranda_tree": {"leaves": 0.5}}   # decimation quadrique des feuilles (21 -> ~10 triangles par feuille), toutes les feuilles gardees avant selection
import fast_simplification as fs
from scipy.spatial import cKDTree
# E11c : options par (arbre, palier) pour les corrections ciblees (T2/T3 uniquement ; T0/T1 et les autres arbres ne bougent pas)
#  e_bois / e_gros : exposants de lambda pour les petites pieces de bois / grosses pieces (defaut 0.8 / 0.5) ; plus grand = moins de bois, plus de feuilles a triangles egaux
#  strat : selection stratifiee (ordre de Morton) au lieu d'un tirage aleatoire ; garde : on garde toujours la piece qui definit l'emprise de la primitive si elle a <= garde triangles
#  predec : decimation quadrique prealable des feuilles ; cap : plafond d'agrandissement
OPT = {}
OPTCUR = [{}]
# corrections E11c (mission corrective) : seuls les paliers T2/T3 des 3 modeles concernes changent ; T0/T1 et les 4 autres arbres restent identiques
OPT.update({
 ("searsia_lucida", 2): {"strat": True, "e_bois": 2.0},                       # 78 % du budget allait au bois fin : on le rend aux feuilles (triangles egaux)
 ("searsia_lucida", 3): {"strat": True, "e_bois": 2.0},
 ("shrub_02", 2): {"strat": True, "garde": 60},                               # les pieces qui definissent l'emprise (28-38 triangles) sont conservees
 ("shrub_02", 3): {"strat": True, "garde": 60, "cible": 1500},
 ("pachira_aquatica_01", 3): {"strat": True, "predec": {"leaves": 0.7}, "e_bois": 1.0, "e_gros": 0.7, "garde": 120, "cible": 4200},
})
GARDE_BBOX = set()   # modeles ou la reduction aleatoire faisait perdre 14-43 % de hauteur : on garde toujours les pieces qui definissent l'emprise (6 extremes)
CUR = [None]; CURM = [None]   # CURM : (matrice, translation) du noeud de la primitive courante
FOL_UNIQUE = {"shrub_01", "shrub_02", "shrub_04", "pachira_aquatica_01"}
def charger(k, g, b, tier=None):
    """liste (mi,pi,attrs,idx,material) ; applique la pre-decimation des feuilles si prevue pour ce modele"""
    out = []
    for mi, m in enumerate(g["meshes"]):
        for pi, p in enumerate(m["primitives"]):
            attrs = {a: O.lire(g, b, v) for a, v in p["attributes"].items()}; idx = O.lire(g, b, p["indices"])[0].reshape(-1, 3).astype(np.int64)
            nm = g["materials"][p["material"]]["name"]
            for key, rho in OPT.get((k, tier), {}).get("predec", PREDEC.get(k, {})).items():
                if key in nm:
                    P = attrs["POSITION"][0].astype(np.float32); pts, fac = fs.simplify(P, idx.astype(np.int32), target_reduction=rho, agg=3)
                    _, nn = cKDTree(P).query(pts); attrs = {a: (v[0][nn], v[1]) for a, v in attrs.items()}; attrs["POSITION"] = (pts.astype(np.float64), False); idx = fac.astype(np.int64)
            out.append((mi, pi, attrs, idx, p["material"]))
    return out
def est_classes(g, b, k, chg=None):
    """tris (petits/gros) par primitive pour resoudre lambda"""
    res = []
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for (mi, pi, attrs, idx, mat) in chg:
        if True:
            p = {"material": mat}; nv = len(attrs["POSITION"][0]); nt = len(idx)
            A = coo_matrix((np.ones(nt * 3), (np.repeat(idx[:, 0], 3), idx.reshape(-1))), shape=(nv, nv)); nc, lab = connected_components(A, directed=False)
            cnt = np.bincount(lab[idx[:, 0]], minlength=nc); gros = cnt >= O.BIG
            nm = g["materials"][p["material"]]["name"]; fol = ("leaves" in nm) or ("twigs" in nm) or (k in FOL_UNIQUE and "bark" not in nm)
            res.append((mi, pi, fol, int(cnt[~gros].sum()), int(cnt[gros].sum())))
    return res
def attendu(res, lam, o=None):
    o = o or {}; eb = o.get("e_bois", 0.8); eg = o.get("e_gros", 0.5); t = 0
    for _, _, fol, s, gr in res:
        if fol: t += (s + gr) * min(1, lam)
        else: t += s * min(1, lam ** eb) + gr * min(1, lam ** eg)
    return t
def resoudre(res, cible, o=None):
    if cible >= attendu(res, 1.0, o) * 0.999: return 1.0
    lo, hi = 1e-4, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if attendu(res, mid, o) > cible: hi = mid
        else: lo = mid
    return (lo + hi) / 2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
np_=np
def traiter11(attrs, idx, fol, f_fol, f_bois, r_gros, rng, cap=None):
    P = attrs["POSITION"][0].astype(np.float64); nv = len(P); nt = len(idx)
    A = coo_matrix((np.ones(nt * 3), (np.repeat(idx[:, 0], 3), idx.reshape(-1))), shape=(nv, nv)); nc, lab = connected_components(A, directed=False)
    tl = lab[idx[:, 0]]; cnt = np.bincount(tl, minlength=nc); gros = cnt >= O.BIG
    f = f_fol if fol else f_bois
    if f >= 1 and r_gros >= 1: return attrs, idx, nt, nt
    o = OPTCUR[0]; keep = np.zeros(nc, bool); small = (~gros) & (cnt > 0)
    if o.get("strat") and f < 1:
        cen0 = np.zeros((nc, 3)); w0 = np.bincount(lab, minlength=nc).astype(float)
        for kk in range(3): cen0[:, kk] = np.bincount(lab, weights=P[:, kk], minlength=nc) / np.maximum(w0, 1)
        q = np.clip(((cen0 - P.min(0)) / np.maximum(P.max(0) - P.min(0), 1e-9) * 1023).astype(np.int64), 0, 1023); mo = np.zeros(nc, np.int64)
        for b_ in range(10):
            for kk in range(3): mo |= ((q[:, kk] >> b_) & 1) << (3 * b_ + kk)
        def systematique(m):
            ids = np.where(m)[0]; ids = ids[np.argsort(mo[ids], kind="stable")]; n_ = len(ids); u = rng.random()
            k_ = (np.floor(np.arange(1, n_ + 1) * f + u) - np.floor(np.arange(0, n_) * f + u)) > 0; out = np.zeros(nc, bool); out[ids[k_]] = True; return out
        keep[small] = systematique(small)[small]
        if fol: keep[gros] = systematique(gros)[gros] if gros.any() else False
        else: keep[gros] = True
    else:
        keep[small] = rng.random(small.sum()) < f if f < 1 else True
        if fol: keep[gros] = rng.random(gros.sum()) < f if f < 1 else True
        else: keep[gros] = True
    if o.get("garde") and f < 1:
        Wg = P @ CURM[0][0].T + CURM[0][1]
        for ax in range(3):
            for fn in (np.argmax, np.argmin):
                c_ = lab[fn(Wg[:, ax])]
                if cnt[c_] <= o["garde"]: keep[c_] = True
    if not keep.any() and (cnt > 0).any(): keep[np.argmax(cnt)] = True   # jamais de primitive vide
    if CUR[0] in GARDE_BBOX and f < 1:
        Wp = P @ CURM[0][0].T + CURM[0][1]   # emprise en repere monde (les noeuds ont des rotations)
        for ax in range(3):
            keep[lab[np.argmax(Wp[:, ax])]] = True; keep[lab[np.argmin(Wp[:, ax])]] = True
    s = np.ones(nc)
    if f < 1:
        capf = cap if cap else (5.0 if f >= .025 else (7.0 if f >= .015 else 8.0))
        s[small] = min(f ** -0.5, capf) if fol else min(f ** -0.25, 2.2)
        # garde-fou : une piece ne peut pas depasser 8 % de la plus grande dimension du maillage (evite de gonfler la hauteur)
        mn = np.full((nc, 3), 1e18); mx = np.full((nc, 3), -1e18)
        for k in range(3): np.minimum.at(mn[:, k], lab, P[:, k]); np.maximum.at(mx[:, k], lab, P[:, k])
        ext = (mx - mn).max(1); lmax = 0.08 * (P.max(0) - P.min(0)).max()
        s = np.where(small, np.minimum(s, np.maximum(1.0, lmax / np.maximum(ext, 1e-9))), s)
    cen = np.zeros((nc, 3)); w = np.bincount(lab, minlength=nc).astype(float)
    for k in range(3): cen[:, k] = np.bincount(lab, weights=P[:, k], minlength=nc) / np.maximum(w, 1)
    sv = s[lab]; P2 = cen[lab] + (P - cen[lab]) * sv[:, None]
    mt = keep[tl]; T = idx[mt]; sel = np.unique(T); remap = -np.ones(nv, np.int64); remap[sel] = np.arange(len(sel)); T = remap[T]
    out = {k: (v[0][sel], v[1]) for k, v in attrs.items()}; Q = P2[sel]; out["POSITION"] = (Q, False)
    if (not fol) and r_gros < 1:
        big_v = gros[lab[sel]]; tb = gros[lab[sel][T[:, 0]]]
        if tb.sum() > 0:
            Tb = T[tb]; ub = np.unique(Tb); rm = -np.ones(len(Q), np.int64); rm[ub] = np.arange(len(ub))
            pts, fac = fs.simplify(Q[ub].astype(np.float32), rm[Tb].astype(np.int32), target_reduction=1 - r_gros, agg=5)
            tree = cKDTree(Q[ub]); _, nn = tree.query(pts); nvb = len(pts)
            new = {k: (np.concatenate([v[0][~big_v] if False else v[0], v[0][ub][nn]]), v[1]) for k, v in out.items()}
            nbase = len(Q); newP = np.concatenate([Q, pts.astype(np.float64)]); new["POSITION"] = (newP, False)
            Tk = np.concatenate([T[~tb], fac.astype(np.int64) + nbase]); sel2 = np.unique(Tk); r2 = -np.ones(len(newP), np.int64); r2[sel2] = np.arange(len(sel2))
            out = {k: (v[0][sel2], v[1]) for k, v in new.items()}; T = r2[Tk]
    return out, T, nt, len(T)

def noeud_matrice(n):
    t = np.array(n.get("translation", [0, 0, 0]), float); s = np.array(n.get("scale", [1, 1, 1]), float); q = np.array(n.get("rotation", [0, 0, 0, 1]), float)
    x, y, z, w = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return R * s[None, :], R, t
def fabriquer(k, tier, rng_seed=1234, cible=None):
    d = f"{V}/{k}/ORIGINALS"; g = json.load(open(f"{d}/{k}_1k.gltf")); b = open(f"{d}/{k}.bin", "rb").read()
    CUR[0] = k; o = OPT.get((k, tier), {}); OPTCUR[0] = o; chg = charger(k, g, b, tier); res = est_classes(g, b, k, chg); lam = resoudre(res, cible if cible else o.get('cible', CIBLES[k][tier]), o); rng = np.random.default_rng(rng_seed + tier)
    prims = {}
    for (mi, pi, attrs, idx, mat) in chg:
        fol = [r for r in res if r[0] == mi and r[1] == pi][0][2]; _nd = [n for n in g["nodes"] if n.get("mesh") == mi]; CURM[0] = noeud_matrice(_nd[0])[::2] if _nd else (np.eye(3), np.zeros(3))
        f_f = min(1.0, lam); f_w = min(1.0, lam ** o.get('e_bois', 0.8)); r_g = min(1.0, lam ** o.get('e_gros', 0.5))
        oo, T, _, _ = traiter11(attrs, idx, fol, f_f, f_w, r_g, rng, o.get('cap', CAPS[tier]))
        if isinstance(T, np.ndarray) is False or oo is attrs: T = idx
        prims[(mi, pi)] = (oo, np.asarray(T).reshape(-1, 3), mat)
    return g, prims, lam
def fusion(g, prims):
    """fusionne par materiau en appliquant les transformations de noeuds"""
    noeud_de = {n["mesh"]: n for n in g["nodes"] if "mesh" in n}; groupes = {}
    def cle(i):
        m = {kk: vv for kk, vv in g["materials"][i].items() if kk != "name"}; m["alphaMode"] = "OPAQUE" if m.get("alphaMode") == "BLEND" else m.get("alphaMode", "OPAQUE")
        def img(t): return g["images"][g["textures"][t["index"]]["source"]]["uri"]
        tex = [img(m["normalTexture"]) if "normalTexture" in m else None, img(m["pbrMetallicRoughness"]["baseColorTexture"]) if "baseColorTexture" in m["pbrMetallicRoughness"] else None]
        return json.dumps([{kk: vv for kk, vv in m.items() if kk not in ("normalTexture", "pbrMetallicRoughness")}, tex], sort_keys=True)
    rep = {}
    for i in range(len(g["materials"])): rep.setdefault(cle(i), i)
    for (mi, pi), (a, T, mat) in list(prims.items()): prims[(mi, pi)] = (a, T, rep[cle(mat)])
    for (mi, pi), (a, T, mat) in prims.items():
        M, R, t = noeud_matrice(noeud_de.get(mi, {})); a2 = {kk: (np.asarray(v[0]).copy(), v[1]) for kk, v in a.items()}
        P = np.asarray(a2["POSITION"][0], float); a2["POSITION"] = (P @ M.T + t, False)
        if "NORMAL" in a2: N = np.asarray(a2["NORMAL"][0], float) @ R.T; a2["NORMAL"] = (N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), False)
        groupes.setdefault(mat, []).append((a2, T))
    fus = {}
    for mat, lst in groupes.items():
        base = 0; arrs = {}; tris = []
        for a2, T in lst:
            for kk, v in a2.items(): arrs.setdefault(kk, []).append((np.asarray(v[0]), v[1]))
            tris.append(T + base); base += len(a2["POSITION"][0])
        att = {kk: (np.concatenate([x[0] for x in v]), v[0][1]) for kk, v in arrs.items()}
        fus[mat] = (att, np.concatenate(tris))
    return fus
def ecrire_bin(g, specs, binpath):
    """specs: liste de (mesh_idx, prim_idx, attrs, T, material). Retourne le gabarit gltf (sans URIs finales)."""
    g2 = copy.deepcopy(g); buf = bytearray(); g2["accessors"] = []; g2["bufferViews"] = []
    rv = {v: kk for kk, v in O.CT.items()}
    def add(arr, ctype, typ, target, norm=False, mm=None):
        while len(buf) % 4: buf.append(0)
        g2["bufferViews"].append({"buffer": 0, "byteOffset": len(buf), "byteLength": arr.nbytes, "target": target}); buf.extend(arr.tobytes())
        a = {"bufferView": len(g2["bufferViews"]) - 1, "componentType": ctype, "count": int(len(arr)), "type": typ}
        if norm: a["normalized"] = True
        if mm: a["min"], a["max"] = mm
        g2["accessors"].append(a); return len(g2["accessors"]) - 1
    meshes = {}
    for mi, pi, attrs, T, mat in specs: meshes.setdefault(mi, []).append((pi, attrs, T, mat))
    newm = []
    for mi in sorted(meshes):
        pl = []
        for pi, attrs, T, mat in meshes[mi]:
            p = {"attributes": {}, "material": mat, "mode": 4}
            for kk, (arr, norm) in attrs.items():
                arr = np.asarray(arr)
                if kk == "POSITION": arr = arr.astype(np.float32); mm = ([float(x) for x in arr.min(0)], [float(x) for x in arr.max(0)])
                elif kk == "NORMAL": arr = arr.astype(np.float32); mm = None
                else: mm = None
                dt = arr.dtype.str.replace("|", ""); p["attributes"][kk] = add(np.ascontiguousarray(arr), rv.get(dt, 5126), O.TY[arr.shape[1]], 34962, norm, mm)
            p["indices"] = add(np.ascontiguousarray(np.asarray(T).reshape(-1).astype("<u4")), 5125, "SCALAR", 34963); pl.append(p)
        newm.append({"name": g["meshes"][mi].get("name", f"mesh{mi}"), "primitives": pl})
    g2["meshes"] = newm
    for m in g2["materials"]:
        if m.get("alphaMode") == "BLEND": m["alphaMode"] = "OPAQUE"
    open(binpath, "wb").write(bytes(buf)); g2["buffers"] = [{"byteLength": len(buf)}]
    return g2, len(buf)
def construire(k, tiers=range(4)):
    os.makedirs(f"{V}/{k}/SHARED/geo", exist_ok=True); rap = json.load(open(f"{V}/{k}/SHARED/geo/PALIERS.json")) if os.path.exists(f"{V}/{k}/SHARED/geo/PALIERS.json") else {}
    g0 = json.load(open(f"{V}/{k}/ORIGINALS/{k}_1k.gltf"))
    for tier in tiers:
        binp = f"{V}/{k}/SHARED/geo/{k}_T{tier}.bin"
        if CIBLES[k][tier] >= sum(g0["accessors"][p["indices"]]["count"] // 3 for m in g0["meshes"] for p in m["primitives"]) * 0.999 and tier == 0:
            g, prims, lam = fabriquer(k, tier)   # lambda=1 : identique a l'original
            g2, nb = ecrire_bin(g, [(mi, pi, a, T, mat) for (mi, pi), (a, T, mat) in prims.items()], binp)
        else:
            g, prims, lam = fabriquer(k, tier)
            if tier == 0:
                g2, nb = ecrire_bin(g, [(mi, pi, a, T, mat) for (mi, pi), (a, T, mat) in prims.items()], binp)
            else:
                fus = fusion(g, prims)
                specs = [(0, i, a, T, mat) for i, (mat, (a, T)) in enumerate(sorted(fus.items()))]
                g2, nb = ecrire_bin(g, specs, binp)
                g2["nodes"] = [{"mesh": 0, "name": k}]; g2["scenes"] = [{"nodes": [0]}]; g2["scene"] = 0
                g2["meshes"] = [g2["meshes"][0]]
        tris = sum(g2["accessors"][p["indices"]]["count"] // 3 for m in g2["meshes"] for p in m["primitives"]); verts = sum(g2["accessors"][p["attributes"]["POSITION"]]["count"] for m in g2["meshes"] for p in m["primitives"])
        json.dump(g2, open(f"{V}/{k}/SHARED/geo/{k}_T{tier}.gabarit.json", "w"))
        rap[f"T{tier}"] = {"cible": OPT.get((k, tier), {}).get("cible", CIBLES[k][tier]), "triangles": int(tris), "sommets": int(verts), "primitives": sum(len(m["primitives"]) for m in g2["meshes"]), "lambda": round(lam, 4), "bin_Mo": round(nb / 1e6, 2)}
        print(k, f"T{tier}", rap[f"T{tier}"], flush=True)
    json.dump(rap, open(f"{V}/{k}/SHARED/geo/PALIERS.json", "w"), indent=1)
if __name__ == "__main__":
    # usage : paliers.py <arbre> [paliers...]   (ex. paliers.py shrub_02 2 3)
    k0 = sys.argv[1]; construire(k0, [int(x) for x in sys.argv[2:]] or range(4))
