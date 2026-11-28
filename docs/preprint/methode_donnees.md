# Brouillon : sections Méthode et Données

Brouillon du 27/11/2026, rédigé à partir du code (`src/tsfm_hier/`), des configs et du rapport
[`docs/results/tourism_large/README.md`](../results/tourism_large/README.md). Ces deux sections
ne devraient plus changer (les emplacements réservés au run TourismLarge en moyenne et aux
tests tenant compte de la dépendance entre séries ont été remplis le 27/11 au soir). Les numéros de section suivent le
[plan](plan.md). Une version anglaise sera faite au moment de la rédaction finale.

---

## 3. Méthode / *Methodology*

### 3.1 Notation

Une hiérarchie (ou une structure groupée) compte n séries, dont m au niveau le plus bas. À
chaque instant, le vecteur y ∈ ℝⁿ de toutes les séries vérifie **y = S b**, où b ∈ ℝᵐ est le
vecteur des séries du bas et S ∈ {0, 1}^{n×m} la matrice d'agrégation : la ligne d'un nœud
agrégé vaut 1 sur les séries du bas qui le composent. Les lignes de S sont ordonnées du Total
vers le bas, le bas en dernier (S se termine par l'identité I_m).

Pour un horizon h et une origine T, un modèle de base produit des prévisions ŷ_{T+k|T}
(k = 1 … h) pour les n séries, indépendamment ou conjointement. Elles sont dites
**cohérentes** si ŷ = S b̂ pour un certain b̂, c'est-à-dire si chaque nœud agrégé est égal à la
somme des prévisions du bas qui le composent.

### 3.2 Réconciliation

Toutes les méthodes testées, sauf Top-Down, sont des projections linéaires
ỹ = S G ŷ. Pour la famille des moindres carrés :

  ỹ = S (Sᵀ W⁻¹ S)⁻¹ Sᵀ W⁻¹ ŷ,

qui est la projection de ŷ sur l'espace cohérent selon la métrique W⁻¹. MinT (Wickramasuriya
et al., 2019) montre que, si les prévisions de base sont sans biais et que W est la covariance
des erreurs de prévision de base, ce choix minimise la trace de la covariance des erreurs
réconciliées. Les méthodes diffèrent par W :

| Méthode | W | Données nécessaires |
|---|---|---|
| Bottom-Up (BU) | — (ỹ = S b̂, on garde le bas) | aucune |
| OLS | I_n | aucune |
| WLS-struct | diag(S 1_m) : nombre de séries du bas sous chaque nœud | aucune |
| WLS-var | diag(σ̂²_i) : variance des résidus à un pas | résidus |
| MinT-shrink | λ D + (1 − λ) Σ̂, Σ̂ = e eᵀ / T_r, D = diag(Σ̂) | résidus |

**MinT-shrink.** Σ̂ est la covariance empirique **non centrée** des résidus à un pas
(T_r résidus par série), rétrécie vers sa diagonale avec le λ de Schäfer et Strimmer, comme
dans le package R `hts` et l'article original. La bibliothèque `hierarchicalforecast` centre
les résidus ; notre option `centred=True` la reproduit exactement (test automatique), avec un
écart d'environ 1 % sur les prévisions réconciliées.

**MinT à rang faible (M5).** Avec 2 114 séries, W ∈ ℝ^{2114×2114} n'est pas formée. On écrit
W = diag(d) + U Uᵀ, avec d = λ diag(Σ̂) et U = √((1 − λ) / T_r) eᵀ (rang ≤ T_r), et on
calcule la projection sous la forme équivalente ỹ = ŷ − W Cᵀ (C W Cᵀ)⁻¹ C ŷ, où C = [I_k, −A]
exprime les k contraintes d'agrégation (A est la partie agrégée de S). Seules des matrices
k × k et T_r × T_r sont inversées. λ est calculé sans former la matrice des corrélations
(matrices de Gram T_r × T_r). OLS, WLS-struct et WLS-var utilisent la même écriture.

