# Résultats TourismLarge : Chronos-2 in-context contre réconciliation a posteriori

Analyse de trois campagnes : deux lancées sur Colab (GPU T4) le 24/11/2026, une troisième
(Chronos-2 sur 4 origines) le 25/11/2026 sur CPU, faute de GPU Colab disponible. Les
chiffres CPU et GPU sont identiques sur les origines communes.

| Campagne | Config | Modèles | Origines |
|---|---|---|---|
| In-context | [`tourism_chronos2_incontext.yaml`](../../../configs/tourism_chronos2_incontext.yaml) | naïf saisonnier, ETS, Chronos-Bolt small, Chronos-2 série par série, Chronos-2 in-context | 1 (test 2016) |
| Glissante | [`tourism_chronos_rolling.yaml`](../../../configs/tourism_chronos_rolling.yaml) | naïf saisonnier, ETS, Chronos-Bolt small | 4 (tests 2013 à 2016) |
| Chronos-2 glissante | [`tourism_chronos2_rolling.yaml`](../../../configs/tourism_chronos2_rolling.yaml) | les 5 modèles | 4 (tests 2013 à 2016) |
| Chronos-2 nettoyé | [`tourism_chronos2_clip.yaml`](../../../configs/tourism_chronos2_clip.yaml) | Chronos-2 (deux modes) avec et sans nettoyage des pics, ETS | 4 (tests 2013 à 2016) |
| Tout nettoyé | [`tourism_clip_all.yaml`](../../../configs/tourism_clip_all.yaml) | les 5 modèles, chacun avec et sans nettoyage | 4 (tests 2013 à 2016) |
| 12 origines | [`tourism_12origins.yaml`](../../../configs/tourism_12origins.yaml) | les 5 modèles, chacun avec et sans nettoyage | 12 (tests 2005 à 2016, GPU T4) |
| Autres TSFM et Top-Down | [`tourism_tsfm_zoo.yaml`](../../../configs/tourism_tsfm_zoo.yaml) | TimesFM 2.5, TimesFM 3 (série par série et in-context), Moirai 2 small, avec et sans nettoyage, + ETS et Chronos-2 ; 3 variantes de Top-Down | 12 (tests 2005 à 2016, GPU) |
| Moyenne (27/11, section 1 quaterdecies) | [`tourism_mean.yaml`](../../../configs/tourism_mean.yaml), [`tourism_mean_tail.yaml`](../../../configs/tourism_mean_tail.yaml) | les 7 TSFM nettoyés en moyenne des quantiles (+ queue pour les grilles 0,1-0,9), ETS et naïf ; mêmes réconciliations | 12 (tests 2005 à 2016, GPU) |

TourismLarge : 555 séries, 8 niveaux (dont 304 séries Région × Motif au bas), horizon 12 mois.
Chaque modèle passe par six méthodes : aucune, BU, OLS, WLS-struct, WLS-var, MinT-shrink.
Les CSV bruts sont dans [`data/`](data/). L'origine 2016 de la campagne glissante est
identique, au chiffre près, à la campagne in-context (même cache).

> Les sections 1 et 2 portent sur l'origine 2016 seule. La **section 1 bis** reprend la
> question centrale sur les 4 origines et nuance fortement la section 1.

> **CRPS absent.** Le pipeline n'enregistre que des prévisions ponctuelles (MASE, RMSSE).
> H4 (probabiliste) n'est pas encore testable.

## En bref

- **Tests par sous-arbres refaits en moyenne (section 1 quindecies, 27/11).** Sur Tourism en
  moyenne, le résultat robuste devient **Chronos-2 in-context > ETS en RMSSE** (−2,9 %, p < 0,001
  en tirant États et motifs en bloc) ; son avance en MASE (−2,2 %) ne tient plus en croisé après
  Holm (p brute 0,006). **TimesFM 3 in-context bat ETS en croisé dans les deux métriques**, et
  Chronos-2 + MinT bat ETS + MinT en croisé dans les deux. TimesFM 2.5 et Moirai 2 : rien
  d'établi. **MinT n'a plus aucun effet établi sur les TSFM.**
- **TourismLarge en moyenne (section 1 quaterdecies, 27/11).** Avec la moyenne des quantiles
  au lieu de la médiane, **les modèles de fondation deviennent plus cohérents qu'ETS** (4,9-7,8 %
  contre 9,5 %, au lieu de 12,5-14,9 %), **Bottom-Up ne coûte plus rien** à Chronos-2 et
  TimesFM 3, et **MinT n'apporte presque plus rien** aux TSFM (RMSSE −0,1 à −0,8 % contre
  −1,1 % pour ETS ; coût en MASE ramené de +3 % à +0,4-1,6 %). Chronos-2 in-context bat ETS de
  2,2 % en MASE et 2,9 % en RMSSE, significatif dans le temps pour les deux, chaque année : le
  creux de 2014-2016 s'aplatit.
- **Tests qui respectent la dépendance entre séries (section 1 terdecies, 27/11).** En tirant
  des sous-arbres entiers (États, magasins), puis sous-arbres et motifs (rayons) croisés, au
  lieu de séries une à une : **Chronos-2 > ETS en MASE sur Tourism tient** (p = 0,008 en
  croisé), TimesFM 3 in-context aussi. **L'impact de MinT sur Tourism** (RMSSE −1 à −2 %,
  MASE +3 % pour les TSFM) tient par sous-arbres mais plus en croisé après Holm. **Sur M5,
  « TSFM > ETS en WRMSSE » ne tient plus** en croisé (seulement par magasins pour 3 modèles sur
  4), et aucune réconciliation n'a d'effet établi.
- **Tourism refait en moyenne (section 1 duodecies, 27/11, run préparé).** Les campagnes
  principales de Tourism ont pris la médiane des TSFM, M5 leur moyenne : une somme de médianes
  sous-estime le total (12-17 % sur Tourism, 31 % sur M5), ce qui fausse Bottom-Up,
  l'incohérence et l'apport de MinT. `tourism_mean.yaml` refait les 7 TSFM nettoyés en moyenne
  (~1 h 50 sur T4), `tourism_mean_tail.yaml` applique la même règle de queue que M5. Les
  sections 1 sexies à 1 nonies sont à lire comme des résultats « médiane ».
- **M5 en moyenne, 6 fenêtres (section 1 decies, 27/11).** La moyenne des quantiles règle le
  piège de la médiane pour Chronos-2 et TimesFM 3 (Bottom-Up redevient normal, incohérence
  5,5-6,5 %), mais pas pour TimesFM 2.5, Moirai 2 et Chronos-Bolt, dont la grille s'arrête à
  q0,9 (somme du bas 12-16 % sous le Total). Une fois le biais retiré, **MinT n'apporte presque
  rien sur M5** (−1 à +1 % de WRMSSE, ETS compris) et déraille sur 2 fenêtres sur 60 ;
  WLS-struct gagne 0,3 à 1,9 %. Les modèles de fondation battent ETS de 4 à 8 % en WRMSSE
  (entre séries ; pas établi dans le temps avec 6 fenêtres). ETS reste le moins incohérent ;
  la stabilité dans le temps des TSFM vue sur Tourism ne se retrouve pas.
- **M5, moyenne corrigée de la queue et pannes de MinT (section 1 undecies, 27/11).** Prolonger
  la grille 0,1-0,9 par une queue exponentielle, depuis le cache, ramène Bottom-Up sur le Total
  de +40-44 % à +5-19 % (3 fenêtres) pour TimesFM 2.5, Moirai 2 et Chronos-Bolt (mais nuit à TimesFM 3, déjà
  juste). Leur avance en MASE sur ETS passe de −8/−9 % à −3,5/−6 % ; le reste des conclusions
  tient. Les pannes de MinT ne viennent ni d'un résidu aberrant ni d'une direction dominante :
  c'est la covariance de rang faible estimée sur 28 résidus, imprévisible (λ = 1 la supprime).
- **Taille des groupes de Chronos-2 in-context (section 1 nonies, 26/11).** Découper les 555
  séries en sous-arbres (zones, États, motifs) ou en groupes aléatoires de 32 à 128 séries ne
  change presque rien : tous à moins de 1 % de MASE et de RMSSE. La hiérarchie entière en une
  entrée reste la meilleure (de 0,3 à 0,6 % devant les petits groupes, significatif dans le
  temps). Des groupes aléatoires font aussi bien que des sous-arbres de même taille.
  L'incohérence (14 à 15 %) et l'apport de MinT ne bougent pas. Sans nettoyage, le pic de
  décembre 2013 dégrade 2014 de 12 à 16 % quel que soit le groupe.
- **Gain de la réconciliation, modèle par modèle (section 1 octies, 26/11).** Chaque modèle
  comparé à lui-même, ETS comme cas normal. En RMSSE, **MinT aide les modèles de fondation
  autant qu'ETS** (−1,0 à −2,0 % contre −1,1 %, différence non significative). En MASE,
  **MinT ne coûte rien à ETS (+0,4 %) mais coûte +2,8 à +3,5 % aux modèles de fondation**
  (différence significative pour 5 modèles sur 6). Bottom-Up, neutre pour ETS, leur fait
  perdre 3 à 4 % : ils sont bien meilleurs en haut de la hiérarchie que la somme de leurs
  prévisions du bas.
- **Autres TSFM et Top-Down (section 1 septies, 26/11).** TimesFM 2.5, TimesFM 3 (série par
  série et in-context) et Moirai 2 battent tous ETS nettoyé en MASE (−3,5 à −4,9 %, 70 à 83 %
  des séries), mais pas en RMSSE. **TimesFM 3 in-context talonne Chronos-2 in-context** (écart
  non significatif) ; ce sont les deux meilleures bases. Tous les TSFM ont le même profil par
  année (gros gain sur 2005-2013, à peu près nul sur 2014-2016). **MinT garde le même effet
  sur chacun** (RMSSE −1 à −2 %, MASE +3 %). **Top-Down ne remplace pas MinT** : à
  proportions historiques il est le pire (+20 % MASE), à proportions des prévisions il est
  significativement moins bon que MinT en RMSSE (+1,4 à +2,9 %).
- **12 origines (section 1 sexies, 25/11).** Sur 12 années de test (2005 à 2016), Chronos-2
  in-context nettoyé bat ETS nettoyé en MASE de **−5,4 %**, chaque année et sur 86 % des
  séries, et c'est **significatif dans le temps** (DM par blocs p = 0,003 après Holm). Mais
  l'écart est de −5 à −10 % sur 2005-2013 et de −0,3 à −1,5 % sur 2014-2016 : les 4 origines
  précédentes tombaient dans la période la moins favorable. En RMSSE, Chronos-2 + MinT est
  le meilleur (0,689 contre 0,699 pour ETS + MinT), mais l'écart n'est pas établi dans le
  temps. MinT améliore significativement le RMSSE des deux familles et dégrade
  significativement le MASE de Chronos-2 (+3,5 %).
- **Tests appariés (section 1 quinquies).** L'avance en MASE de Chronos-2 in-context nettoyé
  sur ETS nettoyé (−2,1 %) est significative à travers les séries (60 % des séries, Wilcoxon
  p = 4·10⁻⁹ après Holm), mais pas à travers les 4 années (Diebold-Mariano non
  significatif). En RMSSE, Chronos-2 in-context + MinT et ETS + MinT sont statistiquement
  indiscernables (−0,25 %, IC [−1,0 ; +0,5] %). MinT améliore significativement le RMSSE
  des deux modèles (−2,6 % et −1,0 %). Le gain du nettoyage n'est pas significatif (une
  poignée de séries en 2014). 4 origines suffisent pour la dimension séries, pas pour la
  dimension temporelle.
- **Comparaison équitable (section 1 quater).** Avec le même nettoyage pour tous, ETS en
  profite autant que Chronos-2 (−4 % de MASE). Chronos-2 in-context nettoyé reste le
  meilleur en MASE aux 4 origines, mais avec 2 % d'avance sur ETS nettoyé au lieu de 6 %.
  En RMSSE, Chronos-2 in-context nettoyé + MinT et ETS nettoyé + MinT sont à égalité
  (0,758 contre 0,760).


0. **Mise à jour du 25/11 (section 1 ter).** Une fois les pics isolés retirés du contexte
   (0,85 % des points), **Chronos-2 in-context redevient le meilleur en MASE aux 4 origines**
   (moyenne 0,816 contre 0,846 pour Chronos-2 série par série + MinT), et **in-context + MinT
   le meilleur en RMSSE aux 4 origines** (0,758). Le point 1 ci-dessous décrit le résultat
   *sans* nettoyage.
1. **Sur 4 origines, Chronos-2 in-context ne bat plus Chronos-2 série par série + MinT en
   moyenne** (MASE global 0,846 contre 0,846, RMSSE 0,789 contre 0,769). Sur 3 années
   de test sur 4, l'in-context sans réconciliation a le meilleur MASE et l'in-context + MinT
   le meilleur RMSSE. En 2014, il s'effondre : un **pic isolé** (×10, décembre 2013, dernier
   point observé) sur deux séries « autres motifs » de l'État D est **amplifié par
   l'in-context** (MASE 25 contre 9 en série par série sur ces séries).
2. **La réconciliation ajoute encore quelque chose par-dessus l'in-context, en RMSSE
   seulement** : MinT améliore le RMSSE global aux 4 origines (−0,9 à −3,8 %), mais pas le
   MASE (+2,7 %, +0,6 %, −4,7 %, +4,5 %) et dégrade souvent le total.
3. **L'in-context ne rend pas les prévisions cohérentes** : 12 à 20 % d'écart relatif selon
   le niveau, comme Chronos-2 série par série, et **2 à 3 fois plus que ETS**.
4. **Le paradoxe « MinT améliore le RMSSE mais dégrade le MASE » vient surtout du fait que
   Chronos prévoit la médiane, pas la moyenne.** Sur des séries du bas asymétriques à
   droite, la somme des médianes sous-estime le total de 12 à 17 %. MinT corrige ce biais
   vers le haut : bon pour l'erreur quadratique, mauvais pour l'erreur absolue (dont la
   médiane est justement l'optimum). Vérifié en refaisant tourner Chronos-Bolt (section 4).

## 1 bis. Chronos-2 sur 4 origines (tests 2013 à 2016)

![Chronos-2 sur 4 origines](figures/fig5_chronos2_origines.png)

**Global (555 séries), par année de test**

| Modèle + méthode | MASE 2016 | 2015 | 2014 | 2013 | **Moy. 4** | Moy. sans 2014 | RMSSE 2016 | 2015 | 2014 | 2013 | **Moy. 4** | Moy. sans 2014 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C2 in-context | **0,839** | **0,862** | 0,975 | **0,706** | 0,846 | **0,802** | 0,768 | 0,816 | 0,862 | 0,708 | 0,789 | 0,764 |
| C2 in-context + MinT | 0,862 | 0,867 | 0,929 | 0,738 | 0,849 | 0,822 | **0,749** | **0,789** | 0,829 | **0,702** | **0,767** | **0,747** |
| C2 in-context + WLS-var | 0,847 | 0,871 | 0,933 | 0,720 | 0,843 | 0,813 | 0,763 | 0,809 | 0,841 | 0,705 | 0,780 | 0,759 |
| C2 série par série | 0,853 | 0,877 | 0,919 | 0,712 | **0,840** | 0,814 | 0,780 | 0,830 | 0,843 | 0,714 | 0,792 | 0,775 |
| C2 série par série + MinT | 0,872 | 0,875 | 0,895 | 0,742 | 0,846 | 0,830 | 0,755 | 0,799 | 0,814 | 0,707 | 0,769 | 0,753 |
| Chronos-Bolt + MinT | 0,893 | 0,883 | 0,893 | 0,779 | 0,862 | 0,852 | 0,761 | 0,802 | 0,814 | 0,735 | 0,778 | 0,766 |
| ETS + MinT | 0,893 | 0,896 | **0,883** | 0,781 | 0,863 | 0,857 | 0,763 | 0,799 | **0,794** | 0,717 | 0,768 | 0,760 |
| Naïf saisonnier | 1,165 | 1,128 | 1,105 | 0,980 | 1,095 | 1,091 | 1,037 | 1,033 | 1,031 | 0,947 | 1,012 | 1,005 |

**Lecture.**

- **Hors 2014, le classement est stable** : in-context seul a le meilleur MASE aux 3 origines,
  in-context + MinT le meilleur RMSSE aux 3 origines. L'apport du contexte (in-context contre
  série par série, sans réconciliation) va de −0,9 à −1,7 % de MASE global, et jusqu'à −7 % sur les
  États et −9 % sur les motifs.
