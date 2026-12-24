import json, os, random, re, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data") + "/"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labels

rng = random.Random(7)
P = json.load(open(T + "phrases.json", encoding="utf-8"))
phrases = sorted(set(P["phrases"]) | {
    "Non eliminare", "Não excluir", "നീക്കം ചെയ്യരുത്", "Не удалять", "हटाएं नहीं",
    "ഇല്ലാതാക്കുക", "Elimina", "हटाएं", "తొలగించు", "Удалить", "löschen nicht verwertbar"})
companies = [c for c in P["companies"]]
rng.shuffle(companies)
cut = int(len(companies) * 0.25)
test_companies, train_companies = companies[:cut], companies[cut:]

# synthetic companies built only from words of the TRAIN companies
w1 = sorted({c.split()[0] for c in train_companies})
w2 = sorted({c.split()[1] for c in train_companies})
w3 = sorted({c.split()[-1] for c in train_companies})
known = set(companies)
synthetic = set()
while len(synthetic) < 500:
    c = f"{rng.choice(w1)} {rng.choice(w2)} {rng.choice(w3)}"
    if c not in known:
        synthetic.add(c)
synthetic = sorted(synthetic)

# ---- group phrases by core; hold some cores out (never the ones we must fix) ----
def core_of(p):
    return re.split(r"\s+-\s+", re.sub(r"[()\[\]]", "", p.lower()).strip(" -"))[0].strip()

MUST_TRAIN = {"slet", "slett", "slette", "slettes", "hapus", "menghapus", "a elimina", "elimina",
              "silmek", "silme", "sil", "löschen nicht verwertbar", "nu elimina", "löschen",
              "ikke slette", "slet ikke", "apagar", "silmeyin"}
cores = collections.defaultdict(list)
for p in phrases:
    r = labels.lookup(p)
    if r in (None, "skip"):
        continue
    cores[core_of(p)].append(p)
lang_label = {c: labels.lookup(ps[0]) for c, ps in cores.items()}
heldout_cores = set()
for c in sorted(cores):
    r = rng.random()
    if not os.environ.get("ALL_PHRASES") and c not in MUST_TRAIN and lang_label[c][0] != "none" and r < 0.12:
        heldout_cores.add(c)

TOUGH = {"silme", "sil", "silmek", "apagar", "silmeyin"}   # confusable pairs: extra examples
NOISE = ["TEMP", "Archive", "QA", "TEST"]

def styled(ph):
    r = rng.random()
    return ph.upper() if r < .15 else ph.lower() if r < .30 else ph[:1].upper() + ph[1:] if r < .50 else ph

def make(ph, co):
    ph = styled(ph)
    if " - " in ph and rng.random() < 0.3:          # reason without separator
        ph = ph.replace(" - ", " ")
    f = rng.choices(range(9), [30, 20, 10, 10, 8, 8, 4, 4, 4])[0]
    if f == 0: s = f"{ph} {co}"
    elif f == 1: s = f"{co} - {ph}"
    elif f == 2: s = f"{ph} - {co}"
    elif f == 3: s = f"{co} {ph}"
    elif f == 4: s = f"({ph}) {co}"
    elif f == 5: s = f"{co} - ({ph})"
    elif f == 6: s = f"{co} - [{ph}]"
    elif f == 7: s = f"[{ph}] {co}"
    else: s = ph
    if rng.random() < 0.08:
        s = f"{rng.choice(NOISE)}{rng.choice([' - ', ' '])}{s}"
    return s

def rows_for(phs, cos, n):
    out = []
    for p in phs:
        lang, lab = labels.lookup(p)
        for _ in range(n):
            out.append({"text": make(p, rng.choice(cos)), "label": lab, "lang": lang, "core": core_of(p)})
    return out

train, test_phrase, test_company, hold_lang = [], [], [], []
for c, ps in cores.items():
    lang, lab = lang_label[c]
    if lang == "none":
        continue
    n = 24 if c == "silme" else 8 if c in TOUGH else 3 if c in MUST_TRAIN else 2
    if c in heldout_cores:
        test_phrase += rows_for(ps, train_companies + test_companies, 6)
    else:
        train += rows_for(ps, train_companies + synthetic, 6 * n)
        test_company += rows_for(ps, test_companies, 2)
# plain company names (+ noise prefix / punctuation) are Do Not Delete
plain = lambda c: rng.choice([c, c, f"{rng.choice(NOISE)} - {c}", f"({c})", c.upper()])
for c in train_companies + synthetic:
    for _ in range(2):
        train.append({"text": plain(c), "label": 0, "lang": "none", "core": ""})
for c in test_companies:
    for _ in range(3):
        test_company.append({"text": plain(c), "label": 0, "lang": "none", "core": ""})
rng.shuffle(train)
val = rng.sample(test_company, 300)

dump = lambda name, rows: open(T + name, "w", encoding="utf-8").write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
dump("train.jsonl", train); dump("val.jsonl", val)
dump("test_unseen_phrase.jsonl", test_phrase); dump("test_unseen_company.jsonl", test_company)
json.dump({"heldout_cores": sorted(heldout_cores), "test_companies": test_companies}, open(T + "split.json", "w", encoding="utf-8"), ensure_ascii=False)

cnt = lambda rows: dict(collections.Counter(r["label"] for r in rows))
print("train", len(train), cnt(train), "| val", len(val), "| unseen-phrase test", len(test_phrase), cnt(test_phrase), "| unseen-company test", len(test_company), cnt(test_company))
print("held-out phrases (cores):", sorted(heldout_cores))
print("train languages:", dict(collections.Counter(r["lang"] for r in train)))
print("\nexamples:"); [print("  ", r["label"], "|", r["text"]) for r in rng.sample(train, 18)]
