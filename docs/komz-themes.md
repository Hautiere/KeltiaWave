# Thèmes Komz

Les enrichissements gallois décrits ci-dessous ont ensuite été livrés sur staging
et production : voir la [livraison OVH du 7 décembre 2026](deployment-2026-12-07-tools-welsh.md).

## Enrichissement gallois local — 7 décembre 2026

Les 1 300 références Common Voice galloises de la base Docker locale ont maintenant
une traduction française, une traduction anglaise et un sous-domaine proposé.
134 thèmes ont été corrigés, ainsi que les domaines des 134 audios associés ;
les fichiers audio, les textes gallois et les niveaux n'ont pas été modifiés.
Les thèmes ne contiennent donc plus exactement 100 phrases chacun.
Cette opération n'a pas été appliquée sur OVH.

Les traductions proviennent de brouillons Google Translate via son interface
publique, avec des corrections ponctuelles. Le classement combine des règles
lexicales et des propositions éditoriales. Il reste à relire : sept phrases
ambiguës portent `needs_linguistic_review` dans le paquet local ; ces statuts
ne sont pas stockés dans la base et ne constituent pas une validation éditoriale.
Les phrases sources sont conservées même lorsqu'elles semblent contenir une faute.

Préparation : `scripts/corpus/prepare_welsh_enrichment.py`, manifest initial
`../datasets/exports/common_voice_cy_1300.json`, traductions et corrections dans
`output/corpus/`, paquet final `welsh-enrichment-complete.json`.
L'importeur `backend/scripts/enrich_welsh_references.py` simule par défaut,
vérifie les textes, langues, sources, thèmes initiaux et la taxonomie
`backend/app/phrase_subdomains.json`. Il refuse d'écraser une traduction ou un
sous-domaine différent, puis applique la transaction avec contrôle de concurrence.
`--apply` exige un nouveau fichier snapshot. Une sauvegarde PostgreSQL complète
et le snapshot des changements sont conservés hors Git, dans
`/private/tmp/kw-welsh-enrichment-backups/2026-12-07/`.
La seconde simulation locale ne propose aucun changement.

Speak (`/lire`) et Listen (`/`) affichent ces traductions selon la langue de
l'interface ou le choix de traduction. Pour le corpus gallois, Histoire et
patrimoine propose « Langue galloise ». Culture propose aussi « Musique & arts »
et « Spectacles & cinéma ».

### Traductions bretonnes du lot gallois

Les 1 300 phrases ont également reçu une `traduction_br` dans la base locale.
Le paquet `output/corpus/welsh-enrichment-with-breton.json` conserve les brouillons
Google Translate directement du gallois vers le breton, avec quelques corrections
ponctuelles (`welsh-breton-corrections.json`). Toutes ces traductions restent à
relire. Elles permettent une comparaison de phrases, sans constituer une analyse
étymologique des mots proches. Le texte gallois et les traductions françaises et
anglaises restent identiques. Les empreintes des 16 tables, après exclusion du
seul nouveau champ breton, sont identiques avant/après cette importation locale.

Dans Speak et Listen, choisir « Brezhoneg » dans le menu des traductions,
ou utiliser `?audioLang=cy&lang=br`. Le gallois reste affiché au-dessus du breton.
Une mention localisée signale les propositions automatiques à relire.
Le champ est aussi disponible dans l'API, l'administration et les exports/imports
de corpus ; les anciennes archives sans ce champ restent importables.
La colonne nullable est ajoutée au démarrage par `ensure_phrase_columns()`.
La sauvegarde `before-breton.dump` et le snapshot `breton-changes.json` sont dans
le même dossier privé de sauvegarde que l'enrichissement français/anglais.
Aucun déploiement OVH n'a été effectué pour cet ajout.

## Parcours Komz et Listen

- **Komz** : choisir un thème et une phrase, enregistrer sa voix, puis demander le score expérimental. La voix de référence devient accessible sous le score, avec un titre et un texte expliquant comment comparer la prononciation, le rythme et les pauses.
- **Listen** : choisir l'image d'un domaine, consulter ses phrases validées et écouter la voix de référence. Le lien « Répéter et comparer » apparaît pour la phrase après cette écoute et ouvre directement Komz.

Les deux parcours utilisent le même corpus de phrases et d'audios approuvés. Les phrases sans audio approuvé peuvent être affichées dans Komz sur demande, mais ne figurent pas dans la liste des voix de Listen.

### Filtres Listen

La page d'un domaine propose les niveaux Toutes, A1, A2, B1 et B2, un sous-domaine et une recherche textuelle combinables. Les compteurs portent sur les phrases distinctes ayant un audio approuvé. La taxonomie des sous-domaines est définie dans `apps/corpus/src/app/core/subdomains.ts` ; le champ `Phrase.subdomain` est facultatif et peut être renseigné par l'API de création ou de mise à jour.