- **2014 renverse tout.** Le dernier point observé avant cette origine (décembre 2013) est un
  pic isolé d'environ 1 450 visiteurs-nuits contre une centaine d'habitude, sur les séries
  « État D, autres motifs » et « Zone DA, autres motifs ». Chronos-2 série par série le
  prolonge déjà (prévision moyenne 490 à 530 pour un réel d'environ 100), l'in-context le
  prolonge **deux à trois fois plus** (1 200 à 1 340). Sur les 32 séries État × Motif, la seule
  série « État D, autres motifs » fait passer le MASE moyen de l'in-context de 1,02 à 1,69. L'attention de groupe
  propage donc aussi les anomalies, et c'est un risque propre à l'in-context.
- **En moyenne sur 4 origines, l'in-context ne remplace pas la réconciliation** : MASE à
  égalité avec Chronos-2 série par série + MinT (0,846), RMSSE moins bon (0,789 contre 0,769).
  Le meilleur compromis global est **in-context + WLS-var** (MASE 0,843, RMSSE 0,780), mais
  les écarts entre les quatre premières lignes restent de l'ordre de 1 à 3 %, à confirmer
  par des tests appariés (faits : section 1 quinquies).
- **Incohérence au total** : 4 à 12 % pour l'in-context selon l'origine, 6 à 16 % pour
  Chronos-2 série par série, 1,5 à 5 % pour ETS. Le constat de la section 2 tient.

## 1 ter. Nettoyer les pics du contexte (tests 2013 à 2016)

`clip_outliers` (dans `src/tsfm_hier/forecasters.py`) remplace un point par une base robuste
quand il la dépasse de plus de 5 fois le niveau moyen de sa série. La base est le maximum
entre la médiane des 12 derniers mois et la médiane du même mois sur les 3 années
précédentes. La règle touche 0,82 à 0,86 % des points selon l'origine, dont le pic de
décembre 2013 (1 458 ramené à 89 pour la série « État D, autres motifs »). Seule l'entrée du modèle change : cibles,
échelles MASE/RMSSE et résidus évalués restent les vraies valeurs.

**Global (555 séries)**

| Modèle + méthode | MASE 2016 | 2015 | 2014 | 2013 | **Moy. 4** | RMSSE 2016 | 2015 | 2014 | 2013 | **Moy. 4** |
|---|---|---|---|---|---|---|---|---|---|---|
| C2 in-context | 0,839 | 0,862 | 0,975 | 0,706 | 0,846 | 0,768 | 0,816 | 0,862 | 0,708 | 0,789 |
| C2 in-context nettoyé | 0,840 | 0,865 | **0,855** | **0,705** | **0,816** | 0,771 | 0,820 | 0,813 | 0,709 | 0,778 |
| C2 in-context nettoyé + MinT | 0,862 | 0,868 | 0,861 | 0,738 | 0,832 | **0,749** | **0,790** | **0,792** | **0,701** | **0,758** |
| C2 in-context nettoyé + WLS-var | 0,848 | 0,872 | 0,863 | 0,719 | 0,826 | 0,764 | 0,812 | 0,808 | 0,705 | 0,772 |
| C2 série par série nettoyé | 0,853 | 0,878 | 0,859 | 0,712 | 0,825 | 0,780 | 0,832 | 0,816 | 0,714 | 0,786 |
| C2 série par série nettoyé + MinT | 0,872 | 0,874 | 0,866 | 0,742 | 0,838 | 0,754 | 0,799 | 0,796 | 0,706 | 0,764 |
| C2 série par série + MinT (sans nettoyage) | 0,872 | 0,875 | 0,895 | 0,742 | 0,846 | 0,755 | 0,799 | 0,814 | 0,707 | 0,769 |
| ETS + MinT | 0,893 | 0,896 | 0,883 | 0,781 | 0,863 | 0,763 | 0,799 | 0,794 | 0,717 | 0,768 |

**Lecture.**

- **Le nettoyage ne coûte rien les années sans pic** (écarts de 0,001 à 0,004) et **répare
  2014** : MASE in-context de 0,975 à 0,855 (−12 %), État × Motif de 1,69 à 1,01.
- **Avec un contexte nettoyé, l'in-context bat la version série par série aux 4 origines**
  en MASE (−0,5 à −1,5 %) et le classement de la section 1 se rétablit : in-context seul
  meilleur MASE, in-context + MinT meilleur RMSSE, chaque fois aux 4 origines.
- **La réconciliation garde donc un rôle par-dessus l'in-context** : MinT apporte −1,1 à
  −3,7 % de RMSSE à chaque origine, au prix de +0,3 à +4,7 % de MASE (le mécanisme
  médiane / moyenne de la section 4).
- **Conséquence pratique** : l'in-context est plus sensible aux anomalies que la version
  série par série (en 2014, +6 % de MASE sans nettoyage contre −0,5 % avec). Un nettoyage
  des pics du contexte devrait faire partie du protocole pour toute comparaison
  in-context.
- Incohérence au total : le nettoyage la fait remonter en 2014 (4 % à 10 %). Le pic, présent
  dans l'État D et dans le total, « alignait » par hasard les niveaux en 2014.

## 1 quater. Le même nettoyage pour tous les modèles

`with_clipped_context` applique `clip_outliers` (k = 5) à l'entrée de n'importe quel modèle
(`seasonal_naive_clip`, `ets_clip`, `chronos_bolt_small_clip`). Pour ETS et le naïf, les
résidus ajustés sont recalculés sur la série brute : WLS-var et MinT voient les vraies
erreurs, pics compris.

**Global (555 séries), moyenne des 4 origines**

| Modèle | Sans nettoyage, aucune | Nettoyé, aucune | Nettoyé + WLS-var | Nettoyé + MinT |
|---|---|---|---|---|
| *MASE* | | | | |
| Chronos-2 in-context | 0,846 | **0,816** | 0,826 | 0,832 |
| Chronos-2 série par série | 0,840 | 0,825 | 0,833 | 0,838 |
| ETS | 0,871 | 0,834 | 0,838 | 0,841 |
| Chronos-Bolt small | 0,851 | 0,850 | 0,857 | 0,862 |
| Naïf saisonnier | 1,095 | 1,027 | 1,028 | 1,033 |
| *RMSSE* | | | | |
| Chronos-2 in-context | 0,789 | 0,778 | 0,772 | **0,758** |
| Chronos-2 série par série | 0,792 | 0,786 | 0,778 | 0,764 |
| ETS | 0,778 | 0,768 | 0,763 | 0,760 |
| Chronos-Bolt small | 0,811 | 0,810 | 0,803 | 0,778 |
| Naïf saisonnier | 1,012 | 0,944 | 0,935 | 0,935 |

**Par année de test (nettoyé)**

| | 2016 | 2015 | 2014 | 2013 |
|---|---|---|---|---|
| MASE, C2 in-context | **0,840** | **0,865** | **0,855** | **0,705** |
| MASE, ETS | 0,854 | 0,873 | 0,858 | 0,751 |
| RMSSE, C2 in-context + MinT | **0,749** | **0,790** | 0,792 | **0,701** |
| RMSSE, ETS + MinT | 0,751 | 0,794 | **0,787** | 0,709 |

**Lecture.**

- **ETS profite autant du nettoyage que Chronos-2** : −4,2 % de MASE et −1,3 % de RMSSE
  (Chronos-2 in-context : −3,5 % et −1,4 %). Le naïf saisonnier aussi (−6 %), puisqu'il
  répète le pic tel quel. **Chronos-Bolt n'y est presque pas sensible** (−0,1 %) : il
  amortissait déjà les pics.
- **En MASE, Chronos-2 in-context nettoyé reste le meilleur aux 4 origines**, mais son avance
  sur ETS nettoyé n'est plus que de 2,2 % en moyenne (0,816 contre 0,834), au lieu de 6,3 %
  contre l'ETS brut. Une partie de l'avance des TSFM venait donc de leur meilleure tenue face
  aux anomalies, pas seulement de la qualité de prévision.
- **En RMSSE, la meilleure option est une égalité** : Chronos-2 in-context nettoyé + MinT
  (0,758) et ETS nettoyé + MinT (0,760), le premier devant 3 années sur 4 avec des écarts de
  0,3 à 1,1 %. Les tests appariés (section 1 quinquies) confirment l'égalité.
- **La réconciliation garde le même profil** pour tous les modèles nettoyés : MinT améliore
  le RMSSE (−1 à −4 %) et dégrade un peu le MASE (+0,8 à +2 %).
- Conséquence pour le protocole : **tous les modèles doivent recevoir le même nettoyage**,
  sinon on mesure surtout la robustesse aux anomalies.

## 1 quinquies. Les écarts sont-ils significatifs ? Tests appariés

Script : [`scripts/significance_tests.py`](../../../scripts/significance_tests.py), module
[`src/tsfm_hier/significance.py`](../../../src/tsfm_hier/significance.py), config
[`tourism_significance.yaml`](../../../configs/tourism_significance.yaml) (mêmes prévisions
que la section 1 quater, régénérées sur CPU le 25/11/2026, chiffres identiques). Tables
complètes : [`data/significance/`](data/significance/) (`pairwise.csv` : 7 paires × 2
métriques × 9 niveaux, `ranks.csv`, `friedman.csv`).

### Qu'est-ce qu'un test apparié ? (version simple)

Tous les modèles sont jugés sur exactement les mêmes séries, les mêmes mois et les mêmes
années. Plutôt que de comparer deux moyennes (0,816 contre 0,834), on regarde la différence
d'erreur **cas par cas** : c'est ce qu'on appelle « apparier », comme comparer deux coureurs
sur le même parcours. La question devient : cette différence est-elle trop régulière pour
venir du hasard ? Un modèle qui gagne de peu mais presque partout est significativement
meilleur. Un modèle qui gagne gros sur quelques séries et perd ailleurs ne l'est pas, même
avec une meilleure moyenne.

### Version technique

Pour une paire (A, B), on définit pour chaque origine o, série i et pas t la différence de
perte mise à l'échelle comme le MASE et le RMSSE :

- MASE : d = |e_A| / s1_i − |e_B| / s1_i, avec s1_i = moyenne |y_t − y_{t−12}| sur l'apprentissage ;
- RMSSE : d = e_A² / s2_i − e_B² / s2_i, avec s2_i = moyenne (y_t − y_{t−12})².

H0 : les deux méthodes ont la même perte espérée, E[d] = 0. Chaque test a une faiblesse
différente, d'où quatre tests.

1. **Diebold-Mariano (DM, dimension temporelle).** On fait la moyenne de d sur les séries
   d'un niveau pour chacun des T = 48 mois cibles (4 origines × 12 pas) :
   d̄_t = (1/n) Σ_i d_{i,t}. On calcule DM = d̄ / √(V̂/T), où V̂ est la variance de long
   terme de Newey-West (noyau de Bartlett, retard h − 1 = 11). On applique la correction de
   Harvey-Leybourne-Newbold, √((T + 1 − 2h + h(h−1)/T) / T), puis on compare à une loi de
   Student t(T − 1). En moyennant d'abord sur les séries, on respecte la dépendance entre
   séries d'une même hiérarchie (le total est la somme du bas). **Limite** : 48 points très
   corrélés, c'est peu. En simulation (test unitaire `test_dm_size_and_power`), ce test
   rejette H0 à tort environ 16 % du temps au lieu de 5 %.
2. **DM par blocs.** On prend la même série d̄_t, mais la variance vient des 4 moyennes par
   origine (batch means) : t = m̄ / (s_m / √4) suit une loi t(3). Ce test garde bien son
   niveau de 5 %, mais il a très peu de puissance : avec 4 années, seul un écart énorme et
   de même signe chaque année peut passer.
3. **Wilcoxon signé (dimension séries).** L'unité est la série, avec sa métrique moyennée
   sur les 4 origines. On classe les |Δ_i| et on somme les rangs des Δ_i positifs (statistique
   W). Le test n'exige pas la normalité, mais il **suppose les séries indépendantes**, ce qui
   est optimiste dans une hiérarchie. On donne aussi la part des séries où A bat B.
4. **Bootstrap à deux voies.** On tire avec remise n séries et 4 origines (chaque origine
   reste un bloc de 12 mois), puis on recalcule le ratio métrique(A) / métrique(B),
   2 000 fois. On en tire l'intervalle percentile à 95 % et une p-valeur
   p = 2 min(P*(r ≥ 1), P*(r ≤ 1)). C'est un compromis : la variabilité entre années est
   prise en compte, la dépendance entre séries ne l'est toujours pas.

**Classement de plusieurs méthodes à la fois.** On compare 10 candidats (5 modèles nettoyés,
chacun sans réconciliation et avec MinT). Sur chaque série, on les classe du 1er au 10e, puis
on calcule le rang moyen R̄_j. Le test de Friedman vérifie que les rangs ne sont pas tous
égaux. Ensuite, deux méthodes diffèrent selon Nemenyi si |R̄_j − R̄_k| > CD, avec
CD = q_{0,05; k; ∞} / √2 · √(k(k+1) / (6N)). Pour k = 10 et N = 555, CD = 0,575. Le **MCB**
(multiple comparisons with the best) retient comme « aussi bon que le meilleur » toute
méthode dont l'intervalle R̄_j ± CD/2 recoupe celui de la meilleure.

**Comparaisons multiples.** On fait 63 tests par type de test et par métrique (7 paires ×
9 niveaux). Avec un seuil de 5 % chacun, on obtiendrait 3 faux positifs en moyenne. On
applique donc la **correction de Holm** : on trie les p-valeurs, on multiplie la plus petite
par 63, la suivante par 62, et ainsi de suite, en imposant la monotonie. La probabilité d'au
moins un faux positif dans la famille reste ainsi ≤ 5 %. Toutes les p-valeurs citées
ci-dessous sont ajustées, sauf mention « brute ».

### Résultats, toutes séries (555), moyenne des 4 origines

| Comparaison (A contre B) | Métrique | Écart A/B | IC 95 % bootstrap | Séries où A gagne | Wilcoxon (Holm) | DM HAC (Holm) | DM blocs (brute) |
|---|---|---|---|---|---|---|---|
| C2 in-context nettoyé contre ETS nettoyé | MASE | **−2,1 %** | [−4,9 ; −0,2] % | 60 % | **4·10⁻⁹** | 1 | 0,17 |
| | RMSSE | +1,3 % | [−0,2 ; +2,6] % | 37 % | **1·10⁻⁶ (ETS meilleur)** | 0,09 | 0,04 |
| C2 in-context nettoyé + MinT contre ETS nettoyé + MinT | MASE | −1,1 % | [−2,4 ; 0,0] % | 59 % | **4·10⁻⁶** | 1 | 0,11 |
| | RMSSE | **−0,25 %** | [−1,0 ; +0,5] % | 51 % | 1 | 1 | 0,31 |
| C2 in-context nettoyé contre C2 série par série nettoyé | MASE | −1,1 % | [−1,6 ; −0,5] % | 58 % | **3·10⁻⁸** | **0,002** | 0,03 |
| | RMSSE | −0,9 % | [−1,4 ; −0,4] % | 57 % | **4·10⁻⁶** | 0,10 | 0,04 |
| C2 in-context nettoyé contre Chronos-Bolt nettoyé | MASE | −4,0 % | [−5,9 ; −2,5] % | 69 % | **2·10⁻²⁷** | **2·10⁻⁹** | 0,01 |
| C2 in-context nettoyé contre non nettoyé | MASE | −3,5 % | [−12,3 ; +0,3] % | 46 % | 1 | 1 | 0,40 |
| C2 in-context nettoyé : MinT contre aucune | MASE | +1,9 % | [+0,1 ; +4,1] % | 45 % | **0,02** (MinT pire) | 1 | 0,11 |
| | RMSSE | **−2,6 %** | [−3,6 ; −1,5] % | 68 % | **1·10⁻²⁵** | **7·10⁻⁵** | 0,01 |
| ETS nettoyé : MinT contre aucune | MASE | +0,9 % | [+0,2 ; +1,7] % | 49 % | 1 | 0,15 | 0,03 |
| | RMSSE | −1,0 % | [−1,6 ; −0,5] % | 61 % | **6·10⁻⁸** | **0,02** | 0,03 |

![MCB MASE](figures/fig6_mcb_mase.png) ![MCB RMSSE](figures/fig7_mcb_rmsse.png)

**MCB, 555 séries.** En MASE, le groupe « aussi bon que le meilleur » réunit C2 in-context
nettoyé (rang moyen 3,68, le meilleur), C2 in-context nettoyé + MinT (4,10) et C2 série par
série nettoyé (4,25). **ETS nettoyé (4,64) en est exclu.** En RMSSE, le groupe réunit C2
in-context nettoyé + MinT (3,49), **ETS nettoyé + MinT (3,63)**, C2 série par série + MinT
(3,96) et ETS nettoyé sans réconciliation (4,03). Tous les Chronos sans réconciliation en
sont exclus. Le test de Friedman rejette l'égalité des rangs à tous les niveaux d'au moins
27 séries (p < 10⁻²⁰).

### Lecture

- **Chronos-2 in-context contre ETS, en MASE : significatif à travers les séries, pas à
  travers les années.** Chronos-2 bat ETS sur 60 % des séries (Wilcoxon p = 4·10⁻⁹),
  surtout au bas de la hiérarchie (−3,0 %, Région × Motif). Mais sur 4 années, ni DM ni le
  bootstrap ajusté ne concluent : l'avance est régulière d'une série à l'autre, mais pas
  assez stable d'une année à l'autre pour être établie avec 4 années seulement. Par
  niveau, l'écart n'est significatif nulle part au-dessus du bas.
- **Attention au biais de métrique.** Chronos prévoit la médiane, qui est la prévision
  optimale pour l'erreur absolue (MASE). ETS prévoit la moyenne. Une partie de l'avance
  en MASE vient donc du choix de la métrique : en RMSSE, ETS nettoyé est significativement
  meilleur que Chronos-2 in-context sans réconciliation (+1,3 %, 63 % des séries).
- **L'égalité en RMSSE avec MinT est confirmée** : −0,25 %, intervalle [−1,0 ; +0,5] %,
  aucun test ne s'en approche. Les deux options sont statistiquement indiscernables, et
  ce sont les deux meilleures du MCB.
- **La réconciliation apporte un gain réel en RMSSE**, pour Chronos-2 in-context (−2,6 %,
  68 % des séries, significatif par Wilcoxon, DM et bootstrap) comme pour ETS (−1,0 %). Le
  coût en MASE est significatif au bas de la hiérarchie (+4,2 % pour C2, +3,0 % pour ETS,
  Région × Motif). C'est le mécanisme médiane / moyenne de la section 4, maintenant
  confirmé statistiquement.
- **L'in-context apporte un gain petit (−1,1 %) mais solide sur le mode série par série** :
  c'est la seule comparaison entre bons modèles que le DM HAC confirme aussi (p = 0,002),
  et le bootstrap brut aussi (p = 0,001).
- **Le gain du nettoyage (−3,5 %) n'est pas significatif** : il vient d'une poignée de
  séries en 2014 (le nettoyage ne gagne que sur 46 % des séries). C'est une protection
  contre un accident rare, pas une amélioration systématique. Le test le dit correctement.
- **Le DM par blocs ne passe jamais après correction.** Ce n'est pas un défaut des données :
  avec 4 années et 63 tests, il faudrait p brute < 0,0008 avec une loi t(3). **Pour
  conclure dans la dimension temporelle, il faut plus d'origines** (par exemple 12 origines
  avec un pas de 3 ou 6 mois).

**Verdict.** Les tests confirment le classement de la section 1 quater sans le renforcer.
Chronos-2 in-context nettoyé est le meilleur en MASE de façon significative sur les séries,
mais pas de façon établie dans le temps, et en partie grâce à la prévision médiane. En
RMSSE, il n'est pas meilleur qu'ETS + MinT. La réconciliation MinT apporte un gain RMSSE
significatif aux deux familles de modèles. La conclusion pour le projet est donc : avec
Chronos-2 en zero-shot, la réconciliation reste utile, et l'avantage du TSFM sur une bonne
base statistique nettoyée est faible.

## 1 sexies. Douze origines (tests 2005 à 2016) : ce que le temps confirme

Config [`tourism_12origins.yaml`](../../../configs/tourism_12origins.yaml), lancée sur Colab
(GPU T4) le 25/11/2026 avec [`notebooks/colab_run.ipynb`](../../../notebooks/colab_run.ipynb)
(Chronos-2 : 4 à 6 min par variante pour les 12 origines ; ETS : 32 min sur le CPU de Colab). 12 origines espacées de 12 mois :
chaque année civile de 2005 à 2016 est une fenêtre de test, sans chevauchement. L'historique
va de 84 mois (test 2005) à 216 mois (test 2016). Mêmes 10 modèles (avec et sans nettoyage
des pics) et mêmes 6 réconciliations que la section 1 quater. CSV :
[`data/12origins/`](data/12origins/).

**Contrôle.** Sur les 4 origines communes (2013 à 2016), les chiffres GPU reproduisent ceux
de la section 1 quater à 10⁻⁶ près (10⁻⁴ pour ETS, dont l'optimiseur n'est pas
déterministe au dernier chiffre).

