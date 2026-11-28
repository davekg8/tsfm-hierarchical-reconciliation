# Plan du preprint

État au 27/11/2026 (mis à jour le soir avec les runs en moyenne). Ce plan s'appuie sur le
rapport [`docs/results/tourism_large/README.md`](../results/tourism_large/README.md) (sections 1
à 1 quindecies), sur [`m5_median_pitfall.md`](../results/m5_median_pitfall.md), sur
[`failures_and_lessons.md`](../failures_and_lessons.md) et sur
[`related_work.md`](../related_work.md). Les sections Méthode et Données sont rédigées en
brouillon dans [`methode_donnees.md`](methode_donnees.md) ; le résumé d'une page pour le mail
à Mme Malek est dans [`resume_une_page.md`](resume_une_page.md).

Les deux compléments attendus sont intégrés :

- **[RUN-MOYENNE]** : TourismLarge refait en moyenne des quantiles, 7 TSFM, 12 origines
  (`tourism_mean.yaml` puis `tourism_mean_tail.yaml`, run du 27/11, rapport section
  1 quaterdecies) ;
- **[TESTS-DÉPENDANCE]** : bootstrap par sous-arbres (États, magasins) et croisé (États x
  motifs, magasins x rayons), MCB sur le bas et sur les origines ; M5 en section 1 terdecies,
  Tourism en moyenne en section 1 quindecies.

> **Règle unique.** Tous les chiffres ci-dessous suivent la **règle finale** sur les deux jeux :
> moyenne des quantiles, avec queue exponentielle pour les grilles 0,1-0,9 (TimesFM 2.5,
> Moirai 2, Chronos-Bolt). Les chiffres en médiane ne servent plus qu'à l'analyse du piège
> (section 6.1). Écarts relatifs sur toutes les séries, 12 années de test (Tourism) ou
> 6 fenêtres (M5). « Dans le temps » = Diebold-Mariano par blocs ; « croisé » = bootstrap qui
> tire sous-arbres et motifs (rayons) en bloc, le plus prudent ; p-valeurs ajustées par Holm.
>
> **Ce qui a changé en passant à la moyenne (Tourism)** : les TSFM deviennent plus cohérents
> qu'ETS (H1 s'inverse), MinT ne leur apporte presque plus rien (H2), Bottom-Up ne coûte plus
> rien aux deux in-context, et l'avance robuste sur ETS passe du MASE au RMSSE.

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
   pour la multiplicité **et pour la dépendance entre séries** (bootstrap par sous-arbres et
   croisé, Owen 2007).
2. **Le gain de la réconciliation mesuré modèle par modèle**, avec un test sur la différence
   de gain entre un TSFM et ETS, plutôt que la seule comparaison « TSFM contre ETS ».
3. **Un piège de méthode documenté : le choix de la prévision ponctuelle.** La médiane, sortie
   par défaut des TSFM (et la « mean » de la bibliothèque Chronos), fausse l'incohérence,
   Bottom-Up et le gain de MinT : sur Tourism, elle fait passer les TSFM de « plus cohérents
   qu'ETS » à « 1,3 à 1,6 fois plus incohérents » et fabrique l'essentiel de l'apport de MinT ; la
   moyenne tirée d'une grille de quantiles tronquée à 0,1-0,9 laisse un biais sur données
   intermittentes, corrigé par une queue exponentielle. Contrôle proposé : la somme du bas
   rapportée au Total, avant toute réconciliation.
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
  - **TourismLarge** (rapport 1 quaterdecies et 1 quindecies) :

    | Modèle | MASE vs ETS | RMSSE vs ETS | Dans le temps | Croisé (États x motifs) |
    |---|---:|---:|---|---|
    | Chronos-2 in-context | −2,2 % | **−2,9 %** | les deux (p < 0,001) | RMSSE (p < 0,001) ; MASE p = 0,13 |
    | TimesFM 3 in-context | **−3,2 %** | −2,4 % | MASE (p < 0,001) | les deux (p = 0,011 et 0,029) |
    | TimesFM 2.5 | −1,3 % | −0,9 % | non | non |
    | Moirai 2 | −1,5 % | −1,2 % | non | non |
    | Chronos-Bolt | +4,5 % | +3,4 % | ETS meilleur (p = 0,01 / 0,04) | – |

    Avec MinT des deux côtés, Chronos-2 in-context bat ETS de 1,8 % (MASE) et 2,0 % (RMSSE),
    significatif dans le temps et en croisé pour les deux. Meilleur RMSSE : Chronos-2
    in-context avec ou sans MinT (0,685-0,686 contre 0,698 pour ETS + MinT) ; meilleur MASE :
    TimesFM 3 in-context sans réconciliation (0,740 contre 0,765). La différence entre les deux
    in-context n'est établie par aucun test.
  - **M5** (1 decies, 1 undecies, 1 terdecies) : les TSFM battent ETS de 5 à 8 % en WRMSSE,
    mais ni dans le temps (6 fenêtres) ni en croisé ; par magasins en bloc, seuls TimesFM 2.5
    (p < 0,001), Chronos-2 et TimesFM 3 in-context (p = 0,03). En métriques non pondérées,
    TimesFM 2.5 (MASE −6,4 %) et Chronos-2 (RMSSE −2,3 %) battent ETS même en croisé.
  - **Profil par année (Tourism)** : en moyenne, Chronos-2 in-context bat ETS chaque année
    dans les deux métriques (−1,1 à −3,3 % de MASE, −1,6 à −4,5 % de RMSSE) ; le creux de
    2014-2016 vu en médiane s'aplatit, ce qui affaiblit l'hypothèse d'une fuite sans
    l'écarter.
  - Message : l'avance des TSFM est petite (2-3 % sur Tourism) mais, pour les deux
    in-context, robuste à la dépendance entre séries ; celle de TimesFM 2.5 et Moirai 2 ne se
    distingue pas du bruit sur Tourism.