**Top-Down.** Trois variantes, qui partent de la prévision du Total : proportions historiques
moyennes (moyenne des parts p_j = moyenne_t(b_{j,t} / y_{Total,t})), proportions des moyennes
historiques (p_j = moyenne(b_j) / moyenne(y_Total)), et proportions des prévisions
(Athanasopoulos et al., 2009), qui descend une chaîne de niveaux emboîtés en répartissant
chaque parent selon les parts des prévisions de base de ses enfants. TourismLarge étant
groupé (géographie × motif), cette dernière suit l'arbre géographique Pays > État > Zone >
Région > Région × Motif ; sur M5, une chaîne Total > État > Magasin > Magasin × Catégorie >
Magasin × Département > Magasin × Article.

ERM (Ben Taieb et Koo, 2019) et la réconciliation probabiliste ne sont pas évalués (voir
Limites).

### 3.3 Modèles de base

| Modèle | Identifiant | Mode | Grille de quantiles |
|---|---|---|---|
| Naïf saisonnier | — | série par série | — |
| ETS | `statsforecast.AutoETS` (saison 12 ou 7) | série par série | — (moyenne) |
| Croston SBA (M5) | `statsforecast.CrostonSBA` | série par série | — (moyenne) |
| Chronos-Bolt | `amazon/chronos-bolt-small` (Tourism), `-base` (M5) | série par série | 0,1 … 0,9 (9) |
| Chronos-2 | `amazon/chronos-2` | série par série et in-context | 0,01 … 0,99 (21) |
| TimesFM 2.5 | `google/timesfm-2.5-200m-pytorch` | série par série | 0,1 … 0,9 (9) |
| TimesFM 3.0 | `google/timesfm-3.0-pytorch` | série par série et in-context | 0,1 … 0,9 (9) |
| Moirai 2.0 | `Salesforce/moirai-2.0-R-small` | série par série | 0,1 … 0,9 (9) |

Tous les TSFM sont utilisés en **zero-shot**, sans covariables ni fine-tuning.

**In-context.** Chronos-2 (attention de groupe) et TimesFM 3 (attention entre variables)
acceptent une entrée multivariée : toutes les séries d'un groupe se voient mutuellement. Sur
TourismLarge, le groupe est la hiérarchie entière (555 séries en une entrée, comme dans
Chronos-2 étendu §6.5). Sur M5, la mémoire impose des groupes : une entrée par article
(l'article, ses 3 croisements État × Article et ses 10 croisements Magasin × Article, soit
14 séries), et une entrée pour les 154 séries agrégées des niveaux 1 à 9. Le modèle ne voit
jamais S : la cohérence n'est pas imposée, on mesure à quel point elle émerge. Une expérience
dédiée (section 5.4) fait varier la taille et la composition des groupes sur TourismLarge.

### 3.4 Prévision ponctuelle : médiane, moyenne, moyenne avec queue

Les TSFM renvoient une grille de quantiles q(p₁) < … < q(p_K). La prévision ponctuelle en est
tirée de trois façons (`forecasters.point_from_quantiles`) :

- **médiane** : q(0,5) (interpolation linéaire si 0,5 n'est pas sur la grille) ;
- **moyenne** : E[Y] = ∫₀¹ Q(p) dp, avec Q linéaire entre les niveaux (trapèzes) et
  **constante** au-delà du premier et du dernier niveau ;
- **moyenne + queue** : même intégrale, mais Q est prolongée au-delà de la grille par des
  **queues exponentielles** calées sur les deux quantiles extrêmes. À droite,
  Q(p) = Q(p_K) + β log((1 − p_K) / (1 − p)) pour p > p_K, avec
  β = (Q(p_K) − Q(p_{K−1})) / log((1 − p_{K−1}) / (1 − p_K)) ; l'intégrale de la queue vaut
  (1 − p_K)(Q(p_K) + β). À gauche, l'image miroir, bornée à 0 pour des ventes.

**Règle retenue.** Moyenne pour Chronos-2 et TimesFM 3 ; moyenne + queue pour TimesFM 2.5,
Moirai 2 et Chronos-Bolt, **sur les deux jeux**. ETS et Croston donnent directement une
moyenne. Sur TourismLarge, la queue n'est pas nécessaire (elle baisse l'incohérence mais coûte
1 à 2 % de MASE aux trois modèles concernés, sans gain de RMSSE) ; elle est gardée pour
appliquer une seule règle aux deux jeux. Les runs en médiane ne servent qu'à l'analyse du
piège (section 6.1).

