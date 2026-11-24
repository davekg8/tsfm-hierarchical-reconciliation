# Plan de recherche

## 1. Contexte

La réconciliation hiérarchique corrige deux défauts des prévisions produites indépendamment pour chaque série d'une hiérarchie :

1. **l'incohérence** : la somme des prévisions des enfants ne correspond pas à la prévision du parent ;
2. **la perte d'information** : chaque série ignore ce que les autres niveaux savent.

MinT et ses variantes montrent des gains réguliers avec ETS/ARIMA. Les TSFM changent la donne : ils sont plus précis en zero-shot, partagent une représentation commune entre séries, et certains (Moirai, Toto) sont multivariés. La question est de savoir si ces propriétés rendent la réconciliation superflue.

L'état de l'art, la liste de lecture et le positionnement du projet sont dans [related_work.md](related_work.md).

## 2. Étapes

### Phase 1 — Infrastructure (semaines 1-2)
- [ ] Chargeurs pour Tourism, Labour, Traffic, M5, Wiki2 → (`Y_df`, `S`, `tags`)
- [ ] Implémentation de référence BU / OLS / WLS / MinT-shrink + tests contre `hierarchicalforecast`
- [ ] Métriques par niveau (MASE, RMSSE, CRPS) et mesure d'incohérence

### Phase 2 — Bases statistiques (semaine 3)
- [ ] ETS, ARIMA, naive saisonnier sur toutes les hiérarchies
- [ ] Reproduire les gains MinT publiés (contrôle de cohérence avec la littérature)

### Phase 3 — TSFM zero-shot (semaines 4-6)
- [ ] Chronos-Bolt (small / base), TimesFM, Moirai, Lag-Llama
- [ ] Chronos-2 en mode in-context (hiérarchie entière en une entrée multivariée) comme concurrent de la réconciliation a posteriori (voir [related_work.md §5](related_work.md#5-positionnement-de-notre-question))
- [ ] Prévisions ponctuelles + quantiles / échantillons
- [ ] Mesure de l'incohérence brute (H1)

### Phase 4 — Réconciliation des TSFM (semaines 6-8)
- [ ] Toutes les méthodes × tous les TSFM × tous les jeux de données (H2, H3)
- [ ] Réconciliation probabiliste par échantillons (H4)
- [ ] Tests statistiques (Friedman / Nemenyi, MCB)

### Phase 5 — Analyses complémentaires (semaines 9-10)
- [ ] Influence de la longueur du contexte et de l'horizon
- [ ] Fine-tuning léger vs zero-shot : la réconciliation reste-t-elle utile ?
- [ ] Coût de calcul : réconcilier vs prédire tous les niveaux
- [ ] Alternative : ne prédire que le bas avec un TSFM, puis Bottom-Up

### Phase 6 — Rédaction (semaines 11-12)
- [ ] Figures, tableaux, article / rapport

## 3. Risques

- **Fuite de données** : certains jeux (M5, Tourism, Traffic) figurent dans les corpus d'entraînement de TSFM. Documenter, et privilégier des fenêtres de test postérieures ou des jeux absents des corpus.
- **Coût GPU** : M5 compte 42 840 séries ; prévoir un sous-échantillonnage ou un traitement par lots.
- **Estimation de la covariance** : MinT est instable quand le nombre de séries dépasse la longueur des résidus ; utiliser le shrinkage.
