"""E11 : compile manifeste, fiches par espece, planche finale et rapport unique a partir des mesures reelles (aucune valeur inventee)."""
import json, os, csv, glob, shutil
from PIL import Image, ImageDraw, ImageFont
E = "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale"; os.chdir(E)
IDS = ["jacaranda_tree", "searsia_burchellii", "searsia_lucida", "pachira_aquatica_01", "shrub_01", "shrub_02", "shrub_04"]
VERS = ["PC_2K", "PC_1K", "PC_LIGHT", "ANDROID_2K", "ANDROID_1K", "ANDROID_LIGHT"]
D = json.load(open("DIAGNOSTIC_INITIAL.json")); SIL = json.load(open("mesures/silhouettes_face_vs_PC2K.json")); MULTI = json.load(open("mesures/MULTI_INSTANCES.json"))
RES = {"2K": "2K", "1K": "1K", "LIGHT": "512"}
man = []
for k in IDS:
    P = json.load(open(f"VEGETATION/{k}/SHARED/geo/PALIERS.json")); M = json.loads(open(f"mesures/{k}.log").read().split("RES ", 1)[1])["versions"]
    for v in VERS:
        fs = sorted(f for f in os.listdir(f"VEGETATION/{k}/{v}") if f.endswith(".gltf")); t = [f.split("_")[-1][:2] for f in fs]; res = RES[v.split("_")[1]]
        texd = f"VEGETATION/{k}/SHARED/tex/{res}"; vu = M[v]["vues"]; f1 = vu["1_face"]; far = vu["6_eloignee"]
        man.append({"arbre": k, "version": v, "plateforme": v.split("_")[0], "profil": v.split("_", 1)[1], "textures": res, "paliers_LOD": "+".join(t), "triangles_par_LOD": [P[x]["triangles"] for x in t],
            "materiaux_apres_fusion": P[t[1]]["primitives"], "scene": f"VEGETATION/{k}/{v}/{k}_{v}.tscn", "gltf": [f"VEGETATION/{k}/{v}/{x}" for x in fs], "dependances": [f"VEGETATION/{k}/SHARED/geo/{k}_{x}.bin" for x in t] + [f"{texd}/"],
            "taille_geometrie_Mo": round(sum(os.path.getsize(f"VEGETATION/{k}/SHARED/geo/{k}_{x}.bin") for x in t) / 1048576, 1), "taille_textures_disque_Mo": round(sum(os.path.getsize(f"{texd}/{x}") for x in os.listdir(texd)) / 1048576, 1),
            "distances_LOD_m": [round(x, 1) for x in M[v]["distances_LOD_m"]], "mesure_proche_sans_ombres": {"draw_calls": f1["sans_ombres"]["draw_calls"], "primitives": f1["sans_ombres"]["primitives"]},
            "mesure_proche_avec_ombres": {"draw_calls": f1["avec_ombres"]["draw_calls"], "primitives": f1["avec_ombres"]["primitives"]}, "mesure_eloigne": {"draw_calls": far["sans_ombres"]["draw_calls"], "primitives": far["sans_ombres"]["primitives"]},
            "mem_textures_Godot_MB_mesure": f1["avec_ombres"]["mem_textures_MB"], "silhouette_face_vs_PC2K": SIL[k][v]})
