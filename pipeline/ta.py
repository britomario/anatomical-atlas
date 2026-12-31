import json,re,sys
O=json.load(open('work/ta2_official.json'))
for q in sys.argv[1:]:
    print('##',q)
    if re.fullmatch(r'\d+-\d+',q):
        a,b=map(int,q.split('-')); rows=[(i,O[str(i)]) for i in range(a,b+1) if str(i) in O]
    else: rows=[(int(i),r) for i,r in O.items() if re.search(q,' ; '.join([r['la'],r['laSyn'],r['uk'],r['us'],r['enSyn'],r['other']]),re.I)]
    for i,r in rows[:40]: print(i,r['la'],'|',r['uk'],('|| '+r['laSyn']+' / '+r['enSyn']+' / '+r['other']) if (r['laSyn'] or r['enSyn'] or r['other']) else '')