Avec 12 blocs, le DM par blocs a 11 degrés de liberté au lieu de 3 : il peut maintenant
conclure dans la dimension temporelle. Même méthode qu'en section 1 quinquies, 8 paires
(on ajoute l'effet du nettoyage sur ETS), Holm sur 72 tests par type.

### Résultats, toutes séries (555), moyenne des 12 origines

| Comparaison (A contre B) | Métrique | Écart A/B | IC 95 % bootstrap | Séries où A gagne | Wilcoxon (Holm) | DM HAC (Holm) | DM blocs (Holm) |
|---|---|---|---|---|---|---|---|
| C2 in-context nettoyé contre ETS nettoyé | MASE | **−5,4 %** | [−7,4 ; −3,6] % | 86 % | **10⁻⁶⁷** | **9·10⁻⁸** | **0,003** |
| | RMSSE | −1,0 % | [−2,5 ; +0,4] % | 54 % | 0,04 | 1 | 1 |
| C2 in-context nettoyé + MinT contre ETS nettoyé + MinT | MASE | **−2,5 %** | [−3,5 ; −1,6] % | 75 % | **2·10⁻³⁶** | **2·10⁻⁸** | **0,002** |
| | RMSSE | −1,4 % | [−2,2 ; −0,7] % | 66 % | **9·10⁻¹⁸** | 1 | 1 |
| C2 in-context nettoyé contre C2 série par série nettoyé | MASE | **−0,95 %** | [−1,3 ; −0,6] % | 64 % | **4·10⁻²¹** | **2·10⁻⁸** | **0,004** |
| | RMSSE | −0,7 % | [−1,0 ; −0,4] % | 58 % | **3·10⁻⁹** | **6·10⁻⁴** | 0,07 |
| C2 in-context nettoyé contre Chronos-Bolt nettoyé | MASE | **−5,6 %** | [−7,0 ; −4,2] % | 76 % | **6·10⁻⁵²** | **4·10⁻¹⁵** | **4·10⁻⁵** |
| | RMSSE | **−5,3 %** | [−6,8 ; −4,0] % | 69 % | **3·10⁻³⁸** | **10⁻⁹** | **2·10⁻⁴** |
| C2 in-context nettoyé contre non nettoyé | MASE | −1,4 % | [−5,2 ; 0,0] % | 49 % | 1 | 1 | 1 |
| ETS nettoyé contre ETS non nettoyé | MASE | **−5,8 %** | [−10,9 ; −3,7] % | 38 % | **10⁻³⁴** | **10⁻⁶** | **0,006** |
| | RMSSE | −1,8 % | [−3,7 ; −1,0] % | 32 % | **6·10⁻¹⁹** | 1 | 1 |
| C2 in-context nettoyé : MinT contre aucune | MASE | **+3,5 %** (MinT pire) | [+2,1 ; +4,9] % | 30 % | **10⁻²⁷** | **3·10⁻⁸** | **0,003** |
| | RMSSE | **−1,5 %** | [−2,3 ; −0,7] % | 66 % | **2·10⁻²⁰** | **4·10⁻⁵** | **0,02** |
| ETS nettoyé : MinT contre aucune | MASE | +0,35 % | [−0,3 ; +1,0] % | 54 % | 1 | 1 | 1 |
| | RMSSE | **−1,1 %** | [−1,4 ; −0,7] % | 64 % | **9·10⁻¹³** | **3·10⁻¹⁴** | **2·10⁻⁴** |

Précision moyenne (toutes séries, 12 origines), meilleures options : C2 in-context nettoyé
MASE 0,723 (ETS nettoyé 0,765) ; C2 in-context nettoyé + MinT RMSSE 0,689 (ETS nettoyé +
MinT 0,699). Incohérence relative moyenne des prévisions de base : ETS 0,08 à 0,09,
Chronos-Bolt 0,12, Chronos-2 0,12 à 0,13 (in-context compris).

![Écart par année](figures/fig8_ecart_par_annee.png)

![MCB MASE, 12 origines](figures/fig9_mcb_mase_12origines.png) ![MCB RMSSE, 12 origines](figures/fig10_mcb_rmsse_12origines.png)

**MCB, 555 séries, 12 origines (CD = 0,575).** Le groupe « aussi bon que le meilleur » ne
contient plus qu'une méthode par métrique : **C2 in-context nettoyé sans réconciliation en
MASE** (rang moyen 2,55, devant C2 série par série nettoyé 3,32) et **C2 in-context nettoyé
+ MinT en RMSSE** (2,93, devant C2 série par série + MinT 3,57 et ETS nettoyé + MinT 4,06).

### Lecture

- **L'avance de Chronos-2 sur ETS en MASE est maintenant établie dans le temps**, et plus
  grande qu'on ne le pensait : −5,4 % en moyenne, 86 % des séries, DM par blocs p = 0,003
  après Holm. Elle tient avec MinT des deux côtés (−2,5 %, p = 0,002). Chronos-2 bat ETS en
  MASE **chaque année de 2005 à 2016**.
- **Mais elle dépend fortement de l'année.** L'écart est de −5 à −10 % de 2005 à 2013, et
  seulement de −0,3 à −1,5 % de 2014 à 2016. Les 4 origines de la section 1 quinquies
  tombaient presque toutes dans la période la moins favorable : d'où le −2,1 % « non
  significatif dans le temps ». Deux explications possibles, non départagées ici :
  (1) **l'historique** : ETS a 84 à 180 mois pour apprendre sur 2005-2013, contre 192 à 216
  ensuite, et les TSFM se débrouillent mieux avec un historique court ; (2) **la
  contamination** : si des séries de tourisme australien proches de TourismLarge sont dans
  les corpus de pré-entraînement de Chronos-2, les années anciennes seraient « déjà vues ».
  Ce second point n'est pas vérifiable avec nos données ; il invite à prudence sur les
  années anciennes.
- **En RMSSE, toujours pas d'écart établi dans le temps.** Sans réconciliation : −1,0 %,
  intervalle qui contient 0, DM non significatif ; ETS est même meilleur en 2014-2016.
  Avec MinT des deux côtés : −1,4 %, significatif à travers les séries (Wilcoxon,
  bootstrap) mais pas dans le temps (DM par blocs p brute = 0,31). L'« égalité » de la
  section 1 quinquies devient un **léger avantage de Chronos-2 + MinT, régulier entre séries
  mais pas d'une année sur l'autre**.
- **La réconciliation MinT reste utile en RMSSE, maintenant de façon établie dans le temps**
  pour les deux familles : −1,5 % pour C2 in-context (p = 0,02) et −1,1 % pour ETS
  (p = 2·10⁻⁴). **En MASE, elle dégrade significativement Chronos-2** (+3,5 %, 70 % des
  séries, p = 0,003) mais pas ETS (+0,35 %, non significatif). C'est la signature du
  mécanisme médiane / moyenne de la section 4, confirmée sur 12 ans.
- **L'in-context apporte un petit gain établi** sur le mode série par série : −0,95 % en
  MASE (DM par blocs p = 0,004), −0,7 % en RMSSE (p = 0,07, limite).
- **Le nettoyage des pics** n'a pas d'effet significatif sur Chronos-2 en moyenne, mais
  il **améliore ETS de façon significative** (−5,8 % MASE, p = 0,006), alors qu'il ne gagne
  que sur 38 % des séries : il évite quelques grosses erreurs plutôt qu'il n'améliore
  partout. Sans nettoyage, l'avance de Chronos-2 sur ETS serait encore plus large : le
  nettoyage de toutes les bases reste indispensable pour une comparaison équitable.
- **Par niveau**, le gain de Chronos-2 sur ETS se fait au bas et aux niveaux fins (Région,
  Région × Motif : −5 à −6 % MASE). Au niveau Pays et État, aucune différence
  significative ; au total (Pays), ETS est même un peu meilleur (+1,3 %, non significatif).
  MinT dégrade le niveau Pays pour les deux modèles (+2 à +5 % selon la métrique).

**Verdict (12 origines).** La conclusion de la section 1 quinquies se renforce dans un
sens et se nuance dans l'autre. Chronos-2 in-context nettoyé est **significativement le
meilleur en MASE, dans le temps comme entre les séries**, mais son avance sur ETS est
surtout acquise sur les années à historique court. En erreur quadratique, la meilleure
option est **Chronos-2 in-context + MinT**, avec un avantage sur ETS + MinT faible et non
établi dans le temps. Et la réconciliation reste utile : elle améliore significativement le
RMSSE des deux familles, au prix du MASE pour Chronos (prévision médiane).

## 1 septies. D'autres modèles de fondation et Top-Down (12 origines)

Config [`tourism_tsfm_zoo.yaml`](../../../configs/tourism_tsfm_zoo.yaml), lancée sur Colab
(GPU) le 25/11/2026 au soir. Même protocole que la section 1 sexies (12 origines, tests 2005
à 2016, 36 résidus à un pas par backtest, nettoyage des pics k = 5), avec quatre nouveaux
modèles zero-shot, tous réduits à leur médiane comme Chronos :

- **TimesFM 2.5** (Google, 200M), série par série ;
- **TimesFM 3.0** (Google), série par série et **in-context** : comme Chronos-2, il accepte la
  hiérarchie entière en une entrée multivariée (attention entre séries) ;
- **Moirai 2.0 small** (Salesforce), série par série.

Et trois variantes de **Top-Down** en plus des 6 méthodes habituelles : proportions
historiques moyennes (`td_avg_prop`), proportions des moyennes historiques (`td_prop_avg`) et
proportions des prévisions (`td_fcst_prop`, Athanasopoulos et al., 2009), cette dernière le
long de la hiérarchie géographique Pays > État > Zone > Région > Région × Motif (TourismLarge
étant groupé, il faut choisir un arbre). CSV : [`data/tsfm_zoo/`](data/tsfm_zoo/).

**Contrôle.** ETS nettoyé et Chronos-2 in-context nettoyé, relus depuis le cache, redonnent
exactement les chiffres de la section 1 sexies (MASE 0,765 et 0,723 ; RMSSE avec MinT 0,699
et 0,689). Durée GPU : environ 1 h par variante de TimesFM 2.5, 12 min pour TimesFM 3, 2 min
pour Moirai.

### Précision moyenne, toutes séries (555), 12 origines (versions nettoyées)

| Modèle | MASE sans réconc. | MASE + MinT | RMSSE sans réconc. | RMSSE + MinT | Incohérence des bases |
|---|---|---|---|---|---|
| Naïf saisonnier | 0,938 | 0,943 | 0,876 | 0,870 | 0,02 |
| ETS | 0,765 | 0,767 | 0,706 | 0,699 | 0,08 |
| **Chronos-2 in-context** | **0,723** | 0,748 | 0,699 | **0,689** | 0,13 |
| TimesFM 3 in-context | 0,728 | 0,752 | 0,699 | 0,691 | 0,11 |
| TimesFM 3 série par série | 0,732 | 0,753 | 0,704 | 0,694 | 0,11 |
| TimesFM 2.5 | 0,738 | 0,758 | 0,709 | 0,696 | 0,12 |
| Moirai 2 small | 0,738 | 0,759 | 0,713 | 0,698 | 0,13 |

Le nettoyage des pics ne change presque rien pour les nouveaux modèles (au plus 0,002 de
MASE), comme pour Chronos-2.

### Tests appariés, toutes séries, 12 origines (p ajustées par Holm sur 270 tests par type)

| Comparaison (A contre B) | Métrique | Écart A/B | IC 95 % bootstrap | Séries où A gagne | Wilcoxon | DM blocs |
|---|---|---|---|---|---|---|
| TimesFM 3 in-context contre ETS | MASE | **−4,9 %** | [−6,7 ; −3,2] % | 83 % | **5·10⁻⁵⁴** | **0,009** |
| | RMSSE | −1,1 % | [−2,6 ; +0,2] % | 54 % | 0,05 | 1 |
| TimesFM 2.5 contre ETS | MASE | **−3,5 %** | [−5,3 ; −1,9] % | 72 % | **10⁻³⁰** | 0,08 |
| | RMSSE | +0,4 % | [−1,0 ; +1,6] % | 40 % | 0,02 | 1 |
| Moirai 2 contre ETS | MASE | **−3,5 %** | [−5,5 ; −1,7] % | 70 % | **7·10⁻²⁷** | 0,23 |
| | RMSSE | +0,9 % | [−0,6 ; +2,2] % | 38 % | 2·10⁻⁵ (ETS mieux) | 0,74 |
| TimesFM 3 in-context contre Chronos-2 in-context | MASE | +0,6 % | [0,0 ; +1,2] % | 44 % | 0,005 | 1 |
| | RMSSE | −0,1 % | [−0,6 ; +0,5] % | 57 % | 0,20 | 1 |
| TimesFM 3 : in-context contre série par série | MASE | −0,6 % | [−1,2 ; −0,1] % | 57 % | 4·10⁻⁶ | 1 |
| | RMSSE | −0,8 % | [−1,3 ; −0,2] % | 67 % | 10⁻¹² | 1 |
| TimesFM 3 in-context + MinT contre ETS + MinT | MASE | **−2,1 %** | [−3,0 ; −1,2] % | 68 % | **10⁻²²** | **0,02** |
| | RMSSE | −1,0 % | [−2,0 ; −0,2] % | 61 % | 3·10⁻⁸ | 1 |
| TimesFM 2.5 + MinT contre ETS + MinT | MASE | −1,2 % | [−2,0 ; −0,5] % | 63 % | 8·10⁻⁸ | 0,04 |
| Moirai 2 + MinT contre ETS + MinT | MASE | −1,1 % | [−1,9 ; −0,3] % | 61 % | 10⁻⁵ | 0,38 |
| MinT contre aucune, TimesFM 3 in-context | MASE | **+3,3 %** (MinT pire) | [+2,1 ; +4,6] % | 29 % | **10⁻²⁸** | **0,004** |
| | RMSSE | **−1,0 %** | [−1,6 ; −0,3] % | 66 % | **4·10⁻¹⁹** | **0,02** |
| MinT contre aucune, TimesFM 2.5 | MASE | +2,8 % | [+1,4 ; +4,3] % | 41 % | 4·10⁻¹⁰ | 0,09 |
| | RMSSE | −1,9 % | [−2,8 ; −0,8] % | 72 % | 5·10⁻³¹ | 0,07 |
| MinT contre aucune, Moirai 2 | MASE | +2,9 % | [+1,3 ; +4,6] % | 39 % | 2·10⁻¹¹ | 0,19 |
| | RMSSE | **−2,0 %** | [−2,9 ; −0,9] % | 73 % | **3·10⁻³⁷** | **0,047** |
| Top-Down (prop. des prévisions) contre MinT, Chronos-2 in-context | MASE | +0,1 % | [−1,2 ; +1,6] % | 43 % | 1 | 1 |
| | RMSSE | **+2,9 %** (TD pire) | [+2,1 ; +3,9] % | 28 % | **8·10⁻³⁴** | **0,001** |
| idem, TimesFM 3 in-context | RMSSE | **+1,9 %** (TD pire) | [+1,3 ; +2,5] % | 29 % | **3·10⁻²⁷** | **2·10⁻⁴** |
| idem, ETS | RMSSE | **+1,4 %** (TD pire) | [+0,9 ; +1,9] % | 34 % | **10⁻²¹** | **4·10⁻⁴** |
| Top-Down (prop. des prévisions) contre BU, Chronos-2 in-context | MASE | −0,6 % | [−2,8 ; +2,3] % | 46 % | 1 | 1 |
| | RMSSE | −2,8 % | [−4,6 ; −0,5] % | 72 % | 4·10⁻¹⁶ | 0,75 |

![TSFM contre ETS par année](figures/fig11_tsfm_vs_ets_par_annee.png)

**MCB, 555 séries (28 combinaisons modèle × méthode).** Aussi bons que le meilleur : en MASE,
**Chronos-2 in-context** (rang moyen 7,1) et **TimesFM 3 in-context** (8,0), sans
réconciliation ; en RMSSE, **Chronos-2 in-context + MinT** (7,1), **TimesFM 3 in-context +
MinT** (8,1) et **TimesFM 3 série par série + MinT** (8,9). ETS + MinT est 10,7e.

### Lecture

- **Le résultat tient au-delà de Chronos.** Les quatre nouveaux TSFM battent ETS nettoyé en
  MASE sur 70 à 83 % des séries (−3,5 à −4,9 %). Seul TimesFM 3 in-context le fait de façon
  établie dans le temps (DM par blocs p = 0,009) ; pour TimesFM 2.5 et Moirai, l'avantage est
  net entre séries mais pas d'une année sur l'autre. **En RMSSE, aucun TSFM ne bat ETS sans
  réconciliation** : TimesFM 2.5 et Moirai sont même un peu moins bons (Moirai
  significativement entre séries).
- **Chronos-2 reste le meilleur, TimesFM 3 in-context le talonne.** L'écart entre eux
  (+0,6 % MASE, −0,1 % RMSSE) n'est significatif ni dans le temps ni au bootstrap. Les deux
  seuls modèles « in-context » sont les deux premiers en MASE ; mais pour TimesFM 3, le gain
  de l'in-context sur le mode série par série (−0,6 à −0,8 %) n'est significatif qu'entre
  séries, pas dans le temps (Chronos-2 : −0,95 %, établi).
- **Le profil par année est le même pour tous les TSFM** (figure ci-dessus) : −4 à −10 % sur
  2005-2013, à peu près 0 sur 2014-2016, où TimesFM 2.5 et Moirai passent même derrière ETS.
  Quatre modèles de trois équipes, entraînés sur des corpus différents, ont le même
  comportement : cela pèse plutôt pour l'explication **« historique court »** de la section
  1 sexies que pour une contamination propre à Chronos-2 (sans l'exclure : les corpus
  publics se recoupent).
- **MinT garde le même effet sur chaque TSFM** : RMSSE −1,0 à −2,0 % (établi dans le temps
  pour TimesFM 3 in-context et Moirai), MASE +2,8 à +3,3 % (MinT pire, établi pour TimesFM 3).
  C'est le même mécanisme médiane / moyenne que pour Chronos (section 4) : il concerne tous les
  TSFM qui prévoient une médiane.
- **Top-Down ne remplace pas MinT.** Avec des proportions historiques, il est très mauvais
  pour tout le monde (MASE 0,91 à 0,92, soit +20 % sur ETS) : la répartition fixe du total
  ignore l'évolution des parts. Avec les proportions des prévisions, il fait à peu près comme
  MinT en MASE (écart non significatif), mais il est **significativement moins bon en RMSSE**
  pour tous les modèles testés (+1,4 à +2,9 %, établi dans le temps). Il améliore le RMSSE par
  rapport à Bottom-Up pour les TSFM (−2,8 % pour Chronos-2, non établi dans le temps).
  Par niveau, il se comporte bien sur la branche géographique qu'il suit (il garde le total
  de base intact et change peu les États et les Zones), mais il est mauvais sur les niveaux par motif (Pays × Motif : MASE 1,12 à 1,30
  contre 0,86 à 0,94 sans réconciliation) : avec une structure groupée, l'arbre choisi
  sacrifie l'autre dimension. L'option `td_levels` permet de tester l'arbre par motif.
