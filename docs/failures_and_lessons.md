# Échecs, pièges et résultats négatifs

Ce document recense ce qui n'a pas marché dans le projet : les pièges de méthode, les résultats
négatifs, les objections qui ne se sont pas confirmées et les problèmes d'infrastructure. Chaque
entrée suit le même plan : **ce qui s'est passé**, **la cause**, **ce que ça a coûté**, **la leçon**.

Les chiffres viennent du rapport TourismLarge (`docs/results/tourism_large/README.md`), de
l'analyse M5 (`docs/results/m5_median_pitfall.md`), des PR #1 à #21 et des configs. État au
26/11/2026.

## Sommaire

| # | Entrée | Type | Statut |
|---|---|---|---|
| 1 | Médiane contre moyenne sur TourismLarge | Piège de méthode | Compris, corrigé pour M5, Tourism encore en médiane |
| 2 | Médiane contre moyenne sur M5 | Piège de méthode | Run médiane à refaire en moyenne (`m5_mean.yaml`) |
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
moyenne sur 6 origines (`configs/m5_mean.yaml`, ~9 h T4, PR #20).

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

---

## Ce qui reste ouvert

- Relancer M5 en moyenne (`configs/m5_mean.yaml`) et refaire l'analyse de MinT et de
  l'incohérence.
- Refaire les campagnes TourismLarge principales en moyenne, pour des verdicts H1 et H2 qui ne
  dépendent pas de la médiane.
- Tester H4 maintenant que les quantiles sont gardés.
- Trancher la cause du profil 2014-2016 (historique court ou fuite).
