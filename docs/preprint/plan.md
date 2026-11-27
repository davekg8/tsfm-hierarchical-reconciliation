# Plan du preprint

État au 27/11/2026. Ce plan s'appuie sur le rapport
[`docs/results/tourism_large/README.md`](../results/tourism_large/README.md) (sections 1 à
1 undecies), sur [`m5_median_pitfall.md`](../results/m5_median_pitfall.md), sur
[`failures_and_lessons.md`](../failures_and_lessons.md) et sur
[`related_work.md`](../related_work.md). Les sections Méthode et Données sont rédigées en
brouillon dans [`methode_donnees.md`](methode_donnees.md) ; le résumé d'une page pour le mail
à Mme Malek est dans [`resume_une_page.md`](resume_une_page.md).

Deux compléments tournent en parallèle et ont un emplacement réservé, marqué
**[À COMPLÉTER : …]** :

- **[RUN-MOYENNE]** : les campagnes TourismLarge principales (12 origines, zoo de modèles)
  refaites avec la moyenne des quantiles comme prévision ponctuelle, comme sur M5 ;
- **[TESTS-DÉPENDANCE]** : des tests qui tiennent compte de la dépendance entre séries d'une
  même hiérarchie (bootstrap par sous-arbre).

> **Point d'attention.** Tous les chiffres TourismLarge cités ci-dessous viennent des runs en
> **médiane**. Ils seront remplacés par ceux de [RUN-MOYENNE]. Les conclusions marquées (M)
> sont celles qui dépendent probablement de ce choix (incohérence, coût de MinT en MASE,
> Bottom-Up) ; celles qui n'en dépendent pas a priori sont marquées (R).

---

## 1. Titre

**Proposition principale**

- EN : *Do Time Series Foundation Models Still Need Forecast Reconciliation? A Zero-Shot
  Evaluation on Hierarchical Data*
- FR : *Les modèles de fondation pour séries temporelles ont-ils encore besoin de la
  réconciliation ? Une évaluation zero-shot sur des données hiérarchiques*

**Variantes**

- EN : *Coherence Is Not Free: Zero-Shot Foundation Models Meet Hierarchical Reconciliation*
  / FR : *La cohérence n'est pas gratuite : modèles de fondation zero-shot et réconciliation
  hiérarchique*
- EN : *Median, Mean and MinT: Pitfalls in Reconciling Foundation-Model Forecasts* / FR :
  *Médiane, moyenne et MinT : les pièges de la réconciliation des prévisions de modèles de
  fondation* (si l'on veut mettre en avant la contribution méthodologique)

La proposition principale pose la question du projet telle quelle ; la deuxième annonce la
réponse ; la troisième vise un public de praticiens.

## 2. Question de recherche

Les modèles de fondation pour séries temporelles (TSFM), utilisés en zero-shot, produisent-ils
des prévisions cohérentes sur une hiérarchie, et les méthodes de réconciliation classiques
(Bottom-Up, Top-Down, OLS, WLS, MinT) leur apportent-elles encore un gain ?

Deux sous-questions :

1. **Voie in-context contre voie a posteriori.** Un TSFM multivarié qui voit toute la
   hiérarchie (Chronos-2, TimesFM 3 in-context) rend-il la réconciliation inutile ?
2. **Le gain de la réconciliation dépend-il du modèle de base ?** Chaque modèle est comparé
   à lui-même (avec et sans réconciliation), ETS servant de cas de référence pour lequel MinT
   a été conçu.

Hypothèses de départ (README) : H1 incohérence comparable à ETS ; H2 MinT aide toujours,
mais moins qu'ETS ; H3 gain concentré au bas ; H4 réconciliation probabiliste utile (non
testée).

## 3. Contributions (à annoncer en fin d'introduction)

1. **Première évaluation systématique** de 7 TSFM zero-shot (Chronos-Bolt, Chronos-2 série
   par série et in-context, TimesFM 2.5, TimesFM 3 série par série et in-context, Moirai 2)
   face à ETS sur deux hiérarchies de nature opposée (TourismLarge : 555 séries mensuelles
   lisses ; M5 : 2 114 séries journalières intermittentes), avec 6 méthodes de réconciliation
   et 3 variantes de Top-Down, 12 et 6 origines glissantes, et des tests appariés corrigés
   pour la multiplicité.
2. **Le gain de la réconciliation mesuré modèle par modèle**, avec un test sur la différence
   de gain entre un TSFM et ETS, plutôt que la seule comparaison « TSFM contre ETS ».