# statuts
def statut(r):
    a = r["silhouette_face_vs_PC2K"]; l0 = r["triangles_par_LOD"][0]
    if r["plateforme"] == "PC": return "VALIDÉ PC (rendu logiciel, hors FPS)"
    if r["arbre"] == "jacaranda_tree": return "À TESTER SUR APPAREIL (LOD0 %d k triangles, silhouette %.2f)" % (l0 // 1000, a)
    return "VALIDÉ sur critères mesurés, à tester sur appareil" if a >= 0.7 else "À CORRIGER (silhouette %.2f)" % a
for r in man: r["statut"] = statut(r)
FIN = {"jacaranda_tree": "ACCEPTÉ PC UNIQUEMENT", "searsia_burchellii": "ACCEPTÉ PC + ANDROID", "searsia_lucida": "ACCEPTÉ PC + ANDROID", "pachira_aquatica_01": "ACCEPTÉ PC + ANDROID", "shrub_01": "ACCEPTÉ PC + ANDROID", "shrub_02": "ACCEPTÉ PC + ANDROID", "shrub_04": "ACCEPTÉ PC + ANDROID"}
FACT = {  # facteurs de lourdeur tires des mesures (diagnostic initial, mesures Godot)
 "jacaranda_tree": ("Triangles de feuillage : 2,40 M sur 3,86 M (62 %), 116 084 petites feuilles de ~21 triangles", "Triangles de bois : 1,46 M (dont 1,23 M de petites branches), puis textures 2K (150 Mo non compressés mesurés)",
   "Feuilles simplifiées une à une (21 → ~10 triangles) au lieu d'être agrandies ; plafond d'agrandissement 1,5× en proche ; T0 porté à 1 M triangles ; fond noir de l'atlas corrigé.",
   "Au LOD3 la profondeur tombe à 17,4 m contre 19,2 m (-9 %). Android 2K/1K : LOD0 de 182 k triangles et silhouette de face à 0,52 de PC 2K, non validable sans appareil ; un seul jacaranda PC 2K proche = 3,7 M primitives avec ombres."),
 "searsia_burchellii": ("Triangles : 616 k répartis sur 9 surfaces, dont 61 812 feuilles de 2 triangles", "Draw calls : 9 surfaces d'origine (10 draw calls en PC T0, 2 dès T1)", "Fusion des matériaux identiques ; fond noir de l'atlas corrigé ; plafond d'agrandissement 2× en T1.", "Aucun défaut visuel relevé ; LIGHT à 1,11 de la surface de PC 2K en vue de face (feuilles de T1 un peu plus grandes)."),
 "searsia_lucida": ("Triangles : 377 k", "Draw calls : 21 surfaces d'origine (22 draw calls en PC T0, 2 dès T1)", "Fusion des matériaux ; fond noir de l'atlas corrigé.", "PC T0 garde 22 draw calls (structure d'origine conservée) ; Android 1K à 0,92 de silhouette."),
 "pachira_aquatica_01": ("Textures : 102 Mo mesurés en 2K pour un modèle de seulement 76 914 triangles", "Draw calls : 8 surfaces d'origine (9 en PC/Android 2K-1K, 3 dès T2)", "LOD0 des versions Android et LIGHT = original (déjà léger) ; T1/T2/T3 fusionnés.", "Aucun défaut visuel relevé ; au LOD3 (T3) l'épaisseur tombe à 0,69 m contre 1,00 m (-31 %) et la hauteur à 1,63 m contre 1,90 m (-14 %) : feuilles peu nombreuses, la silhouette change vite avec la distance."),
 "shrub_01": ("Triangles : 156 k sur une seule surface (1 736 pièces de ~72 triangles)", "Textures 2K : 54 Mo mesurés pour un petit arbuste", "Réduction par paliers ; plafonds d'agrandissement par palier.", "Android 1K à 0,91 de silhouette ; aucun défaut visuel relevé."),
 "shrub_02": ("Textures 2K : 54 Mo mesurés pour un modèle de 27 254 triangles", "Draw calls : 5 surfaces", "LOD0 des versions Android et LIGHT = original (déjà léger).", "Aucun défaut visuel relevé en proche ; aux LOD2/3 la hauteur passe de 1,70 m à 1,45 m puis 1,40 m (-15 % / -18 %) et la profondeur à 1,53 m au LOD3 (-33 %) : les pièces les plus hautes sont retirées par la sélection."),
 "shrub_04": ("Textures 2K : 54 Mo mesurés pour un modèle de 27 327 triangles", "Triangles : 27 k, 2 surfaces", "Réduction par paliers ; plafonds d'agrandissement par palier.", "Silhouette ≥ 0,94 sur toutes les versions ; aucun défaut visuel relevé.")}
for k in IDS:
    os.makedirs(f"VEGETATION/{k}/PREVIEWS", exist_ok=True); os.makedirs(f"VEGETATION/{k}/REPORT", exist_ok=True)
    for f in os.listdir(f"rendus/{k}"): shutil.copy(f"rendus/{k}/{f}", f"VEGETATION/{k}/PREVIEWS/{f}")
    f1, f2, corr, rest = FACT[k]
    json.dump({"arbre": k, "decision_finale": FIN[k], "facteur_principal": f1, "facteur_secondaire": f2, "corrections": corr, "problemes_restants": rest, "diagnostic_initial": D[k], "versions": [r for r in man if r["arbre"] == k]}, open(f"VEGETATION/{k}/REPORT/fiche_{k}.json", "w"), indent=1, ensure_ascii=False)
json.dump(man, open("MANIFESTE_E11.json", "w"), indent=1, ensure_ascii=False)
with open("MANIFESTE_E11.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["arbre", "version", "plateforme", "profil", "textures", "paliers", "triangles_par_LOD", "draw_calls_proche", "primitives_proche_hors_ombres", "mem_tex_MB_Godot", "geo_Mo", "tex_Mo_disque", "silhouette_vs_PC2K", "distances_LOD_m", "statut"])
    for r in man: w.writerow([r["arbre"], r["version"], r["plateforme"], r["profil"], r["textures"], r["paliers_LOD"], "/".join(map(str, r["triangles_par_LOD"])), r["mesure_proche_sans_ombres"]["draw_calls"], r["mesure_proche_sans_ombres"]["primitives"], r["mem_textures_Godot_MB_mesure"], r["taille_geometrie_Mo"], r["taille_textures_disque_Mo"], r["silhouette_face_vs_PC2K"], "/".join(map(str, r["distances_LOD_m"])), r["statut"]])
# planche finale
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; ft = ImageFont.truetype(F, 13); fb = ImageFont.truetype(F, 15)
cols = [("ORIG", "1_face", "Original (E10)"), ("PC_2K", "1_face", "PC 2K - vue générale"), ("PC_2K", "4_feuilles", "PC 2K - feuillage"), ("PC_1K", "5_moyenne", "PC 1K - distance moyenne"), ("ANDROID_1K", "1_face", "Android 1K"), ("ANDROID_LIGHT", "1_face", "Android LIGHT"), ("ANDROID_LIGHT", "4_feuilles", "Android LIGHT - feuillage")]
w, h, tw = 360, 203, 340; W = w * len(cols) + tw; H = (h + 4) * len(IDS) + 40; sh = Image.new("RGB", (W, H), (18, 18, 18)); d = ImageDraw.Draw(sh)
d.text((6, 8), "GTA BOMA - Végétation série 1 - planche finale E11 (Godot 4.7.2 Compatibility, rendu logiciel llvmpipe, même éclairage)", fill=(255, 255, 255), font=fb)
for j, c in enumerate(cols): d.text((tw + j * w + 6, 24), c[2], fill=(180, 220, 255), font=ft)
for i, k in enumerate(IDS):
    y = 40 + i * (h + 4); rs = {r["version"]: r for r in man if r["arbre"] == k}; k3 = lambda v: "/".join(f"{x // 1000}k" for x in rs[v]["triangles_par_LOD"])
    for j, (v, vue, _) in enumerate(cols):
        p = f"../E10_serie1_arbres/apercus/{k}_{vue}.jpg" if v == "ORIG" else f"rendus/{k}/{k}_{v}_{vue}.jpg"
        if os.path.exists(p): sh.paste(Image.open(p).resize((w, h), Image.LANCZOS), (tw + j * w, y))
    L = [k, FIN[k], f"original : {D[k]['triangles'] // 1000} k tris", f"PC 2K : LOD {k3('PC_2K')}", f"Android 1K : LOD {k3('ANDROID_1K')}", f"Android LIGHT : LOD {k3('ANDROID_LIGHT')}", f"draw calls proche PC/Android : {rs['PC_2K']['mesure_proche_sans_ombres']['draw_calls']}/{rs['ANDROID_1K']['mesure_proche_sans_ombres']['draw_calls']}"]
    for n, t in enumerate(L): d.text((6, y + 6 + n * 19), t, fill=(255, 220, 120) if n < 2 else (230, 230, 230), font=ft)
sh.save("PLANCHE_FINALE_E11.jpg", quality=88)
# tableau multi-instances
def mt(serie, profils):
    out = ["| Profil | N | Draw calls | Primitives (avec ombres) | Mémoire vidéo (Mo) | Temps CPU rendu (ms)* |", "|---|---|---|---|---|---|"]
    for p in profils:
        for r in MULTI:
            if r["serie"].startswith(serie) and r["profil"] == p and r["nombre"] in (1, 10, 100, 500): out.append(f"| {p} | {r['nombre']} | {r['draw_calls']} | {r['primitives']:,} | {r['mem_video_MB']} | {r['temps_cpu_rendu_ms']:.0f} |".replace(",", " "))
    return "\n".join(out)
t = ["| Arbre | Original (tris) | PC 2K LOD0/1/2 | Android 1K LOD0/1/2 | Android LIGHT LOD0/1/2 | Draw calls proche PC / Android | Décision |", "|---|---|---|---|---|---|---|"]
for k in IDS:
    rs = {r["version"]: r for r in man if r["arbre"] == k}; f = lambda v: " / ".join(f"{x:,}".replace(",", " ") for x in rs[v]["triangles_par_LOD"])
    t.append(f"| {k} | {D[k]['triangles']:,} | {f('PC_2K')} | {f('ANDROID_1K')} | {f('ANDROID_LIGHT')} | {rs['PC_2K']['mesure_proche_sans_ombres']['draw_calls']} / {rs['ANDROID_1K']['mesure_proche_sans_ombres']['draw_calls']} | {FIN[k]} |".replace(",", " "))
t = [x.replace(f"{D[k]['triangles']:,}", f"{D[k]['triangles']:,}".replace(",", " ")) if False else x for x in t]
fiches = "\n".join(f"### {k} — {FIN[k]}\n- Facteur principal : {FACT[k][0]}\n- Second facteur : {FACT[k][1]}\n- Corrections : {FACT[k][2]}\n- Problèmes restants : {FACT[k][3]}\n" for k in IDS)
sil = "| Arbre | " + " | ".join(VERS) + " |\n|---|" + "---|" * 6 + "\n" + "\n".join(f"| {k} | " + " | ".join(str(SIL[k][v]) for v in VERS) + " |" for k in IDS)
open("tableaux_rapport.json", "w").write(json.dumps({"synthese": "\n".join(t), "fiches": fiches, "silhouettes": sil, "multi_mixte_pc": mt("mixte", ["PC_2K", "PC_1K", "PC_LIGHT"]), "multi_mixte_android": mt("mixte", ["ANDROID_2K", "ANDROID_1K", "ANDROID_LIGHT"]), "multi_jac": mt("jacaranda", ["PC_2K", "ANDROID_1K"])}, ensure_ascii=False, indent=1))
print("compilé :", len(man), "versions")
