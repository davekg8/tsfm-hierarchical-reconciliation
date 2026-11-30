# État de l'art

Ce document situe notre question par rapport à deux littératures qui se sont peu croisées jusqu'ici : la **réconciliation de prévisions hiérarchiques** et les **modèles de fondation pour séries temporelles** (TSFM). Il se termine par une liste de lecture priorisée et par le positionnement du projet.

> Recherche bibliographique arrêtée au 24 novembre 2026, vérifiée et complétée le 30 novembre 2026 (fichier BibTeX associé : `paper/references.bib`). Les points marqués **(à vérifier)** n'ont pas été lus dans le texte intégral.

---

## 1. Réconciliation hiérarchique classique

### 1.1 Cadre commun

Une hiérarchie de `n` séries dont `m` au niveau le plus bas s'écrit `y_t = S · b_t`, avec `S` (n × m) la matrice de sommation. Des prévisions de base `ŷ` produites indépendamment pour chaque série sont en général **incohérentes** (`ŷ ∉ span(S)`). Les méthodes linéaires de réconciliation produisent `ỹ = S · G · ŷ` ; le choix de `G` définit la méthode. Panagiotelis et al. (2021) donnent la lecture géométrique : toute méthode de la famille OLS/WLS/MinT est une **projection** sur le sous-espace cohérent, et une projection orthogonale (au sens de `W`) ne peut pas dégrader la perte quadratique totale.

C'est ce cadre que suit `src/tsfm_hier/reconciliation.py`.

### 1.2 Méthodes à un seul niveau

- **Bottom-Up (BU)** : `G = [0 | I_m]`. Aucune perte d'information au bas, mais le bruit des séries fines remonte. Référence historique : Dunn, Williams & DeChaine (1976) ; discussion dans Gross & Sohl (1990).
- **Top-Down (TD)** : désagrégation du total par des proportions historiques (Gross & Sohl, 1990) ou par des proportions prévues (Athanasopoulos, Ahmed & Hyndman, 2009, sur Tourism). TD est biaisé dès que les proportions changent dans le temps, ce qui le rend souvent inférieur aux méthodes par combinaison optimale.
- **Middle-Out** : combinaison des deux à partir d'un niveau intermédiaire.

### 1.3 Combinaison optimale (famille des moindres carrés)

