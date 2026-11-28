# M5 : le piège de la médiane (run `m5_subset.yaml`, 26/11/2026)

> **Mise à jour 27/11.** Le run en moyenne est analysé dans la section 1 decies de
> [`tourism_large/README.md`](tourism_large/README.md).
>
> **Statut.** Ce run n'est **pas** le résultat M5 principal. Les modèles de fondation y sont
> réduits à leur médiane (q0.5). Sur des ventes intermittentes, ce choix fausse Bottom-Up,
> l'incohérence et le gain de MinT. Ce document explique le mécanisme et ce qu'il change. Le run
> principal est `configs/m5_mean.yaml` (moyenne de la grille de quantiles, PR #20).

Protocole : sous-échantillon M5 de 2 114 séries sur 12 niveaux (20 articles par rayon,
graine 42, 10 magasins, 1 400 séries du bas dont ~70 % de jours à zéro). Horizon de 28 jours,
3 origines (tests d_1886-1913, d_1914-1941 et d_1942-1969). Réconciliation MinT à rang faible
avec 28 résidus de backtest à un pas. Pour ETS et le naïf saisonnier, on prend les résidus
in-sample. Les métriques suivent la compétition (RMSSE, MASE, WRMSSE avec les poids en dollars
des 28 derniers jours) et sont moyennées sur les 3 origines. Le run a pris 4,6 h sur T4.

## 1. Le mécanisme

Pour une série du bas vendue un jour sur trois, la loi prédictive met plus de la moitié de sa
masse en 0, donc la médiane vaut 0. Or la somme des médianes n'est pas la médiane de la somme.
Au niveau Total, avec 1 400 séries, la loi est presque symétrique et la médiane reste proche de
la moyenne. En bas, la médiane est très inférieure à la moyenne. Les prévisions de base sont
donc très incohérentes, et toujours dans le même sens : le bas est sous-estimé.

Exemple mesuré sur Chronos-2 in-context, dernière origine (d_1942-1969) :

| | Prévision base Total | Somme du bas | Ventes réelles |
|---|---:|---:|---:|
| Unités / jour (moyenne) | 1 927 | 1 340 (69 %) | 1 944 |

| RMSSE du Total | Sans réconciliation | Bottom-Up | WLS (variance) | MinT |
|---|---:|---:|---:|---:|
| Chronos-2 in-context | 0,556 | **2,208** | 0,774 | 0,573 |

## 2. Ce que le piège produit dans les résultats

### 2.1 Bottom-Up s'effondre pour tous les modèles de fondation, pas pour ETS

RMSSE du niveau Total, moyenne sur les 3 origines :

| Modèle | Sans réconc. | Bottom-Up | MinT |
|---|---:|---:|---:|
| ETS | 0,798 | 0,839 | 0,801 |
| Croston SBA | 1,188 | 1,111 | 1,158 |
| Chronos-2 in-context | 0,756 | 2,026 | 0,746 |
| Chronos-2 univarié | 0,732 | 1,936 | 0,743 |
| TimesFM 3 in-context | 0,699 | 1,687 | 0,724 |
| TimesFM 3 univarié | 0,738 | 1,720 | 0,719 |
| TimesFM 2.5 | 0,700 | 2,057 | 0,715 |
| Moirai 2 small | 0,751 | 2,255 | 0,711 |
| Chronos-Bolt base | 0,765 | 2,353 | 0,724 |

ETS et Croston prévoient une moyenne, et leur somme du bas reste proche du Total.

### 2.2 Le classement dépend de la métrique, parce que la médiane optimise l'erreur absolue

Niveau bas (Store/Item), sans réconciliation : les modèles de fondation battent ETS de 19 à 20 %
en MASE. Ils sont pourtant **moins bons** de 3 à 6 % en RMSSE (ETS 0,764 contre 0,79 à 0,81).
Le test de Wilcoxon apparié entre séries donne p < 0,001 dans les deux sens, après correction de
Holm. C'est ce qu'on attend d'une médiane : elle minimise l'erreur absolue (MASE) et non l'erreur
quadratique (RMSSE, WRMSSE). Sur M5 en médiane, l'avantage MASE des modèles de fondation est donc
en partie un artefact du choix de la prévision ponctuelle. Il ne mesure pas une meilleure prévision
de la demande.

WRMSSE global (moyenne des 12 niveaux), sans réconciliation et avec MinT :

| Modèle | Sans réconc. | Bottom-Up | OLS | MinT |
|---|---:|---:|---:|---:|
| ETS | 0,909 | 0,902 | 0,909 | 0,901 |
| Chronos-2 in-context | 0,863 | 1,563 | 0,857 | 0,876 |
| TimesFM 3 in-context | 0,820 | 1,365 | 0,821 | 0,866 |
| TimesFM 2.5 | 0,817 | 1,530 | 0,817 | 0,846 |
| Moirai 2 small | 0,831 | 1,643 | 0,834 | 0,847 |

### 2.3 Une partie du « gain » de MinT corrige le biais de la médiane

Pour les modèles de fondation, MinT améliore le RMSSE du bas de 2 à 5 %, par exemple 0,806 → 0,765
pour Chronos-2 in-context. Il le ramène ainsi au niveau d'ETS (0,764), pour qui MinT ne change rien
(+0,3 %). MinT augmente en même temps le MASE du bas de 22 à 25 %. Cela correspond à une
redistribution vers le bas d'une partie du Total, qui sort les prévisions du bas de zéro. Cette
redistribution aide l'erreur quadratique et pénalise l'erreur absolue. Un tel gain ne dit rien de
l'apport de la réconciliation à une prévision bien centrée. Il faut le remesurer avec la moyenne.

Avec MinT, l'écart entre modèles de fondation et ETS disparaît presque. Le WRMSSE global est de
0,85 à 0,88 contre 0,90, et au niveau du bas les tests ne sont plus significatifs (Chronos-2
in-context + MinT contre ETS + MinT : RMSSE −0,1 %, p Wilcoxon Holm = 0,09).

### 2.4 L'incohérence des prévisions de base est gonflée

L'incohérence relative moyenne (niveaux agrégés, écart à la somme des prévisions du bas) vaut
0,07 pour ETS et 0,09 pour Croston. Elle va de **0,41 à 0,51** pour les modèles de fondation.
Ce chiffre ne mesure pas une incohérence propre aux modèles : il reflète surtout l'écart entre
somme de médianes et médiane de la somme. La comparaison d'incohérence sur M5 ne vaudra donc
qu'avec la moyenne. Le constat Tourism (modèles de fondation plus stables dans le temps, ETS
globalement moins incohérent) reste **à vérifier** sur le run moyenne.

