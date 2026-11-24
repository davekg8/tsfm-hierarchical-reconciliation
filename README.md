# Les modèles de fondation pour séries temporelles ont-ils encore besoin de réconciliation hiérarchique ?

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
| TSFM (zero-shot) | Chronos-Bolt, TimesFM, Moirai, Lag-Llama (+ fine-tuning léger en option) |
| Concurrent in-context | Chronos-2, hiérarchie entière en une entrée multivariée (attention de groupe) |
| Réconciliation | Aucune, Bottom-Up, Top-Down, OLS, WLS (struct / var), MinT (shrink), ERM |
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
├── notebooks/          # explorations et figures
├── results/            # sorties des expériences (non versionnées)
├── scripts/            # points d'entrée CLI
├── src/tsfm_hier/      # code du projet
│   ├── data.py             # chargement des hiérarchies (matrice S, tags)
│   ├── reconciliation.py   # BU, OLS, WLS, MinT (implémentation de référence)
│   ├── coherence.py        # mesures d'incohérence
│   └── metrics.py          # MASE, RMSSE, CRPS
└── tests/
```

## Démarrage

Python 3.10 à 3.12 (pandas et statsforecast n'ont pas encore de wheels pour les versions plus récentes). Avec [uv](https://docs.astral.sh/uv/) :

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"
uv pip install --python .venv\Scripts\python.exe torch --index-url https://download.pytorch.org/whl/cu126
uv pip install --python .venv\Scripts\python.exe -e ".[tsfm]"
.venv\Scripts\python -m pytest
```

Lancer une expérience :

```powershell
python scripts/run_experiment.py --config configs/tourism_chronos.yaml
python scripts/run_experiment.py --config configs/tourism_chronos_rolling.yaml  # 4 origines
```

## Références clés

- Hyndman, Ahmed, Athanasopoulos & Shang (2011). *Optimal combination forecasts for hierarchical time series.*
- Wickramasuriya, Athanasopoulos & Hyndman (2019). *Optimal forecast reconciliation for hierarchical and grouped time series through trace minimization* (MinT).
- Panagiotelis et al. (2023). *Probabilistic forecast reconciliation: properties, evaluation and score optimisation.*
- Olivares et al. (2022). *HierarchicalForecast: A reference framework for hierarchical forecasting in Python.*
- Ansari et al. (2024). *Chronos: Learning the language of time series.*
- Das et al. (2024). *A decoder-only foundation model for time-series forecasting* (TimesFM).
- Woo et al. (2024). *Unified training of universal time series forecasting transformers* (Moirai).

Voir [docs/research_plan.md](docs/research_plan.md) pour le plan détaillé et [docs/related_work.md](docs/related_work.md) pour l'état de l'art, la liste de lecture et le positionnement du projet.

## Licence

MIT
