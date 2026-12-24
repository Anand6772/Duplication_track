import sys,re,json,os,collections;sys.stdout.reconfigure(encoding="utf-8")
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),"data")+"/"
clean=json.load(open(T+"clean_names.json",encoding="utf-8"))["clean"]
standalone=sorted({n for n in clean if len(n.split())==3 and all(w[0].isupper() for w in n.split())})
attached=["Summit Delta Properties","Golden Field Energy","Willow Compass Foods","Northstar Holdings","Maple Beacon Systems","Lakeside Bridge Systems","Orchid Bay Ventures","Silver Crest Partners","Alpine Voyager Systems","Blue River Technologies","Cedar Valley Services","Pioneer Tower Group","Coastal Canyon Properties","Prairie Cedar Group","Meridian Retail","Apex Financial","Evergreen Harbor Ltd","Harbor Bridge Fund","Granite Peak Logistics","Redwood Compass Group","Pioneer Tower Partners","Prairie Voyager Group","Ivory Garden Services","Meridian Stone Foundation"]
companies=sorted(set(standalone)|set(attached),key=lambda s:-len(s))
phr=collections.Counter(); nocomp=[]
for n in clean:
    m=n
    hit=next((c for c in companies if c in m),None)
    TC=r"[A-Z][a-z]+ [A-Z][a-z]+ [A-Z][a-z]+"
    if hit is None:
        t=re.search(TC+r"$",re.sub(r"[()\[\]]","",m)) or re.search(r"^"+TC,re.sub(r"[()\[\]]","",m))
        if t is None: nocomp.append(n); continue
        hit=t.group(); m=re.sub(r"[()\[\]]","",m)
    p=m.replace(hit," ")
    p=re.sub(r"\s+"," ",p).strip(" -–—,:;")
    p=re.sub(r"^[\s\-–—]+|[\s\-–—]+$","",p)
    phr[p]+=1
print("companies",len(companies),"| unique phrases",len(phr),"| names with no known company",len(nocomp))
print("\nno company found (sample):",nocomp[:15])
json.dump({"phrases":sorted(phr),"companies":companies,"standalone":standalone},open(T+"phrases.json","w",encoding="utf-8"),ensure_ascii=False,indent=0)
for p,c in sorted(phr.items(),key=lambda x:x[0].lower()): print(f"{c:3} | {p}")