- **OLS** — Hyndman, Ahmed, Athanasopoulos & Shang (2011). Premier article à traiter toutes les prévisions de base comme information et à les projeter sur l'espace cohérent avec `W = I`.
- **WLS** — Hyndman, Lee & Wang (2016) pour le calcul rapide sur grandes hiérarchies ; Athanasopoulos et al. (2017) introduisent la mise à l'échelle **structurelle** (`W = diag(S·1)`), utile quand les résidus sont indisponibles (ce qui est notre cas en zero-shot, voir §4.2).
- **MinT** — Wickramasuriya, Athanasopoulos & Hyndman (2019). `G = (S' W⁻¹ S)⁻¹ S' W⁻¹` avec `W` la covariance des erreurs de prévision à un pas ; minimise la trace de la covariance des erreurs réconciliées sous contrainte d'absence de biais. La variante **MinT-shrink** (shrinkage de Schäfer-Strimmer vers la diagonale) est la plus utilisée en pratique, la covariance d'échantillon étant instable quand `n` dépasse la longueur des résidus.
- **ERM** — Ben Taieb & Koo (2019). Lève la contrainte d'absence de biais et apprend `G` par régression régularisée ; meilleur quand les prévisions de base sont biaisées. Point important pour nous : un TSFM zero-shot n'a aucune raison d'être non biaisé sur une série donnée.
- **Extensions récentes** : réconciliation robuste à l'erreur d'estimation de `W` (Aikawa et al., 2025, programme semi-défini sur un ensemble d'incertitude autour de la covariance) ; réconciliation **multivariée** de plusieurs variables partageant la même hiérarchie via `I ⊗ S` (Pinheiro, Bulhões, Hyndman & Canas Rodrigues, 2026) ; non-négativité (Wickramasuriya, Turlach & Hyndman, 2020).

### 1.4 Hiérarchies temporelles et croisées

- Hiérarchies temporelles (THieF) : Athanasopoulos, Hyndman, Kourentzes & Petropoulos (2017).
- Réconciliation croisée (transversale × temporelle) : Kourentzes & Athanasopoulos (2019) sur le tourisme australien ; Di Fonzo & Girolimetto (2023) pour la formulation optimale et ses heuristiques.

Hors périmètre pour l'instant, mais pertinent en phase 5 si l'on compare des TSFM interrogés à plusieurs fréquences.

### 1.5 Réconciliation probabiliste

- Ben Taieb, Taylor & Hyndman (2017, ICML) : prévisions probabilistes cohérentes par échantillonnage et copules ; application à la demande électrique dans Ben Taieb, Taylor & Hyndman (2021, JASA).
- Jeon, Panagiotelis & Petropoulos (2019) : réconciliation d'échantillons (permutations, tri par rang).
- Panagiotelis, Gamakumara, Athanasopoulos & Hyndman (2023) : définition rigoureuse de la cohérence probabiliste, propriétés des projections, optimisation directe de l'energy score. **Article de référence pour H4.**
- Wickramasuriya (2024) : réconciliation probabiliste dans le cadre gaussien.
- Évaluation : CRPS par série ne suffit pas, il faut aussi un score multivarié (energy score, variogram score), voir Panagiotelis et al. (2023).
- **Non-additivité des quantiles et choix de la prévision ponctuelle** : Kolassa (2020, 2023) et Gneiting (2011) rappellent que la médiane minimise le MAE mais ne s'additionne pas sur une hiérarchie, contrairement à la moyenne. Hu & Kang (2026, `arXiv:2609.15167`) formalisent cet écart entre cohérence de la distribution, des quantiles marginaux et des décisions, avec une illustration sur le tourisme australien (renversement de classements moyenne vs quantile selon la perte) — directement lié à notre analyse du piège médiane/moyenne (§6.1 du preprint).

### 1.6 Synthèses et outils

- **Revue** : Athanasopoulos, Hyndman, Kourentzes & Panagiotelis (2024), *Forecast reconciliation: A review*, IJF 40(2), 430-456. Point d'entrée à lire en premier.
- **Logiciels** : `hierarchicalforecast` (Olivares et al., 2022/2024, Nixtla), contre lequel nos implémentations sont testées ; `fable`/`hts` en R ; `FoReco` (Girolimetto & Di Fonzo) pour le croisé.

---

## 2. Cohérence apprise de bout en bout (sans TSFM)

Une seconde famille intègre la contrainte dans l'apprentissage d'un réseau au lieu d'une projection a posteriori. Elle est la plus proche conceptuellement d'un TSFM multivarié.

- **HierE2E** — Rangapuram et al. (2021, ICML) : projection différentiable sur l'espace cohérent dans la dernière couche d'un DeepVAR ; cohérence exacte par construction.
- **SHARQ** — Han et al. (2021, AISTATS) : quantiles réconciliés par régularisation.
- **PROFHiT** — Kamarthi et al. (2022/2023, KDD 2023, `arXiv:2206.07940`) : cohérence probabiliste souple, robuste aux séries manquantes.
- **DPMN** — Olivares et al. (2024, IJF) : mélanges de Poisson cohérents pour données de comptage (pertinent pour M5).
- **CoRe** — Cristian, Harsha, Perakis & Quanz (2025, arXiv 2502.15983) : pénalité de cohérence sur la dernière couche linéaire, testée sur Traffic, Labour et Tourism-Large, y compris avec 20 % de séries du bas supprimées.
- Apprentissage automatique pour la réconciliation : Spiliotis et al. (2021), réconciliation non linéaire par arbres de régression.

Leçon pour nous : ces méthodes montrent qu'un modèle **qui voit toute la hiérarchie** peut être cohérent sans projection. Mais elles sont entraînées sur la hiérarchie cible, alors qu'un TSFM zero-shot ne l'est pas.

---

## 3. Modèles de fondation pour séries temporelles

### 3.1 Modèles univariés (prévision série par série)

| Modèle | Référence | Remarque pour notre projet |
|---|---|---|
| Chronos / Chronos-Bolt | Ansari et al. (2024, TMLR) | Tokenisation par quantification, sortie probabiliste par échantillons (Chronos) ou quantiles (Bolt). Base de notre phase 1. |
| TimesFM (1.0 → 2.5) | Das et al. (2024, ICML) | Décodeur pur, patchs ; quantiles `0.1…0.9` en tête de sortie. |
| Moirai 2.0 | Liu et al. (2025/2026, `arXiv:2511.11698`) | Décodeur pur, patch unique, perte quantile (`0.1…0.9`), **univarié** (contrairement à Moirai 1.0). Évalué sur TourismLarge et M5. |
| Lag-Llama | Rasul et al. (2023/2024, `arXiv:2310.08278`) | Décodeur probabiliste à lags ; souvent dépassé dans les benchmarks récents. |
| TimeGPT-1 | Garza, Challu & Mergenthaler-Canseco (2023/2024, `arXiv:2310.03589`) | Fermé, accès par API ; Nixtla l'interface directement avec `hierarchicalforecast`. |
| TiRex | Auer et al. (2025, `arXiv:2505.23719`) | xLSTM, fort sur GIFT-Eval ; candidat à ajouter. |

Appliqués série par série, ces modèles n'ont **aucun mécanisme** pour respecter les contraintes d'agrégation : l'incohérence est attendue (H1). La question ouverte est son ampleur relative à ETS/ARIMA.

### 3.2 Modèles multivariés ou « in-context »

- **Moirai 1.0** — Woo et al. (2024, ICML) : encodeur masqué, attention « any-variate » qui aplatit les variables ; coût mémoire quadratique en nombre de séries (remplacé par Moirai 2.0, univarié, voir §3.1).
- **Toto** — Cohen et al. (2025, `arXiv:2505.14766`, Datadog) : attention alternée temps / variables, entraîné sur des métriques d'observabilité.
- **TimesFM 3.0** — Jain & Sen (août 2026, Google Research Blog ; `google/timesfm-3.0-pytorch`) : 330 M de paramètres, décodeur avec attention alternée temps / variables, décodage non-autorégressif en une passe, grille `0.1…0.9` ; pas de papier arXiv dédié à date. Évalué en mode série par série et in-context sur TourismLarge et M5.
- **Chronos-2** — Ansari et al. (2025, arXiv 2510.15821, rapport technique) : 120 M de paramètres, encodeur seul, **attention de groupe** qui agrège l'information entre séries d'un même groupe à chaque patch, coût linéaire en nombre de séries. Permet un apprentissage in-context entre séries liées sans réentraînement.
- **Chronos-2, version étendue** — Ansari et al. (2026, arXiv 2610.41956), §6.5 et annexe A.8, lus dans le texte intégral (v1, 30 oct. 2026) :
  - **Jeux** : Tourism-Q (89 séries, 4 niveaux, trimestriel, 1998-2006, H = 8) et Tourism-M (555 séries dont 304 au bas, 8 niveaux, croisement géographie × motif, mensuel, 1998-2016, 228 observations, H = 12). **Tourism-M est notre TourismLarge.** Une seule fenêtre de test (les 12 derniers mois d'après les longueurs données, donc 2016 ; le texte ne le dit pas explicitement).
  - **Deux configurations** : Chronos-2 (U), série par série, et Chronos-2 (ICL), « toutes les séries de la hiérarchie passées ensemble comme une entrée multivariée ». Aucune taille de groupe ni sous-groupe n'est mentionnée : les 555 séries sont dans un seul groupe, comme chez nous.
  - **Métrique** (reprise de Rangapuram et al., 2021) : pour chaque série agrégée i et chaque pas t, |(S ŷ_b)_i,t − ŷ_i,t| / |ŷ_i,t|, avec ŷ_b les prévisions « moyennes » du bas ; moyenne et maximum sur toutes les séries agrégées et tous les pas. C'est **la même formule que notre `relative_incoherence`** (src/tsfm_hier/coherence.py). Seule l'agrégation diffère : eux font la moyenne sur les 251 séries agrégées (chaque série pèse pareil, donc les niveaux fins dominent), nous faisons la moyenne par niveau puis sur les 7 niveaux agrégés. Sur nos runs, les deux agrégations donnent des chiffres proches (écart d'un point environ).
  - **Résultats** : erreur de cohérence moyenne 3,8 % → 2,0 % (Tourism-Q) et 15,2 % → 4,4 % (Tourism-M) en passant de U à ICL. Puis Bottom-Up probabiliste (100 échantillons tirés des quantiles du bas) pour tous les modèles ; Chronos-2 (ICL) + BU a la meilleure SQL médiane (0,56 et 0,60) devant HierE2E, ETS + BU et ARIMA + BU. Pas de MinT, OLS ni WLS (« more sophisticated reconciliation methods could also be applied »).
  - **Guide d'utilisation (annexe A.9)** : pré-entraînement avec des groupes d'au plus 32 séries ; bénéfices du cross-learning observés jusqu'à environ 256 séries, au-delà les auteurs recommandent des sous-groupes ou un fine-tuning. Leur propre expérience Tourism-M (555 séries) dépasse cette limite.
  - **Notre reproduction** (TourismLarge, Chronos-2 zero-shot sur CPU, leur métrique, 2026-11-26) : Chronos-2 (U) avec la médiane q0,5 donne **15,2 %** sur 2016, exactement leur chiffre. *Déduction* : leurs « mean forecasts » sont la sortie `mean` de `predict_quantiles`, qui dans la bibliothèque chronos est **la médiane** (commentaire du code : « the median is returned as the mean here »). En revanche leur 4,4 % pour l'ICL **n'est pas reproduit** : nous obtenons 16,4 % avec un groupe de 555, et 16 à 18 % avec `cross_learning` par lots de 100 ou 256, dans trois ordres de séries différents. Sur 12 origines (2005-2016), l'ICL avec médiane ne réduit pas l'incohérence (15,0 % contre 14,5 % en U). Avec la moyenne des déciles q0,1…q0,9, l'incohérence tombe à 7,2 % (U) et 6,2 % (ICL) en moyenne sur 12 origines, 8,2 % et 7,0 % sur 2016 : l'ICL aide un peu, sans atteindre 4,4 %. L'écart restant tient à quelque chose que le papier ne décrit pas (version des poids, prétraitement, prévision ponctuelle retenue pour les agrégats) : à signaler comme non reproduit, sans le présenter comme une erreur du papier.

Ce dernier travail reste le point de comparaison le plus direct pour notre étude (voir §4.1 et §5).

### 3.3 Benchmarks et regards critiques

- Benchmarks : GIFT-Eval (Aksu et al., 2024), fev / fev-bench (Shchur et al., 2025), Chronos Benchmark II. Aucun ne rapporte de métrique de cohérence hiérarchique ni d'évaluation par niveau d'agrégation.
- Karaouli et al. (2025, arXiv 2510.00742) : les TSFM restent liés à leurs domaines de pré-entraînement ; un modèle léger entraîné de zéro peut faire jeu égal sur une série hors distribution.
- **Fuite de données** : plusieurs jeux hiérarchiques classiques (Tourism, M5, Traffic) ou leurs proches figurent dans les corpus de pré-entraînement de certains TSFM. À documenter modèle par modèle à partir de leurs fiches **(à vérifier)**.

---

## 4. Ce que la littérature ne dit pas encore

### 4.1 Le trou

1. **Aucune étude systématique** de l'incohérence des TSFM *univariés* zero-shot sur des hiérarchies standard, comparée à ETS/ARIMA. Les articles TSFM ne mesurent pas la cohérence, les articles de réconciliation n'utilisent pas de TSFM.
2. **Aucune évaluation** de BU / TD / OLS / WLS / MinT / ERM appliqués à des prévisions de base TSFM, avec tests statistiques entre méthodes et analyse par niveau.
3. Le seul résultat TSFM × hiérarchie identifié (Chronos-2 étendu) porte sur **un seul modèle**, **une seule famille de jeux** (Tourism-Q / Tourism-M), **une seule fenêtre de test**, et n'applique que le Bottom-Up, pas OLS / WLS / MinT aux mêmes prévisions de base. Sa baisse d'incohérence par l'in-context (15,2 % → 4,4 % sur Tourism-M) n'est pas retrouvée dans nos runs (voir §3.2) : c'est un résultat à **citer et discuter**, pas à reprendre comme acquis, et nous ne pouvons pas présenter l'émergence de la cohérence par l'in-context comme une découverte à nous.
4. La réconciliation **probabiliste** de sorties TSFM (échantillons Chronos, quantiles TimesFM/Bolt) n'est pas étudiée.

### 4.2 Difficultés méthodologiques propres aux TSFM

- **Résidus in-sample** : WLS-var et MinT exigent la covariance des erreurs à un pas. Un TSFM zero-shot n'a pas de résidus d'ajustement ; il faut les produire par **fenêtres glissantes** (prévisions à un pas sur l'historique), ce qui coûte cher et peut fuiter si le contexte chevauche le test. WLS-struct et OLS n'ont pas ce problème.
- **Biais** : la condition d'absence de biais de MinT est discutable pour un TSFM zero-shot, ce qui donne un intérêt particulier à ERM (Ben Taieb & Koo, 2019).
- **Sorties probabilistes hétérogènes** : échantillons (Chronos, Lag-Llama) contre quantiles (Bolt, TimesFM, Chronos-2). La réconciliation par échantillons suppose de reconstruire des échantillons à partir de quantiles, ou d'utiliser des approches par quantiles (SHARQ).
- **Échelle** : M5 (≈ 42 840 séries) rend MinT-sample impossible et MinT-shrink coûteux ; le multivarié in-context est borné par la mémoire.

---

## 5. Positionnement de notre question

Notre question — *les TSFM zero-shot rendent-ils la réconciliation superflue ?* — se situe exactement à l'intersection vide décrite au §4.1. Nous apportons :

1. **Une mesure** de l'incohérence brute de plusieurs TSFM univariés, par niveau, sur cinq hiérarchies, contre ETS/ARIMA (H1).
2. **Un test** du gain de chaque méthode de réconciliation appliquée aux TSFM, par niveau et avec tests de Friedman / Nemenyi / MCB (H2, H3).
3. **La réconciliation probabiliste** des sorties TSFM (H4).
4. **Une comparaison directe entre deux voies vers la cohérence** :
   - *voie a posteriori* : TSFM univarié + MinT / WLS / ERM ;
   - *voie in-context* : TSFM multivarié (Chronos-2 avec attention de groupe, éventuellement Moirai / Toto) recevant la hiérarchie entière, suivi ou non d'un BU.
   Chronos-2 en mode in-context devient donc un **concurrent** à part entière dans le protocole, pas seulement un modèle de base de plus.

Ce qui nous distingue du travail Chronos-2 étendu : plusieurs TSFM, plusieurs jeux au-delà de Tourism, toutes les méthodes classiques (pas seulement BU), analyse par niveau, et la question explicite de savoir si la réconciliation *ajoute* encore quelque chose une fois l'in-context utilisé.

Résultats possibles, tous publiables :
- la réconciliation garde un gain net → les TSFM ne dispensent pas de la boîte à outils classique ;
- le gain disparaît au haut mais persiste au bas → recommandation pratique (TSFM + BU partiel / MinT ciblé) ;
- l'in-context égale ou bat MinT → la cohérence se déplace dans le modèle, et la réconciliation devient un simple garde-fou.

---

## 6. Liste de lecture priorisée

**Priorité 1 — socle principal**

- [ ] Athanasopoulos, Hyndman, Kourentzes & Panagiotelis (2024). *Forecast reconciliation: A review.* IJF 40(2), 430-456. https://ideas.repec.org/a/eee/intfor/v40y2024i2p430-456.html
- [ ] Wickramasuriya, Athanasopoulos & Hyndman (2019). *Optimal forecast reconciliation for hierarchical and grouped time series through trace minimization.* JASA 114(526), 804-819.
- [x] Ansari et al. (2026). *Chronos-2: A foundation model for multivariate time series forecasting.* arXiv 2610.41956, §6.5 et annexe A.8 lus le 26/11. https://arxiv.org/abs/2610.41956
- [ ] Ansari et al. (2025). *Chronos-2: From univariate to universal forecasting.* arXiv 2510.15821. https://arxiv.org/abs/2510.15821
- [ ] Panagiotelis, Gamakumara, Athanasopoulos & Hyndman (2023). *Probabilistic forecast reconciliation: Properties, evaluation and score optimisation.* EJOR 306(2), 693-706.

**Priorité 2 — modèles évalués et méthodes centrales**

- [ ] Hyndman, Ahmed, Athanasopoulos & Shang (2011). *Optimal combination forecasts for hierarchical time series.* CSDA 55(9), 2579-2589.
- [ ] Ben Taieb & Koo (2019). *Regularized regression for hierarchical forecasting without unbiasedness conditions.* KDD, 1337-1347.
- [ ] Panagiotelis, Athanasopoulos, Gamakumara & Hyndman (2021). *Forecast reconciliation: A geometric view with new insights on bias correction.* IJF 37(1), 343-359.
- [ ] Rangapuram et al. (2021). *End-to-end learning of coherent probabilistic forecasts for hierarchical time series.* ICML (PMLR 139), 8832-8843.
- [ ] Olivares et al. (2022/2024). *HierarchicalForecast: A reference framework for hierarchical forecasting.* arXiv 2207.03517 (v1 2022 « …in Python » ; v6 oct. 2024).
- [ ] Ansari et al. (2024). *Chronos: Learning the language of time series.* TMLR (arXiv 2403.07815).
- [ ] Das, Kong, Sen & Zhou (2024). *A decoder-only foundation model for time-series forecasting.* ICML (PMLR 235), 10148-10167.
- [ ] Jain & Sen (2026). *TimesFM-3: A zero-shot foundation model for multivariate forecasting.* Google Research Blog, août 2026 (`google/timesfm-3.0-pytorch`). https://research.google/blog/timesfm-3-a-zero-shot-foundation-model-for-multivariate-forecasting/
- [ ] Liu et al. (2025/2026). *Moirai 2.0: When Less Is More for Time Series Forecasting.* arXiv 2511.11698 (v1 nov. 2025 ; v3 fév. 2026). https://arxiv.org/abs/2511.11698
- [ ] Woo et al. (2024). *Unified training of universal time series forecasting transformers.* ICML (PMLR 235), 53140-53164 (Moirai 1.0).

**Priorité 3 — discussion, piège médiane/moyenne et travaux connexes**

- [ ] Hu & Kang (2026). *Coherence is not enough: Aggregation constraints across predictive distributions, forecasts and decisions.* arXiv 2609.15167. https://arxiv.org/abs/2609.15167
- [ ] Kolassa (2023). *Do we want coherent hierarchical forecasts, or minimal MAPEs or MAEs? (We won't get both!).* IJF 39(4), 1512-1517.
- [ ] Kolassa (2020). *Why the "best" point forecast depends on the error or accuracy measure.* IJF 36(1), 208-211.
- [ ] Gneiting (2011). *Making and evaluating point forecasts.* JASA 106(494), 746-762.
- [ ] Cristian, Harsha, Perakis & Quanz (2025). *CoRe: Coherency regularization for hierarchical time series.* arXiv 2502.15983.
- [ ] Aikawa et al. (2025/2026). *Hierarchical time series forecasting with robust reconciliation.* arXiv 2510.20383 (v1 oct. 2025 ; v2 fév. 2026).
- [ ] Pinheiro, Bulhões, Hyndman & Canas Rodrigues (2026). *Multivariate reconciliation for hierarchical time series.* arXiv 2605.17920.
- [ ] Athanasopoulos, Ahmed & Hyndman (2009). *Hierarchical forecasts for Australian domestic tourism.* IJF 25(1), 146-166.
- [ ] Athanasopoulos, Hyndman, Kourentzes & Petropoulos (2017). *Forecasting with temporal hierarchies.* EJOR 262(1), 60-74.
- [ ] Di Fonzo & Girolimetto (2023). *Cross-temporal forecast reconciliation: Optimal combination method and heuristic alternatives.* IJF 39(1), 39-57.
- [ ] Jeon, Panagiotelis & Petropoulos (2019). *Probabilistic forecast reconciliation with applications to wind power and electric load.* EJOR 279(2), 364-379.
- [ ] Olivares et al. (2024). *Probabilistic hierarchical forecasting with deep Poisson mixtures.* IJF 40(2), 470-489.
- [ ] Karaouli et al. (2025). *How foundational are foundation models for time series forecasting?* arXiv 2510.00742.
- [ ] Aksu et al. (2024). *GIFT-Eval: A benchmark for general time series forecasting model evaluation.* arXiv 2410.10393.
- [ ] Shchur et al. (2025). *fev-bench: A realistic benchmark for time series forecasting.* arXiv 2509.26468.
- [ ] Rasul et al. (2023/2024). *Lag-Llama: Towards foundation models for probabilistic time series forecasting.* arXiv 2310.08278 (v3 fév. 2024).
- [ ] Garza, Challu & Mergenthaler-Canseco (2023/2024). *TimeGPT-1.* arXiv 2310.03589 (v3 mai 2024).
- [ ] Gross & Sohl (1990). *Disaggregation methods to expedite product line forecasting.* Journal of Forecasting 9(3), 233-254.

**Références méthodologiques incluses dans `paper/references.bib`**

- Schäfer & Strimmer (2005, *Stat. Appl. Genet. Mol. Biol.* 4(1), 1-32) · Owen (2007, *Ann. Appl. Stat.* 1(2), 386-411) · Diebold & Mariano (1995, *JBES* 13(3), 253-263) · Harvey, Leybourne & Newbold (1997, *IJF* 13(2), 281-291) · Holm (1979, *Scand. J. Stat.* 6(2), 65-70) · Demšar (2006, *JMLR* 7, 1-30) · Koning et al. (2005, *IJF* 21(3), 397-409) · Hyndman & Koehler (2006, *IJF* 22(4), 679-688) · Makridakis, Spiliotis & Assimakopoulos (2022, *IJF* 38(4), 1346-1364) · Syntetos & Boylan (2005, *IJF* 21(2), 303-314).

---

## 7. À faire

- ~~Lire en entier le §6.5 de Chronos-2 étendu~~ (fait le 2026-11-26, voir §3.2). Reste : dans le rapport, donner aussi notre incohérence avec leur agrégation (moyenne sur toutes les séries agrégées) et avec une prévision ponctuelle moyenne, pour que les chiffres soient directement comparables.
- Vérifier, pour chaque TSFM retenu, la présence de Tourism / M5 / Traffic / Labour / Wiki dans le corpus de pré-entraînement.
- Refaire une recherche datée (arXiv, IJF, NeurIPS/ICML/ICLR 2026) juste avant la rédaction pour repérer d'éventuels travaux concurrents.
