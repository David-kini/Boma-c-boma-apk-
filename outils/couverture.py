"""Diagnostic E11 : couverture projetee (3 vues orthographiques, trame fixe), surface de feuillage et emprise serree par palier.
usage : python3 -I couverture.py <arbre> [palier ...]   (lit SHARED/geo/<arbre>_T*.bin + gabarit ; 'orig' = ORIGINALS)"""
import sys, json, numpy as np
sys.path.insert(0, "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/outils"); sys.path.insert(0, "/home/claude/V1_VEGETATION/experiences/E10_serie1_arbres/outils")
import optimiser_serie1 as O
from PIL import Image, ImageDraw
V = "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/VEGETATION"
def mat_nodes(n):
    t = np.array(n.get("translation", [0, 0, 0]), float); s = np.array(n.get("scale", [1, 1, 1]), float); q = np.array(n.get("rotation", [0, 0, 0, 1]), float)
    x, y, z, w = q; R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    return R * s[None, :], t
def charger_monde(g, b):
    """-> liste (nom_materiau, sommets monde (n,3), triangles (m,3))"""
    nd = {n["mesh"]: n for n in g["nodes"] if "mesh" in n}; out = []
    for mi, m in enumerate(g["meshes"]):
        M, t = mat_nodes(nd.get(mi, {}))
        for p in m["primitives"]:
            P = O.lire(g, b, p["attributes"]["POSITION"])[0].astype(float) @ M.T + t; I = O.lire(g, b, p["indices"])[0].reshape(-1, 3).astype(np.int64)
            out.append((g["materials"][p["material"]].get("name", ""), P, I))
    return out
def palier(k, t):
    if t == "orig":
        d = f"{V}/{k}/ORIGINALS"; return charger_monde(json.load(open(f"{d}/{k}_1k.gltf")), open(f"{d}/{k}.bin", "rb").read())
    d = f"{V}/{k}/SHARED/geo"; return charger_monde(json.load(open(f"{d}/{k}_{t}.gabarit.json")), open(f"{d}/{k}_{t}.bin", "rb").read())
def feuillage(nm, k): return ("leaves" in nm) or ("twigs" in nm) or (k in {"shrub_01", "shrub_02", "shrub_04", "pachira_aquatica_01"} and "bark" not in nm)
def aires(P, I): a = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); return 0.5 * np.linalg.norm(a, axis=1)
def trame(prims, boite, res=420):
    """3 vues : (x,y) face, (z,y) cote, (x,z) dessus -> images binaires (pixel plein si au moins un triangle le couvre)"""
    lo, hi = boite; out = {}
    for nom, (a, b) in {"face": (0, 1), "cote": (2, 1), "dessus": (0, 2)}.items():
        ext = max(hi[a] - lo[a], hi[b] - lo[b]); sc = res / ext; w = int((hi[a] - lo[a]) * sc) + 2; h = int((hi[b] - lo[b]) * sc) + 2
        im = Image.new("1", (w, h), 0); dr = ImageDraw.Draw(im)
        for _, P, I in prims:
            X = (P[:, a] - lo[a]) * sc; Y = (hi[b] - P[:, b]) * sc
            for tri in I: dr.polygon([(X[i], Y[i]) for i in tri], fill=1)
        out[nom] = np.asarray(im)
    return out
def rapport(k, paliers):
    ref = palier(k, "orig"); allp = np.concatenate([P for _, P, _ in ref]); boite = (allp.min(0) - 0.05, allp.max(0) + 0.05); res = {}
    for t in paliers:
        pr = palier(k, t) if t != "orig" else ref; tr = trame(pr, boite)
        if t == "orig": base = tr
        fol = sum(aires(P, I).sum() for nm, P, I in pr if feuillage(nm, k)); bois = sum(aires(P, I).sum() for nm, P, I in pr if not feuillage(nm, k))
        ntri = sum(len(I) for _, _, I in pr); pp = np.concatenate([P for _, P, I in pr if len(I)]); dim = pp.max(0) - pp.min(0)
        res[t] = {"triangles": int(ntri), "aire_feuillage_m2": round(float(fol), 3), "aire_bois_m2": round(float(bois), 3), "dim_serree": [round(float(x), 3) for x in dim], "tr": tr}
    for t in paliers:
        r = res[t]; tr = r.pop("tr"); r["couverture_vs_orig"] = {v: round(float(tr[v].sum() / max(1, base_[v].sum())), 3) for v in tr} if (base_ := res.get("orig_tr")) else None
    return res
if __name__ == "__main__":
    k = sys.argv[1]; ts = sys.argv[2:] or ["orig", "T0", "T1", "T2", "T3"]; ref = palier(k, "orig"); allp = np.concatenate([P for _, P, _ in ref]); boite = (allp.min(0) - 0.05, allp.max(0) + 0.05)
    base = None; rows = {}
    for t in ts:
        pr = ref if t == "orig" else palier(k, t); tr = trame(pr, boite)
        if base is None: base = tr
        fol = sum(aires(P, I).sum() for nm, P, I in pr if feuillage(nm, k)); ntri = sum(len(I) for _, _, I in pr); pp = np.concatenate([P for _, P, I in pr if len(I)]); dim = pp.max(0) - pp.min(0)
        rows[t] = {"tri": int(ntri), "aire_fol_m2": round(float(fol), 2), "dim": [round(float(x), 2) for x in dim], "couv": {v: round(float(tr[v].sum() / base[v].sum()), 3) for v in tr}}
        print(k, t, rows[t], flush=True)