La liste Komz reprend les mêmes sous-domaines, leurs compteurs et le choix « Non classées ». Ses compteurs tiennent compte du réglage « Inclure les phrases sans audio ». Le niveau et le sous-domaine se combinent pour filtrer les phrases à pratiquer.

Un préclassement lexical prudent a été appliqué à la base **locale** : 258 des 555 phrases distinctes avec audio approuvé ont un sous-domaine proposé. Les 297 autres restent accessibles via « Non classées » ; 52 ont plusieurs correspondances possibles et 245 n'ont pas de correspondance suffisante. Le fichier `../datasets/exports/library_subdomains_proposed.csv` garde les propositions et leur statut pour relecture. Le script `backend/scripts/apply_subdomain_proposals.py` n'écrase jamais un sous-domaine existant et vérifie l'identifiant, le texte et le thème avant la mise à jour. Un sous-domaine encore vide apparaît avec le compteur 0 et un message explicite quand on le choisit. Aucun tag transversal n'a été appliqué.

Les 13 thèmes éditoriaux affichés par Corpus/Komz sont définis dans
`apps/corpus/src/app/core/domains.ts`. Les nouvelles phrases utilisent ces valeurs :

| Valeur | Libellé français |
| --- | --- |
| `rencontres` | Se présenter et se rencontrer |
| `maison-quotidien` | Maison et vie quotidienne |
| `famille-relations` | Famille et relations |
| `alimentation-achats` | Manger, cuisiner et acheter |
| `deplacements` | Se déplacer |
| `travail-etudes` | Travail et études |
| `sante-bien-etre` | Santé et bien-être |
| `nature-meteo` | Nature et météo |
| `loisirs-sport` | Loisirs et sport |
| `culture-fetes` | Culture et fêtes |
| `histoire-patrimoine` | Histoire et patrimoine |
| `demarches-services` | Démarches et services |
| `numerique-technologies` | Numérique et technologies |

Les anciennes valeurs restent stockées et sont rapprochées de ces thèmes dans
les libellés et filtres de l'interface. Par exemple, `cuisine` apparaît sous
« Manger, cuisiner et acheter » et `education` sous « Travail et études ».
`vie-quotidienne` reste dans « Maison et vie quotidienne » ; les présentations
ne peuvent être séparées de cet ancien groupe sans relecture phrase par phrase.
De même, `culture-patrimoine` est provisoirement associé à « Histoire et
patrimoine ». Les données ne sont pas modifiées par ce changement d'interface.

« Non classé » reste une catégorie de travail dans les fichiers source, mais
pas un choix de thème pour les nouvelles phrases. Le classement Common Voice
et les votes audio ne valident pas le thème éditorial d'une phrase.

## Simulation du reclassement Common Voice

Depuis la racine du projet :

```sh
python3 scripts/corpus/preview_theme_migration.py
```

Le résultat `../datasets/exports/preview_themes_komz.csv` ne modifie ni le
CSV source ni Komz. `correspondance_directe` indique une ancienne catégorie
qui se rattache clairement à un nouveau thème ; `a_relire` signale un choix
éditorial encore nécessaire. Les lignes « Vie quotidienne » reçoivent une
proposition `maison-quotidien`, mais certaines relèvent de `rencontres`, des
achats ou des déplacements. « Culture & patrimoine » et « Non classé » sont
également à relire.

Le lot de 50 phrases sélectionnées est annoté séparément dans
`../datasets/exports/selection_50_vie_quotidienne_komz_themes_proposes.csv`.
Ses thèmes sont des propositions éditoriales, pas des catégories validées.

## Premier lot local de 50 phrases

Le fichier `../datasets/exports/selection_50_vie_quotidienne_komz_themes_proposes.csv`
contient une traduction française, un niveau A1 ou A2 et un thème proposé
pour chaque phrase. Les colonnes `traduction_statut`, `niveau_statut` et
`decision` indiquent que ces choix restent à relire par un responsable
éditorial. Le backend ne stocke pas ces trois statuts : ils restent dans le CSV.

Le script `backend/scripts/import_selected_phrases.py` simule par défaut,
vérifie les 13 thèmes et les niveaux A1 à C2, et crée uniquement les phrases
absentes. Il ne modifie pas les phrases déjà présentes et n'importe pas les
audios. Le premier lot de 50 phrases a été ajouté à la base Docker **locale**
le 30 septembre 2026, puis vérifié via l'API (50 phrases et métadonnées
conformes au CSV). Aucune importation en staging ou production n'a été faite.

## Audios Common Voice du premier lot

Le champ `best_audio_filename` du CSV désigne un MP3 sélectionné pour chacune
des 50 phrases. Le script `backend/scripts/import_selected_common_voice_audios.py`
vérifie les correspondances avec les phrases existantes et les fichiers MP3,
puis simule l'import par défaut. Son option `--apply` associe les fichiers aux
phrases, avec `origin=dataset`, `phrase_source=common-voice` et `status=pending`.
Il n'ajoute aucune validation KeltiaWave : les votes Common Voice ne sont pas
une validation interne.

