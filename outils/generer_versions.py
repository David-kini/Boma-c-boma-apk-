"""E11 : genere, pour chaque arbre, les 6 versions (glTF par palier + scene .tscn avec LOD) a partir des paliers partages SHARED/geo.
Usage : generer_versions.py [arbre ...]   (sans argument : les 7 arbres)"""
import json, os, re, sys
E11 = "/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale"; V = f"{E11}/VEGETATION"
IDS = ["jacaranda_tree", "searsia_burchellii", "searsia_lucida", "pachira_aquatica_01", "shrub_01", "shrub_02", "shrub_04"]
TAIL = json.load(open(f"{E11}/TAILLES_MODELES.json"))
# version -> (paliers, resolution textures, ombres par LOD, famille de distances)
VERS = {"PC_2K": (["T0", "T1", "T2"], "2K", [1, 1, 0], "std"), "PC_1K": (["T0", "T1", "T2"], "1K", [1, 1, 0], "std"), "PC_LIGHT": (["T1", "T2", "T3"], "512", [1, 0, 0], "light"),
        "ANDROID_2K": (["T1", "T2", "T3"], "2K", [1, 0, 0], "std"), "ANDROID_1K": (["T1", "T2", "T3"], "1K", [1, 0, 0], "std"), "ANDROID_LIGHT": (["T1", "T2", "T3"], "512", [0, 0, 0], "light")}
# modeles deja legers : l'original (T0) sert de LOD0 aux versions Android 2K/1K (une version reduite perdait ~40 % de la silhouette)
ANDROID_T0 = {"pachira_aquatica_01", "shrub_02"}
SUF = {"2K": "2k", "1K": "1k", "512": "512"}
def distances(fam, tail):
    if fam == "std": return [max(3 * tail, 12.0), max(8 * tail, 40.0)]
    return [max(2.1 * tail, 8.0), max(5 * tail, 25.0)]
def main(ids):
    for k in ids:
        tail = TAIL[k]["tail"]
        for ver, (tiers, res, omb, fam) in VERS.items():
            if ver in ("ANDROID_2K", "ANDROID_1K", "ANDROID_LIGHT", "PC_LIGHT") and k in ANDROID_T0: tiers = ["T0", "T2", "T3"]
            d = f"{V}/{k}/{ver}"; os.makedirs(d, exist_ok=True)
            for t in tiers:
                g = json.load(open(f"{V}/{k}/SHARED/geo/{k}_{t}.gabarit.json")); g["buffers"] = [{"uri": f"../SHARED/geo/{k}_{t}.bin", "byteLength": g["buffers"][0]["byteLength"]}]
                for im in g["images"]:
                    n = re.sub(r"_1k\.", f"_{SUF[res]}.", os.path.basename(im["uri"])); assert os.path.exists(f"{V}/{k}/SHARED/tex/{res}/{n}"), (k, res, n); im["uri"] = f"../SHARED/tex/{res}/{n}"
                json.dump(g, open(f"{d}/{k}_{t}.gltf", "w"))
            for f in os.listdir(d):
                if f.endswith(".gltf") and f.split("_")[-1][:2] not in tiers: os.remove(f"{d}/{f}")   # fichier genere par ce script, devenu inutile
            dist = distances(fam, tail)
            ext = ['[ext_resource type="Script" path="res://VEGETATION/arbre_lod.gd" id="1"]'] + [f'[ext_resource type="PackedScene" path="res://VEGETATION/{k}/{ver}/{k}_{t}.gltf" id="{i+2}"]' for i, t in enumerate(tiers)]
            nodes = "\n".join(f'[node name="LOD{i}" parent="." instance=ExtResource("{i+2}")]' for i in range(len(tiers)))
            open(f"{d}/{k}_{ver}.tscn", "w").write(f'[gd_scene load_steps={len(tiers)+2} format=3]\n\n' + "\n".join(ext) + f'\n\n[node name="{k}" type="Node3D"]\nscript = ExtResource("1")\nprofil = "{ver}"\n'
                f'distances = PackedFloat32Array({", ".join(str(round(x, 1)) for x in dist)})\nombres_par_lod = PackedInt32Array({", ".join(map(str, omb))})\ndistance_max = 0.0\n\n' + nodes + "\n")
        print(k, "ok")
if __name__ == "__main__": main(sys.argv[1:] or IDS)