#### Pourquoi la moyenne et pas la médiane : historique du changement

La médiane était le choix par défaut du projet jusqu'au 26/11/2026, parce que c'est la sortie
naturelle des TSFM : la bibliothèque `chronos` renvoie même la médiane sous le nom `mean`
(« the median is returned as the mean here »), et c'est ce qu'utilise le papier Chronos-2
étendu. Le choix a été abandonné en trois temps.

1. **TourismLarge, 25/11.** En analysant un paradoxe (MinT améliore le RMSSE des TSFM mais
   dégrade leur MASE, ce qu'il ne fait pas pour ETS), on a constaté que la somme des médianes
   du bas sous-estimait le Total de 12 à 17 %. Les séries du bas sont asymétriques à droite,
   et la médiane d'une somme n'est pas la somme des médianes. MinT, qui projette vers
   l'espace cohérent, remonte le bas : il rapproche les prévisions de la moyenne (bon pour le
   RMSSE, dont la moyenne est l'optimum) et les éloigne de la médiane (mauvais pour le MASE,
   dont la médiane est l'optimum). Recalculé avec la moyenne des quantiles, le gain de MinT en
   RMSSE sur Chronos-Bolt passe de −4,1 % à −1,8 % : une bonne part du « gain » corrigeait un
   biais créé par la médiane (`scripts/check_median_bias.py`).
2. **M5, 26/11.** Sur des ventes à ~70 % de zéros, l'effet devient massif : la médiane vaut 0
   sur 71 % des séries du bas, la somme du bas ne fait que 69 % des ventes, et Bottom-Up
   s'effondre (RMSSE du Total 2,21 contre 0,56 pour la prévision directe ; +133 à +208 % selon
   le TSFM, contre +5 % pour ETS). L'incohérence mesurée monte à 32-41 % contre 3,3 % pour ETS
   ([`m5_median_pitfall.md`](../results/m5_median_pitfall.md)). Décision de David : laisser
   finir le run en médiane, le présenter comme l'analyse du piège, et relancer M5 avec la
   moyenne, quantiles gardés en cache.
3. **Grille tronquée, 27/11.** Avec la moyenne, le piège disparaît pour Chronos-2 (grille
   0,01-0,99) et TimesFM 3, mais pas pour TimesFM 2.5, Moirai 2 et Chronos-Bolt, dont la
   grille s'arrête à 0,9 : la queue droite supposée plate ignore les rares fortes ventes, qui
   portent une grande part de la moyenne (somme du bas à 86 % du Total). Tronquer la grille de
   Chronos-2 à 0,1-0,9 reproduit exactement ce biais (93 % → 86 %), ce qui en établit la
   cause. La queue exponentielle, calculée depuis le cache, ramène Bottom-Up sur le Total de
   +40-44 % à +5-19 %. Elle nuit en revanche à TimesFM 3, dont la moyenne était déjà juste
   (somme du bas au-dessus du Total) : d'où une règle par modèle, choisie sur un critère qui
   ne regarde pas l'erreur de prévision.

**Justification théorique.** La réconciliation linéaire et l'agrégation reposent sur
l'additivité : E[Σ b_j] = Σ E[b_j], alors qu'aucune relation de ce type n'existe pour la
médiane. MinT suppose de plus des prévisions de base sans biais pour la moyenne. Une
prévision ponctuelle destinée à être sommée ou réconciliée doit donc estimer la moyenne. Le
MASE reste rapporté, mais il favorise mécaniquement les prévisions médianes : on le lit en
gardant ce point en tête.

