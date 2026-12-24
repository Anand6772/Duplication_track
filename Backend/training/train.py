import argparse, json, os, random, sys, time, collections
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

sys.stdout.reconfigure(encoding="utf-8")
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data") + "/"
ap = argparse.ArgumentParser()
ap.add_argument("--exclude-langs", default="")
ap.add_argument("--epochs", type=int, default=3)
ap.add_argument("--out", required=True)
ap.add_argument("--max-steps", type=int, default=0)
ap.add_argument("--lr", type=float, default=3e-5)
ap.add_argument("--freeze-layers", type=int, default=6)
ap.add_argument("--sample", type=int, default=3000)
ap.add_argument("--threads", type=int, default=4)
a = ap.parse_args()
exclude = {x for x in a.exclude_langs.split(",") if x}
torch.manual_seed(0); random.seed(0)
torch.set_num_threads(a.threads)

load = lambda n: [json.loads(l) for l in open(T + n, encoding="utf-8") if l.strip()]
train = [r for r in load("train.jsonl") if r["lang"] not in exclude]
val = load("val.jsonl")
tests = {"unseen phrases": load("test_unseen_phrase.jsonl"), "unseen companies": load("test_unseen_company.jsonl")}
tests = {k: v for k, v in tests.items() if v}
if exclude:   # languages the model never sees in training
    held = [r for r in load("train.jsonl") if r["lang"] in exclude]
    held += [r for n in tests.values() for r in n if r["lang"] in exclude]
    tests = {k: [r for r in v if r["lang"] not in exclude] for k, v in tests.items()}
    tests["UNSEEN LANGUAGES " + ",".join(sorted(exclude))] = held
MUST = {"slet", "slett", "slette", "slettes", "hapus", "menghapus", "a elimina", "elimina", "silmek", "silme", "sil",
        "löschen nicht verwertbar", "nu elimina", "löschen", "ikke slette", "slet ikke", "apagar", "silmeyin"}
must = [r for r in train if r["core"] in MUST]
rest = [r for r in train if r["core"] not in MUST]
random.shuffle(rest)
train = must + rest[:max(0, a.sample - len(must))]
random.shuffle(train)
print(f"train {len(train)} (of which must-fix phrases: {len(must)}) | excluded languages: {sorted(exclude) or 'none'}", flush=True)

MODEL = os.environ.get("MODEL_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "nli_model"))
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSequenceClassification.from_pretrained(
    MODEL, num_labels=2, ignore_mismatched_sizes=True, dtype=torch.float32,
    id2label={0: "Do Not Delete", 1: "Delete"}, label2id={"Do Not Delete": 0, "Delete": 1})


def batches(rows, size, shuffle=False):
    rows = rows[:]
    if shuffle:
        random.shuffle(rows)
    for i in range(0, len(rows), size):
        chunk = rows[i:i + size]
        enc = tok([r["text"].lower() for r in chunk], return_tensors="pt", truncation=True, max_length=48, padding=True)
        yield enc, torch.tensor([r["label"] for r in chunk]), chunk


def predict(rows):
    model.eval(); preds = []
    with torch.inference_mode():
        for enc, _, _ in batches(rows, 64):
            preds += model(**enc).logits.argmax(-1).tolist()
    model.train()
    return preds


def report(name, rows):
    if not rows:
        return []
    p = predict(rows)
    ok = sum(int(x == r["label"]) for x, r in zip(p, rows))
    wd = sum(1 for x, r in zip(p, rows) if x == 1 and r["label"] == 0)
    md = sum(1 for x, r in zip(p, rows) if x == 0 and r["label"] == 1)
    print(f"  {name:38} acc {ok/len(rows):.1%}  ({len(rows)} rows)  wrong Deletes {wd}  missed Deletes {md}", flush=True)
    return p


model.deberta.embeddings.word_embeddings.weight.requires_grad_(False)   # 190M numbers; not worth updating
for layer in model.deberta.encoder.layer[:a.freeze_layers]:
    for prm in layer.parameters():
        prm.requires_grad_(False)
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.01)
steps_total = a.epochs * ((len(train) + 15) // 16)
sched = get_linear_schedule_with_warmup(opt, int(0.06 * steps_total), steps_total)
model.train(); step = 0; t0 = time.time()
for epoch in range(a.epochs):
    run = 0.0
    for enc, y, _ in batches(train, 16, shuffle=True):
        loss = torch.nn.functional.cross_entropy(model(**enc).logits, y)
        loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad()
        step += 1; run += loss.item()
        if step % 25 == 0:
            print(f"epoch {epoch+1} step {step}/{steps_total} loss {run/25:.3f}  {time.time()-t0:.0f}s elapsed  (~{(time.time()-t0)/step*(steps_total-step)/60:.0f} min left)", flush=True); run = 0.0
        if a.max_steps and step == 8: t8 = time.time()
        if a.max_steps and step >= a.max_steps:
            sps=(time.time()-t8)/(step-8); print(f"benchmark steady-state: {sps:.2f} s/step -> full run ~{sps*steps_total/60:.0f} min"); sys.exit()
    print(f"--- end of epoch {epoch+1}", flush=True); report("validation (unseen companies)", val)

print("\nFINAL TESTS", flush=True)
allpred = {}
for name, rows in tests.items():
    allpred[name] = report(name, rows)
for name, rows in tests.items():
    if name.startswith("UNSEEN LANG"):
        by = collections.defaultdict(lambda: [0, 0])
        for p, r in zip(allpred[name], rows):
            by[r["lang"]][1] += 1; by[r["lang"]][0] += int(p == r["label"])
        print("  per language:", {k: f"{v[0]}/{v[1]}" for k, v in by.items()})
model.half().save_pretrained(a.out); tok.save_pretrained(a.out)
print("saved", a.out, f"| total {time.time()-t0:.0f}s")