- **Incohérence (H1).** Tous les TSFM sont 1,3 à 1,6 fois plus incohérents qu'ETS (0,10 à
  0,13 contre 0,08). L'in-context de TimesFM 3 réduit un peu l'incohérence (0,109 contre
  0,114 en série par série), celui de Chronos-2 non.

**Verdict.** La conclusion de la section 1 sexies se généralise : les TSFM zero-shot battent
ETS en erreur absolue sur TourismLarge (de façon établie pour Chronos-2 et TimesFM 3
in-context), pas en erreur quadratique ; et **la réconciliation MinT reste utile pour tous**,
en RMSSE, au prix du MASE. Les deux modèles in-context se valent et sont les meilleures bases
pour MinT. Top-Down n'est pas une alternative : à proportions historiques, il est nettement
le pire ; à proportions des prévisions, il est moins bon que MinT en RMSSE.

## 1 octies. Combien la réconciliation apporte-t-elle, modèle par modèle ? (12 origines)

Les sections précédentes comparent surtout « modèle de fondation contre ETS ». Cette
comparaison ne dit pas ce que la réconciliation apporte. Ici, chaque modèle est comparé
**à lui-même** : erreur des prévisions de base, puis erreur après chaque méthode, et gain
relatif. ETS sert de cas normal, celui pour lequel MinT a été conçu et validé dans la
littérature. La question devient : **la réconciliation aide-t-elle un modèle de fondation
autant, plus ou moins qu'elle aide ETS ?**

Aucun nouveau calcul de prévision : tout vient des CSV des campagnes 12 origines et TSFM
(`data/12origins/`, `data/tsfm_zoo/`), relus par
[`scripts/reconciliation_gain.py`](../../../scripts/reconciliation_gain.py) (module
[`recon_gain.py`](../../../src/tsfm_hier/recon_gain.py)). Le même script resservira pour M5.
Résultats : [`data/recon_gain/`](data/recon_gain/) (gain global, par niveau, par origine,
tests). Toutes les versions sont nettoyées (k = 5), 555 séries, 12 années de test (2005-2016).

**Définitions.** Pour un modèle m et une méthode r, le gain est
G(m, r) = moyenne des 12 origines de l'erreur après r / moyenne de l'erreur de base − 1
(négatif = la méthode améliore). La comparaison à ETS porte sur la **différence de gains**
D = G(modèle de fondation, r) − G(ETS, r), en points de pourcentage (négatif = la méthode aide
plus le modèle de fondation qu'ETS).

### Tableau central : erreur de base et gain de chaque méthode

« (ns) » : gain non significatif dans le temps (test t sur les 12 gains annuels, p ajustée
par Holm < 0,05 sinon). TD = Top-Down par proportions des prévisions, la meilleure des trois
variantes (non calculé pour Chronos-2 série par série, absent de la campagne TSFM).

**MASE (erreur absolue)**

| Modèle | Base | BU | TD | OLS | WLS-struct | WLS-var | MinT |
|---|---|---|---|---|---|---|---|
| **ETS** | 0,765 | −0,3 % (ns) | +0,8 % (ns) | +11,5 % | +4,4 % | +0,2 % (ns) | +0,4 % (ns) |
| Chronos-2 in-context | 0,723 | +4,2 % | +3,6 % | +12,1 % | +6,5 % | +1,6 % | +3,5 % |
| Chronos-2 série par série | 0,730 | +3,8 % | – | +15,0 % | +6,6 % | +1,3 % | +3,1 % |
| TimesFM 3 in-context | 0,728 | +2,8 % | +2,7 % | +11,7 % | +6,1 % | +1,5 % | +3,3 % |
| TimesFM 3 série par série | 0,732 | +3,4 % | +2,8 % | +11,7 % | +6,0 % | +1,2 % | +2,9 % |
| TimesFM 2.5 | 0,738 | +3,8 % | +2,6 % | +10,8 % | +5,5 % | +1,1 % | +2,8 % |
| Moirai 2 small | 0,738 | +4,1 % | +3,2 % | +12,2 % | +5,9 % | +1,2 % | +2,9 % |

**RMSSE (erreur quadratique)**

| Modèle | Base | BU | TD | OLS | WLS-struct | WLS-var | MinT |
|---|---|---|---|---|---|---|---|
| **ETS** | 0,706 | +0,1 % (ns) | +0,3 % (ns) | +4,1 % | +0,7 % | −0,8 % | **−1,1 %** |
| Chronos-2 in-context | 0,699 | +4,2 % | +1,3 % (ns) | +0,5 % (ns) | −1,2 % | −0,6 % | −1,5 % (ns) |
| Chronos-2 série par série | 0,704 | +4,0 % | – | +2,1 % (ns) | −1,2 % | −0,8 % | −1,6 % (ns) |
| TimesFM 3 in-context | 0,699 | +3,1 % | +0,8 % (ns) | +1,6 % (ns) | −0,6 % (ns) | −0,5 % | −1,0 % (ns) |
| TimesFM 3 série par série | 0,704 | +3,7 % | +1,0 % (ns) | +1,4 % (ns) | −1,1 % (ns) | −0,9 % | −1,5 % (ns) |
| TimesFM 2.5 | 0,709 | +4,4 % | +0,5 % (ns) | +0,4 % (ns) | −1,5 % | −1,0 % | −1,9 % (ns) |
| Moirai 2 small | 0,713 | +4,3 % | +1,0 % (ns) | +1,0 % (ns) | −1,5 % | −0,9 % | −2,0 % (ns) |

![Impact de MinT sur le RMSSE, par modèle](figures/fig12_gain_mint_rmsse.png)
![Impact de MinT sur le MASE, par modèle](figures/fig12_gain_mint_mase.png)
![Impact de MinT sur le RMSSE, boxplot des 12 années](figures/fig12_gain_mint_box_rmsse.png)
![Impact de MinT sur le MASE, boxplot des 12 années](figures/fig12_gain_mint_box_mase.png)

### Test sur le gain lui-même : la réconciliation aide-t-elle plus ou moins qu'avec ETS ?

D = G(modèle de fondation) − G(ETS), en points de %, intervalle bootstrap à 95 % sur les
origines, p du test t sur les 12 différences annuelles (Holm sur les 48 tests de la
famille). D > 0 : la méthode aide **moins** (ou pénalise plus) le modèle de fondation qu'ETS.

| Modèle de fondation | Métrique | BU | WLS-struct | WLS-var | MinT |
|---|---|---|---|---|---|
| Chronos-2 in-context | MASE | +4,5 [+3,2 ; +5,6], p = 0,001 | +2,1 [+1,3 ; +2,9], p = 0,010 | +1,4 [+1,0 ; +1,8], p = 0,001 | **+3,1** [+1,9 ; +4,4], p = 0,010 |
| | RMSSE | +4,2 [+3,3 ; +5,0], p < 0,001 | **−1,9** [−2,2 ; −1,6], p < 0,001 | +0,2 [0,0 ; +0,3], p = 1 | −0,5 [−1,1 ; +0,2], p = 1 |
| Chronos-2 série par série | MASE | +4,1 [+2,9 ; +5,2], p = 0,002 | +2,2 [+1,4 ; +3,0], p = 0,007 | +1,1 [+0,7 ; +1,5], p = 0,007 | **+2,7** [+1,5 ; +4,0], p = 0,022 |
| | RMSSE | +4,0 [+3,1 ; +4,7], p < 0,001 | **−1,9** [−2,3 ; −1,5], p < 0,001 | 0,0 [−0,2 ; +0,1], p = 1 | −0,6 [−1,3 ; +0,2], p = 1 |
| TimesFM 3 in-context | MASE | +3,1 [+2,3 ; +3,7], p < 0,001 | +1,7 [+1,0 ; +2,5], p = 0,020 | +1,2 [+0,9 ; +1,5], p < 0,001 | **+3,0** [+1,9 ; +4,1], p = 0,007 |
| | RMSSE | +3,1 [+2,5 ; +3,6], p < 0,001 | **−1,3** [−1,5 ; −1,0], p < 0,001 | +0,3 [+0,2 ; +0,4], p = 0,007 | 0,0 [−0,5 ; +0,6], p = 1 |
| TimesFM 3 série par série | MASE | +3,7 [+2,5 ; +4,7], p = 0,004 | +1,6 [+0,8 ; +2,4], p = 0,033 | +1,0 [+0,6 ; +1,3], p = 0,006 | **+2,5** [+1,5 ; +3,6], p = 0,015 |
| | RMSSE | +3,6 [+2,7 ; +4,4], p < 0,001 | **−1,8** [−2,1 ; −1,4], p < 0,001 | −0,1 [−0,2 ; +0,1], p = 1 | −0,4 [−1,0 ; +0,3], p = 1 |
| TimesFM 2.5 | MASE | +4,1 [+2,9 ; +5,2], p = 0,002 | +1,1 [+0,5 ; +1,8], p = 0,065 | +0,8 [+0,5 ; +1,2], p = 0,020 | **+2,4** [+1,1 ; +3,7], p = 0,045 |
| | RMSSE | +4,4 [+3,5 ; +5,2], p < 0,001 | **−2,2** [−2,5 ; −1,8], p < 0,001 | −0,2 [−0,4 ; −0,1], p = 0,52 | −0,8 [−1,6 ; +0,1], p = 1 |
| Moirai 2 small | MASE | +4,4 [+3,2 ; +5,5], p = 0,001 | +1,5 [+0,6 ; +2,4], p = 0,064 | +1,0 [+0,5 ; +1,4], p = 0,019 | +2,5 [+1,0 ; +4,0], p = 0,064 |
| | RMSSE | +4,3 [+3,5 ; +5,0], p < 0,001 | **−2,2** [−2,6 ; −1,8], p < 0,001 | −0,1 [−0,3 ; 0,0], p = 1 | −0,9 [−1,7 ; 0,0], p = 1 |

Wilcoxon sur les 12 origines donne les mêmes conclusions (avec 12 points, sa plus petite p
possible est 0,0005, d'où un plancher vers 0,03 après Holm). Toutes les colonnes sont dans
[`gain_tests_origins.csv`](data/recon_gain/gain_tests_origins.csv), y compris OLS et les
trois Top-Down.

### Lecture

- **En RMSSE, MinT aide les modèles de fondation à peu près autant qu'ETS.** Gain de −1,0 à
  −2,0 % pour les modèles de fondation, −1,1 % pour ETS. La différence de gains (−0,9 à
  0,0 point) n'est significative pour aucun modèle : on ne peut pas dire que MinT aide plus,
  ni moins, un modèle de fondation qu'ETS. Pour ETS, le gain est très régulier (12 années
  sur 12) ; pour les modèles de fondation, il est plus grand en moyenne mais plus variable
  d'une année à l'autre (10 années sur 12), d'où l'absence de significativité dans le temps.
  Les tests par série de la section 1 septies (DM par blocs p = 0,02 à 0,07) vont dans le même
  sens : le gain existe, avec une incertitude temporelle.
- **En MASE, MinT ne coûte rien à ETS (+0,4 %, non significatif) mais coûte +2,8 à +3,5 % aux
  modèles de fondation.** Cette fois la différence est significative pour 5 modèles sur 6
  (+2,4 à +3,1 points). C'est le résultat le plus net de la section : **la réconciliation
  ne se comporte pas pareil sur un modèle de fondation que sur ETS**, et l'écart vient de
  l'erreur absolue. Le mécanisme est celui de la section 4 : les modèles de fondation
  prévoient une médiane, la somme des médianes du bas sous-estime le haut, MinT corrige
  vers le haut ce qui rapproche de la moyenne (bon pour le RMSSE) et éloigne de la médiane
  (mauvais pour le MASE). Par niveau, la perte se concentre au bas (Région × Motif, 304
  séries) : +5,5 à +6,1 % pour les modèles de fondation contre +2,4 % pour ETS
  ([`gain_by_level.csv`](data/recon_gain/gain_by_level.csv)).
- **Bottom-Up est le cas le plus clair.** Pour ETS, sommer le bas ne change presque rien en
  moyenne (−0,3 % MASE, +0,1 % RMSSE). Pour les modèles de fondation, c'est +2,8 à +4,4 %, et
  au total (Pays) +49 à +73 % de MASE, contre +18 % pour ETS. Autrement dit, **les modèles de
  fondation sont bien meilleurs en haut de la hiérarchie que la somme de leurs propres
  prévisions du bas** : leur incohérence (section 1 septies) est surtout de l'information
  utile en haut, que Bottom-Up jette.
- **WLS-struct est la seule méthode qui aide nettement plus les modèles de fondation
  qu'ETS, en RMSSE** (−1,3 à −2,2 points, significatif pour tous). Pour ETS, WLS-struct
  dégrade même le RMSSE (+0,7 %). En MASE, il pénalise tout le monde, et plus les modèles de
  fondation.
- **OLS et Top-Down ne sont pas des options** : OLS dégrade le MASE de 11 à 15 % pour tous
  les modèles ; Top-Down (proportions des prévisions) dégrade tout le monde en MASE, plus les
  modèles de fondation (+1,9 à +2,9 points de plus qu'ETS), et ne gagne rien en RMSSE.
- **Le meilleur couple reste un modèle de fondation.** Même pénalisés par MinT, les modèles
  de fondation gardent un MASE après MinT (0,748 à 0,759) meilleur que celui d'ETS + MinT
  (0,767), et un RMSSE après MinT (0,689 à 0,698) un peu meilleur que celui d'ETS + MinT
  (0,699).

**Limite.** Ces tests prennent l'année de test comme unité (12 points). Les tests par série
sur la différence de gains (Wilcoxon sur 555 séries, Diebold-Mariano HAC et par blocs,
bootstrap séries × origines) sont prêts dans le même script (`--config`), mais demandent le
cache des prévisions, qui est sur Drive : à lancer sur Colab, quelques minutes sur CPU. Le
bootstrap sur 12 origines seulement est un peu optimiste (intervalles trop étroits) ; c'est
pourquoi le texte s'appuie sur le test t.

**Verdict.** Mesurée modèle par modèle, la réconciliation n'apporte pas plus aux modèles
de fondation qu'à ETS. Elle leur apporte autant en erreur quadratique (MinT : −1 à −2 %,
contre −1,1 % pour ETS, différence non significative) et elle leur coûte davantage en erreur
absolue (+3 % contre 0 %, différence significative). Bottom-Up, neutre pour ETS, leur fait
perdre 3 à 4 %. Pour un modèle de fondation zero-shot, la réconciliation reste utile, mais
c'est un arbitrage entre les deux métriques, pas un gain gratuit comme pour ETS en RMSSE.

## 1 nonies. Chronos-2 in-context : la taille des groupes compte-t-elle ? (12 origines)

**Question.** Jusqu'ici, Chronos-2 in-context reçoit les 555 séries de TourismLarge en une
seule entrée multivariée. Un relecteur objecte que le modèle a été pré-entraîné sur des
groupes plus petits et qu'une entrée de 555 séries pourrait le desservir. Le papier
Chronos-2 étendu (Ansari et al., arXiv 2610.41956, §6.5) fait d'ailleurs la même chose que
nous sur Tourism-M (toute la hiérarchie en un groupe, réconciliation Bottom-Up seulement). Le
texte que nous avons lu ne donne ni taille maximale de groupe au pré-entraînement ni courbe
de précision selon la taille du groupe : nous mesurons donc directement.

**Protocole.** Config [`tourism_c2_groups.yaml`](../../../configs/tourism_c2_groups.yaml),
12 années de test (2005-2016), contexte nettoyé des pics (k = 5), mêmes résidus (36 prévisions
à un pas, calculées avec le même regroupement) et mêmes réconciliations que la section 1 sexies.
Seule change la façon de découper les 555 séries en entrées :

| Regroupement | Groupes | Taille | Contenu d'un groupe |
|---|---|---|---|
| Série par série | 555 | 1 | une série |
| Par zone | 28 | 10 à 45 | une zone, ses régions et leurs croisements avec les motifs ; + 1 groupe des 40 séries Total / État |
| Aléatoire, 32 max. | 18 | 30-31 | séries tirées au hasard (graine 0), sans structure |
| Par État | 8 | 5 à 135 | un État et tout son sous-arbre ; + 1 groupe des 5 séries Total |
| Par motif | 5 | 111 | l'arbre géographique complet d'un motif (All, Hol, Vis, Bus, Oth) |
| Aléatoire, 128 max. | 5 | 111 | séries tirées au hasard, même taille que par motif |
| Hiérarchie entière | 1 | 555 | tout (protocole des sections précédentes) |

Les variantes « série par série » et « hiérarchie entière » ont été recalculées sur CPU : elles
retrouvent au chiffre près les valeurs GPU de la section 1 sexies. Code :
`series_groups(group_by, group_size, group_seed)` et l'option `model_kwargs.<nom>.forecaster`
([`experiment.py`](../../../src/tsfm_hier/experiment.py)). Analyse :
[`scripts/analyze_c2_groups.py`](../../../scripts/analyze_c2_groups.py), CSV dans
[`data/c2_groups/`](data/c2_groups/), figures dans [`figures/c2_groups/`](figures/c2_groups/).

### Résultats, toutes séries (555), moyenne des 12 années

| Regroupement | MASE | RMSSE | RMSSE + MinT | MinT sur RMSSE | MinT sur MASE | Incohérence | Temps CPU |
|---|---|---|---|---|---|---|---|
| ETS (référence) | 0,765 | 0,706 | 0,699 | −1,1 % | +0,3 % | 9,5 % | 2 min |
| Série par série | 0,730 | 0,704 | 0,693 | −1,6 % | +3,1 % | 14,1 % | 33 min |
| Par zone | 0,728 | 0,704 | 0,692 | −1,7 % | +3,3 % | 14,9 % | 32 min |
| Aléatoire, 32 max. | 0,726 | 0,702 | 0,690 | −1,7 % | +3,3 % | 15,2 % | 30 min |
| Par État | 0,725 | 0,701 | 0,690 | −1,6 % | +3,4 % | 14,9 % | 30 min |
| Par motif | 0,724 | 0,700 | 0,689 | −1,6 % | +3,5 % | 15,0 % | 30 min |
| Aléatoire, 128 max. | 0,724 | 0,700 | 0,689 | −1,6 % | +3,4 % | 15,0 % | 30 min |
| Hiérarchie entière | **0,723** | **0,699** | **0,689** | −1,5 % | +3,5 % | 14,9 % | 33 min |

Incohérence : écart relatif des prévisions de base à la somme du bas, moyenne des 7 niveaux
agrégés. Temps : prévision + 36 résidus à un pas, somme des 12 origines, CPU 4 cœurs.

Tests appariés (DM par blocs sur les 12 années, Wilcoxon sur les 555 séries,
[`significance/pairwise.csv`](data/c2_groups/significance/pairwise.csv)), base sans
réconciliation :

| Comparaison (MASE) | Écart | Séries où A gagne | DM blocs p | Wilcoxon p |
|---|---|---|---|---|
| Par zone / hiérarchie entière | +0,6 % | 40 % | 0,001 | < 0,001 |
| Par État / hiérarchie entière | +0,3 % | 44 % | 0,004 | < 0,001 |
| Aléatoire 32 / hiérarchie entière | +0,4 % | 38 % | < 0,001 | < 0,001 |
| Par motif / hiérarchie entière | +0,05 % | 52 % | 0,59 | 0,78 |
| Par zone / aléatoire 32 | +0,2 % | 49 % | 0,05 | 0,04 |
| Par zone / série par série | −0,3 % | 56 % | 0,03 | < 0,001 |

Mêmes conclusions en RMSSE et après MinT (par zone + MinT : +0,5 % de RMSSE contre la
hiérarchie entière + MinT, p < 0,001).

### Lecture

- **La taille des groupes ne change presque rien.** Tous les regroupements tiennent dans 1 %
  de MASE et de RMSSE. Les écarts sont minuscules mais réguliers : ils vont dans le même sens
  presque chaque année (figure 08), d'où la significativité.
- **Plus de contexte fait (un peu) mieux, pas moins bien.** La hiérarchie entière en une
  entrée est la meilleure ; les petits groupes (≈ 32 séries, la taille supposée du
  pré-entraînement) perdent 0,4 à 0,6 %. L'objection du relecteur ne se vérifie pas sur
  TourismLarge : 555 séries en une entrée ne dégradent pas Chronos-2.
- **La structure compte moins que la taille.** Des groupes tirés au hasard font aussi bien
  que des sous-arbres de même taille (aléatoire 128 ≈ par motif ; aléatoire 32 légèrement
  meilleur que par zone). Le gain de l'in-context ne vient donc pas surtout de la cohérence
  parent-enfants à l'intérieur d'un groupe, mais du nombre de séries voisines vues.
- **L'incohérence ne dépend pas du regroupement** (14,1 à 15,2 %, contre 9,5 % pour ETS). Même
  la hiérarchie entière, où chaque parent voit tous ses enfants, n'est pas plus cohérente que
  série par série. C'est l'opposé du papier Chronos-2 sur Tourism-M (15,2 % → 4,4 %) ;
  la différence de mesure (la leur est définie en annexe, que nous n'avons pas pu lire) et de
  données (contexte nettoyé ici) reste à éclaircir avant de conclure.
- **L'apport de MinT est le même pour tous** : −1,5 à −1,7 % de RMSSE, +3,1 à +3,5 % de MASE.
  Le regroupement ne remplace pas la réconciliation, et ne change pas ce qu'elle apporte.
- **Temps de calcul.** Sur CPU, le regroupement ne change pas le coût (30 à 33 min pour les
  12 origines) : l'essentiel est le backtest à un pas, identique pour tous. Sur GPU, la seule
  contrainte est la mémoire (la hiérarchie entière tient sur une T4 pour 555 séries ; pour
  M5 il faut des groupes, voir `m5_subset.yaml`).

### Sensibilité au pic de décembre 2013

Les mêmes regroupements sans nettoyage des pics
([`tourism_c2_groups_raw.yaml`](../../../configs/tourism_c2_groups_raw.yaml), tests 2014 à
2016, les trois années dont le contexte contient le pic isolé de décembre 2013 sur DOth /
DAOth, voir section 1 ter). Écart de MASE, sans nettoyage contre avec
([`sensitivity_spike.csv`](data/c2_groups/sensitivity_spike.csv)) :

| Regroupement | MASE 2014 | MASE 2014-2016 | RMSSE + MinT 2014 |
|---|---|---|---|
| ETS | +4,0 % | +4,2 % | +0,8 % |
| Série par série | +6,9 % | +2,3 % | +2,3 % |
| Par zone | +13,8 % | +4,6 % | +5,8 % |
| Aléatoire, 32 max. | +14,8 % | +4,8 % | +4,7 % |
| Par État | +12,3 % | +4,1 % | +4,7 % |
| Par motif | +15,9 % | +5,3 % | +5,5 % |
| Aléatoire, 128 max. | +15,8 % | +5,1 % | +5,6 % |
| Hiérarchie entière | +14,1 % | +4,5 % | +4,7 % |

- **Des groupes plus petits ne protègent pas du pic.** Dès qu'il y a du contexte partagé, le
  pic dégrade le MASE de 2014 de 12 à 16 %, deux fois plus que série par série (+6,9 %),
  même dans des groupes de 30 séries ou dans un sous-arbre d'État. La meilleure protection
  reste le nettoyage du contexte, pas le découpage.
- Le regroupement par État fait un peu mieux (+12,3 %) : le pic, sur deux séries de l'État D,
  n'atteint alors que les 85 séries de cet État. Un groupe aléatoire de 32 séries, qui peut
  contenir l'une de ces séries sans rapport avec les autres, fait moins bien (+14,8 %).

## 1 decies. M5 en moyenne : réconciliation, incohérence et tests (6 fenêtres)

**Question.** Le premier run M5 (`m5_subset.yaml`, 3 fenêtres) prenait la médiane des modèles
de fondation. Sur des ventes à ~70 % de zéros, la médiane du bas vaut presque toujours 0 :
Bottom-Up s'effondrait et une partie du « gain » de MinT corrigeait ce biais
([`m5_median_pitfall.md`](../m5_median_pitfall.md)). Ce run reprend M5 avec la **moyenne de la
grille de quantiles** comme prévision ponctuelle et pose les questions de la section 1 octies :
la correction suffit-elle, et que vaut la réconciliation pour chaque modèle ?

**Protocole.** Config [`m5_mean.yaml`](../../../configs/m5_mean.yaml), GPU L4, le 26-27/11.
Sous-échantillon M5 de 2 114 séries sur 12 niveaux (1 400 séries magasin × article au bas),
horizon 28 jours, **6 fenêtres de test** de 28 jours (premiers jours : 04/01, 01/02, 29/02,
28/03, 25/04 et 23/05/2016). 7 modèles de fondation en moyenne (Chronos-2 et TimesFM 3,
in-context par article et série par série ; TimesFM 2.5 ; Moirai 2 small ; Chronos-Bolt
base), plus le naïf saisonnier, ETS et Croston SBA. MinT à rang faible avec 28 résidus pour
tous les modèles (backtest à un pas pour les TSFM, 28 derniers résidus ajustés pour ETS) ;
λ de shrinkage entre 0,84 et 0,95 pour ETS et les TSFM (`residuals.csv`). Métriques de la compétition : RMSSE, MASE
et WRMSSE (moyenne des 12 niveaux pondérés en dollars). CSV dans
[`data/m5_mean/`](data/m5_mean/), figures dans [`figures/m5_mean/`](figures/m5_mean/)
([`scripts/plot_m5_mean.py`](../../../scripts/plot_m5_mean.py)). Gain de réconciliation :
[`scripts/reconciliation_gain.py`](../../../scripts/reconciliation_gain.py) relancé tel quel
(`data/m5_mean/recon_gain/`).

### 1. La moyenne règle le piège pour Chronos-2 et TimesFM 3, pas pour les trois autres

Mêmes 3 fenêtres que le run médiane (28/03, 25/04, 23/05) :

| Modèle | Grille de quantiles | Impact de BU sur le RMSSE du Total, médiane | idem, moyenne | Incohérence des 9 niveaux agrégés, médiane | idem, moyenne |
|---|---|---:|---:|---:|---:|
| ETS | (moyenne) | +5,1 % | +5,1 % | 3,3 % | 3,3 % |
| Croston SBA | (moyenne) | −6,5 % | −6,5 % | 6,1 % | 6,1 % |
| Chronos-2 in-context | 0,01 … 0,99 (21) | +168 % | **−1,1 %** | 37 % | **5,5 %** |
| Chronos-2 | 0,01 … 0,99 (21) | +165 % | **+3,6 %** | 36 % | **6,1 %** |
| TimesFM 3 in-context | 0,1 … 0,9 | +141 % | **+2,8 %** | 32 % | **6,1 %** |
| TimesFM 3 | 0,1 … 0,9 | +133 % | **+4,8 %** | 32 % | **6,5 %** |
| TimesFM 2.5 | 0,1 … 0,9 | +194 % | +40 % | 36 % | 13,7 % |
| Moirai 2 | 0,1 … 0,9 | +200 % | +40 % | 40 % | 14,2 % |
| Chronos-Bolt | 0,1 … 0,9 | +208 % | +44 % | 41 % | 15,3 % |

Figures : [`01_impact_bu_total_mediane_moyenne.png`](figures/m5_mean/01_impact_bu_total_mediane_moyenne.png),
[`02_incoherence_total_mediane_moyenne.png`](figures/m5_mean/02_incoherence_total_mediane_moyenne.png).

Pour Chronos-2 et TimesFM 3, Bottom-Up redevient un choix normal : son coût sur le Total
(−1 à +5 %) est celui d'ETS (+5 %). L'incohérence tombe de 32-37 % à 5,5-6,5 %.

Pour **TimesFM 2.5, Moirai 2 et Chronos-Bolt**, il reste un biais : la somme du bas reste
12 à 16 % sous la prévision du Total, et Bottom-Up coûte encore +40 % sur le Total. La cause
la plus probable est la **grille de quantiles tronquée à 0,1-0,9** : notre moyenne
(`point_from_quantiles`) intègre la fonction quantile en la supposant plate au-delà de q0,9.
Sur une loi très asymétrique à droite (ventes rares mais parfois fortes), la queue au-delà de
q0,9 porte une part importante de la moyenne, qui est donc sous-estimée. Vérification sur
CPU, fenêtre du 23/05, 2 114 séries
([`data/m5_mean/grid_check.csv`](data/m5_mean/grid_check.csv)) :

| Modèle (série par série) | Prévision ponctuelle | Prévision du Total (unités/jour) | Somme du bas | Somme du bas / Total | Somme du bas / ventes |
|---|---|---:|---:|---:|---:|
| Chronos-Bolt | médiane | 1 962 | 1 249 | 64 % | 64 % |
| Chronos-Bolt | moyenne, grille 0,1-0,9 | 1 962 | 1 686 | **86 %** | 87 % |
| Chronos-2 | médiane | 2 052 | 1 367 | 67 % | 70 % |
| Chronos-2 | moyenne, grille 0,01-0,99 | 2 061 | 1 923 | **93 %** | 99 % |
| Chronos-2 | moyenne, grille **tronquée** à 0,1-0,9 | 2 057 | 1 768 | **86 %** | 91 % |

Ventes réelles : 1 944 unités/jour. Tronquer la grille de Chronos-2 à 0,1-0,9 fait perdre
7 points à la somme du bas (93 % → 86 %), exactement le niveau de Chronos-Bolt : la grille
explique l'essentiel du biais restant. Script :
[`scripts/check_quantile_grid.py`](../../../scripts/check_quantile_grid.py) (CPU, ~8 min).

TimesFM 3 a la même grille que TimesFM 2.5 mais n'a presque pas de biais : ses quantiles
semblent moins étalés vers la droite. Nous ne l'avons pas vérifié (pas de TimesFM sur le
conteneur).

**Conséquence.** Les résultats de TimesFM 2.5, Moirai 2 et Chronos-Bolt sur M5 restent
faussés en partie, dans le même sens que la médiane mais plus faiblement. Leur meilleur MASE
(ci-dessous) vient en partie de là : une prévision tirée vers le bas se rapproche de la
médiane, optimale en erreur absolue. Correction possible sans relancer les modèles, car les
quantiles sont en cache : extrapoler la queue au-delà de q0,9 (par exemple une queue
exponentielle ajustée sur q0,8-q0,9), ou prendre la sortie « moyenne » native de TimesFM.

### 2. Précision des prévisions de base

Moyenne des 6 fenêtres, toutes séries, sans réconciliation :

| Modèle | WRMSSE | RMSSE | MASE | WRMSSE contre ETS | Fenêtres où il bat ETS (WRMSSE) |
|---|---:|---:|---:|---:|---:|
| ETS | 0,870 | 0,777 | 1,045 | | |
| Croston SBA | 1,077 | 0,805 | 1,082 | +23,8 % | 0 / 6 |
| Chronos-2 in-context | 0,826 | 0,758 | 1,017 | −5,0 % | 6 / 6 |
| TimesFM 3 in-context | 0,809 | 0,753 | 0,990 | −7,0 % | 6 / 6 |
| TimesFM 2.5 | **0,800** | 0,758 | 0,951 | −8,1 % | 6 / 6 |
| Moirai 2 | 0,817 | 0,755 | 0,959 | −6,1 % | 5 / 6 |
| Chronos-2 | 0,823 | 0,759 | 1,014 | −5,4 % | 5 / 6 |
| TimesFM 3 | 0,810 | 0,758 | 1,010 | −6,9 % | 6 / 6 |
| Chronos-Bolt | 0,837 | 0,770 | 0,955 | −3,8 % | 6 / 6 |
| Naïf saisonnier | 1,059 | 1,011 | 1,208 | +21,7 % | 0 / 6 |

Figure : [`03_wrmsse_base.png`](figures/m5_mean/03_wrmsse_base.png).

- Les 7 modèles de fondation battent ETS de 4 à 8 % en WRMSSE et de 1 à 3 % en RMSSE. En
  RMSSE, tous sauf Chronos-Bolt battent ETS dans chacune des 6 fenêtres.
- L'avance en MASE n'est plus celle du run médiane (−19 % au bas) : elle tombe à −3 % pour
  Chronos-2 et −5 % pour TimesFM 3 in-context. Les −8 à −9 % de TimesFM 2.5, Moirai 2 et
  Chronos-Bolt sont gonflés par leur biais vers le bas (point 1).
- **In-context contre série par série** : aucune différence pour Chronos-2 (WRMSSE +0,4 %,
  RMSSE −0,1 %). Pour TimesFM 3, l'in-context gagne 1,9 % de MASE (significatif dans le temps,
  DM par blocs Holm p = 0,03) mais rien en RMSSE ni en WRMSSE.

