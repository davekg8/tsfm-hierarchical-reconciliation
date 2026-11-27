# Les modèles de fondation pour séries temporelles ont-ils encore besoin de réconciliation hiérarchique ?

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/davekg8/tsfm-hierarchical-reconciliation/blob/main/notebooks/colab_run.ipynb)

Projet de recherche qui évalue si les **modèles de fondation pour séries temporelles** (TSFM : Chronos, TimesFM, Moirai, Lag-Llama, TimeGPT, Toto…) produisent des prévisions **cohérentes** sur des hiérarchies (pays → région → magasin, total → catégorie → produit), et si les méthodes de **réconciliation hiérarchique** classiques (Bottom-Up, Top-Down, OLS, WLS, MinT) apportent encore un gain une fois ces modèles utilisés en zero-shot.

## Question de recherche

> Les TSFM, appliqués série par série en zero-shot, produisent-ils des prévisions dont l'incohérence est assez faible — et la précision assez homogène entre niveaux — pour que la réconciliation n'apporte plus de gain significatif ?

### Hypothèses

- **H1 — Incohérence** : les TSFM produisent des prévisions incohérentes, d'une ampleur comparable aux modèles statistiques (ETS/ARIMA).
- **H2 — Gain de précision** : MinT appliqué aux TSFM améliore toujours la précision (MASE, RMSSE), mais moins qu'avec les modèles statistiques.
- **H3 — Hétérogénéité par niveau** : le gain se concentre sur les niveaux bas (séries intermittentes, bruitées), où les TSFM sont les moins fiables.
- **H4 — Probabiliste** : la réconciliation probabiliste (échantillons / copules) améliore le CRPS et la couverture des intervalles des TSFM.

## Protocole

| Axe | Choix |
|---|---|
| Jeux de données | Tourism (Australian), Labour, Traffic, M5 (Walmart), Wiki2 |
| Modèles de base | Naive saisonnier, ETS, ARIMA (statsforecast) |
| TSFM (zero-shot) | Chronos-Bolt, TimesFM 2.5, TimesFM 3.0, Moirai 2.0 (Lag-Llama, fine-tuning léger en option) |
| Concurrent in-context | Chronos-2 et TimesFM 3.0, hiérarchie entière en une entrée multivariée (attention entre séries) |
| Réconciliation | Aucune, Bottom-Up, Top-Down (proportions historiques ×2, proportions des prévisions), OLS, WLS (struct / var), MinT (shrink), ERM |
| Métriques ponctuelles | MASE, RMSSE, sMAPE par niveau ; score relatif vs base |
| Métriques probabilistes | CRPS, scaled CRPS, couverture des intervalles 80 % / 95 % |
| Cohérence | Norme de l'écart `‖ŷ − S·G·ŷ‖` relative, par niveau |
| Tests statistiques | Test de Friedman + Nemenyi / MCB (Diebold-Mariano par paire) |

## Structure du dépôt

```
.
├── configs/            # configs YAML des expériences (jeu de données × modèle × réconciliation)
├── data/               # données brutes et préparées (non versionnées)
├── docs/               # plan de recherche, état de l'art (related_work.md), bibliographie
│   └── results/        # rapports de résultats commentés (tableaux, figures, CSV)
├── notebooks/          # explorations, figures, colab_run.ipynb (expériences sur GPU Colab)
├── results/            # sorties des expériences (non versionnées)
├── scripts/            # points d'entrée CLI
├── src/tsfm_hier/      # code du projet
│   ├── data.py             # chargement des hiérarchies (matrice S, tags)
│   ├── m5.py               # M5 : sous-échantillon à 12 niveaux, chiffre d'affaires (poids WRMSSE)
│   ├── forecasters.py      # ETS, ARIMA, Chronos, Chronos-2, TimesFM, Moirai, nettoyage des pics
│   ├── reconciliation.py   # BU, Top-Down, OLS, WLS, MinT (dense, et sans matrice n x n pour M5)
│   ├── coherence.py        # mesures d'incohérence
│   └── metrics.py          # MASE, RMSSE, CRPS
└── tests/
```

## Démarrage