3. **Un piège de méthode documenté : le choix de la prévision ponctuelle.** La médiane, sortie
   par défaut des TSFM (et la « mean » de la bibliothèque Chronos), fausse l'incohérence,
   Bottom-Up et le gain de MinT ; la moyenne tirée d'une grille de quantiles tronquée à
   0,1-0,9 laisse un biais sur données intermittentes, corrigé par une queue exponentielle.
   Contrôle proposé : la somme du bas rapportée au Total, avant toute réconciliation.
4. **Une reproduction partielle du seul résultat publié** sur la cohérence d'un TSFM
   (Chronos-2 étendu, §6.5) : 15,2 % d'incohérence en univarié reproduit (avec la médiane),
   4,4 % en in-context non reproduit.
5. **Des résultats négatifs rapportés comme tels** : la taille des groupes in-context ne
   compte presque pas, Top-Down ne remplace pas MinT, MinT à rang faible déraille sans signe
   avant-coureur quand les résidus sont trop peu nombreux.
6. **Code et protocole ouverts** : pipeline avec cache, résidus de TSFM par backtest à un
   pas, MinT à rang faible pour les grandes hiérarchies, notebook Colab.

## 4. Structure du preprint

Les titres sont donnés en français puis en anglais. Longueur cible : 12 à 15 pages hors
annexes.

### 1. Introduction / *Introduction* (1,5 p.)

- Contexte pratique : prévision hiérarchique en entreprise (origine : stage de David en
  Allemagne avec Chronos), cohérence exigée par les décisions (stocks, budgets).
- Les TSFM changent la donne : zero-shot, représentation partagée, modes in-context.
- Le trou dans la littérature (related_work §4.1) : les articles TSFM ne mesurent pas la
  cohérence, les articles de réconciliation n'utilisent pas de TSFM ; seul Chronos-2 étendu
  traite le sujet (un modèle, Tourism, Bottom-Up seul).
- Question, contributions (section 3 ci-dessus), plan.

### 2. Travaux connexes / *Related work* (1,5 p.)

Repris de [`related_work.md`](../related_work.md) en version courte.

- 2.1 Réconciliation : BU/TD, OLS/WLS, MinT (Hyndman et al., 2011 ; Wickramasuriya et al.,
  2019), revue d'Athanasopoulos et al. (2024), vue géométrique (Panagiotelis et al., 2021),
  ERM (Ben Taieb & Koo, 2019), probabiliste (Panagiotelis et al., 2023).
- 2.2 Cohérence apprise de bout en bout (HierE2E, Rangapuram et al., 2021 ; CoRe).
- 2.3 TSFM univariés et in-context (Chronos, Chronos-Bolt, Chronos-2, TimesFM, Moirai).
- 2.4 Chronos-2 étendu §6.5 : le travail le plus proche, et ce qui nous en distingue.

### 3. Méthode / *Methodology* (2,5 p.) — **brouillon rédigé**

Voir [`methode_donnees.md`](methode_donnees.md) §3 : notation, réconciliation, modèles de
base, prévision ponctuelle (médiane, moyenne, moyenne + queue, et pourquoi), résidus par
backtest, nettoyage du contexte, métriques, incohérence, gain de réconciliation, tests.

### 4. Données et protocole / *Data and experimental setup* (1 p.) — **brouillon rédigé**

Voir [`methode_donnees.md`](methode_donnees.md) §4 : TourismLarge, M5 sous-échantillonné,
origines glissantes, matériel.

### 5. Résultats / *Results* (4 à 5 p.)

Ordre choisi : de la précision de base vers la réconciliation, puis les analyses qui
expliquent.