**Contrôle proposé.** Avant toute réconciliation, comparer la somme des prévisions du bas à
la prévision du Total (et aux ventes réelles sur la période d'apprentissage). Un rapport
nettement inférieur à 1 signale une prévision ponctuelle biaisée vers le bas (médiane, grille
tronquée).

**Conséquence pour TourismLarge.** Les campagnes principales sur TourismLarge (12 origines,
zoo de modèles) ont tourné en médiane, M5 en moyenne. Pour que les deux jeux suivent la même
règle, elles ont été refaites en moyenne avec les mêmes modèles (run du 27/11/2026 sur GPU T4,
89 min de calcul, `tourism_mean.yaml`, puis `tourism_mean_tail.yaml` depuis le cache).
L'incohérence moyenne des 7 niveaux agrégés passe de 12,5-14,9 % à 4,9-7,8 % pour les TSFM
(ETS : 9,5 %), le coût de Bottom-Up sur le Total de +47-69 % à +8-34 % de RMSSE, et l'apport
de MinT aux TSFM de −1 à −2 % à −0,1 à −0,8 % de RMSSE.

### 3.5 Résidus des modèles zero-shot : backtest à un pas

WLS-var et MinT ont besoin des erreurs de prévision à un pas. ETS et le naïf les fournissent
par leurs valeurs ajustées ; un TSFM zero-shot n'en a pas. Pour chaque origine (historique
y₁ … y_T) et chaque t de T − T_r à T − 1, le TSFM prévoit y_{t+1} à partir de y₁ … y_t
seulement, dans le même mode (série par série ou in-context, mêmes groupes) que pour la
prévision évaluée ; le résidu est e_{t+1} = y_{t+1} − ŷ_{t+1|t}. Toutes ces prévisions sont
antérieures à la fenêtre de test (test automatique contre les fuites). T_r = 36 sur
TourismLarge et 28 sur M5. Sur M5, ETS et le naïf n'utilisent aussi que leurs 28 derniers
résidus ajustés, pour que tous les modèles aient le même nombre de résidus ; sur TourismLarge,
ETS utilise tous ses résidus ajustés (asymétrie signalée). Quand la prévision ponctuelle est
corrigée de la queue, les résidus sont décalés de la même correction. Le λ de MinT est
enregistré pour chaque modèle et chaque origine.

### 3.6 Nettoyage du contexte (TourismLarge)

