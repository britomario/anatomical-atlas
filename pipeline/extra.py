# Structures the 3D model lacks: named by TA2, described from the sources, shown without geometry.
# slug: ta2, la, pt, en, parent, regions, system, anchor (nearest structure in the model)
def _x(ta2,la,pt,en,parent,regions,system,anchor,syn=()): return dict(ta2=ta2,la=la,pt=pt,en=en,parent=parent,regions=regions,system=system,anchor=anchor,syn=list(syn))
EXTRA={
'recurrent-laryngeal-nerve':_x(6344,'Nervus laryngeus recurrens','Nervo laríngeo recorrente','Recurrent laryngeal nerve','vagus-nerve',['neck','mediast'],'nervous','vagus-nerve',['recurrent nerve']),
'superior-laryngeal-nerve':_x(6339,'Nervus laryngeus superior','Nervo laríngeo superior','Superior laryngeal nerve','vagus-nerve',['neck'],'nervous','vagus-nerve'),
'phrenic-nerve':_x(6380,'Nervus phrenicus','Nervo frênico','Phrenic nerve','spinal-nerves',['neck','mediast'],'nervous','diaphragm'),
'cervical-plexus':_x(6374,'Plexus cervicalis','Plexo cervical','Cervical plexus','spinal-nerves',['neck'],'nervous','scalenus-medius-muscle'),
'ansa-cervicalis':_x(6376,'Ansa cervicalis','Alça cervical','Ansa cervicalis','spinal-nerves',['neck'],'nervous','internal-jugular-vein'),
'greater-occipital-nerve':_x(6366,'Nervus occipitalis major','Nervo occipital maior','Greater occipital nerve','spinal-nerves',['neck','skull'],'nervous','trapezius-muscle'),
'great-auricular-nerve':_x(6385,'Nervus auricularis magnus','Nervo auricular magno','Great auricular nerve','spinal-nerves',['neck','ear'],'nervous','sternocleidomastoid-muscle'),
'inferior-gluteal-nerve':_x(6544,'Nervus gluteus inferior','Nervo glúteo inferior','Inferior gluteal nerve','sacral-plexus',['hip'],'nervous','inferior-gluteal-artery'),
'thoracic-duct':_x(5137,'Ductus thoracicus','Ducto torácico','Thoracic duct',None,['mediast','abdomen'],'cardiovascular','azygos-vein'),
'vagina':_x(3523,'Vagina','Vagina','Vagina',None,['pelvis'],'genital','cervix-of-uterus'),
'common-hepatic-duct':_x(3092,'Ductus hepaticus communis','Ducto hepático comum','Common hepatic duct','extrahepatic-bile-ducts',['abdomen'],'digestive','bile-duct'),
'cystic-duct':_x(3101,'Ductus cysticus','Ducto cístico','Cystic duct','extrahepatic-bile-ducts',['abdomen'],'digestive','gallbladder'),
'superior-thyroid-artery':_x(4370,'Arteria thyreoidea superior','Artéria tireóidea superior','Superior thyroid artery','external-carotid-artery',['neck'],'cardiovascular','external-carotid-artery'),
'lingual-artery':_x(4383,'Arteria lingualis','Artéria lingual','Lingual artery','external-carotid-artery',['neck','mouth'],'cardiovascular','external-carotid-artery'),
'posterior-interosseous-artery':_x(4665,'Arteria interossea posterior','Artéria interóssea posterior','Posterior interosseous artery','common-interosseous-artery',['forearm'],'cardiovascular','posterior-interosseous-nerve-of-forearm'),
'patellar-ligament':_x(2622,'Ligamentum patellae','Ligamento da patela','Patellar ligament','quadriceps-femoris-muscle',['knee'],'muscular','patella',['patellar tendon']),
}

