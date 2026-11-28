# Échecs, pièges et résultats négatifs

Ce document recense ce qui n'a pas marché dans le projet : les pièges de méthode, les résultats
négatifs, les objections qui ne se sont pas confirmées et les problèmes d'infrastructure. Chaque
entrée suit le même plan : **ce qui s'est passé**, **la cause**, **ce que ça a coûté**, **la leçon**.

Les chiffres viennent du rapport TourismLarge (`docs/results/tourism_large/README.md`), de
l'analyse M5 (`docs/results/m5_median_pitfall.md`), des PR #1 à #21 et des configs. État au
27/11/2026 (entrées 16 à 19 : run M5 en moyenne, section 1 decies du rapport ; entrées 20 et 21 : correction de la queue et diagnostic de MinT, section 1 undecies ; entrée 22 : Tourism refait en moyenne, section 1 duodecies ; entrée 24 : tests par sous-arbres
refaits en moyenne, section 1 quindecies).

## Sommaire

| # | Entrée | Type | Statut |
|---|---|---|---|
| 1 | Médiane contre moyenne sur TourismLarge | Piège de méthode | Compris, corrigé pour M5 ; Tourism à refaire, voir 22 |
| 2 | Médiane contre moyenne sur M5 | Piège de méthode | Refait en moyenne (`m5_mean.yaml`, 27/11), voir 16 |
| 3 | Pic de décembre 2013 | Piège de données | Corrigé (nettoyage pour tous les modèles) |
| 4 | Nettoyage appliqué à un seul camp | Comparaison inéquitable | Corrigé (PR #10) |
| 5 | Quatre origines puis trois origines sur M5 | Puissance statistique | Corrigé (12 origines, 6 sur M5) |
| 6 | Diebold-Mariano HAC sur 48 points | Test mal calibré | Remplacé par DM par blocs |
| 7 | MinT dégrade le MASE des modèles de fondation | Résultat négatif | Expliqué en partie |
| 8 | Hypothèses H2 et H3 rejetées, H4 non testée | Résultats négatifs | À écrire tel quel |
| 9 | Top-Down ne remplace pas MinT | Résultat négatif | Clos |
| 10 | L'avance des TSFM disparaît sur 2014-2016 | Résultat fragile | Cause non tranchée |
| 11 | Taille des groupes Chronos-2 | Objection non confirmée | Clos |
| 12 | Écart avec le 4,4 % du papier Chronos-2 | Non reproduit | Clos, à citer avec prudence |
| 13 | Sessions Colab et PC qui coupent | Infrastructure | Contourné (cache, bundle git) |
| 14 | Incompatibilités de versions | Infrastructure | Corrigé (PR #7, #14) |
| 15 | Petits pièges de code et d'outillage | Code | Corrigés |
| 16 | Moyenne sous-estimée par une grille 0,1-0,9 (M5) | Piège de méthode | Mesuré ; correction depuis le cache à faire |
| 17 | MinT à rang faible déraille sur 2 fenêtres (M5) | Résultat négatif | Constaté, cause non vérifiée |
| 18 | MinT n'apporte rien sur M5 une fois le biais corrigé | Résultat négatif | À écrire tel quel |
| 19 | Prévisions M5 trop lourdes pour le connecteur Drive | Infrastructure | Contourné (CSV seulement) |
| 20 | Run Colab lancé depuis la version main du notebook | Infrastructure | Contourné (lien de la branche) |
| 21 | Correction de la queue appliquée deux fois dans le diagnostic de MinT | Code | Corrigé |
| 22 | TourismLarge resté en médiane alors que M5 est passé à la moyenne | Piège de méthode | Refait (27/11) : H1 et H2 s'inversent en partie, section 1 quaterdecies |
| 23 | Tests appariés qui comptaient les séries comme indépendantes | Test mal calibré | Corrigé (bootstrap par sous-arbres, section 1 terdecies) |
| 24 | Le « résultat le plus solide » dépendait de la règle de prévision ponctuelle | Résultat fragile | Refait en moyenne (section 1 quindecies) : la robustesse passe du MASE au RMSSE |

---

## 1. Médiane contre moyenne sur TourismLarge

**Ce qui s'est passé.** Les forecasters Chronos renvoyaient la médiane (q0,5) comme prévision
ponctuelle. On a d'abord conclu que les modèles de fondation étaient 2 à 3 fois plus incohérents
qu'ETS, et que MinT améliorait leur RMSSE beaucoup plus que celui d'ETS (−4,1 % contre −1,3 %
pour Chronos-Bolt) tout en dégradant leur MASE.

**La cause.** Les séries du bas sont asymétriques à droite. La somme des médianes du bas
sous-estime le total de 12 à 17 %. MinT corrige ce biais vers le haut, ce qui aide l'erreur
quadratique et pénalise l'erreur absolue, dont la médiane est l'optimum. Le papier Chronos-2
fait d'ailleurs la même chose : sa sortie `mean` est en fait la médiane.

**Ce que ça a coûté.** Une première version des verdicts H1 et H2 était fausse dans son
ampleur. Avec la moyenne des quantiles, le gain RMSSE de MinT sur Chronos-Bolt passe de −4,1 %
à −1,8 %, et l'incohérence de Chronos-2 sur 12 origines tombe de ~15 % à 6-7 %, soit au niveau
d'ETS (~8 %). Les runs TourismLarge publiés restent en médiane.

**La leçon.** Fixer le choix de la prévision ponctuelle avant de comparer, et le dire. Pour
réconcilier par sommes ou évaluer en erreur quadratique, il faut la moyenne. Toujours vérifier
ce que renvoie réellement une API (« mean » peut vouloir dire médiane).

## 2. Médiane contre moyenne sur M5

**Ce qui s'est passé.** Le premier run M5 (`configs/m5_subset.yaml`, 3 origines, 4,6 h sur T4)
a tourné avec la médiane. Bottom-Up s'effondre pour tous les modèles de fondation (RMSSE du
Total 1,7 à 2,4 contre 0,84 pour ETS ; 2,21 contre 0,56 sans réconciliation pour Chronos-2
in-context sur la dernière origine). L'incohérence monte à 0,41-0,51 contre 0,07 pour ETS.

**La cause.** Le même mécanisme qu'en 1, en bien plus fort : sur des ventes intermittentes,
la médiane vaut 0 sur 71 % des séries du bas, et la somme du bas ne fait que 69 % des ventes.
Les TSFM gagnent 19 % de MASE en bas mais perdent 3 à 6 % de RMSSE, simplement parce que la
médiane optimise l'erreur absolue. Une partie du gain de MinT (RMSSE du bas −2 à −5 %, au prix
de +22 à +25 % de MASE) ne fait que corriger ce biais.