Un pic isolé (×10 en décembre 2013 sur deux séries « autres motifs » de l'État D) dégradait
fortement les prévisions de 2014, en particulier en in-context, où il contamine les séries
voisines. Le contexte d'entrée de **tous** les modèles (ETS compris) est donc nettoyé des pics
isolés : un point est remplacé par une base robuste (le maximum de la médiane des 12 points
précédents et de la médiane du même mois des 3 années précédentes) s'il la dépasse de plus de
k = 5 fois le niveau absolu moyen de la série. Cela touche ~0,85 % des points. Seule l'entrée
des modèles change : les cibles et les échelles des métriques restent brutes. Le nettoyage
n'est pas appliqué à M5, où les pics de ventes sont une partie normale du signal.

### 3.7 Métriques

Pour une série i, une origine et un horizon h :

- **MASE** = moyenne_k |y_{T+k} − ŷ_{T+k}| / moyenne_t |y_t − y_{t−s}| ;
- **RMSSE** = √( moyenne_k (y_{T+k} − ŷ_{T+k})² / moyenne_t (y_t − y_{t−s})² ),

les échelles étant calculées sur l'historique de l'origine seulement, avec s = 12 sur
TourismLarge et s = 1 sur M5 (convention de la compétition M5 ; zéros initiaux retirés). Les
métriques sont moyennées par niveau, puis sur toutes les séries.

- **WRMSSE** (M5) : par niveau, RMSSE pondéré par les ventes en dollars des 28 derniers jours
  d'apprentissage ; puis moyenne des 12 niveaux, comme dans la compétition.

### 3.8 Incohérence

Pour un nœud agrégé i, l'**incohérence relative** des prévisions de base est

  inc_i = moyenne_k |ŷ_{i,T+k} − (S ŷ_bas)_{i,T+k}| / |ŷ_{i,T+k}|,

l'écart à la somme des prévisions **du bas** qui le composent (pas du niveau immédiatement
inférieur). C'est la formule de Rangapuram et al. (2021), reprise par Chronos-2 étendu. Nous
la moyennons par niveau, puis sur les niveaux agrégés (7 sur TourismLarge ; 9 sur M5, les
niveaux Article et État × Article étant exclus car des prévisions proches de 0 y font exploser
l'écart relatif). Chronos-2 étendu fait la moyenne directement sur toutes les séries
agrégées ; les deux agrégations diffèrent d'environ un point sur nos runs.

### 3.9 Gain de la réconciliation, modèle par modèle

Pour un modèle m, une méthode r et une métrique M :

  G(m, r) = M̄(m, r) / M̄(m, aucune) − 1,

où M̄ est la moyenne sur les origines (G < 0 : la méthode améliore). Pour comparer à ETS, on
teste la **différence de gains** D(m, r) = G(m, r) − G(ETS, r), en points de pourcentage, par
un test t sur les différences par origine (Holm), avec un intervalle bootstrap sur les
origines. ETS sert de cas de référence : c'est le modèle pour lequel MinT a été conçu et
validé dans la littérature. Cette mesure répond à la question posée (la réconciliation
apporte-t-elle un gain à ce modèle ?) mieux que la comparaison « TSFM réconcilié contre ETS
réconcilié ».

### 3.10 Tests statistiques

Comparaisons appariées (même série, même origine) entre deux couples modèle × méthode :

- **entre séries** : test de Wilcoxon signé sur les erreurs relatives par série (moyennées
  sur les origines), intervalle bootstrap à 95 % de l'écart relatif ;
- **dans le temps** : Diebold-Mariano **par blocs** (une valeur par origine, test t à
  n_origines − 1 degrés de liberté). Le DM avec variance HAC sur toutes les paires (série,
  origine) a été écarté : sur 48 points il rejetait à tort ~16 % du temps au seuil de 5 % ;
- **classements** : Friedman, puis MCB (multiple comparisons with the best) sur les rangs
  moyens par série ;
- **multiplicité** : correction de Holm sur chaque famille de tests.

Les tests entre séries ci-dessus traitent les séries comme indépendantes, alors qu'elles se
recouvrent dans la hiérarchie (un nœud agrégé contient ses enfants) et partagent leurs chocs
le long des deux dimensions d'une hiérarchie groupée : ils surestiment la significativité. Le
DM par blocs n'est pas concerné (il moyenne toutes les séries à chaque date). Les tests
principaux du preprint sont donc :

- **bootstrap par sous-arbres** : chaque série reçoit l'étiquette de son sous-arbre
  géographique (l'État sur Tourism, le magasin sur M5 ; « Total » ou l'État pour les séries
  au-dessus) ; on tire des sous-arbres entiers avec remise (8 grappes sur Tourism, 14 sur
  M5), et les périodes de test en blocs entiers ;
- **bootstrap croisé** (Owen, 2007) : sous-arbres et motifs (rayons) tirés indépendamment, une
  série entrant avec le produit des deux multiplicités ; il autorise des chocs communs le long
  des deux dimensions et sert de borne prudente ;
- **MCB** avec comme unités les seules séries du bas (qui ne sont pas des sommes les unes des
  autres) ou les périodes de test.

La statistique est l'écart relatif des métriques moyennes (ou des WRMSSE), 5 000 tirages,
p-valeur bilatérale, Holm par métrique et par schéma (`src/tsfm_hier/dependence.py`).
Effet sur les conclusions : sur Tourism, l'avance des deux TSFM in-context sur ETS tient en
croisé (en RMSSE pour Chronos-2, dans les deux métriques pour TimesFM 3), l'apport de MinT
ne tient pour aucun modèle ; sur M5, l'avance des TSFM en WRMSSE ne tient que par
sous-arbres, et seulement pour 3 modèles sur 4.

---

## 4. Données et protocole / *Data and experimental setup*

### 4.1 TourismLarge

Nuitées du tourisme intérieur australien (Athanasopoulos et al., 2009 ; Tourism-M dans
Chronos-2 étendu), mensuelles, janvier 1998 à décembre 2016 (228 mois), chargées via
`datasetsforecast`. Structure **groupée** géographie × motif du voyage :

| Niveau | Séries |
|---|---:|
| Pays | 1 |
| État | 7 |
| Zone | 27 |
| Région | 76 |
| Pays × Motif | 4 |
| État × Motif | 28 |
| Zone × Motif | 108 |
| Région × Motif (bas) | 304 |
| **Total** | **555** |

Quatre motifs : vacances, visite à la famille ou aux amis, affaires, autres. Séries lisses et
fortement saisonnières ; quelques pics isolés (section 3.6).

**Protocole.** Horizon de 12 mois, **12 origines** espacées de 12 mois : chaque année civile
de 2005 à 2016 est une fenêtre de test, sans chevauchement. L'historique va de 84 mois (test
2005) à 216 mois (test 2016). Pour chaque origine, prévisions, résidus de backtest (36) et
échelles des métriques sont recalculés sur le seul passé de cette origine. Configs :
`tourism_12origins.yaml` (naïf, ETS, Chronos-Bolt, Chronos-2) et `tourism_tsfm_zoo.yaml`
(TimesFM 2.5, TimesFM 3, Moirai 2, Top-Down) pour les runs en médiane ;
`tourism_mean.yaml` et `tourism_mean_tail.yaml` (règle finale, même protocole, les 7 TSFM
nettoyés) pour les résultats du preprint.