### 3. Impact de la réconciliation, modèle par modèle

Chaque modèle comparé à lui-même (définitions de la section 1 octies : G = erreur moyenne après
la méthode / erreur moyenne de base − 1 ; négatif = la méthode aide). Toutes séries, 6 fenêtres :

| Modèle | BU, WRMSSE | WLS-struct, WRMSSE | MinT, WRMSSE | MinT, RMSSE | MinT, MASE |
|---|---:|---:|---:|---:|---:|
| ETS | −0,7 % | −0,7 % | +0,3 % | +0,4 % | +0,3 % |
| Croston SBA | −2,4 % | −0,5 % | −0,4 % | −0,6 % | −0,7 % |
| Chronos-2 in-context | +1,9 % | −1,0 % | −0,3 % | +0,2 % | +0,5 % |
| TimesFM 3 in-context | +3,0 % | −0,8 % | −0,9 % | +1,0 % | +2,5 % |
| Chronos-2 | +2,5 % | −1,3 % | −0,4 % | +0,3 % | +1,0 % |
| TimesFM 3 | +5,0 % | −1,3 % | +4,4 % (a) | +6,6 % (a) | +8,6 % (a) |
| TimesFM 2.5 | +21,4 % (b) | −0,3 % | +2,2 % | +1,3 % | +8,5 % |
| Moirai 2 | +17,9 % (b) | −1,9 % | +10,0 % (a) | +12,7 % (a) | +19,2 % (a) |
| Chronos-Bolt | +27,7 % (b) | −0,5 % | +0,0 % | +1,3 % | +9,6 % |

(a) une fenêtre où MinT déraille (point 4). (b) biais de la grille tronquée (point 1).

Figures : [`04_impact_mint_wrmsse.png`](figures/m5_mean/04_impact_mint_wrmsse.png),
[`05_impact_mint_rmsse.png`](figures/m5_mean/05_impact_mint_rmsse.png),
[`06_impact_mint_mase.png`](figures/m5_mean/06_impact_mint_mase.png),
[`07_impact_wls_struct_wrmsse.png`](figures/m5_mean/07_impact_wls_struct_wrmsse.png).

- **Sur M5, MinT n'apporte presque rien, ni à ETS ni aux modèles de fondation.** Pour les
  modèles sans biais ni panne (ETS, Chronos-2, TimesFM 3 in-context), l'impact de MinT reste
  entre −1 et +1 % en WRMSSE et en RMSSE. C'est très différent de TourismLarge, où MinT donnait
  −1 à −2 % de RMSSE à tous les modèles.
- **Le coût de MinT en MASE** se retrouve, mais plus faible que sur Tourism pour Chronos-2
  (+0,5 à +1,0 %, contre +3 %) ; il est de +2,5 % pour TimesFM 3 in-context et de +8 à +10 %
  pour les trois modèles biaisés, où MinT remonte le bas.
- **WLS-struct est la seule méthode qui aide tout le monde** en WRMSSE, de −0,3 à −1,9 %, ETS
  compris (−0,7 %). Les gains par fenêtre changent de signe (figure 07) : l'effet est petit.
- **Bottom-Up** ne coûte plus que +2 à +5 % en WRMSSE à Chronos-2 et TimesFM 3 (+66 à +82 %
  avec la médiane), contre −0,7 % à ETS.
- Les tests sur le gain lui-même (`recon_gain/gain_tests_origins.csv`) ne trouvent aucune
  différence de gain significative entre un modèle de fondation et ETS après Holm : avec 6
  fenêtres, ces tests n'ont que très peu de puissance.

### 4. MinT déraille sur 2 cellules sur 60

Pour Moirai 2 (fenêtre du 04/01) et TimesFM 3 série par série (fenêtre du 01/02), MinT
augmente l'erreur de 40 à 50 % à **tous** les niveaux (RMSSE global 0,708 → 1,083 pour
Moirai 2), alors que WLS-var, qui utilise les mêmes résidus sans les covariances, reste au
niveau des prévisions de base (0,707). Le problème vient donc de la partie hors diagonale de
la covariance (rang faible, λ = 0,89-0,94). Cause probable : quelques résidus de backtest
extrêmes qui créent une direction de covariance dominante ; écrêter à zéro (`mint_shrink+clip0`)
ne corrige qu'une partie (1,083 → 0,976). Ces deux cellules suffisent à faire passer la
moyenne de Moirai 2 de « neutre » à +10 % en WRMSSE. Non vérifié : il faut relire les résidus
en cache sur Colab.

### 5. Incohérence des prévisions de base

Écart relatif entre chaque nœud agrégé et la somme des prévisions du bas qui le composent,
moyenne des 9 niveaux au-dessus de l'article (les niveaux Article et État × Article sont
exclus : avec des prévisions proches de 0, l'écart relatif y explose jusqu'à 200 %).