- **5.1 Précision des prévisions de base** / *Base forecast accuracy*
  - TourismLarge : les TSFM battent ETS nettoyé en MASE de −3,5 à −5,4 %, établi dans le
    temps pour Chronos-2 et TimesFM 3 in-context ; pas en RMSSE. (R, à confirmer par
    [RUN-MOYENNE] : en moyenne, l'avance MASE devrait se réduire, comme sur M5.)
  - M5 : les 7 TSFM battent ETS de 4 à 8 % en WRMSSE, entre séries, pas dans le temps
    (6 fenêtres).
  - Le profil par année sur Tourism : gros gain 2005-2013, à peu près nul 2014-2016, pour
    les 4 familles de modèles (historique court plutôt que contamination, non tranché).
  - **[À COMPLÉTER : RUN-MOYENNE]** tableau MASE / RMSSE en moyenne, 12 origines.
  - **[À COMPLÉTER : TESTS-DÉPENDANCE]** significativité entre séries corrigée.
- **5.2 Incohérence des prévisions de base (H1)** / *Incoherence of base forecasts*
  - En médiane, les TSFM sont 1,3 à 1,6 fois plus incohérents qu'ETS sur Tourism, et 32 à
    41 % contre 3,3 % sur M5. (M)
  - En moyenne : M5, ETS reste le moins incohérent (3,7 % contre 6,0 à 6,6 % pour Chronos-2
    et TimesFM 3) ; Tourism, contrôle sur Chronos-2 : 6 à 7 %, au niveau d'ETS (~8 %).
  - L'in-context ne rend pas les prévisions cohérentes (Chronos-2 6,0 % contre 6,4 % sur M5).
  - **[À COMPLÉTER : RUN-MOYENNE]** incohérence des 7 TSFM en moyenne sur Tourism, par année
    et par niveau ; vérifier le constat « TSFM plus stables dans le temps qu'ETS » (vu sur
    Tourism en médiane, non retrouvé sur M5).
- **5.3 Gain de la réconciliation, modèle par modèle (H2, H3)** / *Reconciliation gain per
  model*
  - Tourism (médiane) : MinT −1 à −2 % de RMSSE pour les TSFM, −1,1 % pour ETS (différence
    non significative) ; MASE +2,8 à +3,5 % pour les TSFM contre +0,4 % pour ETS (différence
    significative pour 5 sur 6). (M pour le MASE)
  - M5 (moyenne) : MinT neutre (−1 à +1 % de WRMSSE) pour tous ; WLS-struct seule méthode qui
    aide tout le monde (−0,3 à −2,2 %).
  - Bottom-Up : neutre pour ETS, coûteux pour les TSFM en médiane ; en moyenne, +2 à +5 % sur
    M5 pour Chronos-2 et TimesFM 3. (M)
  - Par niveau : gain le plus net aux niveaux intermédiaires et croisés ; MinT dégrade le
    Total (H3 plutôt rejetée).
  - **[À COMPLÉTER : RUN-MOYENNE]** tableau central de la section 1 octies refait en moyenne.
    C'est la mise à jour la plus importante : elle dira si le coût de MinT en MASE (+3 %)
    survit à la moyenne.
- **5.4 In-context contre a posteriori** / *In-context versus post-hoc reconciliation*
  - Chronos-2 in-context : petit gain établi sur le mode série par série (−0,95 % MASE sur
    Tourism), nul sur M5 ; TimesFM 3 in-context ≈ Chronos-2 in-context.
  - La réconciliation reste utile par-dessus l'in-context sur Tourism (meilleur RMSSE :
    in-context + MinT), pas sur M5.
  - Taille et composition des groupes : moins de 1 % d'écart ; la hiérarchie entière est la
    meilleure ; groupes aléatoires ≈ sous-arbres de même taille.
  - Comparaison au papier Chronos-2 (15,2 % reproduit, 4,4 % non reproduit).
- **5.5 Top-Down et méthodes simples** / *Top-down and simple methods*
  - Proportions historiques : le pire (+20 % MASE) ; proportions des prévisions ≈ MinT en
    MASE mais +1,4 à +2,9 % de RMSSE ; mauvais sur l'autre dimension d'une hiérarchie
    groupée. OLS dégrade le MASE de 11 à 15 %.

### 6. Discussion / *Discussion* (2 p.)

- 6.1 **Le choix de la prévision ponctuelle conditionne les conclusions** : mécanisme
  médiane / moyenne, contrôle « somme du bas / Total », grille de quantiles.
- 6.2 **Quand la réconciliation vaut-elle le coup ?** Elle dépend des données (petit gain sur
  Tourism, rien sur M5) bien plus que du modèle de base ; le choix du modèle pèse plus que
  le choix de la méthode. Recommandation pratique : TSFM + WLS-struct (ou WLS-var) comme
  défaut sûr ; MinT seulement avec assez de résidus.
- 6.3 **Fiabilité de MinT à rang faible** : pannes sur 2 cellules sur 60 avec 28 résidus pour
  2 114 séries, imprévisibles, supprimées par λ = 1.
- 6.4 **Contamination et historique court** : profil 2014-2016, que nous ne pouvons pas
  trancher.
