# Résultats TourismLarge : Chronos-2 in-context contre réconciliation a posteriori

Analyse des deux campagnes lancées sur Colab (GPU T4) le 24/11/2026 :

| Campagne | Config | Modèles | Origines |
|---|---|---|---|
| In-context | [`tourism_chronos2_incontext.yaml`](../../../configs/tourism_chronos2_incontext.yaml) | naïf saisonnier, ETS, Chronos-Bolt small, Chronos-2 série par série, Chronos-2 in-context | 1 (test 2016) |
| Glissante | [`tourism_chronos_rolling.yaml`](../../../configs/tourism_chronos_rolling.yaml) | naïf saisonnier, ETS, Chronos-Bolt small | 4 (tests 2013 à 2016) |

TourismLarge : 555 séries, 8 niveaux (dont 304 séries Région × Motif au bas), horizon 12 mois.
Chaque modèle passe par six méthodes : aucune, BU, OLS, WLS-struct, WLS-var, MinT-shrink.
Les CSV bruts sont dans [`data/`](data/). L'origine 2016 de la campagne glissante est
identique, au chiffre près, à la campagne in-context (même cache).

> **Limite principale.** Chronos-2 n'a tourné que sur **une seule origine** (2016). La
> campagne glissante montre que les effets de la réconciliation changent de signe d'une
> année à l'autre (figure 3) : toute conclusion sur Chronos-2 reste donc provisoire tant
> qu'il n'est pas passé sur les 4 origines.

> **CRPS absent.** Le pipeline n'enregistre que des prévisions ponctuelles (MASE, RMSSE).
> H4 (probabiliste) n'est pas encore testable.

## En bref

1. **Chronos-2 in-context sans réconciliation est le meilleur en MASE à presque tous les
   niveaux** (global 0,839 contre 0,872 pour Chronos-2 série par série + MinT et 0,893 pour
   Chronos-Bolt + MinT). En RMSSE, il gagne en haut de la hiérarchie mais **perd au bas**,
   où MinT reste meilleur (0,758 contre 0,737).
2. **La réconciliation ajoute encore un peu par-dessus l'in-context, en RMSSE seulement** :
   in-context + MinT donne le meilleur RMSSE global de toute l'expérience (0,749, −2,5 %)
   mais dégrade le MASE (+2,7 %) et surtout le total (+10 % en MASE).
3. **L'in-context ne rend pas les prévisions cohérentes** : 12 à 20 % d'écart relatif selon
   le niveau, comme Chronos-2 série par série, et **2 à 3 fois plus que ETS**.