| Modèle | Moyenne | Min. – max. sur les 6 fenêtres | Écart-type (points) |
|---|---:|---:|---:|
| ETS | **3,7 %** | 3,2 – 4,8 % | 0,6 |
| Croston SBA | 6,4 % | 3,8 – 11,1 % | 3,0 |
| Chronos-2 in-context | 6,0 % | 4,5 – 7,0 % | 0,9 |
| Chronos-2 | 6,4 % | 5,4 – 8,1 % | 1,0 |
| TimesFM 3 in-context | 6,3 % | 5,6 – 6,8 % | **0,4** |
| TimesFM 3 | 6,6 % | 5,7 – 7,4 % | 0,7 |
| TimesFM 2.5 | 13,6 % | 12,0 – 15,1 % | 1,1 |
| Moirai 2 | 13,6 % | 11,4 – 15,7 % | 1,7 |
| Chronos-Bolt | 15,6 % | 14,6 – 16,1 % | 0,5 |

Figure : [`08_incoherence_par_fenetre.png`](figures/m5_mean/08_incoherence_par_fenetre.png).

Le constat TourismLarge est **confirmé pour la moitié seulement** :

- **ETS reste le moins incohérent**, dans chaque fenêtre et à chacun des 9 niveaux (Total :
  1,7 % contre 4,1 % pour Chronos-2 in-context, le meilleur TSFM).
- **« Les TSFM sont plus stables dans le temps qu'ETS » ne se retrouve pas sur M5.** Sur
  Tourism, ETS avait une année aberrante (2005, 25 %). Sur M5, ETS est déjà stable (écart-type
  de 0,6 point) ; seuls TimesFM 3 in-context (0,4) et Chronos-Bolt (0,5) le sont un peu plus,
  les autres le sont moins. Croston est le seul modèle instable (3,8 à 11,1 %).
- L'in-context n'améliore presque pas la cohérence : Chronos-2 6,0 % contre 6,4 % en série par
  série, TimesFM 3 6,3 % contre 6,6 %.

### 6. Tests appariés (WRMSSE compris)

`significance.log` et [`data/m5_mean/significance/`](data/m5_mean/significance/) : DM par blocs
(dépendance dans le temps, 6 fenêtres), Wilcoxon et bootstrap entre séries, Holm sur les
~620 tests. Niveau global :

| Comparaison | WRMSSE | RMSSE | MASE |
|---|---|---|---|
| TSFM in-context / TimesFM 2.5 / Moirai 2 contre ETS | −5 à −8 % ; entre séries oui, dans le temps non | −2 à −3 % ; entre séries oui, dans le temps non | −3 à −9 % ; **dans le temps oui** (p Holm 0,01 à 0,04 ; 0,08 pour TimesFM 3 in-context) |
| Les mêmes avec MinT, contre ETS + MinT | −5,6 à −8,1 % ; entre séries oui | −2 à −3 % ; entre séries oui | −1 à −3 % ; dans le temps non |
| MinT contre sans réconciliation (même modèle) | −1 à +2 % ; dans le temps non | 0 à +1 % ; dans le temps non | 0 à +9 % ; dans le temps non |
| Chronos-2 in-context contre Chronos-2 | ≈ 0 | ≈ 0 | ≈ 0 |

Friedman rejette l'égalité des 40 couples modèle × méthode à tous les niveaux testés
(p < 10⁻³⁰). Lecture : les modèles de fondation battent ETS de façon nette **entre séries**,
mais avec 6 fenêtres de 28 jours aucun écart en erreur quadratique n'est établi **dans le
temps**. Les tests entre séries ignorent la dépendance entre séries d'une même hiérarchie
(relecture du 26/11) : ils surestiment la significativité.

### Lecture

1. **La moyenne était la bonne correction**, à condition que la grille de quantiles couvre la
   queue. Avec 21 quantiles (Chronos-2), le biais disparaît ; avec 9 quantiles (0,1-0,9), il
   reste 12-16 % de sous-prévision du bas pour trois modèles sur quatre. Sur des données
   intermittentes, il faut vérifier la somme du bas contre le Total avant toute réconciliation.
2. **Sans le biais de la médiane, la réconciliation n'apporte presque rien sur M5**, ni à ETS
   ni aux modèles de fondation : MinT est neutre en WRMSSE, WLS-struct gagne moins de 2 %. Le
   « gain » de MinT du run médiane était une correction de biais. La question « la
   réconciliation apporte-t-elle encore un gain ? » a donc une réponse qui dépend des données :
   petit gain sur Tourism (−1 à −2 % de RMSSE), pas de gain sur M5.
3. **Les modèles de fondation restent plus précis qu'ETS** en WRMSSE (−4 à −8 %), et ce choix
   de modèle pèse bien plus que le choix de la méthode de réconciliation.
4. **MinT à rang faible peut dérailler** sur une fenêtre (2 cas sur 60) : à surveiller avant de
   le recommander en production, WLS-struct est plus sûr ici.

La correction de la queue et le diagnostic de MinT sont dans la section 1 undecies. Reste à
faire : tests en tenant compte de la dépendance entre séries (bootstrap par sous-arbre).

## 1 undecies. M5 : moyenne corrigée de la queue et diagnostic de MinT (6 fenêtres)

**Question.** La section 1 decies laisse deux problèmes : la moyenne de TimesFM 2.5, Moirai 2
et Chronos-Bolt reste biaisée (grille de quantiles 0,1-0,9) et MinT déraille sur 2 fenêtres.
Peut-on corriger la moyenne sans relancer les modèles, et d'où vient la panne de MinT ?

**Méthode.** `configs/m5_mean_tail.yaml` reprend `m5_mean` et recalcule la prévision ponctuelle
depuis les quantiles en cache (`point_override: {from: mean, to: mean_tail}`, aucun modèle
relancé, Colab CPU le 27/11). `mean_tail` prolonge la fonction quantile au-delà de la grille par
des queues exponentielles calées sur les deux derniers quantiles (bornées à 0 à gauche) ; les
résidus de backtest sont décalés de la même correction. `scripts/diagnose_mint.py` relit les
résidus des 2 cellules en panne et de 2 témoins (Chronos-2 in-context, ETS). Données :
[`data/m5_mean_tail/`](data/m5_mean_tail/). ETS, Croston et le naïf saisonnier sont identiques
au run `m5_mean` (contrôle fait).

### 1. La correction de la queue : efficace pour 3 modèles, nuisible pour TimesFM 3

Bottom-Up = impact de BU sur le RMSSE du Total, sur les 3 fenêtres de la section 1 decies
(28/03, 25/04, 23/05) puis sur les 6 ; incohérence = moyenne des 9 niveaux au-dessus de
l'article, 6 fenêtres.

| Modèle | BU, 3 fen., moyenne | BU, 3 fen., + queue | BU, 6 fen., moyenne | BU, 6 fen., + queue | Incohérence, moyenne | Incohérence, + queue |
|---|---:|---:|---:|---:|---:|---:|
| TimesFM 2.5 | +40 % | **+10 %** | +62 % | **+22 %** | 13,6 % | **8,1 %** |
| Moirai 2 | +40 % | **+5 %** | +47 % | **+3 %** | 13,6 % | **7,4 %** |
| Chronos-Bolt | +44 % | **+19 %** | +73 % | **+34 %** | 15,6 % | **9,0 %** |
| TimesFM 3 | +5 % | +9 % | +11 % | +14 % | 6,6 % | 11,2 % |
| TimesFM 3 in-context | +3 % | +6 % | +9 % | +7 % | 6,3 % | 8,6 % |
| Chronos-2 in-context | −1 % | −1 % | +6 % | +5 % | 6,0 % | 6,2 % |
| ETS (témoin) | +5 % | +5 % | +6 % | +6 % | 3,7 % | 3,7 % |

Les deux fenêtres d'hiver (04/01 et 01/02) sont plus difficiles pour Bottom-Up chez tous les
modèles biaisés, d'où des chiffres plus forts sur 6 fenêtres.

- Pour **TimesFM 2.5, Moirai 2 et Chronos-Bolt**, la queue retire la moitié à la quasi-totalité
  du biais : Moirai 2 rejoint Chronos-2, TimesFM 2.5 et Chronos-Bolt s'en rapprochent sans
  l'atteindre.
- Pour **TimesFM 3**, dont la moyenne n'était déjà presque pas biaisée, la queue ajoute trop :
  la somme du bas dépasse le Total (1,03 sur la fenêtre du 01/02) et l'incohérence monte.
- Pour **Chronos-2** (21 quantiles, 0,01-0,99), la correction est négligeable, comme prévu.

**Règle retenue pour la suite** : moyenne + queue pour TimesFM 2.5, Moirai 2 et Chronos-Bolt ;
moyenne simple pour Chronos-2 et TimesFM 3. Cette règle a été choisie après avoir vu les
résultats, sur un critère qui ne regarde pas l'erreur : la somme du bas contre le Total.

### 2. Ce que la correction change aux conclusions

| Modèle (règle retenue) | WRMSSE de base | contre ETS | MASE contre ETS (avant → après) | Impact MinT, WRMSSE | Impact WLS-struct, WRMSSE |
|---|---:|---:|---:|---:|---:|
| TimesFM 2.5 | 0,800 | −8,1 % | −8,9 % → −6,3 % | +2,0 % | −0,7 % |
| Moirai 2 | 0,817 | −6,1 % | −8,2 % → −3,5 % | +10,0 % | −2,2 % |
| Chronos-Bolt | 0,836 | −3,9 % | −8,6 % → −5,1 % | +0,1 % | −1,0 % |

- Le WRMSSE de base ne bouge presque pas (moins de 0,2 %) : la correction touche surtout le bas
  de la hiérarchie, peu pondéré en dollars.
- **L'avance en MASE de ces trois modèles sur ETS était en partie un artefact** : elle passe de
  −8 à −9 % à −3,5 à −6 %. Le MASE, fait pour la médiane, pénalise une moyenne plus haute.
- MinT reste neutre ou nuisible, WLS-struct reste la meilleure méthode (−0,7 à −2,2 %).
- Les tests appariés ne changent pas : les TSFM battent ETS en WRMSSE entre séries (Wilcoxon,
  p Holm < 0,001), jamais dans le temps (DM par blocs, p Holm = 1).

### 3. Pourquoi MinT déraille

| Cellule | λ | Plus grand résidu réduit | Base | WLS-var | MinT | MinT sans le pas extrême | MinT résidus écrêtés | MinT λ = 1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Moirai 2, fenêtre du 04/01 | 0,89 | 5,3 | 0,711 | 0,707 | **1,025** | 1,031 | 0,926 | 0,707 |
| TimesFM 3, fenêtre du 01/02 | 0,93 | 5,3 | 0,778 | 0,770 | **1,215** | 1,213 | 1,341 | 0,770 |
| Chronos-2 in-context, 04/01 (témoin) | 0,88 | 5,3 | 0,712 | 0,710 | 0,717 | 0,717 | 0,712 | 0,710 |
| ETS, 01/02 (témoin) | 0,86 | 5,3 | 0,780 | 0,779 | 0,786 | 0,787 | 0,780 | 0,779 |

(RMSSE moyen de toutes les séries, prévisions moyenne + queue.)

- **Ce n'est pas un résidu aberrant.** Aucun résidu ne dépasse 5,3 écarts-types, le même maximum
  que les témoins ; retirer le pas de temps le plus extrême ne change rien, écrêter les résidus
  aide un peu Moirai 2 et aggrave TimesFM 3. Aucune série n'a une variance nulle.
- **Ce n'est pas une direction dominante.** Le premier vecteur singulier des résidus réduits
  pèse 9 % pour les cellules en panne contre 9-11 % pour les témoins.
- **C'est bien la partie hors diagonale** : MinT avec λ = 1 redonne exactement WLS-var et
  supprime la panne. Avec 28 résidus pour 2 114 séries, la covariance de rang faible est mal
  estimée ; selon la fenêtre, elle tombe sur une combinaison qui déplace beaucoup le Total
  (correction moyenne 2,7 contre 0,5 pour les témoins, 284 unités sur le Total de Moirai 2).
  Rien dans les résidus ne permet de prévoir quelles fenêtres seront touchées : mêmes λ, même
  forme que les témoins.
- Avec la moyenne + queue, une cellule de plus dépasse +10 % (TimesFM 3 in-context, 01/02) :
  la panne n'est pas liée au biais de la grille.

### Lecture

1. **La queue exponentielle corrige le biais de grille** de TimesFM 2.5, Moirai 2 et
   Chronos-Bolt sans relancer les modèles, mais elle ne doit pas être appliquée à un modèle
   dont la moyenne est déjà juste (TimesFM 3). Le contrôle « somme du bas / Total » suffit pour
   choisir.
2. **Les conclusions de la section 1 decies tiennent** : TSFM devant ETS en WRMSSE (entre
   séries), MinT neutre sur M5, WLS-struct seule méthode qui gagne un peu. Seule l'avance en
   MASE de trois modèles se réduit.
3. **MinT à rang faible n'est pas fiable avec si peu de résidus** sur une grande hiérarchie,
   sans signe avant-coureur. Pour le mémoire : recommander WLS-struct (ou WLS-var) sur M5, et
   présenter MinT avec ses pannes. Piste non testée : imposer un λ minimal ou estimer la
   covariance sur plus de résidus (plus de pas de backtest).

## 1 duodecies. Pourquoi TourismLarge est refait en moyenne (run fait le 27/11, résultats en 1 quaterdecies)

Les campagnes principales de TourismLarge (sections 1 sexies à 1 nonies : 12 origines, autres
TSFM et Top-Down, gain de la réconciliation, groupes de Chronos-2) ont pris la **médiane**
(q0,5) comme prévision ponctuelle des modèles de fondation. M5 prend la **moyenne** de leur
fonction quantile depuis le 26/11 (sections 1 decies et 1 undecies). Un même mémoire ne peut
pas comparer deux jeux dont la prévision ponctuelle ne suit pas la même règle : le run
[`tourism_mean.yaml`](../../../configs/tourism_mean.yaml) refait Tourism en moyenne. Cette
section explique comment on en est arrivé là ; l'histoire complète des erreurs est dans
[`docs/failures_and_lessons.md`](../../failures_and_lessons.md), entrées 1, 2, 16 et 22.

### 1. Le problème : une somme de médianes n'est pas la médiane de la somme

La médiane minimise l'erreur absolue (MASE) ; la moyenne minimise l'erreur quadratique (RMSSE)
et, surtout, elle **s'additionne** : la somme des moyennes du bas est la moyenne du total. Ce
n'est pas vrai pour la médiane. Sur des séries asymétriques à droite (petites séries de
tourisme, ventes intermittentes), la médiane de chaque série du bas est sous sa moyenne, et la
somme des médianes du bas sous-estime le total. Or la réconciliation (Bottom-Up, OLS, WLS,
MinT) travaille par sommes et par projections au sens quadratique : elle suppose implicitement
des prévisions de moyenne.

### 2. Chronologie

