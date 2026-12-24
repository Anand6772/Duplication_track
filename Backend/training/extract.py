import sys,re,collections,json,os;sys.stdout.reconfigure(encoding="utf-8")
from openpyxl import load_workbook
P1, P0 = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
def load(p):
    ws=load_workbook(p,read_only=True).active
    return [(str(r[5] or "").strip(),str(r[6] or "").strip()) for r in ws.iter_rows(min_row=2,values_only=True)]
rows=load(P1)+load(P0)
names=list(dict.fromkeys(n for _,n in rows if n))
PREFIX=re.compile(r"^(temp|archive|qa|test)\b[\s-]*",re.I)
clean=list(dict.fromkeys(PREFIX.sub("",n).strip() for n in names))
# company pool: 3-word capitalised names that stand alone
pool=sorted({n for n in clean if len(n.split())==3 and all(w[0].isupper() for w in n.split())}|{n for n in clean if len(n.split())==2 and all(w[0].isupper() for w in n.split()) and n.split()[-1] in {"Ltd","Group","Fund"}})
print("standalone company names:",len(pool));print(pool[:60])
# also companies appearing as suffix/prefix of phrase names: take last 3 words / first 3 words that are capitalised and repeat often
cnt=collections.Counter()
for n in clean:
    w=re.split(r"\s+",re.sub(r"[()\[\]]","",n))
    for k in (2,3):
        cnt[" ".join(w[-k:])]+=1; cnt[" ".join(w[:k])]+=1
common=[(s,c) for s,c in cnt.most_common(120) if c>=6 and all(x[0].isupper() for x in s.split() if x not in "-")]
print("\nfrequent capitalised head/tail sequences:",common[:60])
json.dump({"clean":clean},open(T+"clean_names.json","w",encoding="utf-8"),ensure_ascii=False)
print("\nunique names total",len(names),"unique after removing prefixes",len(clean))