### 4.2 M5 (sous-échantillon)

Ventes journalières à l'unité de Walmart (compétition M5, phase d'évaluation, 1 969 jours du
29/01/2011 au 19/06/2016). La hiérarchie complète compte 30 490 séries du bas et 42 840 séries
sur 12 niveaux ; pour tenir dans une session Colab, nous tirons au hasard (graine 42)
**20 articles par département** dans chacun des 7 départements, dans les 10 magasins. Les
12 niveaux officiels sont conservés, et les niveaux agrégés sont les sommes des articles
retenus (hiérarchie exactement cohérente) :

| Niveau | Séries |
|---|---:|
| 1 Total | 1 |
| 2 État | 3 |
| 3 Magasin | 10 |
| 4 Catégorie | 3 |
| 5 Département | 7 |
| 6 État × Catégorie | 9 |
| 7 État × Département | 21 |
| 8 Magasin × Catégorie | 30 |
| 9 Magasin × Département | 70 |
| 10 Article | 140 |
| 11 État × Article | 420 |
| 12 Magasin × Article (bas) | 1 400 |
| **Total** | **2 114** |

Séries très intermittentes : environ 70 % de zéros au bas. Les poids du WRMSSE sont calculés
sur les ventes en dollars (unités × prix) des 28 derniers jours d'apprentissage de chaque
origine.

**Protocole.** Horizon de 28 jours, saison 7 pour les modèles, **6 fenêtres de test** de
28 jours consécutives, dont les premiers jours sont le 04/01, 01/02, 29/02, 28/03, 25/04 et
23/05/2016. 28 résidus à un pas pour tous les modèles. Configs : `m5_mean.yaml` (moyenne) et
`m5_mean_tail.yaml` (moyenne + queue, recalculée depuis le cache sans relancer les modèles) ;
le run en médiane (`m5_subset.yaml`, 3 fenêtres) sert à l'analyse du piège (section 6.1).

### 4.3 Mise en œuvre

Pipeline Python (`src/tsfm_hier/`) : chargement des données et de S, modèles de base,
réconciliation (implémentation propre, testée contre `hierarchicalforecast` 1.5), métriques,
tests. Chaque prévision de base est mise en cache dès qu'elle est calculée (clé : modèle,
origine, mode), avec ses quantiles, ce qui permet de reprendre un run interrompu et de
recalculer une autre prévision ponctuelle sans relancer les modèles. Les TSFM ont tourné sur
GPU Colab (T4 pour TourismLarge et le premier run M5, L4 pour M5 en moyenne : environ 3 h pour
7 TSFM × 6 fenêtres) ; ETS, la réconciliation et les tests sur CPU. Durées indicatives sur
TourismLarge (12 origines, backtest compris) : Chronos-2 4 à 6 min par variante sur T4,
TimesFM 3 ~12 min, Moirai 2 ~2 min, TimesFM 2.5 ~1 h, ETS ~30 min sur CPU.

Code, configs et notebook : dépôt `tsfm-hierarchical-reconciliation` (lien à rendre public
au moment de la soumission).
