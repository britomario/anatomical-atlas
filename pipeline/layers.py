"""Layer and material assignment for every usable mesh."""
import re
MAT = {n:i for i,n in enumerate("bone cartilage suture enamel root muscle tendon fascia ligament capsule artery vein partery pvein myocardium valve nerve cortex white nucleus cerebellum brainstem csf dura sclera clear iris gland mucosa intestine liver kidney spleen lung airway bile bladder peritoneum lymph skin nail gonad uterus stomach pancreas fat pleura tongue erectile cut conduction valve-scheme myocardium-scheme nerve-scheme pericardium artery-scheme thalamus striatum pallidum amygdala hippocampus limbic commissure fornix internal-capsule vermis choroid red-nucleus claustrum-scheme capsule-scheme subthalamic-scheme dentate-gyrus-scheme dentate-nucleus-scheme peduncle-scheme limbic-scheme peduncle".split())}
SKIP = re.compile(r"bursa|sheath|Axis of eyeball|axis of eyeball|Equator|Meridians|^\?|Hairs|hairs|Eyelashes|arch of foot|Interpeduncular fossa|Anterior segment of eyeball|Posterior segment of eyeball|Triradiate|Cruciform|^Nucleus pulposus|Lymph node$|Frenula|Inferior vein of left ventricle \(", re.I)
def classify(key, r):
    f, n, path = key.split("|")[0], r["name"], r["path"]
    if SKIP.search(n): return None
    low = n.lower()
    if f.startswith("Regions"): return "skin"
    if f.startswith("Skeletal"): return "bone"
    if f.startswith("Joints"): return "joint"
    if f.startswith("Muscular"):
        if any("Fasciae" in p or "fascia" in p.lower() for p in path[:4]) or "fascia" in low and "tensor" not in low: return "fascia"
        return "muscle"
    if f.startswith("Lymphoid"): return "lymph"
    if f.startswith("Nervous"):
        if any(p in ("Eye","Ear","Eyeball","Sense organs","Lacrimal apparatus","Accessory visual structures") for p in path): return "sense"
        if any(p in ("Peripheral nervous system",) for p in path) or "nerve" in low and "nucleus" not in low: return "nerve"
        return "cns"
    if f.startswith("Cardio"):
        if any(p in ("Heart","Valvular complex of heart","Root of aorta","Root of pulmonary trunk","Aortic valve","Pulmonary valve") for p in path) and "Venous system" not in path and not any(m in r["mats"] for m in ("Artery","Vein","Pulmonary artery")): return "heart"
        return "vein" if ("Venous system" in path or any(m in r["mats"] for m in ("Vein","Pulmonary vein"))) else "artery"
    if f.startswith("Visceral"):
        p = " ".join(path) + " " + n
        if "Urinary" in p: return "urinary"
        if "enital" in p: return "repro"
        if "Endocrine" in p: return "endocrine"
        if "Respiratory" in p or n == "Pleura": return "respiratory"
        return "digestive"
def material(layer, name, m):
    low, ml = name.lower(), m.lower()
    if layer == "skin": return "nail" if "Nail" in m else "skin"
    if "teeth-roots" in ml: return "root"
    if "teeth" in ml or "dentine" in ml: return "enamel"
    if "suture" in ml: return "suture" if layer == "bone" else "cartilage"
    if layer == "bone": return "cartilage" if "cartilage" in ml else "bone"
    if layer == "joint": return {"Ligament":"ligament","Articular capsule":"capsule","Cartilage":"cartilage","Fat":"fat"}.get(m, "ligament")
    if layer == "muscle": return "tendon" if m in ("Tendon","Ligament.001","Fascia","Articular capsule.001") or (m=="Trapezius" and "tract" in low) else ("cartilage" if "Cartilage" in m else "muscle")
    if layer == "fascia": return "fascia"
    if layer == "lymph": return {"Gland":"gland","Organ":"spleen"}.get(m, "lymph")
    if layer == "heart": return "valve" if ("Ligament" in m or "Cartilage" in m) else "myocardium"
    if layer == "artery": return "partery" if "Pulmonary" in m else "artery"
    if layer == "vein": return "pvein" if "Pulmonary" in m else "vein"
    if layer == "nerve": return "nerve"
    if layer == "cns":
        if "Cartilage" in m or "Fascia" in m: return "dura"
        if m == "LCR": return "csf"
        if m == "Cerebellum": return "cerebellum"
        if "Nucleus" in m: return "nucleus"
        if m == "White matter" or m == "Brain-Inner": return "white"
        if "Artery" in m: return "artery"
        if any(k in low for k in ("medulla obl","pons","midbrain","pyramid of","olive","peduncle","colliculus")): return "brainstem"
        return "cortex"
    if layer == "sense":
        if m == "Eye": return "sclera"
        if m == "Cornea": return "clear"
        if m == "Iris": return "iris"
        if m == "Gland": return "gland"
        if "Bone" in m: return "bone"
        if m == "Mucosa": return "mucosa"
        return "ligament"
    if layer == "digestive":
        for k,v in (("liver","liver"),("stomach","stomach"),("pancrea","pancreas"),("gallbl","bile"),("bile duct","bile"),("tongue","tongue"),("oment","peritoneum"),("mesocolon","peritoneum"),("meso-app","peritoneum"),("gland","gland"),("taenia","ligament"),("oesophagus","mucosa"),("pharyn","mucosa"),("gingiva","mucosa"),("palate","mucosa")):
            if k in low: return v
        return "intestine" if m == "Intestine" else ("gland" if m in ("Gland","Ductus") else "mucosa")
    if layer == "respiratory":
        if "lobe of" in low: return "lung"
        if n_is(low,"pleura"): return "pleura"
        return "cartilage" if "epiglottis" in low else ("mucosa" if "mucosa" in low else "airway")
    if layer == "urinary": return "kidney" if low == "kidney" else "bladder"
    if layer == "repro": return "gonad" if ("testis" in low or "epidid" in low) else ("erectile" if "penis" in low else "gland")
    if layer == "endocrine": return "gland"
    return "bone"
def n_is(a,b): return a == b
# edge = target mean edge (cm) for subdivision, err = simplification error (cm)
Q = dict(skin=(1.0,.022,2,.5), bone=(.34,.013,2,.6), joint=(.32,.018,2,.3), fascia=(1.1,.04,1,0), muscle=(.8,.030,1,0), lymph=(.25,.014,1,0), sense=(.13,.005,1,0), nerve=(.5,.011,1,0), cns=(.4,.018,1,.35),
         heart=(.4,.012,1,0), artery=(.42,.012,1,0), vein=(.5,.014,1,0), digestive=(.6,.018,1,0), respiratory=(.5,.016,1,0), urinary=(.4,.012,1,0), repro=(.35,.010,2,0), endocrine=(.3,.010,1,0))