4. **Le paradoxe « MinT améliore le RMSSE mais dégrade le MASE » vient surtout du fait que
   Chronos prévoit la médiane, pas la moyenne.** Sur des séries du bas asymétriques à
   droite, la somme des médianes sous-estime le total de 12 à 17 %. MinT corrige ce biais
   vers le haut : bon pour l'erreur quadratique, mauvais pour l'erreur absolue (dont la
   médiane est justement l'optimum). Vérifié en refaisant tourner Chronos-Bolt (section 4).

## 1. Chronos-2 in-context bat-il Chronos + MinT ? (origine 2016)

![Précision par niveau](figures/fig1_niveaux_concurrents.png)

**MASE** (plus bas = mieux ; en gras le meilleur de la ligne hors naïf saisonnier)

| Niveau | C2 in-context | C2 in-context + MinT | C2 série par série + MinT | Bolt + MinT | ETS + MinT | Naïf saisonnier |
|---|---|---|---|---|---|---|
| Total | **0,773** | 0,853 | 0,825 | 0,913 | 0,847 | 0,656 ¹ |
| État | 0,862 | **0,856** | 0,866 | 0,895 | 0,881 | 1,087 |
| Zone | **0,829** | 0,854 | 0,877 | 0,857 | 0,880 | 1,099 |
| Région | 0,836 | **0,830** | 0,835 | 0,846 | 0,834 | 1,109 |
| Motif | 0,921 | 0,916 | 0,984 | 1,001 | **0,912** | 0,863 ¹ |
| État × Motif | 0,844 | **0,821** | 0,848 | 0,862 | 0,840 | 1,125 |
| Zone × Motif | **0,843** | 0,857 | 0,876 | 0,891 | 0,895 | 1,181 |
| Région × Motif (bas) | **0,837** | 0,876 | 0,881 | 0,910 | 0,913 | 1,191 |
| **Global (555 séries)** | **0,839** | 0,862 | 0,872 | 0,893 | 0,893 | 1,165 |

**RMSSE**

| Niveau | C2 in-context | C2 in-context + MinT | C2 série par série + MinT | Bolt + MinT | ETS + MinT | Naïf saisonnier |
|---|---|---|---|---|---|---|
| Total | **0,701** | 0,800 | 0,772 | 0,802 | 0,875 | 0,753 |
| État | 0,860 | 0,845 | **0,844** | 0,846 | 0,872 | 1,132 |
| Zone | **0,783** | 0,794 | 0,803 | 0,785 | 0,818 | 1,035 |
| Région | 0,773 | **0,757** | 0,758 | 0,759 | 0,769 | 0,997 |
| Motif | 0,857 | 0,855 | 0,867 | 0,919 | **0,850** | 0,814 ¹ |
| État × Motif | 0,797 | **0,772** | 0,783 | 0,790 | 0,784 | 1,048 |
| Zone × Motif | 0,776 | **0,759** | 0,772 | 0,778 | 0,774 | 1,060 |
| Région × Motif (bas) | 0,758 | **0,734** | 0,737 | 0,747 | 0,747 | 1,040 |
| **Global (555 séries)** | 0,768 | **0,749** | 0,755 | 0,761 | 0,763 | 1,037 |

¹ Le naïf saisonnier gagne sur le total et les 4 séries Motif en 2016, une année très
proche de 2015. Il ne gagne plus nulle part ailleurs, ni en moyenne sur 4 origines.

**Lecture.**

- **Comparaison 1 du plan (in-context seul contre Chronos + MinT)** : l'in-context
  l'emporte nettement en MASE (−3,8 % global contre Chronos-2 série par série + MinT,
  −6 % contre Bolt + MinT) et en RMSSE sur le total, les États et les zones. MinT
  reprend l'avantage en RMSSE aux niveaux fins (Région, croisements avec Motif, bas). Le
  RMSSE global est donc légèrement meilleur avec MinT (0,755 contre 0,768).
