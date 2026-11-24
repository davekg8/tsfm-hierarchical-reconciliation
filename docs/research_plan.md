# Plan de recherche

## 1. Contexte

La réconciliation hiérarchique corrige deux défauts des prévisions produites indépendamment pour chaque série d'une hiérarchie :

1. **l'incohérence** : la somme des prévisions des enfants ne correspond pas à la prévision du parent ;
2. **la perte d'information** : chaque série ignore ce que les autres niveaux savent.

MinT et ses variantes montrent des gains réguliers avec ETS/ARIMA. Les TSFM changent la donne : ils sont plus précis en zero-shot, partagent une représentation commune entre séries, et certains (Chronos-2, Moirai, Toto) sont multivariés. La question est de savoir si ces propriétés rendent la réconciliation superflue.

Deux voies mènent donc à des prévisions cohérentes, et le projet les met face à face :

- **voie a posteriori** : un TSFM univarié prévoit chaque série seule, puis BU / OLS / WLS / MinT réconcilient ;
- **voie in-context** : Chronos-2 reçoit toute la hiérarchie en une seule entrée multivariée et partage l'information entre séries par attention de groupe.

**Chronos-2 en mode in-context est le concurrent principal** de la réconciliation classique : c'est la seule alternative sérieuse qui ne demande ni matrice S, ni résidus, ni estimation de covariance.

L'état de l'art, la liste de lecture et le positionnement du projet sont dans [related_work.md](related_work.md).

## 2. Étapes

### Phase 1 — Infrastructure (semaines 1-2)
- [x] Chargeurs Tourism (Small/Large), Labour, Traffic, Wiki2 → (`Y_df`, `S`, `tags`) via `datasetsforecast`
- [ ] Chargeur M5 (hiérarchie groupée à construire soi-même)
- [x] Implémentation de référence BU / OLS / WLS / MinT-shrink, testée contre `hierarchicalforecast` 1.5
- [x] Métriques par niveau (MASE, RMSSE) et mesure d'incohérence des prévisions de base
- [x] Boucle d'expérience (`src/tsfm_hier/experiment.py`) avec cache des prévisions de base
- [ ] CRPS par niveau (attend les prévisions probabilistes, phase 4)

#### Choix méthodologiques de la phase 1

- **Covariance MinT.** Par défaut, on suit Wickramasuriya et al. (2019) et le package R `hts` :
  résidus **non centrés** (W = e e′ / T) et λ selon `shrink.estim`. `hierarchicalforecast`
  centre les résidus (`np.cov`) et applique le λ original de Schäfer–Strimmer ; l'option
  `mint_shrink(..., centred=True)` le reproduit exactement (test
  `tests/test_against_hierarchicalforecast.py`). L'écart sur les prévisions réconciliées est
  d'environ 1 % : à garder en tête quand on compare avec des résultats publiés.
- **Résidus des TSFM.** Un modèle de fondation n'a pas de valeurs ajustées. Ses résidus sont
  donc des prévisions à un pas, glissantes, sur les `n_resid` derniers points d'entraînement
  (36 par défaut), chacune ne voyant que le passé. Les modèles statistiques utilisent leurs
  valeurs ajustées sur toute la période. Cette asymétrie (36 contre ~200 résidus) est
  une variable à étudier en phase 5.
- **Évaluation.** Pour l'instant, une seule origine de prévision (les 12 derniers mois).
  Une évaluation à origines multiples est nécessaire avant de conclure (phase 2).

#### Protocole Chronos-2 in-context

Config : [`configs/tourism_chronos2_incontext.yaml`](../configs/tourism_chronos2_incontext.yaml)
(TourismLarge, 555 séries, horizon 12). Code : `chronos2()` dans `src/tsfm_hier/forecasters.py`.

- **Entrée.** Les n séries de tous les niveaux (total, états, zones, régions × motifs),
  dans l'ordre des lignes de S, forment **une seule entrée** de forme (n, T). L'attention de
  groupe de Chronos-2 couvre donc toute la hiérarchie. Le modèle ne voit pas S : ses
  prévisions ne sont pas cohérentes par construction, on mesure à quel point elles s'en
  approchent (H1).