- **5.2 Incohérence des prévisions de base (H1)** / *Incoherence of base forecasts*
  - **Tourism** (moyenne des 7 niveaux agrégés, 12 années) : les TSFM sont **moins
    incohérents qu'ETS** : 4,9 % (Chronos-2 in-context) à 7,8 % (TimesFM 2.5) contre 9,5 %
    pour ETS. Au Total : 1,5-5 % contre 2,7 %. En médiane c'était l'inverse (12,5-14,9 %).
  - **M5** : ETS reste le moins incohérent (3,7 % contre 6,0 à 6,6 % pour Chronos-2 et
    TimesFM 3). La réponse à H1 dépend donc du jeu de données.
  - **Stabilité dans le temps (Tourism)** : l'incohérence des TSFM varie peu d'une année à
    l'autre (écart-type 0,4-1,0 point), celle d'ETS beaucoup plus (4,9 points), surtout à
    cause de 2005, l'année au plus court historique (24,9 %, contre 6,9-9,7 % les autres
    années). Hors 2005, ETS reste plus variable mais l'écart se réduit. Toutes les courbes
    remontent en 2015-2016, Chronos-2 in-context restant le plus bas chaque année (figure
    `tourism_moyenne/09_incoherence_par_annee.png`). Sur M5, ce constat ne se retrouve pas.
  - L'in-context aide un peu sans rendre cohérent : Chronos-2 4,9 % en in-context contre 6,6 %
    série par série (Tourism), 6,0 % contre 6,4 % (M5) ; TimesFM 3 6,6 % contre 7,5 %.
