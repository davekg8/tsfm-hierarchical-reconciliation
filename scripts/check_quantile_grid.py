"""Effet de la grille de quantiles sur la somme du bas (M5, fenêtre du 23/05/2016, CPU).

    python scripts/check_quantile_grid.py [dossier_données] [sortie.csv]

Compare, pour Chronos-Bolt (grille 0,1-0,9) et Chronos-2 (0,01-0,99), la somme des prévisions
du bas au Total selon la prévision ponctuelle : médiane, moyenne sur la grille du modèle, et pour
Chronos-2 moyenne sur sa grille tronquée à 0,1-0,9. Section 1 decies du rapport TourismLarge.
"""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'src'))
from tsfm_hier import data, forecasters as F
Y_df, S_df, tags = data.load('M5', directory=sys.argv[1] if len(sys.argv) > 1 else 'data', items_per_dept=20, seed=42)
ids = list(S_df.index)
W = Y_df.pivot(index='unique_id', columns='ds', values='y').loc[ids].to_numpy(float)
h = 28; ctx, test = W[:, :-h], W[:, -h:]
bot = np.array([i in set(S_df.columns) for i in ids])
tot = ids.index('Total') if 'Total' in ids else 0
rows = []
def summ(name, P):
    sb = P[bot].sum(0).mean(); t = P[tot].mean(); y = test[tot].mean()
    rows.append(dict(prevision=name, total_base=t, somme_bas=sb, ventes=y, ratio_bas_total=sb/t, ratio_bas_ventes=sb/y))
    print(rows[-1], flush=True)
for mid, fn in [('amazon/chronos-bolt-base', 'bolt'), ('amazon/chronos-2', 'c2')]:
    t0 = time.time()
    pipe = F._chronos_pipeline(mid)
    if fn == 'bolt':
        q = F._chronos_quantiles(pipe, list(ctx), h, 256)
    else:
        q = np.concatenate(F._chronos2_quantiles(pipe, list(ctx), h, 256), axis=0)
    lv = np.asarray(pipe.quantiles, float); print(mid, 'grille', lv, time.time()-t0, flush=True)
    summ(f'{fn} médiane', F.point_from_quantiles(q, lv, 'median'))
    summ(f'{fn} moyenne (grille {lv[0]:g}-{lv[-1]:g})', F.point_from_quantiles(q, lv, 'mean'))
    if fn == 'c2':
        k = (lv >= 0.1 - 1e-9) & (lv <= 0.9 + 1e-9)
        summ('c2 moyenne (grille tronquée 0.1-0.9)', F.point_from_quantiles(q[:, k], lv[k], 'mean'))
pd.DataFrame(rows).to_csv(sys.argv[2] if len(sys.argv) > 2 else 'grid_check.csv', index=False)
