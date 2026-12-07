"""E11 : geometries par palier T0..T3 (cibles de triangles propres a chaque modele), partagees entre les 6 versions.
- feuillage/brindilles : fraction lambda des feuilles gardees (composantes connexes), agrandies pour conserver la surface (plafond, garde-fou d'extension)
- bois : petites pieces lambda**0.8, troncs/grosses pieces simplifies (quadrics) a lambda**0.5 -> les branches importantes sont gardees
- T1..T3 : maillages fusionnes par materiau (moins de draw calls). T0 garde la structure d'origine.
- alpha BLEND -> OPAQUE (aucune texture alpha : mesure E10)."""
import sys, os, json, copy, numpy as np
sys.path.insert(0, "/home/claude/V1_VEGETATION/experiences/E10_serie1_arbres/outils")
import optimiser_serie1 as O
V = "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/VEGETATION"
CIBLES = {"jacaranda_tree": [300000, 100000, 35000, 12000], "searsia_burchellii": [150000, 60000, 25000, 9000], "searsia_lucida": [120000, 50000, 20000, 7000],
          "pachira_aquatica_01": [76914, 40000, 18000, 7000], "shrub_01": [50000, 20000, 8000, 3000], "shrub_02": [27254, 14000, 6000, 2500], "shrub_04": [27327, 13000, 5000, 2000]}
FOL_UNIQUE = {"shrub_01", "shrub_02", "shrub_04", "pachira_aquatica_01"}
def est_classes(g, b, k):
    """tris (petits/gros) par primitive pour resoudre lambda"""
    res = []
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for mi, m in enumerate(g["meshes"]):
        for pi, p in enumerate(m["primitives"]):
            idx = O.lire(g, b, p["indices"])[0].reshape(-1, 3).astype(np.int64); nv = g["accessors"][p["attributes"]["POSITION"]]["count"]; nt = len(idx)
            A = coo_matrix((np.ones(nt * 3), (np.repeat(idx[:, 0], 3), idx.reshape(-1))), shape=(nv, nv)); nc, lab = connected_components(A, directed=False)
            cnt = np.bincount(lab[idx[:, 0]], minlength=nc); gros = cnt >= O.BIG
            nm = g["materials"][p["material"]]["name"]; fol = ("leaves" in nm) or ("twigs" in nm) or (k in FOL_UNIQUE and "bark" not in nm)
            res.append((mi, pi, fol, int(cnt[~gros].sum()), int(cnt[gros].sum())))
    return res
def attendu(res, lam):
    t = 0
    for _, _, fol, s, gr in res:
        if fol: t += (s + gr) * min(1, lam)
        else: t += s * min(1, lam ** 0.8) + gr * min(1, lam ** 0.5)
    return t
def resoudre(res, cible):
    if cible >= attendu(res, 1.0) * 0.999: return 1.0
    lo, hi = 1e-4, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if attendu(res, mid) > cible: hi = mid
        else: lo = mid
    return (lo + hi) / 2
def noeud_matrice(n):
    t = np.array(n.get("translation", [0, 0, 0]), float); s = np.array(n.get("scale", [1, 1, 1]), float); q = np.array(n.get("rotation", [0, 0, 0, 1]), float)
    x, y, z, w = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return R * s[None, :], R, t
def fabriquer(k, tier, rng_seed=1234):
    d = f"{V}/{k}/ORIGINALS"; g = json.load(open(f"{d}/{k}_1k.gltf")); b = open(f"{d}/{k}.bin", "rb").read()
    res = est_classes(g, b, k); lam = resoudre(res, CIBLES[k][tier]); rng = np.random.default_rng(rng_seed + tier)
    prims = {}
    for mi, m in enumerate(g["meshes"]):
        for pi, p in enumerate(m["primitives"]):
            attrs = {a: O.lire(g, b, v) for a, v in p["attributes"].items()}; idx = O.lire(g, b, p["indices"])[0].reshape(-1, 3).astype(np.int64)
            fol = [r for r in res if r[0] == mi and r[1] == pi][0][2]
            f_f = min(1.0, lam); f_w = min(1.0, lam ** 0.8); r_g = min(1.0, lam ** 0.5)
            o, T, _, _ = O.traiter(attrs, idx, fol, f_f, f_w, r_g, rng)
            if isinstance(T, np.ndarray) is False or o is attrs: T = idx
            prims[(mi, pi)] = (o, np.asarray(T).reshape(-1, 3), p["material"])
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
def construire(k):
    os.makedirs(f"{V}/{k}/SHARED/geo", exist_ok=True); rap = {}
    g0 = json.load(open(f"{V}/{k}/ORIGINALS/{k}_1k.gltf"))
    for tier in range(4):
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
        rap[f"T{tier}"] = {"cible": CIBLES[k][tier], "triangles": int(tris), "sommets": int(verts), "primitives": sum(len(m["primitives"]) for m in g2["meshes"]), "lambda": round(lam, 4), "bin_Mo": round(nb / 1e6, 2)}
        print(k, f"T{tier}", rap[f"T{tier}"], flush=True)
    json.dump(rap, open(f"{V}/{k}/SHARED/geo/PALIERS.json", "w"), indent=1)
if __name__ == "__main__":
    for k in (sys.argv[1:] or list(CIBLES)): construire(k)