# Parts of the open heart: geometry of their own in the layer heart-in (tools/inside.py), drawn only while the heart is explored from within.
def _i(ta2,la,pt,en,parent,system='cardiovascular',layer='heart',flags=(),syn=(),**k): return dict(ta2=ta2,la=la,pt=pt,en=en,parent=parent,regions=['mediast'],system=system,anchor=None,layer=layer,flags=list(flags),syn=list(syn),**k)
_R,_L=' of right atrioventricular valve',' of left atrioventricular valve'
EXTRA|={
'conducting-system-of-heart':_i(3952,'Complexus stimulans cordis','Sistema de condução do coração','Conducting system of heart','heart',layer=None,kind='group'),
'sinu-atrial-node':_i(3953,'Nodus sinuatrialis','Nó sinoatrial','Sinu-atrial node','conducting-system-of-heart',flags=['schematic'],syn=['sinoatrial node','sinus node','SA node']),
'atrioventricular-node':_i(3954,'Nodus atrioventricularis','Nó atrioventricular','Atrioventricular node','conducting-system-of-heart',flags=['schematic'],syn=['AV node']),
'atrioventricular-bundle':_i(3955,'Fasciculus atrioventricularis','Fascículo atrioventricular','Atrioventricular bundle','conducting-system-of-heart',flags=['schematic'],syn=['bundle of His']),
'right-bundle-branch':_i(3956,'Crus dextrum fasciculi atrioventricularis','Ramo direito do fascículo atrioventricular','Right bundle branch','conducting-system-of-heart',flags=['schematic'],syn=['right bundle']),
'left-bundle-branch':_i(3957,'Crus sinistrum fasciculi atrioventricularis','Ramo esquerdo do fascículo atrioventricular','Left bundle branch','conducting-system-of-heart',flags=['schematic'],syn=['left bundle']),
'subendocardial-branches':_i(3961,'Rami subendocardiales','Ramos subendocárdicos','Subendocardial branches','conducting-system-of-heart',flags=['schematic'],syn=['Purkinje fibers']),
'myocardium':_i(3950,'Myocardium','Miocárdio','Myocardium','heart',spans=['right-atrium','left-atrium','right-ventricle','left-ventricle','interatrial-septum','interventricular-septum']),
'interatrial-septum':_i(3964,'Septum interatriale','Septo interatrial','Interatrial septum','heart',flags=['split-geometry'],syn=['atrial septum']),
'interventricular-septum':_i(3970,'Septum interventriculare','Septo interventricular','Interventricular septum','heart',flags=['split-geometry'],syn=['ventricular septum']),
'superior-leaflet-of-right-atrioventricular-valve':_i(3984,'Cuspis superior valvae atrioventricularis dextrae','Cúspide superior da valva atrioventricular direita','Superior leaflet'+_R,'right-atrioventricular-valve',flags=['schematic'],syn=['anterior cusp']),
'anterior-leaflet-of-left-atrioventricular-valve':_i(3989,'Cuspis anterior valvae atrioventricularis sinistrae','Cúspide anterior da valva atrioventricular esquerda','Anterior leaflet'+_L,'left-atrioventricular-valve',flags=['schematic'],syn=['anterior leaflet']),
'chordae-tendineae-of-right-atrioventricular-valve':_i(4047,'Chordae tendineae valvae atrioventricularis dextrae','Cordas tendíneas da valva atrioventricular direita','Chordae tendineae'+_R,'right-ventricle',flags=['partly-schematic','split-geometry'],syn=['chordae tendineae']),
'chordae-tendineae-of-left-atrioventricular-valve':_i(4069,'Chordae tendineae valvae atrioventricularis sinistrae','Cordas tendíneas da valva atrioventricular esquerda','Chordae tendineae'+_L,'left-ventricle',flags=['partly-schematic','split-geometry'],syn=['chordae tendineae']),
'superior-papillary-muscle-of-left-ventricle':_i(4067,'Musculus papillaris superior ventriculi sinistri','Músculo papilar superior do ventrículo esquerdo','Superior papillary muscle of left ventricle','left-ventricle',flags=['schematic'],syn=['anterolateral papillary muscle']),
'right-marginal-branch-of-right-coronary-artery':_i(4137,'Ramus marginalis dexter arteriae coronariae dextrae','Ramo marginal direito da artéria coronária direita','Right marginal branch of right coronary artery','right-coronary-artery',layer='artery',flags=['split-geometry'],syn=['right marginal artery']),
'inferior-interventricular-artery':_i(4138,'Arteria interventricularis inferior','Artéria interventricular inferior','Inferior interventricular artery','right-coronary-artery',layer='artery',flags=['schematic'],syn=['posterior interventricular artery','posterior descending artery']),
'cardiac-plexus':_i(6688,'Plexus cardiacus','Plexo cardíaco','Cardiac plexus','autonomic-division-of-peripheral-nervous-system','nervous','nerve',flags=['schematic']),
'pericardium':_i(3341,'Pericardium','Pericárdio','Pericardium',None,flags=['schematic']),
}

