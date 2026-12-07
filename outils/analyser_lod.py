"""Analyse des resultats du test LOD en mouvement (resultats_lod.json). Aucune valeur inventee : tout vient des mesures du test."""
import json, sys, math
def lod_mesure(prims, tris):
    # LOD "dominant" d'un echantillon : palier dont le nombre de triangles est le plus proche (pendant un fondu, deux LOD sont rendus : on le signale)
    best = min(range(len(tris)), key=lambda k: abs(prims - tris[k]))
    return best
def analyser(res):
    out = {}
    for cle, r in res.items():
        if r.get("exclu"): out[cle] = {"exclu": True, "refus_ok": r["instancier_renvoie_null"]}; continue
        a, p = cle.split("|"); tris = r["triangles_par_lod"][:r["nombre_lod"]]; d0, d1 = r["distances_LOD"]; o = {}
        app, ret = r["approche"], r["eloignement"]
        # 1) disparition : aire nulle dans un balayage
        series = app + ret + r["lateral"] + r["orbite"]["proche"] + r["orbite"]["moyenne"]
        o["pas_sans_pixel"] = sum(1 for s in series if s["bw"] == 0)   # arbre sous le pixel (loin) : normal
        o["disparitions_soudaines"] = sum(1 for sr_ in (app, ret) for i in range(1, len(sr_)) if sr_[i]["bw"] == 0 and sr_[i - 1]["bw"] >= 3)
        # 2) saut de silhouette entre deux pas : largeur/hauteur de la boite englobante x distance (constante si la forme ne change pas) ; seulement si >= 24 px
        def sauts(serie):
            res_ = []
            for i in range(1, len(serie)):
                for cle_, nom in (("bw", "largeur"), ("bh", "hauteur")):
                    x0, x1 = serie[i - 1][cle_], serie[i][cle_]
                    if x0 >= 24 and x1 >= 24: res_.append((abs(math.log((x1 * serie[i]["d"]) / (x0 * serie[i - 1]["d"]))), serie[i]["d"], nom))
            return res_
        sa = sauts(app); sr = sauts(ret)
        o["saut_max_approche_pct"] = round((math.exp(max([s[0] for s in sa] or [0])) - 1) * 100, 1); o["saut_max_eloignement_pct"] = round((math.exp(max([s[0] for s in sr] or [0])) - 1) * 100, 1)
        o["saut_max_a_distance_m"] = max(sa, key=lambda s: s[0])[1] if sa else None; o["pas_mesurables_(>=24px)"] = len(sa) // 2
        # 3) scintillement : difference d'image entre deux rendus successifs d'une scene immobile
        o["diff_statique_max_pct"] = round(100 * max(s.get("diff_statique", 0) for s in app + ret), 3)
        # 4) transitions : distance ou le nombre de primitives rendues change (fondu = deux LOD rendus), comparee a la distance configuree
        trans = {}
        for k in range(len(tris) - 1):
            dk = [d0, d1][k]; far = [s["prims"] for s in app if s["d"] > dk * 1.5]; near = [s["prims"] for s in app if dk * 0.5 < s["d"] < dk * 0.75]
            if not far or not near: trans[f"LOD{k+1}->LOD{k}"] = {"configuree_m": round(dk, 1), "mesuree_m": None}; continue
            pf = sorted(far)[len(far) // 2]; pn = sorted(near)[len(near) // 2]; seuil = (pf + pn) / 2
            cross = [s["d"] for s in app if dk * 0.5 < s["d"] < dk * 1.6 and s["prims"] >= seuil]
            trans[f"LOD{k+1}->LOD{k}"] = {"configuree_m": round(dk, 1), "mesuree_m": round(max(cross), 1) if cross else None, "primitives_loin": pf, "primitives_pres": pn}
        o["transitions"] = trans
        # 5) sens aller/retour : memes primitives aux memes distances
        ecart = max(abs(x["prims"] - y["prims"]) / max(1, x["prims"]) for x, y in zip(app, reversed(ret))); o["ecart_max_aller_retour_pct"] = round(100 * ecart, 2)
        # 6) rotation camera sur place : retour identique
        rot = r["rotation_sur_place"]; o["rotation_retour_ecart_aire_pct"] = round(100 * abs(rot[0]["aire"] - rot[-1]["aire"]) / max(1, rot[0]["aire"]), 2)
        # 7) orbite : variation de l'aire (la forme change avec l'angle : information, pas un defaut)
        for n in ("proche", "moyenne"):
            ai = [s["aire"] for s in r["orbite"][n]]; o[f"orbite_{n}_aire_min_max"] = [min(ai), max(ai)]
        o["transparence_non_opaque"] = r["transparence_non_opaque"]; o["textures_px"] = r["textures_px"]; o["gltf_par_lod"] = r["gltf_par_lod"][:r["nombre_lod"]]; o["triangles_par_lod"] = tris
        o["bascule_profil"] = r["bascule_profil"]; o["captures"] = r["captures_transition"]
        out[cle] = o
    return out
if __name__ == "__main__":
    res = json.load(open(sys.argv[1])); an = analyser(res); json.dump(an, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    for k, v in an.items():
        if v.get("exclu"): print(k, "EXCLU, refus", v["refus_ok"]); continue
        print(k, "disp soudaines", v["disparitions_soudaines"], "sous-pixel", v["pas_sans_pixel"], "saut max app/ret %", v["saut_max_approche_pct"], v["saut_max_eloignement_pct"], "@", v["saut_max_a_distance_m"], "m | scintill %", v["diff_statique_max_pct"], "| aller/retour %", v["ecart_max_aller_retour_pct"], "| rot %", v["rotation_retour_ecart_aire_pct"], "| trans", v["transitions"], "| bascule", {kk: vv for kk, vv in v["bascule_profil"].items() if kk in ("position_conservee", "rotation_conservee", "echelle_conservee", "ratio_aire")})
