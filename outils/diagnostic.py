"""Diagnostic individuel du cout d'affichage de chaque modele (donnees du fichier ; les draw calls reels sont mesures ensuite dans Godot)."""
import json, os, sys, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
V = "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/VEGETATION"
IDS = ["jacaranda_tree", "searsia_burchellii", "searsia_lucida", "pachira_aquatica_01", "shrub_01", "shrub_02", "shrub_04"]
CT = {5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def acc(g, b, i):
    a = g["accessors"][i]; bv = g["bufferViews"][a["bufferView"]]; n = NC[a["type"]]; dt = np.dtype(CT[a["componentType"]])
    return np.frombuffer(b, dt, a["count"] * n, bv.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], n)
out = {}
for k in IDS:
    d = f"{V}/{k}/ORIGINALS"; g = json.load(open(f"{d}/{k}_1k.gltf")); b = open(f"{d}/{k}.bin", "rb").read()
    cls = {"feuillage": 0, "brindilles": 0, "bois_tronc": 0}; verts = 0; surf = 0; aire_f = 0.0; alpha_tris = 0; tris = 0; casters = 0
    for m in g["meshes"]:
        for p in m["primitives"]:
            mat = g["materials"][p["material"]]; nm = mat["name"]; idx = acc(g, b, p["indices"]).reshape(-1, 3); P = acc(g, b, p["attributes"]["POSITION"]).astype(np.float64)
            nt = len(idx); tris += nt; verts += len(P); surf += 1; casters += 1
            c = "feuillage" if ("leaves" in nm or k in ("shrub_01", "shrub_02", "shrub_04", "pachira_aquatica_01") and "bark" not in nm) else ("brindilles" if "twigs" in nm else "bois_tronc"); cls[c] += nt
            if c == "feuillage":
                aire_f += 0.5 * np.linalg.norm(np.cross(P[idx[:, 1]] - P[idx[:, 0]], P[idx[:, 2]] - P[idx[:, 0]]), axis=1).sum()
            if mat.get("alphaMode") in ("BLEND", "MASK"): alpha_tris += nt
    mn = np.min([g["accessors"][p["attributes"]["POSITION"]]["min"] for m in g["meshes"] for p in m["primitives"]], axis=0); mx = np.max([g["accessors"][p["attributes"]["POSITION"]]["max"] for m in g["meshes"] for p in m["primitives"]], axis=0)
    imgs = {}
    for i in g["images"]:
        im = Image.open(f"{d}/{i['uri']}"); imgs[i["uri"].split("/")[-1]] = list(im.size)
    px = sum(w * h for w, h in imgs.values())
    out[k] = {"triangles": tris, "sommets": verts, "meshes": len(g["meshes"]), "primitives_surfaces": surf, "materiaux": len(g["materials"]), "modes_alpha": sorted({m.get("alphaMode", "OPAQUE") for m in g["materials"]}),
              "triangles_par_classe": cls, "triangles_en_materiau_alpha": alpha_tris, "aire_feuillage_m2": round(float(aire_f), 1), "nb_textures": len(imgs), "textures": imgs,
              "memoire_textures_MB_non_compressee": round(px * 4 * 1.33 / 1e6, 1), "memoire_textures_MB_compressee_8bpp": round(px * 1 * 1.33 / 1e6, 1),
              "memoire_geometrie_MB_estimee": round((verts * 32 + tris * 12) / 1e6, 1), "surfaces_projetant_ombres": casters, "draw_calls_estimes_sans_LOD": surf}
    o = out[k]; print(k, tris, "tris |", {a: round(100 * c / tris) for a, c in cls.items()}, "% | surfaces", surf, "| tex", o["nb_textures"], o["memoire_textures_MB_compressee_8bpp"], "MB compr. /", o["memoire_textures_MB_non_compressee"], "MB non compr. | geom", o["memoire_geometrie_MB_estimee"], "MB")
json.dump(out, open("DIAGNOSTIC_INITIAL.json", "w"), indent=1)
