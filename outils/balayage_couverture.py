"""Essais hors production : fabrique un palier avec des options, mesure couverture/emprise/triangles (n'ecrit rien dans VEGETATION)."""
import sys, json, numpy as np
sys.path.insert(0, "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/outils")
import paliers as PL, couverture as C
def essai(k, tier, opt, cible=None, base_cache={}):
    PL.OPT[(k, tier)] = opt
    if k not in base_cache:
        ref = C.palier(k, "orig"); allp = np.concatenate([P for _, P, _ in ref]); boite = (allp.min(0) - 0.05, allp.max(0) + 0.05); base_cache[k] = (boite, C.trame(ref, boite))
    boite, base = base_cache[k]
    g, prims, lam = PL.fabriquer(k, tier, cible=cible)
    fus = PL.fusion(g, prims) if tier > 0 else None
    pr = [("", np.asarray(a["POSITION"][0], float), np.asarray(T)) for a, T in fus.values()]
    tr = C.trame(pr, boite); ntri = sum(len(I) for _, _, I in pr); pp = np.concatenate([P[np.unique(I)] for _, P, I in pr]); dim = pp.max(0) - pp.min(0)
    return {"lam": round(lam, 4), "tri": int(ntri), "dim": [round(float(x), 2) for x in dim], "couv": {v: round(float(tr[v].sum() / base[v].sum()), 3) for v in tr}}
if __name__ == "__main__":
    k = sys.argv[1]; tier = int(sys.argv[2]); opt = json.loads(sys.argv[3]); cible = int(sys.argv[4]) if len(sys.argv) > 4 else None
    if "predec" in opt: opt["predec"] = {a: b for a, b in opt["predec"].items()}
    print(k, "T%d" % tier, opt, essai(k, tier, opt, cible), flush=True)
