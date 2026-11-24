# Phase 1 — Premiers résultats sur TourismLarge

**Date :** 2026-11-24 · **Config :** [`configs/tourism_chronos.yaml`](../../configs/tourism_chronos.yaml)
· **Données :** 555 séries (304 au niveau bas), mensuelles, 1998-2016, horizon 12 mois,
**une seule origine de prévision** (les 12 derniers mois).

> ⚠️ Résultats préliminaires : une seule fenêtre de test, pas de test statistique.
> À confirmer avec des origines multiples (phase 2).

## Précision des prévisions de base (MASE, plus bas = meilleur)

| Modèle | Pays | État | Bas | Global |
|---|---|---|---|---|
| Naïf saisonnier | **0,656** | 1,087 | 1,191 | 1,165 |
| ETS | 0,815 | **0,900** | 0,902 | 0,895 |
| Chronos-Bolt small | 0,929 | 1,032 | **0,846** | **0,860** |
| Chronos-Bolt base | 1,029 | 1,055 | 0,849 | 0,866 |

Chronos est le meilleur en bas de la hiérarchie et en moyenne globale, mais **moins bon
qu'ETS aux niveaux agrégés**, et même moins bon que le naïf saisonnier au niveau national.

## Incohérence des prévisions de base (H1)

Écart relatif moyen entre la prévision d'un nœud et la somme de ses séries du bas :

| Modèle | Pays | État | Région |
|---|---|---|---|
| ETS | 4,7 % | — | 11,1 % |
| Chronos-Bolt small | 16,6 % | — | 14,9 % |
| Chronos-Bolt base | 16,4 % | — | 14,8 % |

**H1 confirmée, et au-delà :** les TSFM sont *plus* incohérents qu'ETS au sommet de la
hiérarchie (×3,5).

## Effet de la réconciliation (ratio vs prévisions de base, < 1 = gain)

### RMSSE

| Modèle | Méthode | Pays | État | Bas | Global |
|---|---|---|---|---|---|
| ETS | Bottom-Up | 1,582 | 1,139 | 1,000 | 1,001 |
| ETS | OLS | 1,028 | 0,966 | 1,065 | 1,032 |
| ETS | WLS struct | 1,232 | 1,012 | 1,018 | 1,001 |
| ETS | WLS var | 1,275 | 1,033 | 1,000 | 0,991 |
| ETS | **MinT shrink** | 1,140 | 0,992 | 1,000 | **0,987** |
| Chronos small | Bottom-Up | 2,886 | 1,472 | 1,000 | 1,067 |
| Chronos small | OLS | 0,987 | 0,898 | 1,056 | 1,032 |
| Chronos small | WLS struct | 1,439 | 0,951 | 0,985 | 0,975 |
| Chronos small | WLS var | 1,652 | 1,030 | 0,972 | 0,985 |
| Chronos small | **MinT shrink** | 1,010 | 0,858 | 0,975 | **0,965** |
| Chronos base | Bottom-Up | 2,329 | 1,409 | 1,000 | 1,062 |
| Chronos base | OLS | 0,939 | 0,922 | 1,058 | 1,035 |
| Chronos base | WLS struct | 1,174 | 0,921 | 0,988 | 0,975 |
| Chronos base | WLS var | 1,304 | 0,988 | 0,974 | 0,983 |
| Chronos base | **MinT shrink** | 0,885 | 0,842 | 0,976 | **0,966** |

### MASE

| Modèle | Méthode | Pays | État | Bas | Global |
|---|---|---|---|---|---|
| ETS | MinT shrink | 1,040 | 0,979 | 1,012 | 0,998 |
| Chronos small | MinT shrink | 0,983 | 0,867 | 1,075 | 1,038 |
| Chronos base | MinT shrink | 0,961 | 0,846 | 1,072 | 1,032 |
| Chronos base | WLS var | 1,238 | 0,987 | 1,009 | 1,003 |

## Lecture provisoire

1. **La réconciliation reste utile avec Chronos, et plus qu'avec ETS** en RMSSE (−3,4 % contre
   −1,3 % au global avec MinT). Le gain se concentre sur les **niveaux agrégés** (−11 à −16 %
   au niveau État), là où Chronos est le plus faible. C'est l'inverse de **H3**, qui attendait
   un gain surtout en bas de la hiérarchie.
2. **Le signe dépend de la métrique.** En MASE, MinT dégrade le niveau bas de Chronos d'environ 7 %.
   Le RMSSE pénalise les grosses erreurs, que la réconciliation corrige. Le MASE pèse
   davantage la masse de petites séries du bas, qu'elle perturbe.
3. **Bottom-Up est une mauvaise idée avec les TSFM** : il donne ×2,3 à ×2,9 d'erreur au niveau
   national. Chronos prédit bien chaque série du bas, mais leurs erreurs s'additionnent dans
   le même sens au lieu de se compenser.
4. **Chronos base n'apporte rien par rapport à small** sur ce jeu.

## Prochaines étapes

- Origines multiples (fenêtres glissantes) et tests de Friedman/Nemenyi avant toute conclusion.
- Sensibilité de MinT à `n_resid` (36 résidus pour Chronos contre ~216 pour ETS).
- Vérifier si TourismLarge figure dans le corpus d'entraînement de Chronos (risque de fuite).
- Ajouter TimesFM et Moirai, puis Labour, Traffic, Wiki2.