Python 3.10 ou plus récent (testé en 3.12 en local et en 3.13 sur Colab). `uni2ts` (Moirai) épingle `torch<2.5` et `numpy~=1.26`, incompatibles avec Python 3.12+ : l'extra `[tsfm]` installe ses dépendances utiles, et `uni2ts` lui-même s'installe avec `--no-deps` (dernière ligne). Avec [uv](https://docs.astral.sh/uv/) :

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"
uv pip install --python .venv\Scripts\python.exe torch --index-url https://download.pytorch.org/whl/cu126
uv pip install --python .venv\Scripts\python.exe -e ".[tsfm]"
uv pip install --python .venv\Scripts\python.exe --no-deps "uni2ts>=2.0"
.venv\Scripts\python -m pytest
```

Lancer une expérience :

```powershell
python scripts/run_experiment.py --config configs/tourism_chronos.yaml
python scripts/run_experiment.py --config configs/tourism_chronos_rolling.yaml  # 4 origines
python scripts/run_experiment.py --config configs/tourism_tsfm_zoo.yaml  # TimesFM, Moirai, Top-Down (GPU conseillé)
```

Tests appariés de significativité (Diebold-Mariano, Wilcoxon, bootstrap, Friedman / Nemenyi / MCB, correction de Holm), à partir du cache de prévisions d'une config qui a déjà tourné (environ 1 h sur 4 cœurs CPU pour `tourism_significance.yaml`) :

```powershell
python scripts/run_experiment.py --config configs/tourism_significance.yaml
python scripts/significance_tests.py --config configs/tourism_significance.yaml
```

Tests qui respectent la dépendance entre séries (bootstrap par sous-arbres et croisé, MCB sur le niveau du bas et sur les périodes de test), à partir du cache (bloc `dependence:` de la config, voir `src/tsfm_hier/dependence.py`) :

```powershell
python scripts/dependence_tests.py --config configs/tourism_tsfm_zoo.yaml
python scripts/dependence_tests.py --config configs/m5_mean_tail.yaml
```

### M5 (Walmart)

`configs/m5_subset.yaml` évalue les mêmes modèles et méthodes sur M5, en données quotidiennes (horizon 28 jours, 3 origines dont le test officiel d_1942-1969). Pour tenir sur Colab, `tsfm_hier/m5.py` tire 20 articles par rayon dans les 10 magasins : les 12 niveaux de la compétition sont conservés (2 114 séries, dont 1 400 en bas, ~70 % de ventes nulles). Points propres à M5 :

- métriques comme la compétition : échelle du naïf à un pas depuis la première vente (`metric_season: 1`, `trim_leading_zeros`), et WRMSSE (`wrmsse: true`, poids = chiffre d'affaires des 28 derniers jours d'apprentissage, vérifiés contre `weights_evaluation.csv`) ;
- OLS / WLS / MinT sans matrice n x n (`reconciler: lowrank`, formule par contraintes et covariance « diagonale + rang faible »), identiques à la version dense ; plancher de variance pour les séries de résidus nuls ;
- Croston SBA comme référence intermittente, MinT suivi d'une mise à zéro des négatifs (`mint_shrink+clip0`) ;
- Chronos-2 et TimesFM 3 in-context par article (`*_in_context_grouped`, option `group_by`).

**Médiane ou moyenne.** Sur ces ventes intermittentes, la médiane (q0.5) du bas vaut presque toujours 0 : avec les TSFM réduits à leur médiane (`m5_subset.yaml`, run du 26/11), la somme des prévisions du bas ne fait qu'environ 70 % des ventes, ce qui fausse Bottom-Up, l'incohérence et le gain de MinT. Le run principal (`m5_mean.yaml`) prend la moyenne de la fonction quantile de chaque modèle (`*_mean`, `forecasters.point_from_quantiles`), garde les quantiles complets dans le cache (prévisions et backtest à un pas) et limite les résidus ajustés d'ETS aux 28 derniers (`fitted_window`), comme les 28 résidus de backtest des TSFM.

```powershell
python scripts/run_experiment.py --config configs/m5_smoke.yaml  # essai en quelques minutes (350 séries)
python scripts/run_experiment.py --config configs/m5_mean.yaml   # run principal, GPU conseillé
```

Sans GPU local, le notebook [notebooks/colab_run.ipynb](notebooks/colab_run.ipynb) (badge « Open in Colab » ci-dessus) lance les configs Chronos-2 in-context et à origines glissantes sur un GPU Colab, avec données, cache et résultats sur Google Drive. Le dépôt étant privé, il faut un secret Colab `GITHUB_TOKEN` (token fine-grained en lecture seule sur ce dépôt) pour le clone, et autoriser l'accès GitHub privé dans Colab pour que le badge ouvre le notebook.

## Références clés

- Hyndman, Ahmed, Athanasopoulos & Shang (2011). *Optimal combination forecasts for hierarchical time series.*
- Wickramasuriya, Athanasopoulos & Hyndman (2019). *Optimal forecast reconciliation for hierarchical and grouped time series through trace minimization* (MinT).
- Panagiotelis et al. (2023). *Probabilistic forecast reconciliation: properties, evaluation and score optimisation.*
- Olivares et al. (2022). *HierarchicalForecast: A reference framework for hierarchical forecasting in Python.*
- Ansari et al. (2024). *Chronos: Learning the language of time series.*
- Das et al. (2024). *A decoder-only foundation model for time-series forecasting* (TimesFM).
- Woo et al. (2024). *Unified training of universal time series forecasting transformers* (Moirai).

Voir [docs/research_plan.md](docs/research_plan.md) pour le plan détaillé et [docs/related_work.md](docs/related_work.md) pour l'état de l'art, la liste de lecture et le positionnement du projet. Les échecs, pièges et résultats négatifs sont recensés dans [docs/failures_and_lessons.md](docs/failures_and_lessons.md).

## Licence

MIT
