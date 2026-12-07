# Correction : pachira_aquatica_01 et shrub_02 -> versions ANDROID 2K/1K utilisent T0 (original, deja leger) en LOD0 au lieu de T1 (silhouette trop clairsemee mesuree : 60 % / 64 %)
import json,os,re
V="/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/VEGETATION"; T=json.load(open("/home/claude/V1_VEGETATION/experiences/E11_vegetation_finale/TAILLES_MODELES.json"))
for k in ["pachira_aquatica_01","shrub_02"]:
    tail=T[k]["tail"]
    for ver,res in [("ANDROID_2K","2K"),("ANDROID_1K","1K")]:
        d=f"{V}/{k}/{ver}"; g=json.load(open(f"{V}/{k}/SHARED/geo/{k}_T0.gabarit.json"))
        g["buffers"]=[{"uri":f"../SHARED/geo/{k}_T0.bin","byteLength":g["buffers"][0]["byteLength"]}]
        for im in g["images"]:
            b=os.path.basename(im["uri"]); im["uri"]=f"../SHARED/tex/{res}/"+re.sub(r"_1k\.","_%s."%res.lower(),b)
        json.dump(g,open(f"{d}/{k}_T0.gltf","w"))
        s=open(f"{d}/{k}_{ver}.tscn").read()
        s=s.replace(f"{k}_T1.gltf",f"{k}_T0.gltf",1)  # LOD0 : T1 -> T0 (palier suivant T2,T3 inchange)
        s=s.replace("distances = PackedFloat32Array(","distances = PackedFloat32Array(")
        open(f"{d}/{k}_{ver}.tscn","w").write(s)
        os.remove(f"{d}/{k}_T1.gltf")  # fichier genere par moi, devenu inutilise