## 3. Ce qui reste valable

- **Le protocole tourne de bout en bout** à l'échelle M5 : 2 114 séries, MinT à rang faible,
  tests appariés. Le λ de shrinkage vaut ~0,93 avec 28 résidus, donc MinT est proche de WLS
  (variance).
- **In-context groupé contre univarié** : les différences sont inférieures à 1 % au niveau global,
  pour Chronos-2 comme pour TimesFM 3. Au niveau Total, grouper aide TimesFM 3 (−5 % en RMSSE et en
  MASE) mais pas Chronos-2 (+3 % en RMSSE, +8 % en MASE). Ces comparaisons portent sur des
  médianes et seront refaites.
- **Top-Down** (proportions historiques) dégrade tous les modèles. Il ne remplace pas MinT, comme
  sur Tourism.
- **Puissance des tests dans le temps** : avec 3 origines, aucun test par blocs n'est significatif
  après Holm. Les conclusions entre séries (Wilcoxon, bootstrap) ne disent rien de la stabilité
  d'une année à l'autre. Voir les options 6 origines dans la PR #20.

## 4. Conséquence méthodologique (à reprendre dans le mémoire)

Sur des données intermittentes, la prévision ponctuelle d'un modèle de fondation doit être la
**moyenne** de sa loi prédictive, et non la médiane renvoyée par défaut, si on la réconcilie par
sommes ou si on l'évalue en erreur quadratique. Ce choix n'avait presque aucun effet sur Tourism,
où les séries sont continues et peu asymétriques. Sur M5, il renverse Bottom-Up et la mesure
d'incohérence, et il change le sens du gain de MinT. Toute comparaison faite en MASE avec la médiane
par défaut risque de mesurer en partie cet artefact : il faudra vérifier quel point utilisent les
articles cités.

Fichiers source (Drive) : `MyDrive/tsfm-hier/results/m5_subset/M5_ipd20_s42/`
(`accuracy_by_level.csv`, `base_incoherence.csv`, `significance/pairwise.csv`).