| Date | Ce qu'on a vu | Ce qu'on a fait |
|---|---|---|
| 24/11 | Le pipeline reprend la sortie des TSFM, qui est la médiane (même la sortie `mean` de Chronos-2). | Rien : choix non examiné. |
| 25/11 (section 4) | Sur Tourism, la somme des médianes du bas de Chronos-Bolt sous-estime le total de 12 à 17 % ; la médiane est sous la moyenne pour 99 % des séries du bas. Avec la moyenne des quantiles, le gain RMSSE de MinT passe de −4,1 % à −1,8 %. | Vérifié par un script à part (`check_median_bias.py`), noté dans le rapport. **Le pipeline reste en médiane** : les campagnes 12 origines et TSFM-zoo tournent en médiane. |
| 26/11 (M5, médiane) | Sur des ventes à ~70 % de zéros, la médiane vaut 0 sur **71 % des séries du bas** et la somme du bas ne fait que **69 % des ventes**. Bottom-Up s'effondre (RMSSE du Total 2,21 contre 0,56 sans réconciliation pour Chronos-2 in-context), l'incohérence monte à 0,41-0,51 contre 0,07 pour ETS, et une partie du gain de MinT ne fait que corriger ce biais. | Décision de David : garder le run médiane comme analyse du piège, relancer M5 en moyenne (`m5_mean.yaml`, PR #20), quantiles gardés en cache. |
| 26/11 (PR #21) | Reproduction du papier Chronos-2 (§6.5) sur Tourism : son 15,2 % d'incohérence univariée est celui de la médiane. Avec la moyenne, Chronos-2 in-context descend de ~15 % à 6-7 %, **au niveau d'ETS (~8 %)**. | Noté : le constat « les TSFM sont 2 à 3 fois plus incohérents qu'ETS » est en grande partie un artefact de la médiane. |
| 27/11 (M5, moyenne) | La moyenne règle le piège pour Chronos-2 (grille 0,01-0,99) et TimesFM 3, pas pour TimesFM 2.5, Moirai 2 et Chronos-Bolt (grille 0,1-0,9 : somme du bas 12-16 % sous le Total). La queue exponentielle (`mean_tail`) corrige ces trois-là et nuit à TimesFM 3. | Règle fixée : `mean_tail` pour les grilles 0,1-0,9 trop basses, `mean` pour Chronos-2 et TimesFM 3 (PR #24). |
| 27/11 | **Constat : Tourism est resté en médiane.** Les sections 1 sexies à 1 nonies et les comparaisons Tourism / M5 mélangent deux règles. | Ce run : Tourism refait avec la même règle que M5. |

### 3. Ce que la médiane a pu fausser sur Tourism

Les conclusions suivantes de Tourism sont suspectes, parce qu'elles reposent sur des sommes de
prévisions du bas ou sur l'écart MASE / RMSSE :

- **Incohérence (H1)** : TSFM 12 à 20 % contre ~8 % pour ETS (sections 2, 1 sexies). PR #21
  suggère qu'en moyenne ils sont au niveau d'ETS ; le constat « plus stables dans le temps
  qu'ETS » est à revérifier (il n'a pas été retrouvé sur M5).
- **Coût de Bottom-Up pour les TSFM** (+3 à +4 % de MASE, section 1 octies) : une somme de
  médianes trop basse le gonfle mécaniquement.
- **MinT coûte +3 % de MASE aux TSFM et rien à ETS** (sections 1 septies, 1 octies) : MinT
  remonte les médianes du bas vers la moyenne, ce qui pénalise l'erreur absolue. Avec la
  moyenne, ce coût devrait se réduire ; le gain RMSSE de MinT aussi (−4,1 % → −1,8 % pour
  Chronos-Bolt en section 4).
- **Avance des TSFM sur ETS en MASE** (−5,4 % pour Chronos-2 in-context, −3,5 à −4,9 % pour les
  autres) : la médiane est l'optimum du MASE, la moyenne peut réduire cette avance (sur M5,
  elle passe de −8/−9 % à −3,5/−6 % pour trois modèles) et améliorer le RMSSE.

Ce qui ne dépend pas de la prévision ponctuelle reste valable : nettoyage des pics, choix des
12 origines, méthode des tests appariés, taille des groupes de Chronos-2 (les variantes
comparées partagent la même médiane), Top-Down à proportions historiques.

### 4. Le run préparé

| Config | Rôle | Coût |
|---|---|---|
| [`tourism_mean.yaml`](../../../configs/tourism_mean.yaml) | Les 7 TSFM nettoyés (`*_clip_mean`) sur les 12 origines, prévision = moyenne des quantiles (queues plates), résidus de backtest avec la même règle, quantiles gardés en cache. Naïf et ETS relus depuis le cache. Mêmes réconciliations (Top-Down compris) et tests appariés. | GPU, ~1 h 35 de calcul sur T4 (temps mesurés en médiane : TimesFM 2.5 ~57 min, TimesFM 3 ~22 min pour ses deux modes, Chronos-2 ~11 min, Moirai 2 et Chronos-Bolt ~3 min), ~1 h 50 avec l'installation |
| [`tourism_mean_tail.yaml`](../../../configs/tourism_mean_tail.yaml) | Règle finale, comme M5 : `mean_tail` pour TimesFM 2.5, Moirai 2 et Chronos-Bolt, `mean` pour les autres (option `point_override.models`). | CPU, quelques minutes depuis le cache |

Les caches médiane ne peuvent pas servir : ils datent d'avant la PR #20 et ne contiennent que
la prévision ponctuelle, pas les quantiles. Les variantes sans nettoyage ne sont pas refaites
(elles ne servaient qu'à mesurer l'effet du pic de 2013, qui ne dépend pas de la règle).

**À vérifier quand le run aura tourné** : (1) l'incohérence des TSFM tombe-t-elle au niveau
d'ETS pour les 7 modèles, et la somme du bas rejoint-elle le Total ? (2) le coût de Bottom-Up
et le coût en MASE de MinT pour les TSFM disparaissent-ils ? (3) l'avance des TSFM sur ETS en
MASE tient-elle, et devient-elle visible en RMSSE ? (4) le profil 2005-2013 / 2014-2016
change-t-il ? Les sections 1 sexies à 1 nonies resteront dans le rapport, marquées « médiane ».

## 1 terdecies. Les conclusions tiennent-elles si l'on respecte la dépendance entre séries ?

**Question.** Les tests des sections 1 quinquies à 1 undecies traitent les séries comme des
unités indépendantes : Wilcoxon sur les séries, bootstrap qui tire les séries une à une,
Friedman / Nemenyi / MCB avec une série par unité. Dans une hiérarchie, c'est faux : un agrégat
est la somme de ses enfants, et les séries d'un même État (d'un même magasin) ou d'un même motif
(d'un même rayon) partagent leurs chocs. Compter 555 ou 2 114 séries corrélées comme autant
d'observations indépendantes surestime l'information et donne des p-valeurs trop petites.
Quelles conclusions survivent quand on rééchantillonne des groupes entiers de séries ?

**Ce qui n'a pas besoin d'être corrigé.** Le Diebold-Mariano par blocs (dans le temps) moyenne
la différence de perte sur toutes les séries d'un niveau à chaque date : la dépendance entre
séries est à l'intérieur de chaque point, il reste valide tel quel. Ses verdicts (Chronos-2 bat
ETS en MASE dans le temps sur Tourism, p = 0,003 ; rien n'est établi dans le temps sur M5) ne
changent pas.

**Méthode.** `src/tsfm_hier/dependence.py`, `scripts/dependence_tests.py` (bloc `dependence:`
de `configs/tourism_tsfm_zoo.yaml` et `configs/m5_mean_tail.yaml`), calcul CPU dans le cloud
depuis le cache des prévisions, sans relancer de modèle. Chaque série reçoit deux étiquettes :

| | Sous-arbre géographique | Motif / rayon |
|---|---|---|
| Tourism | l'État (A à G), « Total » pour les 5 séries nationales | le motif (Hol, Vis, Bus, Oth), « All » pour les séries purement géographiques |
| M5 | le magasin (10), « CA* », « TX* », « WI* » pour les séries au niveau de l'État, « Total » | le rayon (7), « FOODS* » etc. pour les séries au niveau de la catégorie, « All » |

Trois bootstraps de l'écart relatif (ratio des métriques moyennes, ou des WRMSSE), 5 000
tirages, les périodes de test étant toujours rééchantillonnées en blocs entiers :

- **séries une à une** (`iid`) : le test existant, pour référence ;
- **sous-arbres en bloc** (`subtree`) : un État (un magasin) est tiré avec toutes ses séries,
  8 grappes sur Tourism, 14 sur M5 ;
- **sous-arbres et motifs en bloc** (`crossed`) : États et motifs (magasins et rayons) tirés
  indépendamment, une série entrant avec le produit des deux multiplicités (bootstrap « à deux
  facteurs croisés » d'Owen, 2007). Il autorise des chocs communs le long des deux dimensions
  de la hiérarchie groupée. C'est le plus prudent : avec 5 motifs seulement, il est plutôt
  conservateur.

p-valeurs ajustées par Holm dans chaque famille (une métrique x un schéma : 26 comparaisons
sur Tourism, 28 sur M5). On regarde l'ensemble des séries (« tout ») et le niveau du bas seul,
dont les séries ne sont pas des sommes les unes des autres. En plus : Friedman / Nemenyi / MCB
avec comme unités (a) les seules séries du bas, (b) les périodes de test.

Les prévisions sont relues depuis le cache Drive (reproduction des métriques du rapport à
10⁻¹³ près). Sur M5, les fichiers d'ETS et de Chronos-2 dépassent la limite du connecteur Drive
(entrée 23 du fichier des échecs) : ETS a été recalculé à l'identique sur CPU, Chronos-2
in-context en prévision ponctuelle seule (écart de MASE au run GPU < 3·10⁻⁷), donc sans
résidus : MinT n'est pas testé pour lui. Comme dans la section 1 undecies, la config M5 applique
la queue exponentielle à tous les TSFM, TimesFM 3 compris (effet < 0,2 % sur son WRMSSE).
Données : [`data/dependence/`](data/dependence/), figures :
[`figures/dependence/`](figures/dependence/).

### Tourism (12 origines, 2005-2016)

p-valeurs ajustées par Holm ; « bas » = Région x Motif, 304 séries.

| Comparaison | Métrique | Écart | Une à une | Sous-arbres | Croisé | Croisé, bas |
|---|---|---:|---:|---:|---:|---:|
| Chronos-2 in-context contre ETS | MASE | −5,4 % | < 0,001 | < 0,001 | **0,008** | < 0,001 |
| TimesFM 3 in-context contre ETS | MASE | −4,9 % | < 0,001 | < 0,001 | **0,022** | < 0,001 |
| TimesFM 2.5 contre ETS | MASE | −3,5 % | < 0,001 | 0,008 | 0,16 | < 0,001 |
| Moirai 2 contre ETS | MASE | −3,5 % | < 0,001 | 0,020 | 0,23 | < 0,001 |
| Chronos-2 in-context contre ETS | RMSSE | −1,0 % | 1 | 1 | 1 | 1 |
| Chronos-2 + MinT contre ETS + MinT | RMSSE | −1,4 %* | 0,008 | < 0,001 | 0,34 | 0,13 |
| Impact de MinT, ETS | RMSSE | −1,1 % | < 0,001 | < 0,001 | 0,38 | 1 |
| Impact de MinT, Chronos-2 in-context | RMSSE | −1,5 % | 0,014 | 0,029 | 0,38 | 0,38 |
| Impact de MinT, TimesFM 2.5 / Moirai 2 | RMSSE | −1,9 / −2,0 % | 0,008 / < 0,001 | 0,009 / 0,017 | 0,13 / 0,07 | 0,13 / 0,13 |
| Impact de MinT, ETS | MASE | +0,4 % | 0,28 | 0,28 | 0,84 | 0,73 |
| Impact de MinT, Chronos-2 in-context | MASE | +3,5 % | < 0,001 | < 0,001 | 0,12 | < 0,001 |
| Impact de MinT, TimesFM 3 in-context | MASE | +3,3 % | < 0,001 | < 0,001 | 0,23 | 0,008 |
| Impact de MinT, TimesFM 2.5 / Moirai 2 | MASE | +2,8 / +2,9 % | < 0,001 / 0,002 | 0,024 / 0,030 | 0,73 / 0,73 | 0,18 / 0,09 |

\* écart de RMSSE entre les deux modèles après MinT (0,689 contre 0,699, section 1 sexies) :
significatif entre séries tant qu'on ne tire pas les motifs en bloc, et pas établi dans le temps
(section 1 sexies).

Les p-valeurs brutes du bootstrap croisé pour l'impact de MinT sur le RMSSE sont de 0,02 (ETS,
Chronos-2) et de 0,003 à 0,006 (TimesFM 2.5, Moirai 2) : l'intervalle à 95 % exclut zéro pour
chaque modèle (figure `tourism/04`), c'est l'ajustement de Holm sur 26 tests qui fait passer
au-dessus de 0,05.

MCB : sur les 304 séries du bas, Chronos-2 et TimesFM 3 in-context sans réconciliation sont
seuls « aussi bons que le meilleur » en MASE ; Chronos-2 et TimesFM 3 in-context + MinT seuls
en RMSSE. Avec les 12 années comme unités, les quatre TSFM sans réconciliation sont à égalité en
MASE, et six configurations sur dix (dont ETS + MinT) en RMSSE : la distance critique est de
3,9 rangs.

![MASE contre ETS](figures/dependence/tourism/01_ecart_ets_mase.png)
![Impact de MinT sur le RMSSE](figures/dependence/tourism/04_impact_mint_rmsse.png)

### M5 (6 fenêtres de 28 jours)

p-valeurs ajustées par Holm ; « bas » = Magasin x Article, 1 400 séries.

| Comparaison | Métrique | Écart | Une à une | Sous-arbres | Croisé | Croisé, bas |
|---|---|---:|---:|---:|---:|---:|
| Chronos-2 in-context contre ETS | WRMSSE | −5,0 % | 0,058 | 0,030 | 0,88 | 1 |
| TimesFM 3 in-context contre ETS | WRMSSE | −6,9 % | 0,046 | 0,030 | 0,60 | 0,050 |
| TimesFM 2.5 contre ETS | WRMSSE | −8,1 % | < 0,001 | < 0,001 | 0,17 | 0,13 |
| Moirai 2 contre ETS | WRMSSE | −6,1 % | 0,10 | 0,11 | 0,88 | 0,17 |
| TimesFM 2.5 contre ETS | MASE | −6,4 % | < 0,001 | < 0,001 | **< 0,001** | < 0,001 |
| Chronos-2 in-context contre ETS | RMSSE | −2,3 % | < 0,001 | < 0,001 | **< 0,001** | 0,010 |
| Impact de WLS-struct, 5 modèles | WRMSSE | −0,7 à −2,2 % | ≥ 0,19 | ≥ 0,40 | 1 | 1 |
| Impact de MinT, ETS | WRMSSE | +0,3 % | 1 | 1 | 1 | 0,73 |
| Impact de MinT, TimesFM 2.5 | WRMSSE | +2,0 % | 0,65 | 0,46 | 1 | 0,19 |
| Impact de MinT, Moirai 2 | WRMSSE | +10,0 % | 0,88 | 0,91 | 1 | 0,010 |

Le WRMSSE donne l'essentiel du poids à quelques séries hautes (Total, États, catégories,
magasins) : avec 6 fenêtres et 14 grappes géographiques, ses intervalles sont larges dès qu'on
tire des grappes. Les métriques non pondérées (MASE, RMSSE), qui donnent le même poids aux
2 114 séries, restent significatives en croisé pour TimesFM 2.5 et Chronos-2.

MCB : avec les 6 fenêtres comme unités et le WRMSSE, tous les TSFM (avec ou sans WLS-struct)
sont « aussi bons que le meilleur », ETS et ETS + WLS-struct non (distance critique 5,5 rangs).
Sur les 1 400 séries du bas, TimesFM 2.5 est seul meilleur en MASE ; en RMSSE, Chronos-2
in-context et TimesFM 2.5 (avec ou sans WLS-struct) forment le groupe de tête.

![WRMSSE contre ETS](figures/dependence/m5/01_ecart_ets_wrmsse.png)
![Impact de WLS-struct sur le WRMSSE](figures/dependence/m5/03_impact_wls-struct_wrmsse.png)

### Lecture

1. **Chronos-2 > ETS en MASE (Tourism) tient** quel que soit le schéma, y compris en tirant
   États et motifs en bloc (p = 0,008), et elle tenait déjà dans le temps. C'est le résultat le
   plus solide du projet ; TimesFM 3 in-context l'accompagne (p = 0,022). L'avance de TimesFM
   2.5 et Moirai 2 (−3,5 %) ne tient plus sur l'ensemble des séries en croisé, seulement au
   niveau du bas.
2. **L'impact de MinT sur Tourism est fragile vis-à-vis de la dépendance.** Le gain en RMSSE
   (−1 à −2 %) et le coût en MASE des TSFM (+3 %) restent significatifs quand on tire les États
   en bloc, mais plus, après Holm, quand on tire aussi les motifs. Les intervalles croisés
   excluent zéro pour le RMSSE de chaque modèle, mais il ne faut plus présenter ces effets
   comme établis sans réserve. Le coût en MASE pour Chronos-2 et TimesFM 3 in-context reste
   établi au niveau du bas.
3. **« Les TSFM battent ETS en WRMSSE » (M5) ne tient pas** dès qu'on respecte la structure :
   en tirant les magasins en bloc, seuls TimesFM 2.5 (p < 0,001), Chronos-2 et TimesFM 3
   in-context (p = 0,03) restent significatifs, et plus aucun en croisé. Ce n'était pas établi
   dans le temps non plus. En MASE et RMSSE non pondérés, l'avance de TimesFM 2.5 et de Chronos-2
   sur ETS tient en croisé.
4. **Sur M5, aucune méthode de réconciliation n'a d'effet établi** : ni WLS-struct (−0,7 à
   −2,2 % de WRMSSE, aucun test significatif), ni MinT. La recommandation « WLS-struct » de la
   section 1 undecies doit être présentée comme une tendance, pas comme un gain démontré.
5. **Pour le preprint** : rapporter les tests dans le temps (DM par blocs) et le bootstrap par
   sous-arbres comme tests principaux, le bootstrap croisé comme borne prudente, et abandonner
   les tests où les séries sont des unités indépendantes (Wilcoxon sur toutes les séries,
   Nemenyi sur toutes les séries).

## 1 quaterdecies. TourismLarge en moyenne : ce qui change (12 origines)

Run de `configs/tourism_mean.yaml` sur T4 le 27/11 (89 min de calcul pour les 7 modèles de
fondation, conforme à l'estimation), puis `configs/tourism_mean_tail.yaml` depuis le cache
(**règle finale**, la même que sur M5 : moyenne des quantiles, avec queue exponentielle pour
TimesFM 2.5, Moirai 2 et Chronos-Bolt). Tout le reste est identique aux campagnes médiane
(sections 1 sexies et 1 septies) : 12 années de test, pics nettoyés, mêmes réconciliations.
Données : [`data/mean/`](data/mean/) et [`data/mean_tail/`](data/mean_tail/) ; tableau de
synthèse : [`data/mean_tail/median_vs_mean_summary.csv`](data/mean_tail/median_vs_mean_summary.csv) ;
figures : [`scripts/plot_tourism_mean.py`](../../../scripts/plot_tourism_mean.py).

### 1. Incohérence : les modèles de fondation deviennent plus cohérents qu'ETS

![Incohérence médiane contre moyenne](figures/tourism_mean/01_incoherence_mediane_moyenne.png)

Avec la médiane, les TSFM s'écartaient de la somme de leurs prévisions du bas de 12,5 à 14,9 %
(ETS : 9,5 %). Avec la moyenne, **ils tombent à 4,9-7,8 %, tous sous ETS**. Chronos-2
in-context est le plus cohérent (4,9 %). Au niveau du Total, l'écart passe de 8-10 % à
1,5-5 % (ETS : 2,7 %). **Le constat « les TSFM sont 2 à 3 fois plus incohérents qu'ETS »
(sections 2 et 1 sexies) était un artefact de la médiane** ; il s'inverse. Sur M5, ETS restait
le moins incohérent : la conclusion dépend du jeu de données.

![Incohérence par année, moyenne](figures/tourism_mean/09_incoherence_par_annee.png)

Par année (ajout du 27/11 au soir, `scripts/plot_incoherence_by_year.py`) : Chronos-2
in-context est le moins incohérent chaque année (4,1 à 6,4 %). Les TSFM varient peu d'une année
à l'autre (écart-type 0,4 à 1,0 point) ; ETS varie davantage (4,9 points), surtout à cause de
2005 (24,9 %), l'année au plus court historique (84 mois). Toutes les courbes remontent en
2015-2016.

### 2. Bottom-Up ne coûte plus rien à Chronos-2 et TimesFM 3

![Impact de Bottom-Up sur le Total](figures/tourism_mean/02_impact_bu_total_rmsse.png)

Sur le Total, Bottom-Up dégradait le RMSSE de 47 à 69 % pour tous les TSFM. Avec la moyenne :
+7,8 % pour Chronos-2 in-context et +10,2 % pour TimesFM 3 in-context, **mieux qu'ETS
(+14,5 %)**. Les modèles à grille 0,1-0,9 restent à +19 à +34 % même avec la queue corrigée :
leur somme du bas est encore trop basse. Sur l'ensemble des niveaux, Bottom-Up devient neutre
pour Chronos-2 in-context (−0,1 % de MASE, +0,1 % de RMSSE, au lieu de +4,2 %).

### 3. MinT n'apporte presque plus rien aux modèles de fondation

![Impact de MinT sur le RMSSE](figures/tourism_mean/03_impact_mint_rmsse.png)

![Impact de MinT sur le MASE](figures/tourism_mean/04_impact_mint_mase.png)

| Modèle | MinT, RMSSE (médiane → moyenne) | MinT, MASE (médiane → moyenne) |
|---|---|---|
| ETS (inchangé) | −1,1 % | +0,4 % |
| Chronos-2 in-context | −1,5 % → **−0,1 %** | +3,5 % → **+0,8 %** |
| TimesFM 3 in-context | −1,0 % → −0,2 % | +3,3 % → +1,6 % |
| Chronos-2 | −1,6 % → −0,5 % | +3,1 % → +0,4 % |
| TimesFM 3 | −1,5 % → −0,5 % | +2,9 % → +1,2 % |
| TimesFM 2.5 | −1,9 % → −0,8 % | +2,8 % → +1,0 % |
| Moirai 2 | −2,0 % → −0,5 % | +2,9 % → +0,8 % |
| Chronos-Bolt | −3,2 % → −2,4 % | +2,7 % → −1,1 % |

Le paradoxe « MinT améliore le RMSSE mais coûte 3 % de MASE aux TSFM » venait surtout de la
médiane : MinT remontait des médianes trop basses vers la moyenne. Une fois la moyenne prise,
**son gain en RMSSE devient inférieur à celui qu'il apporte à ETS** (−0,1 à −0,8 % contre
−1,1 %, sauf Chronos-Bolt) et son coût en MASE se réduit à +0,4-1,6 %. Tests dans le temps
(DM par blocs, Holm) : pour Chronos-2 in-context, −0,08 % de RMSSE (p = 0,02, effet minuscule)
et +0,8 % de MASE (p = 0,03) ; pour TimesFM 3 in-context, +1,6 % de MASE (p < 0,001).