- **5.3 Gain de la réconciliation, modèle par modèle (H2, H3)** / *Reconciliation gain per
  model*
  - **Tourism, impact de chaque méthode sur chaque modèle** (toutes séries, 12 années ;
    RMSSE / MASE) :

    | Modèle | MinT | WLS-var | WLS-struct | Bottom-Up | TD prop. des prévisions | OLS |
    |---|---|---|---|---|---|---|
    | ETS | **−1,1** / +0,4 | −0,8 / +0,2 | +0,7 / +4,4 | +0,1 / −0,3 | +0,3 / +0,8 | +4,1 / +11,5 |
    | Chronos-2 in-context | −0,1 / +0,8 | −0,1 / +0,6 | +0,2 / +2,6 | +0,1 / −0,1 | +0,2 / +0,3 | +1,7 / +5,7 |
    | TimesFM 3 in-context | −0,2 / +1,6 | −0,2 / +0,9 | +0,3 / +4,0 | +0,6 / +0,1 | +0,6 / +1,2 | +2,5 / +8,4 |
    | Chronos-2 | −0,5 / +0,4 | −0,5 / +0,2 | 0,0 / +2,6 | +0,5 / +0,3 | +0,4 / +0,1 | +3,1 / +8,6 |
    | TimesFM 3 | −0,5 / +1,2 | −0,5 / +0,6 | −0,1 / +3,8 | +1,1 / +0,6 | +0,7 / +1,2 | +2,5 / +8,6 |
    | TimesFM 2.5 | −0,8 / +1,0 | −0,7 / +0,4 | −0,5 / +3,1 | +1,8 / +1,1 | +0,1 / +0,4 | +1,5 / +7,2 |
    | Moirai 2 | −0,5 / +0,8 | −0,4 / +0,5 | 0,0 / +3,3 | +0,8 / +0,4 | +0,3 / +0,8 | +2,3 / +8,1 |
    | Chronos-Bolt | −2,4 / −1,1 | −0,6 / +0,1 | −0,7 / +1,4 | +1,6 / +1,1 | −0,3 / −0,7 | +2,0 / +6,4 |

    (en %, négatif = erreur plus faible.) MinT apporte **moins** aux TSFM qu'à ETS en RMSSE
    (−0,1 à −0,8 % contre −1,1 %, sauf Chronos-Bolt, le moins bon modèle) et leur coûte
    +0,4 à +1,6 % de MASE. Tests (1 quindecies) : pour les TSFM, aucun gain de MinT en RMSSE
    n'est significatif, même par sous-arbres ; son coût en MASE pour les deux in-context
    tient dans le temps et par sous-arbres, pas en croisé. Pour ETS, −1,1 % de RMSSE tient
    dans le temps (p < 0,001) et par sous-arbres, pas en croisé.
  - **M5** : MinT neutre (−1 à +1 % de WRMSSE) pour tous ; WLS-struct −0,3 à −2,2 %, aucune
    méthode avec un effet établi (1 terdecies).
  - **Bottom-Up** : sur Tourism, neutre pour ETS et les deux in-context sur l'ensemble des
    niveaux ; sur le Total, +7,8 % de RMSSE (Chronos-2 in-context) et +10,2 % (TimesFM 3
    in-context) contre +14,5 % pour ETS, mais +19 à +34 % pour les grilles 0,1-0,9. Sur M5,
    +2 à +5 % pour Chronos-2 et TimesFM 3.
  - Par niveau : MinT dégrade le Total (H3 plutôt rejetée).
  - Message : **la réconciliation a posteriori corrigeait surtout le biais de la médiane** ;
    avec une prévision ponctuelle sans biais, elle n'a d'effet établi sur aucun TSFM, sur
    aucun des deux jeux. Elle reste utile pour obtenir des prévisions cohérentes, à coût quasi
    nul (MinT, WLS-var, Bottom-Up pour les in-context).
- **5.4 In-context contre a posteriori** / *In-context versus post-hoc reconciliation*
  - Chronos-2 in-context contre série par série : −1,7 % de MASE et −1,4 % de RMSSE sur
    Tourism (significatif dans le temps, p = 0,01), nul sur M5 ; TimesFM 3 in-context contre
    série par série : −0,7 / −0,6 %, non significatif. TimesFM 3 in-context ≈ Chronos-2
    in-context (aucun test ne les sépare).
  - La réconciliation n'apporte plus rien par-dessus l'in-context : Chronos-2 in-context +
    MinT et sans MinT ont le même RMSSE (0,685 et 0,686, −0,1 %), et MinT coûte 0,8 % de
    MASE. En médiane, in-context + MinT était le meilleur couple : ce n'est plus le cas.
  - Taille et composition des groupes : moins de 1 % d'écart ; la hiérarchie entière est la
    meilleure ; groupes aléatoires ≈ sous-arbres de même taille.
  - Comparaison au papier Chronos-2 (15,2 % reproduit, 4,4 % non reproduit).
- **5.5 Top-Down et méthodes simples** / *Top-down and simple methods*
  - Proportions historiques (moyenne des proportions ou proportion des moyennes) : le pire,
    +16 à +24 % de MASE et de RMSSE pour tous les modèles.
  - Proportions des prévisions : quasi neutre en moyenne (+0,1 à +1,2 % de MASE, +0,1 à
    +0,7 % de RMSSE pour les TSFM) et à égalité avec MinT pour Chronos-2 in-context (aucun
    écart significatif) ; mauvais sur l'autre dimension d'une hiérarchie groupée.
  - OLS dégrade le MASE de 5,7 à 11,5 % ; WLS-struct le dégrade de 1,4 à 4,4 %.