- 6.5 **Recommandations pour évaluer un TSFM sur une hiérarchie** (liste courte tirée de
  `failures_and_lessons.md`) : fixer la prévision ponctuelle, nettoyer le contexte de tous
  les modèles, assez d'origines, DM par blocs, reproduire un chiffre publié avant de s'y
  opposer.

### 7. Limites / *Limitations* (0,5 p.) — voir section 6 ci-dessous

### 8. Conclusion et travaux futurs / *Conclusion and future work* (0,5 p.) — voir section 7

### Annexes / *Appendices*

- A. Tableaux complets par niveau (Tourism, M5).
- B. Tests appariés complets (Holm, MCB).
- C. Expérience des groupes Chronos-2 (section 1 nonies).
- D. Reproduction du §6.5 de Chronos-2 étendu.
- E. Journal des échecs (version courte de `failures_and_lessons.md`).
- F. Détails d'implémentation (MinT à rang faible, queue exponentielle, nettoyage).

## 5. Figures et tableaux à garder

Règles de David pour les figures : une idée par image, titre descriptif (jamais
l'interprétation), pas de texte de conclusion, valeurs négatives dans une couleur distincte,
pourcentages centrés, matplotlib seul. Les figures TourismLarge actuelles viennent des runs en
médiane : **elles seront régénérées après [RUN-MOYENNE]** avec les mêmes scripts.

| # | Figure (dossier `results/figures/` du projet) | Section | Message | À refaire en moyenne |
|---|---|---|---|---|
| F1 | `01_tsfm_contre_ets.png` | 5.1 | Erreur de base de chaque TSFM rapportée à ETS, Tourism | oui |
| F2 | `02_avance_par_annee.png` | 5.1 / 6.4 | Écart TSFM / ETS par année de test, 2005-2016 | oui |
| F3 | `m5_moyenne/03_wrmsse_base.png` | 5.1 | WRMSSE de base, M5 | non |
| F4 | `m5_moyenne/01_impact_bu_total_mediane_moyenne.png` | 6.1 | Impact de BU sur le Total, médiane contre moyenne, M5 | non |
| F5 | `m5_moyenne/02_incoherence_total_mediane_moyenne.png` | 5.2 / 6.1 | Incohérence, médiane contre moyenne, M5 | non |
| F6 | `10_incoherence_par_annee.png` | 5.2 | Incohérence des bases par année, Tourism | oui |
| F7 | `m5_moyenne/08_incoherence_par_fenetre.png` | 5.2 | Incohérence des bases par fenêtre, M5 | non |
| F8 | `06_gain_mint_rmsse.png` + `07_gain_mint_mase.png` | 5.3 | Impact de MinT par modèle, Tourism (deux panneaux) | oui |
| F9 | `08_impact_mint_rmsse_boxplot.png` | 5.3 | Dispersion de l'impact de MinT sur les 12 années | oui |
| F10 | `m5_moyenne/04_impact_mint_wrmsse.png` | 5.3 | Impact de MinT par modèle, M5 | non |
| F11 | `m5_moyenne/07_impact_wls_struct_wrmsse.png` | 5.3 / 6.2 | Impact de WLS-struct par modèle, M5 | non |
| F12 | `groupes_chronos2/02_mase_vs_hierarchie_entiere.png` | 5.4 | Taille des groupes in-context | non (déjà en médiane, à signaler) |

En annexe seulement : `09_impact_mint_mase_boxplot.png`, `incoherence_par_niveau/*`,
`m5_moyenne/05` et `06`, `groupes_chronos2/01, 03-08`, les MCB (`fig9`, `fig10`).
Écartées : `03_effet_mint.png`, `04_methodes_reconciliation.png`,
`05_tableau_recapitulatif.png` (redondantes avec les tableaux T2 et T3).

**Tableaux**

- T1 : jeux de données et protocole (Données).
- T2 : précision de base, Tourism et M5 côte à côte (5.1). [RUN-MOYENNE]
- T3 : tableau central du gain de réconciliation, modèle × méthode, MASE / RMSSE / WRMSSE
  (5.3). [RUN-MOYENNE]
- T4 : tests appariés principaux, avec les tests par sous-arbre (5.1, 5.3).
  [TESTS-DÉPENDANCE]
- T5 : pannes de MinT (diagnostic de la section 1 undecies) (6.3).

## 6. Limites assumées

À écrire telles quelles dans la section 7 du preprint.

1. **Deux jeux de données seulement** : TourismLarge et un sous-échantillon de M5 (2 114
   séries sur 42 840). Labour, Traffic et Wiki2 sont chargés par le code mais n'ont pas été
   évalués. Les deux jeux sont très différents (lisse contre intermittent), ce qui donne de
   la portée aux résultats communs, mais pas de quoi généraliser.
2. **Évaluation ponctuelle uniquement** : CRPS, couverture des intervalles et réconciliation
   probabiliste (H4) non faits, bien que les quantiles soient en cache pour M5. ERM et ARIMA
   non évalués non plus.
3. **Contamination possible du pré-entraînement** : Tourism (et M5) ou des jeux proches
   figurent dans les corpus de certains TSFM. L'avance des TSFM s'efface sur 2014-2016 ;
   le fait que 4 familles de modèles aient le même profil pèse pour l'explication
   « historique court », sans exclure la fuite. Corpus non vérifiés modèle par modèle.
4. **MinT limité par les résidus sur M5** : 28 résidus à un pas pour 2 114 séries, d'où une
   covariance de rang faible et 2 pannes sur 60 cellules. Plus de résidus ou un λ minimal
   n'ont pas été testés.
5. **Médiane contre moyenne** : le premier run M5 et les campagnes Tourism principales ont
   tourné en médiane. M5 a été refait en moyenne (et en moyenne + queue pour 3 modèles, règle
   choisie après avoir vu les résultats, mais sur un critère qui ne regarde pas l'erreur).
   **[À COMPLÉTER : RUN-MOYENNE]** dire ici que Tourism suit désormais la même règle, ou
   assumer l'écart s'il reste.
6. **Puissance statistique dans le temps** : 12 origines sur Tourism, 6 sur M5 ; sur M5,
   aucun écart en erreur quadratique n'est établi dans le temps.
7. **Dépendance entre séries** : les tests entre séries (Wilcoxon, bootstrap) traitent les
   séries comme indépendantes alors qu'elles se recouvrent dans la hiérarchie.
   **[À COMPLÉTER : TESTS-DÉPENDANCE]** résultat du bootstrap par sous-arbre, ou limite
   maintenue.
8. **Zero-shot seulement**, avec les plus petites variantes de certains modèles (Moirai 2
   small, Chronos-Bolt small sur Tourism) ; pas de fine-tuning ni de covariables.
9. **Écart non expliqué avec le papier Chronos-2** (4,4 % in-context) : version des poids,
   prétraitement ou prévision ponctuelle ; cité comme non reproduit.

## 7. Travaux futurs

1. Évaluation et réconciliation probabilistes (CRPS, couverture), à partir des quantiles
   déjà en cache ; réconciliation par échantillons ou par quantiles.
2. Plus de hiérarchies (Labour, Traffic, Wiki2, M5 complet) et des jeux absents des corpus
   de pré-entraînement, pour trancher la question de la contamination.
3. MinT robuste pour les grandes hiérarchies : plus de pas de backtest, λ minimal, ERM.
4. Fine-tuning léger contre zero-shot : la réconciliation reste-t-elle utile ?
5. Réconciliation intégrée au modèle (contrainte de cohérence dans l'attention de groupe de
   Chronos-2, ou couche de projection en sortie).
6. Coût de calcul : réconcilier contre prévoir tous les niveaux.

## 8. Messages clés (pour l'abstract)

1. Les TSFM zero-shot sont plus précis qu'ETS sur les deux hiérarchies, mais surtout en
   erreur absolue sur Tourism et entre séries plutôt que dans le temps.
2. Ils ne sont pas cohérents par construction, même en in-context, et le niveau
   d'incohérence mesuré dépend d'abord de la prévision ponctuelle choisie.
3. La réconciliation garde un petit gain sur Tourism (−1 à −2 % de RMSSE, autant que pour
   ETS) et n'apporte presque rien sur M5 ; WLS-struct est le choix le plus sûr.
4. Le choix médiane / moyenne est le premier piège à éviter quand on réconcilie des sorties
   de TSFM.

## 9. Étapes de rédaction proposées

1. Valider ce plan avec David, puis avec Mme Malek (mail avec le résumé d'une page).
2. Intégrer [RUN-MOYENNE] et [TESTS-DÉPENDANCE], régénérer les figures marquées « oui ».
3. Rédiger Résultats puis Discussion ; Introduction et abstract en dernier.
4. Recherche bibliographique datée juste avant la soumission (related_work §7).
5. Choix du dépôt : arXiv (stat.ML / cs.LG) ; revue visée à discuter avec Mme Malek
   (International Journal of Forecasting, ou atelier NeurIPS/ICML sur les séries
   temporelles).