- **Trois concurrents, un même modèle de référence :**

  | Modèle | Rôle |
  |---|---|
  | `chronos2_in_context` | voie in-context (concurrent principal) |
  | `chronos2_univariate` | même modèle, série par série : isole l'apport du contexte |
  | `chronos_bolt_small` | meilleur TSFM univarié de la phase 1 : référence a posteriori |

- **Réconciliation par-dessus.** Chaque modèle passe par toutes les méthodes (aucune, BU,
  OLS, WLS, MinT). Deux comparaisons en sortent :
  1. `chronos2_in_context` + aucune contre `chronos_bolt_small` + MinT : l'in-context
     remplace-t-il la réconciliation ?
  2. `chronos2_in_context` + MinT contre `chronos2_in_context` + aucune : la réconciliation
     ajoute-t-elle encore quelque chose une fois l'in-context utilisé ?
- **Résidus.** Comme pour Chronos-Bolt : prévisions à un pas glissantes sur les 36 derniers
  points, calculées elles aussi en contexte (une entrée (n, t) par origine), pour que WLS-var
  et MinT voient les erreurs du vrai mode de prévision.
- **Taille du groupe.** Le rapport technique de Chronos-2 recommande des groupes d'environ
  100 séries ; TourismLarge en a 555 dans un seul groupe. Si l'in-context déçoit, tester en
  phase 5 des groupes par sous-arbre (un état et ses descendants, plus le total).
- **Fuite de données.** Tourism figure dans le corpus de Chronos-2 comme dans celui de
  Chronos-Bolt : la comparaison entre modèles reste équitable, mais pas le niveau absolu.

### Phase 2 — Bases statistiques (semaine 3)
- [ ] ETS, ARIMA, naive saisonnier sur toutes les hiérarchies
- [ ] Reproduire les gains MinT publiés (contrôle de cohérence avec la littérature)

### Phase 3 — TSFM zero-shot (semaines 4-6)
- [ ] Chronos-Bolt (small / base), TimesFM, Moirai, Lag-Llama
- [ ] **Chronos-2 en mode in-context** (hiérarchie entière en une entrée multivariée), concurrent principal de la réconciliation a posteriori (voir le protocole ci-dessus et [related_work.md §5](related_work.md#5-positionnement-de-notre-question))
  - [x] Prévisionneur `chronos2_in_context` / `chronos2_univariate` et config TourismLarge
  - [ ] Lancer sur TourismLarge (GPU) et rédiger `docs/results/` correspondant
  - [ ] Étendre aux autres hiérarchies
- [ ] Prévisions ponctuelles + quantiles / échantillons
- [ ] Mesure de l'incohérence brute (H1)

### Phase 4 — Réconciliation des TSFM (semaines 6-8)
- [ ] Toutes les méthodes × tous les TSFM × tous les jeux de données (H2, H3), Chronos-2 in-context inclus
- [ ] Réconciliation probabiliste par échantillons (H4)
- [ ] Tests statistiques (Friedman / Nemenyi, MCB)

### Phase 5 — Analyses complémentaires (semaines 9-10)
- [ ] Influence de la longueur du contexte et de l'horizon
- [ ] Fine-tuning léger vs zero-shot : la réconciliation reste-t-elle utile ?
- [ ] Coût de calcul : réconcilier vs prédire tous les niveaux
- [ ] Alternative : ne prédire que le bas avec un TSFM, puis Bottom-Up
- [ ] Chronos-2 in-context : taille du groupe (hiérarchie entière vs sous-arbres) et in-context du bas seul + Bottom-Up

### Phase 6 — Rédaction (semaines 11-12)
- [ ] Figures, tableaux, article / rapport

## 3. Risques

- **Fuite de données** : certains jeux (M5, Tourism, Traffic) figurent dans les corpus d'entraînement de TSFM. Documenter, et privilégier des fenêtres de test postérieures ou des jeux absents des corpus.
- **Coût GPU** : M5 compte 42 840 séries ; prévoir un sous-échantillonnage ou un traitement par lots.
- **Estimation de la covariance** : MinT est instable quand le nombre de séries dépasse la longueur des résidus ; utiliser le shrinkage.