### 6. Discussion / *Discussion* (2 p.)

- 6.1 **Le choix de la prévision ponctuelle conditionne les conclusions** : mécanisme
  médiane / moyenne, contrôle « somme du bas / Total », grille de quantiles.
- 6.2 **Quand la réconciliation vaut-elle le coup ?** Une fois la prévision ponctuelle sans
  biais, elle n'améliore la précision d'aucun TSFM de façon établie, ni sur Tourism ni sur
  M5 ; elle garde un petit gain pour ETS sur Tourism (−1,1 % de RMSSE). Le choix du modèle
  pèse plus que le choix de la méthode. Recommandation pratique : réconcilier pour la
  cohérence, avec une méthode qui ne coûte presque rien (WLS-var, MinT avec assez de
  résidus, Bottom-Up pour les in-context), pas pour gagner en précision.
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
pourcentages centrés, matplotlib seul. Les figures TourismLarge en moyenne sont dans
`results/figures/tourism_moyenne/` et `results/figures/dependance/tourism_moyenne_*` ; les
anciennes figures Tourism en médiane (`01` à `10`) ne servent plus qu'à la section 6.1.

| # | Figure (dossier `results/figures/` du projet) | Section | Message | État |
|---|---|---|---|---|
| F1 | `tourism_moyenne/05_ecart_ets_mase.png` + `06_ecart_ets_rmsse.png` | 5.1 | Erreur de base de chaque TSFM rapportée à ETS, Tourism | moyenne (remplace `01_tsfm_contre_ets.png`) |
| F2 | `tourism_moyenne/07_ecart_ets_par_annee_mase.png` + `08_…_rmsse.png` | 5.1 / 6.4 | Écart TSFM / ETS par année de test, 2005-2016 | moyenne (remplace `02_avance_par_annee.png`) |
| F2b | `dependance/tourism_moyenne_02_ecart_ets_rmsse.png` | 5.1 | Intervalles à 95 % selon le rééchantillonnage, RMSSE contre ETS | moyenne |
| F3 | `m5_moyenne/03_wrmsse_base.png` | 5.1 | WRMSSE de base, M5 | non |
| F4 | `m5_moyenne/01_impact_bu_total_mediane_moyenne.png` | 6.1 | Impact de BU sur le Total, médiane contre moyenne, M5 | non |
| F5 | `m5_moyenne/02_incoherence_total_mediane_moyenne.png` | 5.2 / 6.1 | Incohérence, médiane contre moyenne, M5 | non |
| F6 | `tourism_moyenne/09_incoherence_par_annee.png` | 5.2 | Incohérence des bases par année, Tourism | moyenne (remplace `10_incoherence_par_annee.png`) |
| F6b | `tourism_moyenne/01_incoherence_mediane_moyenne.png` | 5.2 / 6.1 | Incohérence, médiane contre moyenne, Tourism | moyenne |
| F7 | `m5_moyenne/08_incoherence_par_fenetre.png` | 5.2 | Incohérence des bases par fenêtre, M5 | non |
| F8 | `tourism_moyenne/03_impact_mint_rmsse.png` + `04_impact_mint_mase.png` | 5.3 | Impact de MinT par modèle, Tourism | moyenne (remplace `06`, `07`) |
| F9 | `dependance/tourism_moyenne_06_impact_mint_rmsse.png` | 5.3 | Impact de MinT par modèle, intervalles selon le rééchantillonnage | moyenne (remplace le boxplot `08`) |
| F9b | `tourism_moyenne/02_impact_bu_total_rmsse.png` | 5.3 | Impact de Bottom-Up sur le Total | moyenne |
| F10 | `m5_moyenne/04_impact_mint_wrmsse.png` | 5.3 | Impact de MinT par modèle, M5 | non |
| F11 | `m5_moyenne/07_impact_wls_struct_wrmsse.png` | 5.3 / 6.2 | Impact de WLS-struct par modèle, M5 | non |
| F12 | `groupes_chronos2/02_mase_vs_hierarchie_entiere.png` | 5.4 | Taille des groupes in-context | non (déjà en médiane, à signaler) |

En annexe seulement : `09_impact_mint_mase_boxplot.png`, `incoherence_par_niveau/*`,
`m5_moyenne/05` et `06`, `groupes_chronos2/01, 03-08`, les MCB (`fig9`, `fig10`).
Écartées : `03_effet_mint.png`, `04_methodes_reconciliation.png`,
`05_tableau_recapitulatif.png` (redondantes avec les tableaux T2 et T3).