- **Comparaison 2 (MinT par-dessus l'in-context)** : −2,5 % de RMSSE global, gain
  concentré sur les niveaux croisés et le bas ; mais +2,7 % de MASE global et une forte
  dégradation du total (+10 % MASE, +14 % RMSSE). La réconciliation « tire » la bonne
  prévision du total vers la somme (biaisée) des séries du bas.
- **Apport du contexte seul** (in-context contre série par série, sans réconciliation) :
  −1,6 % de MASE et −1,5 % de RMSSE au global, mais −7 % (État) à −9 % (Motif) aux niveaux
  agrégés et presque rien au bas (0,837 contre 0,843). L'attention de groupe aide surtout
  les agrégats.
- **Chronos-2 série par série contre Chronos-Bolt** : Chronos-2 est meilleur à tous les
  niveaux sauf Zone × Motif, sans réconciliation (MASE global 0,853 contre 0,860), et surtout aux agrégats.

## 2. Incohérence des prévisions de base (H1)

![Incohérence](figures/fig2_incoherence.png)

| Niveau | C2 in-context | C2 série par série | Bolt small | ETS |
|---|---|---|---|---|
| Total | 12,4 % | 16,2 % | 16,6 % | 4,7 % |
| État | 16,5 % | 16,0 % | 16,8 % | 5,2 % |
| Zone | 15,4 % | 13,0 % | 13,7 % | 6,5 % |
| Région | 16,4 % | 14,5 % | 14,9 % | 11,1 % |
| Motif | 19,8 % | 20,5 % | 21,9 % | 6,4 % |
| État × Motif | 20,2 % | 19,7 % | 19,5 % | 10,4 % |
| Zone × Motif | 15,5 % | 14,9 % | 14,1 % | 6,2 % |

Écart relatif moyen |ŷ − Σ ŷ_bas| / |ŷ| sur l'horizon (le bas est cohérent par définition).

- Les TSFM sont **2 à 3 fois plus incohérents que ETS**. Sur 4 origines, Chronos-Bolt
  reste entre 8 et 17 % au total contre 1,5 à 5 % pour ETS.
- L'in-context ne réduit l'incohérence qu'au total (12 % contre 16 %). Ailleurs il est
  au même niveau, voire un peu au-dessus, que Chronos-2 série par série. Voir les 555
  séries ensemble ne suffit pas au modèle pour en déduire la contrainte d'agrégation.
- Cause probable de l'écart avec ETS : section 4 (médiane contre moyenne).

## 3. Stabilité sur 4 origines (Chronos-Bolt, ETS)

![Effet de MinT par origine](figures/fig3_gain_mint_origines.png)

**Global, moyenne des 4 origines**

| Modèle | Méthode | MASE | RMSSE | Effet MinT MASE | Effet MinT RMSSE |
|---|---|---|---|---|---|
| Chronos-Bolt small | aucune | **0,851** | 0,811 | | |
| Chronos-Bolt small | MinT | 0,862 | 0,778 | +1,3 % (2 origines sur 4 pires) | −4,1 % (4 sur 4 meilleures) |
| Chronos-Bolt small | WLS-var | 0,858 | 0,803 | | |
| ETS | aucune | 0,871 | 0,778 | | |
| ETS | MinT | 0,863 | **0,768** | −0,9 % (4 sur 4) | −1,3 % (4 sur 4) |
| Naïf saisonnier | — | 1,095 | 1,012 | | |

- **En RMSSE, le gain de MinT est robuste** pour Chronos-Bolt : de −2,7 % à −5,9 % selon
  l'origine, et plus grand que pour ETS (−1,0 à −1,6 %).
- **En MASE, il ne l'est pas** : +3,8 %, −1,7 %, +0,2 %, +3,0 %. La dégradation vient
  toujours du niveau le plus bas (+1,6 à +7,5 %), qui pèse 304 séries sur 555 dans la
  moyenne globale. Aux niveaux intermédiaires (Zone, Région, État × Motif), MinT
  améliore le MASE à presque toutes les origines.
- **Le total et les 4 séries Motif sont instables** pour les deux modèles (de −13 % à
  +14 % selon l'année). Ce sont 5 séries seulement : il faudra des tests appariés avant de
  conclure quoi que ce soit à ces niveaux.
- ETS + MinT reste le meilleur RMSSE moyen (0,768) de la campagne glissante ; Chronos-Bolt
  est meilleur en MASE. Rappel : Tourism est dans le corpus d'entraînement de Chronos, le
  niveau absolu des TSFM est donc flatté.

## 4. Pourquoi MinT améliore le RMSSE mais dégrade le MASE

Le pipeline prend comme prévision ponctuelle la **médiane** de Chronos (q0,5, voir
`_chronos_mean` dans `src/tsfm_hier/forecasters.py`). Or :

- La médiane minimise l'erreur absolue (MASE), la moyenne minimise l'erreur quadratique
  (RMSSE). MinT est une projection optimale **au sens quadratique**.
- Les séries du bas de Tourism sont petites et asymétriques à droite : pour 99 % d'entre
  elles, la médiane de Chronos-Bolt est sous la moyenne de ses quantiles.
- La somme de médianes n'est pas la médiane de la somme. **La somme des médianes du bas
  sous-estime le total réel de 12 à 17 %** selon l'origine, alors que la prévision directe
  du total est juste à quelques pour cent près ([`data/bias_check.csv`](data/bias_check.csv)).
  C'est l'essentiel de l'incohérence mesurée en section 2, et cela explique le MASE de
  2,3 à 2,7 du Bottom-Up au total.
- MinT résout ce conflit en remontant les prévisions du bas vers la moyenne : le RMSSE du
  bas baisse, le MASE du bas monte.

**Vérification.** [`scripts/check_median_bias.py`](../../../scripts/check_median_bias.py)
refait tourner Chronos-Bolt small (CPU, environ 2 minutes) sur les 4 origines, avec la
médiane puis la moyenne des quantiles 0,1 à 0,9, et réconcilie les deux. Les chiffres
« médiane » reproduisent exactement ceux de Colab.

![Médiane contre moyenne](figures/fig4_mediane_vs_moyenne.png)

| Prévision ponctuelle | Méthode | MASE global | RMSSE global | Somme du bas / total réel |
|---|---|---|---|---|
| médiane (actuel) | aucune | 0,851 | 0,811 | 0,83 à 0,88 |
| médiane (actuel) | MinT | 0,862 | 0,778 | cohérent |
| moyenne des quantiles | aucune | **0,850** | 0,789 | 0,89 à 0,94 |
| moyenne des quantiles | MinT | 0,858 | **0,775** | cohérent |

- Passer à la moyenne améliore le RMSSE de base de 2,7 % sans toucher au MASE, et réduit
  d'environ un tiers le biais du bas.
- Le gain de MinT en RMSSE tombe alors de −4,1 % à −1,8 % : **près de la moitié du gain
  apparent de MinT sur Chronos n'est qu'une correction du biais de la médiane**. Le reste
  (−1,8 %) est du même ordre que pour ETS (−1,3 %).
- MinT dégrade encore un peu le MASE (+0,9 %) : l'effet ne disparaît pas complètement,
  la moyenne des 9 quantiles restant elle-même sous la vraie moyenne (queue droite coupée
  à q0,9).

## 5. Confrontation aux hypothèses

| Hypothèse | Verdict provisoire | Éléments |
|---|---|---|
| **H1** — les TSFM sont incohérents, d'une ampleur comparable à ETS | **Incohérents : oui. Comparables : non, 2 à 3 fois plus.** | Section 2. Cause identifiée : prévision médiane sur séries asymétriques. L'in-context ne corrige pas. |
| **H2** — MinT améliore toujours les TSFM, mais moins qu'ETS | **Rejetée telle quelle.** En RMSSE, le gain est *plus grand* pour Chronos (−4,1 % contre −1,3 %) ; en MASE il est *négatif* (+1,3 %). | Une fois la médiane remplacée par la moyenne, le gain RMSSE de MinT sur Chronos (−1,8 %) se rapproche de celui d'ETS. Sur Chronos-2 in-context (1 origine) : −2,5 % RMSSE, +2,7 % MASE. |
| **H3** — le gain se concentre aux niveaux bas | **Plutôt rejetée.** | Le gain le plus net est aux niveaux intermédiaires et croisés (État, Zone, Région, État × Motif). Au bas, MinT améliore le RMSSE mais dégrade le MASE. Au total, l'effet est instable, souvent négatif. |
| **H4** — la réconciliation probabiliste améliore le CRPS | **Non testée.** | Le pipeline n'enregistre pas encore de quantiles ni de CRPS. |

**Question centrale.** Sur cette seule origine, Chronos-2 in-context **remplace
largement** la réconciliation pour l'erreur absolue (meilleur MASE à 4 niveaux sur 8, dont le total et le bas, et au
global) et pour les agrégats. Il ne la remplace pas pour l'erreur quadratique aux niveaux
fins, où MinT par-dessus garde un petit avantage (−2,5 % RMSSE global). Ses prévisions
restent nettement incohérentes : si la cohérence est exigée, il faut quand même
réconcilier, et le choix de la méthode (MinT contre WLS-var) dépend de la métrique visée.

## 6. Prochaines étapes proposées

1. **Chronos-2 (in-context et série par série) sur les 4 origines.** Indispensable avant
   toute conclusion ; environ 4 × 70 s sur T4.
2. **Enregistrer les quantiles** des TSFM (et pas seulement q0,5) : permet le CRPS (H4),
   la moyenne comme prévision ponctuelle, et la réconciliation probabiliste.
3. **Ajouter une option `point: median | mean`** aux forecasters Chronos et refaire les
   deux campagnes avec la moyenne : c'est la comparaison équitable avec ETS pour H1 et H2.
4. **Tests appariés** (Wilcoxon série par série, puis Friedman / Nemenyi, MCB) au lieu de
   moyennes par niveau ; garder les métriques par série dans les sorties.
5. Ensuite seulement : groupes d'environ 100 séries pour Chronos-2, TimesFM, Moirai,
   Top-Down, puis M5.