Les 50 audios ont été importés dans la base et le stockage Docker **locaux** le
1er octobre 2026. Vérification : 50 audios pour 50 phrases distinctes, 50 fichiers
présents, 50 statuts `pending`, lecture MP3 via l'API réussie. Une seconde
simulation indique zéro nouvel audio à créer. Aucun import en staging ou
production n'a été fait.

## Nouvelle interface web

La navigation par cartes de sous-domaines, ses filtres combinés et le retour
immédiat à la vue classique sont décrits dans [Komz : interface et retour
arrière](komz-interface.md). Les compteurs restent liés aux données du corpus ;
les phrases sans sous-domaine ou niveau restent accessibles.

## Lot gallois local : 100 références par thème

Listen et Speak/Komz partagent désormais un corpus audio sélectionnable avec
les boutons **Brezhoneg** et **Cymraeg**, indépendamment de la langue de
l’interface. `?audioLang=cy` ouvre directement le corpus gallois ; ce choix est
mémorisé dans le navigateur. Le lien Listen → Speak transmet aussi la langue.
La reconnaissance des mots dans Speak utilise Vosk pour le breton et W2V pour
le gallois ; les scores restent expérimentaux.

Préparation reproductible depuis la racine du dépôt :

```sh
python3 scripts/corpus/prepare_welsh_100.py --per-theme 100 \
  --preserve ../datasets/exports/common_voice_cy_100.json \
  --output ../datasets/exports/common_voice_cy_1300.zip
```

Source : `../datasets/cy`. Sorties :
`../datasets/exports/common_voice_cy_1300.{json,zip}`. La sélection porte sur
1 300 phrases distinctes, exactement 100 dans chacun des 13 thèmes. Le manifeste
initial de 100 phrases au total est conservé pour maintenir leurs thèmes et
références sans doublon. Les catégories ayant le moins de candidats sont servies
en premier afin que les correspondances multiples n’épuisent pas leur sélection.
Les correspondances lexicales galloises proposent les thèmes ;
elles restent à relire. Des mots ambigus et des listes de vocabulaire sont
écartés. Parmi les enregistrements validés admissibles (langue `cy`, au moins
2 votes positifs, aucun vote négatif, durée de 0,5 à 20 secondes), le meilleur
est choisi par votes positifs décroissants, puis nom de fichier. Les phrases
sont ensuite classées par votes dans chaque thème, avec départage déterministe.
Les votes, l’identifiant Common Voice, la durée et le SHA-256 sont conservés dans
le manifeste. Traductions et niveaux CECRL restent vides.

Import dans l’environnement backend configuré :

```sh
python -m scripts.import_welsh_references /chemin/common_voice_cy_1300.zip --expected-count 1300
python -m scripts.import_welsh_references /chemin/common_voice_cy_1300.zip --expected-count 1300 --apply
```

La première commande simule. La seconde ajoute les phrases `cy` et leurs audios
approuvés en lot, comme pour les lots bretons, sans prétendre à une écoute ou
une validation linguistique individuelle. L’import contrôle toutes les empreintes
avant écriture, préserve les phrases bretonnes et les références existantes,
refuse les conflits de thème et les audios déjà rejetés, et peut être relancé
sans doublons. Les voix anonymes restent attribuées à « Inconnu », conformément
à la distinction entre origine du texte et auteur de la voix.

Le lot de **1 300 phrases et 1 300 références a été importé en local le
5 décembre 2026** : 100 phrases avec audio approuvé dans chacun des 13 thèmes.
Les 100 premières références ont été conservées et 1 200 ajoutées ; une seconde
simulation indique zéro création. Les compteurs ont été vérifiés via l’origine
Corpus et un MP3 par thème a été lu avec contrôle de son SHA-256. Un appel W2V
sur une référence galloise a renvoyé du texte ; cela ne valide pas la qualité
linguistique des références ni les scores de prononciation.

Le mode historique du script, sans `--per-theme`, prépare encore 100 phrases au
total. Pour **100 par thème**, utiliser explicitement `--per-theme 100` et
`--expected-count 1300` à l’import. `--preserve` nécessite le manifeste du lot
initial ; sur une nouvelle installation sans ce lot, cette option peut être
omise et la sélection peut alors différer.

Ce lot a aussi été importé sur staging puis production OVH le 6 décembre 2026,
après autorisation du propriétaire, simulations et sauvegardes. Les secondes
simulations ne créent aucun doublon et l’audit conserve les lignes préexistantes.
Voir la [livraison OVH](deployment-2026-12-06-mobile-welsh.md).
Les données et MP3 ne sont pas embarqués dans le front ni ajoutés à Git :
publier le code seul ne transfère pas les références.