# Parts of the open brain: geometry of their own in the layer brain-in (tools/inside_brain.py), drawn only while the brain is explored from within.
def _b(ta2,la,pt,en,parent,flags=(),syn=()): return dict(ta2=ta2,la=la,pt=pt,en=en,parent=parent,regions=['brain'],system='nervous',anchor=None,layer='cns',flags=list(flags),syn=list(syn))
EXTRA|={
'subthalamic-nucleus':_b(5709,'Nucleus subthalamicus','Núcleo subtalâmico','Subthalamic nucleus','diencephalon',['schematic'],['corpus subthalamicum','nucleus of Luys']),
'claustrum':_b(5535,'Claustrum','Claustro','Claustrum','telencephalon',['schematic']),
'internal-capsule':_b(5576,'Capsula interna','Cápsula interna','Internal capsule','white-matter-of-telencephalon'),
'external-capsule':_b(5588,'Capsula externa','Cápsula externa','External capsule','white-matter-of-telencephalon',['schematic'],['capsula externa']),
'extreme-capsule':_b(5589,'Capsula extrema','Cápsula extrema','Extreme capsule','white-matter-of-telencephalon',['schematic'],['capsula extrema']),
'dentate-gyrus':_b(5521,'Gyrus dentatus','Giro denteado','Dentate gyrus','hippocampus',['schematic'],['fascia dentata hippocampi','gyrus dentatus']),
'vermis-of-cerebellum':_b(5819,'Vermis cerebelli','Verme do cerebelo','Vermis of cerebellum','cerebellum',[],['vermis']),
'dentate-nucleus':_b(5836,'Nucleus dentatus','Núcleo denteado','Dentate nucleus','cerebellum',['schematic'],['nucleus dentatus']),
'middle-cerebellar-peduncle':_b(5848,'Pedunculus cerebellaris medius','Pedúnculo cerebelar médio','Middle cerebellar peduncle','cerebellum',['partly-schematic'],['brachium pontis','middle peduncle']),
}
# The mesh that the source model calls "Lentiform nucleus" is the internal capsule (brain/capsule.py, rename_capsule.py): what was measured on it belongs to the capsule, and the nucleus is shown by its two parts.
MESH_OF={'lentiform-nucleus':('internal-capsule',['putamen','globus-pallidus'])}
# Known parts of the brain that the atlas had to complete for the exploration from within.
MORE_FLAGS={'cingulate-gyrus':['completed-inside']}
# Parts of the leg (tools/inside_leg.py): the septa get a thickness there, two arteries the place that the sources give them.
MORE_FLAGS|={**{f'{x}-intermuscular-septum-of-leg':['completed-inside'] for x in('anterior','posterior','transverse')},'anterior-tibial-artery':['moved-inside'],'fibular-artery':['moved-inside']}
# Parts of the thigh (tools/inside_thigh.py): the fascia and the septa get a thickness there; the septa, three nerves and the perforating arteries, the place that the sources give them.
MORE_FLAGS|={'fascia-lata':['completed-inside'],**{f'{x}-femoral-intermuscular-septum':['completed-inside','moved-inside'] for x in('lateral','medial')},**{x:['moved-inside'] for x in('femoral-nerve','saphenous-nerve','sciatic-nerve','perforating-femoral-arteries')}}
# Layers of the femur: geometry of their own in the layer femur-in (tools/inside_femur.py), drawn only while the bone is explored from within. The cavity is shown by the marrow that fills it.
def _f(ta2,la,pt,en,flags=('schematic',),**k): return dict(ta2=ta2,la=la,pt=pt,en=en,parent='femur',regions=['thigh','hip','knee'],system='skeletal',anchor=None,layer='bone',flags=list(flags),**k)
EXTRA|={
'compact-bone':_f(379,'Substantia compacta','Osso compacto','Compact bone',['partly-schematic']),
'spongy-bone':_f(380,'Substantia spongiosa','Osso esponjoso','Spongy bone'),
'articular-cartilage':_f(382,'Cartilago articularis','Cartilagem articular','Articular cartilage',['partly-schematic']),
'periosteum':_f(384,'Periosteum','Periósteo','Periosteum'),
'medullary-cavity':_f(386,'Cavitas medullaris ossis','Cavidade medular','Medullary cavity',spans=['yellow-bone-marrow']),
'endosteum':_f(387,'Endosteum','Endósteo','Endosteum'),
'yellow-bone-marrow':_f(389,'Medulla flava ossis','Medula óssea amarela','Yellow bone marrow'),
'epiphysial-line':_f(396,'Linea epiphysialis','Linha epifisial','Epiphysial line'),
}