**Tableaux**

- T1 : jeux de données et protocole (Données).
- T2 : précision de base, Tourism et M5 côte à côte (5.1) : tableau de la section 5.1 + M5
  (rapport 1 undecies).
- T3 : tableau central du gain de réconciliation, modèle × méthode (5.3) : tableau de la
  section 5.3 pour Tourism, `m5_mean_tail` pour M5 (WRMSSE).
- T4 : tests appariés principaux (5.1, 5.3) : DM par blocs, bootstrap par sous-arbres et
  croisé, Holm ; tableaux des sections 1 terdecies (M5) et 1 quindecies (Tourism).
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
   figurent dans les corpus de certains TSFM. En médiane, l'avance des TSFM s'effaçait sur
   2014-2016 ; en moyenne, Chronos-2 in-context bat ETS chaque année, avec un léger creux en
   2013-2014. Le profil, commun à 4 familles de modèles et moins marqué en moyenne, pèse pour
   l'explication « historique court », sans exclure la fuite. Corpus non vérifiés modèle par modèle.
4. **MinT limité par les résidus sur M5** : 28 résidus à un pas pour 2 114 séries, d'où une
   covariance de rang faible et 2 pannes sur 60 cellules. Plus de résidus ou un λ minimal
   n'ont pas été testés.
5. **Médiane contre moyenne** : le premier run M5 et les campagnes Tourism principales ont
   tourné en médiane. M5 a été refait en moyenne (et en moyenne + queue pour 3 modèles, règle
   choisie après avoir vu les résultats, mais sur un critère qui ne regarde pas l'erreur).
   Tourism a été refait le 27/11 avec la même règle : les deux jeux sont comparables. Sur
   Tourism, la queue n'est pas nécessaire (elle coûte 1-2 % de MASE à TimesFM 2.5, Moirai 2
   et Chronos-Bolt sans gain de RMSSE) ; on la garde pour une règle unique.
6. **Puissance statistique dans le temps** : 12 origines sur Tourism, 6 sur M5 ; sur M5,
   aucun écart en erreur quadratique n'est établi dans le temps.
7. **Dépendance entre séries** : traitée par un bootstrap qui tire des sous-arbres entiers,
   puis sous-arbres et motifs croisés. Limite restante : 8 grappes géographiques sur Tourism,
   14 sur M5, et 4 à 7 motifs ou rayons, donc des intervalles croisés larges et un test
   plutôt conservateur ; plusieurs effets (impact de MinT pour ETS, avance des TSFM en
   WRMSSE sur M5) ne tiennent que par sous-arbres.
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

1. Les deux TSFM in-context (Chronos-2, TimesFM 3) sont plus précis qu'ETS sur Tourism, de
   2 à 3 %, de façon robuste dans le temps et à la dépendance entre séries ; sur M5, l'avance
   des TSFM (5-8 % de WRMSSE) n'est pas établie sous les tests prudents.
2. Ils ne sont pas cohérents par construction, même en in-context, mais avec une prévision
   ponctuelle sans biais ils sont moins incohérents qu'ETS sur Tourism (4,9-7,8 % contre
   9,5 %) et plus sur M5.
3. Une fois la prévision ponctuelle sans biais, la réconciliation a posteriori n'améliore la
   précision d'aucun TSFM de façon établie (MinT : −0,1 à −0,8 % de RMSSE sur Tourism, neutre
   sur M5) ; elle sert la cohérence, à coût quasi nul.
4. Le choix médiane / moyenne est le premier piège à éviter : en médiane, on aurait conclu
   que les TSFM sont plus incohérents qu'ETS et que MinT leur est utile.

## 9. Étapes de rédaction proposées

1. Valider ce plan avec David, puis avec Mme Malek (mail avec le résumé d'une page).
2. ~~Intégrer [RUN-MOYENNE] et [TESTS-DÉPENDANCE], régénérer les figures en moyenne~~
   (fait le 27/11).
3. Rédiger Résultats puis Discussion ; Introduction et abstract en dernier.
4. Recherche bibliographique datée juste avant la soumission (related_work §7).
5. Choix du dépôt : arXiv (stat.ML / cs.LG) ; revue visée à discuter avec Mme Malek
   (International Journal of Forecasting, ou atelier NeurIPS/ICML sur les séries
   temporelles).