### 4. Précision face à ETS : l'avance passe du MASE au RMSSE

![Écart à ETS en MASE](figures/tourism_mean/05_ecart_ets_mase.png)

![Écart à ETS en RMSSE](figures/tourism_mean/06_ecart_ets_rmsse.png)

La médiane est l'optimum de l'erreur absolue, la moyenne celui de l'erreur quadratique.
Passer à la moyenne augmente le MASE des TSFM de 1 à 4 % et baisse leur RMSSE de 1 à 2 % ;
ETS ne change pas. Résultat, toutes séries, 12 années, tests après Holm :

| Modèle (règle finale) | MASE vs ETS | RMSSE vs ETS | Dans le temps (DM par blocs) |
|---|---|---|---|
| Chronos-2 in-context | −2,2 % (médiane : −5,5 %) | **−2,9 %** (médiane : −1,0 %) | significatif pour les deux (p < 0,001) |
| TimesFM 3 in-context | **−3,2 %** (médiane : −4,8 %) | −2,4 % (médiane : −1,0 %) | MASE seulement (p < 0,001) |
| TimesFM 2.5 | −1,3 % (médiane : −3,5 %) | −0,9 % (médiane : +0,4 %) | non |
| Moirai 2 | −1,5 % (médiane : −3,5 %) | −1,2 % (médiane : +1,0 %) | non |
| Chronos-Bolt | +4,5 % (médiane : +0,1 %) | +3,4 % (médiane : +4,7 %) | ETS meilleur (p = 0,01 et 0,04) |

Avec MinT des deux côtés, Chronos-2 in-context bat ETS de 1,8 % en MASE et de 2,0 % en RMSSE,
**significatif dans le temps pour les deux** (p < 0,001 et p = 0,009). En médiane, l'écart en
RMSSE (0,689 contre 0,699) n'était pas établi dans le temps. Meilleur RMSSE de la campagne :
Chronos-2 in-context, avec ou sans MinT (0,685-0,686 contre 0,698 pour ETS + MinT) ; meilleur
MASE : TimesFM 3 in-context sans réconciliation (0,740 contre 0,765 pour ETS).

### 5. Le profil 2014-2016 s'aplatit

![Écart à ETS par année, MASE](figures/tourism_mean/07_ecart_ets_par_annee_mase.png)

![Écart à ETS par année, RMSSE](figures/tourism_mean/08_ecart_ets_par_annee_rmsse.png)

En médiane, l'avance de Chronos-2 in-context sur ETS passait de −5 à −10 % de MASE sur
2005-2013 à presque rien sur 2014-2016, et il était **moins bon** qu'ETS en RMSSE sur
2014-2016 (+1,2 à +2,6 %). En moyenne, il bat ETS **chaque année et dans les deux métriques** :
−1,1 à −3,3 % de MASE, −1,6 à −4,5 % de RMSSE, avec seulement un léger creux en 2013-2014. La
grande avance de 2005-2013 en MASE tenait en partie à la médiane ; la « disparition » sur
2014-2016 (entrée 10 des échecs) est beaucoup moins nette, ce qui affaiblit l'hypothèse d'une
fuite des années récentes dans le pré-entraînement sans l'écarter.

### 6. La queue corrigée sur Tourism : plus cohérent, pas plus précis

Pour TimesFM 2.5, Moirai 2 et Chronos-Bolt, la queue exponentielle baisse l'incohérence (Moirai
8,5 → 6,8 %, TimesFM 2.5 8,9 → 7,8 %) et le coût de Bottom-Up sur le Total, mais augmente leur
MASE de 1 à 2 % sans gagner en RMSSE. Sur M5 (ventes intermittentes, queue lourde), elle était
nécessaire ; sur Tourism, elle ne l'est pas. On la garde pour appliquer une seule règle aux deux
jeux, et le choix est discuté comme une limite.

### Lecture

1. **H1 (cohérence)** : en moyenne, les modèles de fondation zero-shot sont **plus cohérents**
   qu'ETS sur Tourism (4,9-7,8 % contre 9,5 %), moins sur M5. Ils ne sont cohérents nulle part
   par construction.
2. **H2 (apport de la réconciliation)** : sur Tourism, une fois la médiane retirée, MinT
   n'apporte presque plus rien aux TSFM (moins qu'à ETS) et Bottom-Up ne coûte plus rien aux
   deux meilleurs. Cohérent avec M5, où MinT était neutre. **La réconciliation a posteriori
   corrigeait surtout le biais de la médiane.**
3. **Précision** : Chronos-2 in-context reste devant ETS dans le temps, et désormais aussi en
   RMSSE ; l'avance est plus petite (2-3 %) mais plus régulière.
4. Les sections 1 sexies à 1 nonies restent comme résultats « médiane » ; ce sont les chiffres
   ci-dessus qui vont dans le preprint. Les tests par sous-arbres sont refaits en moyenne dans
   la section 1 quindecies.

## 1 quindecies. Tests par sous-arbres refaits en moyenne (Tourism, 12 origines)

**Question.** La section 1 terdecies a vérifié, sur les runs **médiane**, quelles conclusions
tiennent quand on tire des sous-arbres entiers au lieu de séries une à une. Le run Tourism en
moyenne (section 1 quaterdecies) a changé plusieurs conclusions : lesquelles tiennent face à la
dépendance entre séries ?

**Méthode.** Exactement celle de la section 1 terdecies (`scripts/dependence_tests.py`, bloc
`dependence:` ajouté à [`configs/tourism_mean_tail.yaml`](../../../configs/tourism_mean_tail.yaml)) :
bootstrap séries une à une, par États en bloc, et États x motifs croisés, 5 000 tirages, années de
test toujours tirées en bloc, Holm sur 28 tests par métrique et par schéma (14 comparaisons x
{toutes séries, bas}). Règle finale de prévision ponctuelle : moyenne des quantiles, queue
exponentielle pour TimesFM 2.5 et Moirai 2. Prévisions relues depuis le cache Drive (60 fichiers,
calcul CPU de 25 s) ; les écarts retrouvent ceux de la section 1 quaterdecies (Chronos-2
in-context −2,24 % de MASE et −2,94 % de RMSSE contre ETS). Comparaison ajoutée : TimesFM 3 contre
Chronos-2 in-context. Données : [`data/dependence/tourism_mean/`](data/dependence/tourism_mean/),
figures : [`figures/dependence/tourism_mean/`](figures/dependence/tourism_mean/)
(`scripts/plot_dependence.py --dataset tourism_mean`).

### Résultats (p-valeurs ajustées par Holm ; « bas » = Région x Motif, 304 séries)

| Comparaison | Métrique | Écart | Une à une | Sous-arbres | Croisé | Croisé, bas | Médiane : croisé |
|---|---|---:|---:|---:|---:|---:|---:|
| Chronos-2 in-context contre ETS | MASE | −2,2 % | < 0,001 | < 0,001 | 0,13 | 1 | **0,008** |
| Chronos-2 in-context contre ETS | RMSSE | −2,9 % | < 0,001 | < 0,001 | **< 0,001** | **0,029** | 1 |
| TimesFM 3 in-context contre ETS | MASE | −3,2 % | < 0,001 | < 0,001 | **0,011** | **0,011** | **0,022** |
| TimesFM 3 in-context contre ETS | RMSSE | −2,4 % | < 0,001 | < 0,001 | **0,029** | 0,070 | – |
| TimesFM 2.5 contre ETS | MASE | −1,3 % | 0,014 | 0,16 | 1 | 1 | 0,16 |
| Moirai 2 contre ETS | MASE | −1,5 % | 0,013 | 0,077 | 1 | 0,50 | 0,23 |
| TimesFM 2.5 / Moirai 2 contre ETS | RMSSE | −0,9 / −1,2 % | 0,09 / 0,07 | 0,85 / 0,29 | 1 / 1 | 1 / 1 | – |
| Chronos-2 + MinT contre ETS + MinT | MASE | −1,8 % | < 0,001 | < 0,001 | **0,011** | 0,16 | – |
| Chronos-2 + MinT contre ETS + MinT | RMSSE | −2,0 % | < 0,001 | < 0,001 | **< 0,001** | **< 0,001** | 0,34 |
| TimesFM 3 + MinT contre ETS + MinT | MASE / RMSSE | −2,0 / −1,5 % | < 0,001 / 0,007 | < 0,001 / 0,054 | 0,34 / 0,48 | **0,011 / 0,010** | – |
| Impact de MinT, ETS | RMSSE | −1,1 % | < 0,001 | < 0,001 | 0,42 | 1 | 0,38 |
| Impact de MinT, Chronos-2 in-context | RMSSE | −0,1 % | 1 | 1 | 1 | 1 | 0,38 |
| Impact de MinT, TimesFM 3 / 2.5 / Moirai 2 | RMSSE | −0,2 / −0,8 / −0,5 % | ≥ 0,03 | ≥ 0,14 | 1 | 1 | – |
| Impact de MinT, Chronos-2 in-context | MASE | +0,8 % | < 0,001 | 0,014 | 1 | 1 | 0,12 |
| Impact de MinT, TimesFM 3 in-context | MASE | +1,6 % | < 0,001 | < 0,001 | 1 | 0,12 | 0,23 |
| Impact de MinT, TimesFM 2.5 / Moirai 2 | MASE | +1,0 / +0,8 % | 0,024 / 0,022 | 0,16 / 0,16 | 1 / 1 | 1 / 1 | 0,73 |
| TimesFM 3 contre Chronos-2 in-context | MASE / RMSSE | −1,0 / +0,6 % | 0,024 / 0,48 | 0,16 / 1 | 1 / 1 | 1 / 1 | – |

La dernière colonne rappelle la p-valeur croisée (toutes séries) de la même comparaison en
médiane (section 1 terdecies) ; « – » : comparaison absente ou d'une autre ampleur en médiane.
En croisé, la p-valeur brute de Chronos-2 contre ETS en MASE est 0,006 et son intervalle à 95 %
[−3,9 % ; −0,8 %] exclut zéro : c'est l'ajustement de Holm sur 28 tests qui la fait passer
au-dessus de 0,05. Le test dans le temps (DM par blocs, section 1 quaterdecies) reste
significatif pour les deux métriques.

![MASE contre ETS](figures/dependence/tourism_mean/01_ecart_ets_mase.png)

![RMSSE contre ETS](figures/dependence/tourism_mean/02_ecart_ets_rmsse.png)

![RMSSE contre ETS + MinT](figures/dependence/tourism_mean/04_ecart_ets_mint_rmsse.png)

![Impact de MinT sur le RMSSE](figures/dependence/tourism_mean/06_impact_mint_rmsse.png)

**MCB.** Sur les 304 séries du bas : en MASE, TimesFM 3 in-context sans réconciliation est seul
« aussi bon que le meilleur » (en médiane : Chronos-2 et TimesFM 3) ; en RMSSE, Chronos-2
in-context avec ou sans MinT et TimesFM 3 in-context. Avec les 12 années comme unités (distance
critique 3,9 rangs) : en MASE, les quatre TSFM sans réconciliation et Chronos-2 / TimesFM 3 +
MinT ; en RMSSE, Chronos-2 et TimesFM 3 avec ou sans MinT, TimesFM 2.5 + MinT et Moirai 2 +
MinT. **ETS, avec ou sans MinT, n'est dans le groupe de tête pour aucune métrique** (en médiane,
ETS + MinT y était en RMSSE).

### Lecture

1. **Le résultat robuste change de métrique.** En médiane, c'était « Chronos-2 > ETS en MASE »
   (p = 0,008 en croisé). En moyenne, c'est **« Chronos-2 in-context > ETS en RMSSE »** qui tient
   partout : dans le temps, par sous-arbres, en croisé (p < 0,001) et au niveau du bas en croisé
   (p = 0,029). L'avance en MASE (−2,2 %) tient dans le temps et par sous-arbres, plus en croisé
   après Holm. Cohérent avec la théorie : la moyenne vise l'erreur quadratique.
2. **TimesFM 3 in-context est le plus régulier entre séries** : il bat ETS en croisé dans les
   deux métriques (MASE p = 0,011, RMSSE p = 0,029) ; dans le temps, seulement en MASE (DM par
   blocs, section 1 quaterdecies). Chronos-2 in-context est donc le seul à battre ETS en RMSSE
   à la fois dans le temps et en croisé. La différence avec Chronos-2 in-context n'est établie par
   aucun schéma : les deux in-context sont à égalité.
3. **Avec MinT des deux côtés**, Chronos-2 in-context bat ETS en croisé en MASE (p = 0,011) et
   en RMSSE (p < 0,001). C'est la comparaison « pratique » (chaque modèle avec la meilleure
   réconciliation) et elle devient solide, alors qu'en médiane l'écart de RMSSE n'était établi
   ni dans le temps ni en croisé.
4. **TimesFM 2.5 et Moirai 2 ne battent ETS sous aucun schéma prudent** (au mieux une à une) :
   leur avance de 1 à 1,5 % ne se distingue pas du bruit.
5. **MinT n'a plus aucun effet établi sur les modèles de fondation.** Son gain en RMSSE
   (−0,1 à −0,8 %) n'est significatif sous aucun schéma, pas même par sous-arbres ; son coût en
   MASE (+0,8 % et +1,6 % pour les deux in-context) tient par sous-arbres seulement. Pour ETS, le
   gain de −1,1 % de RMSSE tient par sous-arbres, pas en croisé, comme en médiane.
6. **Pour le preprint** : ces chiffres remplacent ceux de la section 1 terdecies pour Tourism
   (la section 1 terdecies reste valable pour M5, déjà en moyenne). Formulation proposée : « les
   deux modèles in-context battent ETS sur Tourism, de 2 à 3 %, de façon robuste à la dépendance
   entre séries en RMSSE ; la réconciliation a posteriori n'a pas d'effet établi sur eux ».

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
| **H1** — les TSFM sont incohérents, d'une ampleur comparable à ETS | **Incohérents : oui. Comparables : non, 2 à 3 fois plus.** | Section 2. Cause identifiée : prévision médiane sur séries asymétriques. L'in-context ne corrige pas. Sur 12 origines, tous les TSFM (Chronos-2, TimesFM, Moirai) sont 1,3 à 1,6 fois plus incohérents qu'ETS. |
| **H2** — MinT améliore toujours les TSFM, mais moins qu'ETS | **Rejetée telle quelle.** En RMSSE, le gain est *plus grand* pour Chronos (−4,1 % contre −1,3 %) ; en MASE il est *négatif* (+1,3 %). | Une fois la médiane remplacée par la moyenne, le gain RMSSE de MinT sur Chronos (−1,8 %) se rapproche de celui d'ETS. Sur Chronos-2 in-context (4 origines) : RMSSE meilleur aux 4 origines (−0,9 à −3,8 %), MASE meilleur 1 fois sur 4. Sur 12 origines (nettoyés) : gain RMSSE de MinT significatif pour C2 (−1,5 %) comme pour ETS (−1,1 %), MASE dégradé significativement pour C2 (+3,5 %) seulement. Même effet sur TimesFM 2.5, TimesFM 3 et Moirai 2 (section 1 septies) : RMSSE −1 à −2 %, MASE +2,8 à +3,3 %. |
| **H3** — le gain se concentre aux niveaux bas | **Plutôt rejetée.** | Le gain le plus net est aux niveaux intermédiaires et croisés (État, Zone, Région, État × Motif). Au bas, MinT améliore le RMSSE mais dégrade le MASE. Au total, l'effet est instable, souvent négatif. Confirmé sur 12 origines : MinT dégrade le niveau Pays de 2 à 5 % pour C2 comme pour ETS. |
| **H4** — la réconciliation probabiliste améliore le CRPS | **Non testée.** | Le pipeline n'enregistre pas encore de quantiles ni de CRPS. |

**Question centrale (mise à jour 12 origines, section 1 sexies).** Sur 2005-2016, Chronos-2
in-context nettoyé est significativement le meilleur en MASE et in-context + MinT le meilleur
en RMSSE : la réconciliation garde un gain significatif en RMSSE par-dessus l'in-context.
L'avance sur ETS nettoyé est nette sur les années à historique court, faible sur 2014-2016.

**Question centrale (mise à jour après nettoyage, section 1 ter).** Avec un contexte nettoyé
des pics isolés, Chronos-2 in-context est le meilleur modèle en MASE aux 4 origines et
in-context + MinT le meilleur en RMSSE aux 4 origines : l'in-context ne rend pas la
réconciliation inutile, il en devient la meilleure base. Sans nettoyage (ci-dessous), la
conclusion était plus pessimiste.

*Sans nettoyage :* sur 4 origines, Chronos-2 in-context **ne remplace pas** la
réconciliation. Il est le meilleur en MASE 3 années sur 4, mais une seule anomalie dans
l'historique suffit à le faire passer derrière Chronos-2 série par série + MinT, et il reste
moins bon en RMSSE. Ses prévisions sont nettement incohérentes. La meilleure option
mesurée est **in-context + réconciliation** (MinT pour le RMSSE, WLS-var pour un compromis
MASE / RMSSE) : la réconciliation reste utile une fois l'in-context utilisé.

## 6. Prochaines étapes proposées

1. ~~Chronos-2 sur les 4 origines~~ : fait (section 1 bis).
2. ~~Robustesse aux anomalies~~ : fait (sections 1 ter et 1 quater). Reste à tester la
   sensibilité au seuil k (3, 5, 8).
3. **Enregistrer les quantiles** des TSFM (et pas seulement q0,5) : permet le CRPS (H4),
   la moyenne comme prévision ponctuelle, et la réconciliation probabiliste.
4. **Ajouter une option `point: median | mean`** aux forecasters Chronos et refaire les
   deux campagnes avec la moyenne : c'est la comparaison équitable avec ETS pour H1 et H2.
5. ~~Tests appariés~~ : fait (section 1 quinquies). ~~12 origines~~ : fait (section 1 sexies).
   Reste à départager « historique court » et « contamination » pour les années anciennes,
   par exemple en tronquant le contexte de Chronos-2 aux 84 derniers mois à toutes les
   origines, ou en vérifiant les corpus de pré-entraînement.
6. ~~TimesFM, Moirai, Top-Down~~ : fait (section 1 septies). Reste à essayer Top-Down le
   long de l'arbre par motif (`td_levels`), puis passer à M5.