**Ce que ça a coûté.** Un run complet de 4,6 h GPU dont les conclusions sur Bottom-Up,
l'incohérence et MinT ne sont pas utilisables. Il faut relancer les 7 modèles de fondation en
moyenne sur 6 origines (`configs/m5_mean.yaml`, ~9 h T4, PR #20). Fait le 26-27/11 sur L4 :
la moyenne corrige le piège pour Chronos-2 et TimesFM 3, pas pour les modèles à grille 0,1-0,9
(entrée 16).

**La leçon.** Le piège était connu depuis Tourism et a quand même été reproduit sur M5, parce
que l'option `point: mean` n'avait pas été généralisée. Un constat de méthode doit devenir un
réglage par défaut, pas une note. Le run médiane est gardé comme analyse du piège, ce qui est en
soi un résultat pour le mémoire.

## 3. Pic de décembre 2013

**Ce qui s'est passé.** Sur 4 origines, Chronos-2 in-context s'effondre en 2014 (MASE 0,975
contre ~0,84 les autres années), ce qui lui faisait perdre sa place de meilleur modèle.

**La cause.** Le dernier point observé avant l'origine 2014 est un pic isolé (~1 450
visiteurs-nuits contre une centaine) sur deux séries « État D, autres motifs ». L'in-context le
propage deux à trois fois plus que Chronos-2 série par série (prévisions de 1 200 à 1 340 pour un
réel d'environ 100).

**Ce que ça a coûté.** Une conclusion provisoire fausse (« l'in-context ne remplace pas la
réconciliation ») et une campagne de plus (`tourism_chronos2_clip.yaml`).

**La leçon.** Regarder les séries qui font la moyenne avant de conclure : deux séries sur 555
suffisaient à renverser le classement. L'attention de groupe propage aussi les anomalies. Un
nettoyage du contexte fait partie du protocole pour tout modèle in-context.

## 4. Nettoyage appliqué à un seul camp

**Ce qui s'est passé.** Après la correction 3, seul Chronos-2 recevait le contexte nettoyé. Son
avance en MASE sur ETS paraissait de 6,3 %.

**La cause.** ETS profite autant du nettoyage (−4,2 % de MASE) que Chronos-2.

**Ce que ça a coûté.** Avec le même nettoyage pour tous (PR #10), l'avance tombe à 2,2 %, et en
RMSSE avec MinT c'est une égalité (0,758 contre 0,760). Une partie de l'avance des TSFM venait de
leur robustesse aux anomalies, pas de la qualité de prévision.

**La leçon.** Tout prétraitement s'applique à tous les modèles, sinon on mesure le
prétraitement.

## 5. Trop peu d'origines

**Ce qui s'est passé.** Avec 4 origines sur Tourism, l'avance de Chronos-2 sur ETS était
significative entre séries mais pas dans le temps. Sur M5, avec 3 origines, aucun test par blocs
n'est significatif après Holm.

**La cause.** Avec 4 ou 3 années, un test dans le temps n'a presque pas de puissance. Les
4 origines tombaient en plus sur 2013-2016, la période la moins favorable aux TSFM (voir 10).

**Ce que ça a coûté.** Une campagne à 12 origines (PR #12, #13) et un passage de M5 à
6 origines (PR #20, ~9 h GPU au lieu de ~4,5 h).

**La leçon.** Dimensionner le nombre d'origines pour le test qu'on veut faire avant de lancer.
Un résultat significatif entre séries ne dit rien de sa stabilité d'une année à l'autre.

## 6. Diebold-Mariano HAC sur 48 points

**Ce qui s'est passé.** Le test DM avec variance HAC sur 48 points (4 origines × 12 mois)
rejetait trop souvent.

**La cause.** Avec si peu de points et des erreurs corrélées dans l'horizon, l'estimation HAC
est trop optimiste : taux de rejet d'environ 16 % pour un niveau nominal de 5 %.

**Ce que ça a coûté.** Peu, le problème a été vu avant d'écrire les conclusions.

**La leçon.** Utiliser le DM par blocs (un point par origine) et le présenter comme test de
référence. Vérifier la calibration d'un test sur un cas nul avant de s'y fier.

## 7. MinT dégrade le MASE des modèles de fondation

**Ce qui s'est passé.** Sur 12 origines, MinT améliore le RMSSE de tous les modèles (−1 à −2 %
pour les TSFM, −1,1 % pour ETS), mais il coûte +2,8 à +3,5 % de MASE aux TSFM et rien à ETS
(+0,4 %, non significatif). La différence est significative pour 5 modèles sur 6. Bottom-Up,
neutre pour ETS, coûte aussi 3 à 4 % aux TSFM.

**La cause.** En partie le biais de la médiane (entrée 1). Il reste aussi que les TSFM sont bien
meilleurs en haut de la hiérarchie que la somme de leurs prévisions du bas, et toute
réconciliation mélange les deux.

**Ce que ça a coûté.** La réponse à la question centrale n'est pas un oui simple : la
réconciliation apporte encore un gain, mais seulement en erreur quadratique.

**La leçon.** Toujours rapporter au moins une erreur absolue et une erreur quadratique.
Mesurer l'effet de la réconciliation pour chaque modèle contre lui-même (avec et sans), et pas
modèle contre ETS. À refaire en moyenne pour séparer le biais de la médiane du vrai effet.

## 8. Hypothèses rejetées ou non testées

**Ce qui s'est passé.**
- **H2** (« MinT améliore toujours les TSFM, mais moins qu'ETS ») est rejetée telle quelle : en
  RMSSE le gain est au moins aussi grand, en MASE il est négatif.
- **H3** (« le gain se concentre aux niveaux bas ») est plutôt rejetée : le gain le plus net est
  aux niveaux intermédiaires et croisés. MinT dégrade le niveau Pays de 2 à 5 %.
- **H4** (réconciliation probabiliste et CRPS) n'est pas testée : le pipeline n'enregistrait pas
  de quantiles jusqu'à la PR #20.
- **H1** (« incohérence comparable à ETS ») : la réponse dépend du choix médiane ou moyenne.

**La cause.** Les hypothèses du plan de recherche ont été écrites avant les premiers résultats,
et H4 demandait des sorties qu'on ne gardait pas.

**Ce que ça a coûté.** Rien de perdu, mais H4 reste un trou dans le mémoire.

**La leçon.** Un rejet est un résultat : il s'écrit avec la même place qu'une confirmation.
Garder dès le départ toutes les sorties d'un modèle (quantiles compris), même si on ne les
exploite pas tout de suite.

## 9. Top-Down ne remplace pas MinT

**Ce qui s'est passé.** Trois variantes de Top-Down ont été ajoutées (PR #14). À proportions
historiques, c'est la pire méthode (MASE ~0,915, +20 %). À proportions des prévisions, il égale
MinT en MASE mais perd 1,4 à 2,9 % de RMSSE (significatif), et il est mauvais sur les niveaux par
motif, parce qu'il suit l'arbre géographique.

**Ce que ça a coûté.** Une variante de modèle et du temps de rédaction, pour un résultat négatif
clair.

**La leçon.** Une méthode qui ne s'appuie que sur un arbre ne convient pas à une hiérarchie
croisée (géographie × motif). Résultat à garder tel quel dans le mémoire.

## 10. L'avance des TSFM disparaît sur 2014-2016

**Ce qui s'est passé.** Sur 12 origines, Chronos-2 in-context bat ETS de −5 à −10 % de MASE sur
2005-2013, mais seulement de −0,3 à −1,5 % sur 2014-2016. Tous les TSFM ont ce profil.

**La cause.** Non tranchée. Deux pistes : ETS a un historique trop court sur les premières
années (il s'améliore quand l'historique s'allonge), ou une fuite des données Tourism dans le
pré-entraînement des modèles de fondation. Le fait que TimesFM, Moirai et Chronos aient tous le
même profil va plutôt dans le sens de l'historique court.

**Ce que ça a coûté.** L'avance moyenne des TSFM (−5,4 %) est surtout portée par les années où
la comparaison est la moins équitable pour ETS.

**La leçon.** Ne pas rapporter une moyenne sur toutes les origines sans le détail par année.
Pour un modèle pré-entraîné, la question de la fuite doit être posée explicitement.

## 11. Taille des groupes Chronos-2 : objection non confirmée

**Ce qui s'est passé.** Une relecture externe affirmait qu'on passait trop de séries d'un coup
à Chronos-2 in-context (555 contre ~256 recommandées) et que le pré-entraînement se faisait par
groupes de 32 au plus. On a testé série par série, par zone, par État, par motif, par groupes
aléatoires de 32 et 128, et la hiérarchie entière (PR #19).

**Le résultat.** Tous les regroupements sont à moins de 1 % en MASE et en RMSSE. La hiérarchie
entière est la meilleure (de 0,3 à 0,6 % devant les petits groupes). Les affirmations du
relecteur sur le pré-entraînement n'ont pas été retrouvées dans le texte du papier.

**Ce que ça a coûté.** Une campagne de 7 variantes × 12 origines (~5 h CPU, minutes sur T4).

**La leçon.** Une objection plausible se teste vite et se vérifie dans la source. Une
affirmation d'un relecteur, humain ou IA, n'est pas une citation tant qu'on ne l'a pas lue dans
le texte.

## 12. Écart avec le 4,4 % du papier Chronos-2

**Ce qui s'est passé.** Le papier Chronos-2 étendu (§6.5) annonce une incohérence de 15,2 % en
univarié et 4,4 % en in-context sur Tourism-M. Nous mesurions 11 à 13 % en in-context, plus
qu'ETS (~8 %).

**Ce qu'on a trouvé (PR #21).** Même jeu de données (Tourism-M = TourismLarge) et même formule.
Le 15,2 % univarié se reproduit exactement avec la médiane. Le 4,4 % in-context ne se reproduit
pas : 16,4 % avec un groupe de 555, 16 à 18 % par lots de 100 ou 256. Avec la moyenne des
quantiles, l'in-context descend à 6-7 %, au niveau d'ETS.

**Ce que ça a coûté.** Une lecture complète du papier et une reproduction sur CPU.

**La leçon.** Reproduire un chiffre publié avant de s'y opposer ou de s'y appuyer. Citer le
4,4 % comme non reproduit, avec nos conditions, plutôt que comme une contradiction.

## 13. Sessions Colab et PC qui coupent

**Ce qui s'est passé.** Les sessions Colab gratuites se coupent (inactivité, durée maximale). Le
25/11, aucun GPU T4 n'était disponible. La session de contrôle sur le PC perdait souvent le
contact. Le conteneur cloud s'endort entre deux échanges et limite une tâche de fond à 2 h. Le
PC ne joint pas GitHub (403 du proxy).

**Ce que ça a coûté.** Des runs à relancer, une campagne Chronos-2 faite sur CPU (~35 min pour
4 origines), et une estimation de durée fausse : les 30 s par origine lues dans `residuals.csv`
venaient du GPU, sur CPU c'est ~260 s.

**Les contournements.** Cache des prévisions de base sur Drive, par origine, pour qu'un run
coupé reprenne là où il s'est arrêté. Un dossier de résultats par config. Commits du PC
transférés par `git bundle`. Le gros du travail se fait dans le cloud, le PC sert seulement à
lancer Colab.

**La leçon.** Sur une infrastructure gratuite, tout run long doit pouvoir reprendre. Mesurer
les durées sur la machine qui fera le run.

## 14. Incompatibilités de versions

**Ce qui s'est passé.**
- Colab est passé à Python 3.13 et le plafond `<3.13` du projet bloquait `pip install -e .`
  (PR #7).
- `uni2ts` (Moirai) épingle `torch<2.5` et `numpy 1.26`, incompatibles avec le reste. Il est
  installé en `--no-deps` (PR #14).
- TimesFM demande `timesfm[torch]>=3.0` sous Python 3.13. TimesFM 2.5 prend ~1 min par appel sur
  CPU, donc GPU obligatoire.
- Le dépôt étant privé, Colab ne pouvait pas le cloner sans un token (PR #6).

**Ce que ça a coûté.** Plusieurs allers-retours sur Colab avant le premier run complet.

**La leçon.** Faire tourner un petit essai de bout en bout (`m5_smoke.yaml`, quelques minutes)
sur l'environnement cible avant chaque gros run. Éviter les épingles strictes quand le projet
mélange plusieurs bibliothèques de modèles.

## 15. Petits pièges de code et d'outillage

- **Clé de cache sans les paramètres du modèle.** Deux variantes d'un même modèle pouvaient
  partager le même cache. Corrigé par un hash des `model_kwargs` dans la clé (PR #20).
- **λ du shrinkage MinT non enregistré.** On ne savait pas que MinT valait presque WLS sur M5
  (λ ≈ 0,93 avec 28 résidus). Il est maintenant écrit dans `residuals.csv`.
- **Regex de sous-arbres.** `^[A-G]{2}` capturait à tort des séries du niveau État (`AAll`,
  `ABus`). Remplacée par une regex avec anticipation.
- **TimesFM 3 in-context** demande un appel par taille de groupe. Vu sur l'essai M5.
- **Nettoyage des pics sur M5.** `clip_outliers` effacerait les ventes intermittentes. Désactivé
  sur M5.
- **Téléchargement M5.** `github.com/.../raw` est bloqué par le proxy du conteneur,
  `raw.githubusercontent.com` passe.
- **Connecteur Drive.** Les fichiers de plus de 10 Mo (`base_forecasts.zip`, 42 Mo) ne passent
  pas : lire les CSV.

**La leçon.** Tester chaque regroupement et chaque clé de cache sur un cas où l'on connaît la
réponse, et enregistrer tous les paramètres estimés pendant un run.

## 16. Moyenne sous-estimée par une grille de quantiles 0,1-0,9 (M5)

**Ce qui s'est passé.** Le run M5 en moyenne (`configs/m5_mean.yaml`, 6 fenêtres, GPU L4,
26-27/11) devait corriger le piège de la médiane (entrée 2). Il le corrige pour Chronos-2 et
TimesFM 3 : Bottom-Up ne coûte plus que −1 à +5 % sur le RMSSE du Total (+133 à +168 % avec la
médiane), comme pour ETS (+5 %). Pour TimesFM 2.5, Moirai 2 et Chronos-Bolt, Bottom-Up coûte
encore +40 à +44 % et la somme du bas reste 12 à 16 % sous le Total.

**La cause.** Ces trois modèles ne donnent que les quantiles 0,1 à 0,9. Notre moyenne intègre
la fonction quantile en la supposant plate au-delà de q0,9 : sur une loi de ventes très
asymétrique à droite, la queue manquante porte une part importante de la moyenne. Mesuré sur
Chronos-Bolt (fenêtre du 23/05, CPU) : somme du bas = 64 % du Total avec la médiane, 86 % avec
cette moyenne. Chronos-2, avec 21 quantiles de 0,01 à 0,99, atteint 93 % ; tronquer sa grille
à 0,1-0,9 le ramène à 86 %, comme Chronos-Bolt (rapport, section 1 decies). TimesFM 3 a la
même grille que TimesFM 2.5 mais presque pas de biais : non expliqué.

**Ce que ça a coûté.** Les lignes TimesFM 2.5, Moirai 2 et Chronos-Bolt du run M5 restent
faussées dans le même sens que la médiane (Bottom-Up, incohérence de 14-16 %, MinT +8 à +19 % de
MASE), et leur avance en MASE sur ETS (−8 à −9 %) est en partie un artefact. Pas besoin de
relancer : les quantiles sont en cache.

**Suite (27/11, section 1 undecies du rapport).** Corrigé depuis le cache avec `mean_tail`
(queue exponentielle au-delà de la grille) : Bottom-Up sur le Total passe de +40-44 % à +5-19 %
pour les trois modèles. Appliquée à TimesFM 3, la même correction surestime (somme du bas au-dessus
du Total) : on la réserve aux trois modèles biaisés. Leur avance en MASE sur ETS tombe de −8/−9 % à
−3,5/−6 %.

**La leçon.** « Prendre la moyenne » ne suffit pas : il faut une grille qui couvre la queue, ou
extrapoler la queue. Avant toute réconciliation sur données intermittentes, vérifier la somme
du bas contre le Total pour chaque modèle, et noter la grille de quantiles de chaque modèle.

## 17. MinT à rang faible déraille sur 2 fenêtres (M5)

**Ce qui s'est passé.** Pour Moirai 2 (fenêtre du 04/01) et TimesFM 3 série par série (fenêtre
du 01/02), MinT augmente l'erreur de 40 à 50 % à tous les niveaux (RMSSE global de Moirai 2 :
0,708 → 1,083). WLS-var, avec les mêmes résidus mais sans covariances, ne bouge pas (0,707).

**La cause.** Vérifiée sur les résidus en cache (27/11, `scripts/diagnose_mint.py`, section
1 undecies du rapport). L'hypothèse des résidus extrêmes est **fausse** : aucun résidu au-delà de
5,3 écarts-types (comme les témoins Chronos-2 et ETS), retirer le pas le plus extrême ne change
rien, écrêter aide peu ou aggrave. Pas de direction dominante non plus (1er vecteur singulier 9 %,
témoins 9-11 %). C'est la covariance hors diagonale estimée sur 28 résidus pour 2 114 séries :
λ = 1 (diagonale seule) supprime la panne. Rien ne distingue les fenêtres en panne des témoins.

**Ce que ça a coûté.** Deux cellules sur 60 suffisent à faire passer l'impact moyen de MinT
de « neutre » à +10 % (Moirai 2) et +4 % (TimesFM 3) en WRMSSE.

**La leçon.** Regarder les gains par fenêtre et pas seulement la moyenne ; garder WLS-var comme
témoin de MinT ; avec beaucoup de séries et peu de résidus, préférer une méthode sans covariance
estimée (WLS-struct) tant que la stabilité de MinT n'est pas établie.

## 18. MinT n'apporte rien sur M5 une fois le biais corrigé

**Ce qui s'est passé.** Sur M5 en moyenne, l'impact de MinT reste entre −1 et +1 % en WRMSSE et
en RMSSE pour ETS, Chronos-2 et TimesFM 3 in-context, sans aucun test significatif dans le
temps. WLS-struct est la meilleure méthode, avec −0,3 à −1,9 % seulement. Sur TourismLarge, MinT
donnait −1 à −2 % de RMSSE à tous les modèles.

**La cause.** Avec la médiane, le « gain » de MinT sur M5 était une correction du biais de la
somme du bas. Une fois ce biais retiré, il ne reste presque rien à corriger : les prévisions de
base sont déjà peu incohérentes (4 à 7 %) et 28 résidus estiment mal les covariances de 1 400
séries.

**Ce que ça a coûté.** Rien en calcul ; c'est un résultat négatif.

**La leçon.** L'apport de la réconciliation dépend des données. À écrire tel quel dans le
mémoire : petit gain sur Tourism, aucun sur M5 ; le choix du modèle de base (−4 à −8 % de WRMSSE
contre ETS) pèse bien plus que la méthode de réconciliation.

## 19. Prévisions M5 trop lourdes pour le connecteur Drive

**Ce qui s'est passé.** `base_forecasts.zip` du run M5 en moyenne fait 447 Mo. Le connecteur
Google Drive refuse les fichiers de plus de 10 Mo.

**La cause.** Limite du connecteur.

**Ce que ça a coûté.** L'analyse cloud s'est faite sur les CSV agrégés (précision par niveau,
incohérence, tests) ; le contrôle de la grille de quantiles a été refait sur CPU pour une seule
fenêtre ; le diagnostic de MinT (entrée 17) attend une session Colab.

**La leçon.** Écrire en fin de run un petit fichier de contrôle par modèle et par fenêtre
(somme du bas / Total, grille de quantiles, plus grand résidu), lisible sans télécharger les
prévisions.

## 20. Run Colab lancé depuis la version main du notebook

**Ce qui s'est passé.** Le 27/11, David a relancé le notebook Colab depuis son téléphone pour
calculer `m5_mean_tail`. Le run a fini, mais sans dossier `m5_mean_tail` : le notebook ouvert
était celui de `main` (badge du README), dont la liste `CONFIGS` relance `m5_mean`. Les résultats
étaient identiques au run précédent.

**La cause.** Les changements (config, `CONFIGS`, étape de diagnostic) n'existaient que sur la
branche de travail, pas encore fusionnée ; le badge pointe toujours vers `main`.

**Ce que ça a coûté.** Un run Colab (CPU, depuis le cache) et un aller-retour.

**La leçon.** Quand un run dépend d'une branche non fusionnée, donner le lien Colab de la branche
(`colab.research.google.com/github/<dépôt>/blob/<branche>/notebooks/colab_run.ipynb`) et dire quel
dossier de résultats doit apparaître.

## 21. Correction de la queue appliquée deux fois dans le diagnostic de MinT

**Ce qui s'est passé.** Dans `diag_mint.csv`, les lignes « + mean_tail » ont des erreurs de MinT
différentes des lignes sans suffixe alors que la prévision de base est identique.

**La cause.** La config `m5_mean_tail` applique déjà `mean_tail` au chargement ; le script
ré-appliquait `repoint(base, "mean_tail")`, ce qui laisse la prévision inchangée mais décale les
résidus une seconde fois.

**Ce que ça a coûté.** Ces lignes sont fausses et ont été ignorées dans le rapport ; les lignes sans
suffixe sont les bonnes (elles retrouvent les erreurs du run). Le script ne refait plus la
correction quand la config a un `point_override`.

**La leçon.** Une transformation qui modifie les résidus doit être idempotente, ou le code doit
savoir si elle a déjà été faite.

## 22. TourismLarge resté en médiane alors que M5 est passé à la moyenne

**Ce qui s'est passé.** Le piège de la médiane a été vu trois fois : sur Tourism le 25/11
(entrée 1, somme des médianes du bas 12-17 % sous le total, vérifié sur Chronos-Bolt seulement),
sur M5 le 26/11 (entrée 2, 71 % de médianes nulles au bas, somme du bas à 69 % des ventes,
Bottom-Up à 2,21 de RMSSE sur le Total), puis à nouveau sur Tourism avec la reproduction du papier
Chronos-2 (entrée 12 : en moyenne, l'incohérence de Chronos-2 tombe au niveau d'ETS). M5 a été
refait en moyenne (PR #20), puis avec la queue corrigée pour les grilles 0,1-0,9 (PR #24). Mais
toutes les campagnes principales de Tourism (12 origines, TSFM-zoo, gain de la réconciliation,
groupes de Chronos-2) étaient restées en médiane. Le 27/11, au moment de préparer le preprint, on
s'est aperçu que les deux jeux ne suivaient pas la même règle.

**La cause.** La correction a été faite là où le piège faisait le plus mal (M5), sous forme de
nouveaux modèles `*_mean`, sans repasser sur les configs déjà tournées. Le passage à la moyenne
était noté comme « à faire » (entrée 1, « Ce qui reste ouvert ») mais aucun run ne l'imposait.
Et les caches médiane de Tourism ne gardaient pas les quantiles (ajoutés par la PR #20, après
ces runs) : impossible de recalculer la moyenne sans relancer les modèles.

**Ce que ça a coûté.** Les verdicts de Tourism sur l'incohérence (H1), le coût de Bottom-Up et
le coût en MASE de MinT pour les TSFM (+3 %) ne sont pas comparables à ceux de M5, et sont
probablement exagérés. Un run GPU de plus (`configs/tourism_mean.yaml`, ~1 h 50 sur T4, 7 modèles
× 12 origines), plus `configs/tourism_mean_tail.yaml` depuis le cache (rapport, section 1
duodecies).

**Ce que le run a montré (27/11, section 1 quaterdecies).** Le changement n'était pas cosmétique :
en moyenne, les TSFM deviennent plus cohérents qu'ETS (4,9-7,8 % contre 9,5 %, au lieu de
12,5-14,9 %), Bottom-Up ne coûte plus rien à Chronos-2 et TimesFM 3, MinT ne leur apporte presque
plus rien (RMSSE −0,1 à −0,8 %, moins que pour ETS) et son coût en MASE tombe de +3 % à +0,4-1,6 %.
L'avance de Chronos-2 in-context sur ETS passe de −5,5 % de MASE à −2,2 %, mais devient aussi
−2,9 % de RMSSE, significative dans le temps. Plusieurs phrases de l'« En bref » écrites en médiane
étaient donc fausses dans leur sens, pas seulement dans leur ampleur.

**La leçon.** Quand une règle de méthode change, refaire la liste de **tous** les runs qui en
dépendent, pas seulement celui où le problème a été vu, et la fixer en un seul endroit. Garder
les sorties brutes (quantiles) dès le premier run : elles auraient évité le recalcul.

## 23. Tests appariés qui comptaient les séries comme indépendantes

**Ce qui s'est passé.** Depuis la section 1 quinquies, les tests « entre séries » (Wilcoxon,
bootstrap qui tire les séries une à une, Nemenyi / MCB sur toutes les séries) traitent les 555
ou 2 114 séries comme des observations indépendantes. Plusieurs conclusions ont été écrites
comme « significatives entre séries » sur cette base, notamment « les TSFM battent ETS en
WRMSSE sur M5 » (Wilcoxon p Holm < 0,001) et l'effet de MinT sur Tourism.

**La cause.** Dans une hiérarchie, un agrégat est la somme de ses enfants et les séries d'un
même État, magasin, motif ou rayon partagent leurs chocs. Le nombre d'unités réellement
indépendantes est bien plus petit que le nombre de séries.

**Ce que ça a coûté.** Avec un bootstrap qui tire des sous-arbres entiers, puis sous-arbres et
motifs croisés (section 1 terdecies), « TSFM > ETS en WRMSSE » ne tient plus sur M5, et
l'impact de MinT sur Tourism n'est plus significatif en croisé après Holm. Chronos-2 > ETS en
MASE sur Tourism, lui, tient. Le travail a aussi demandé de récupérer 78 fichiers de prévisions
un par un sur Drive et de recalculer ETS et Chronos-2 sur M5 (≈ 40 min de CPU), les fichiers
de plus de 10 Mo ne passant pas le connecteur (entrée 19, toujours pas résolue).

**La leçon.** Dans une hiérarchie, l'unité statistique n'est pas la série : choisir dès le
départ des tests dont les unités sont indépendantes (périodes de test en blocs, sous-arbres),
et garder les tests par série pour la description. Et écrire en fin de run un petit fichier des
pertes par série et par fenêtre, pour pouvoir refaire les tests sans les prévisions.

## 24. Le « résultat le plus solide » dépendait de la règle de prévision ponctuelle

**Ce qui s'est passé.** La section 1 terdecies (runs médiane) présentait « Chronos-2 in-context
bat ETS en MASE sur Tourism » comme le résultat le plus solide du projet : significatif dans le
temps et en tirant États et motifs en bloc (p = 0,008). Refait sur les prévisions en moyenne
(section 1 quindecies), l'écart tombe de −5,4 % à −2,2 % et ne tient plus en croisé après Holm
(p = 0,13 ; p brute 0,006). À l'inverse, l'écart de RMSSE, nul en médiane (−1,0 %, p = 1),
devient −2,9 % et tient sous tous les schémas (p < 0,001 en croisé).

**La cause.** La médiane minimise l'erreur absolue, la moyenne l'erreur quadratique. Prendre la
médiane avantageait les TSFM en MASE (ETS donne une moyenne) et les pénalisait en RMSSE. Une
partie de l'avance « robuste » mesurait donc la règle de prévision ponctuelle, pas le modèle.

**Ce que ça a coûté.** La phrase phare de la section 1 terdecies et de l'« En bref » est à
réécrire ; le plan du preprint (section Résultats) aussi. Peu de calcul : 60 fichiers de cache
récupérés sur Drive, 25 s de CPU, grâce aux quantiles gardés dans le cache (entrée 22).

**La leçon.** Une conclusion « robuste » ne l'est que pour le protocole qui l'a produite :
la robustesse statistique (dépendance, Holm, blocs) ne protège pas d'un choix de méthode en
amont. Fixer la règle de prévision ponctuelle **avant** les tests, la choisir alignée sur la
métrique principale, et rapporter les deux métriques côte à côte.

---

## Ce qui reste ouvert

- MinT à rang faible sur M5 : tester un λ minimal ou plus de résidus de backtest (entrée 17).
- Tester H4 maintenant que les quantiles sont gardés.
- Trancher la cause du profil 2014-2016 (historique court ou fuite).
