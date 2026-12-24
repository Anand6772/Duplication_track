# Retraining the Delete / Do Not Delete model

Not part of the app. Run from this folder with the backend's Python environment.

1. `python extract.py <example.xlsx> [<more.xlsx>]` - list the engagement names.
2. `python phrases.py` - split each name into phrase + company (`data/phrases.json`).
3. Edit `labels.py` - one line per new phrase: language and Delete (1) / Do Not Delete (0).
4. `python build_data.py` - builds the training and test sets in `data/`
   (set `ALL_PHRASES=1` to train on every phrase and keep nothing back for testing).
5. `python train.py --out new_model --epochs 3 --sample 3600` - about 45 minutes on a laptop CPU.
   Starts from `../nli_model` (set `MODEL_DIR` to start from another folder).
6. Test `new_model`, then copy its files into `../nli_model`.

Held-out options: `--exclude-langs dn,ro` trains without those languages and tests only on them.
