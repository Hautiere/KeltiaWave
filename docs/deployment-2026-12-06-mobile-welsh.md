# Livraison OVH du 6 décembre 2026 : navigation mobile et gallois

## Révision livrée

Les sept fronts staging et production utilisent le tag
`ovh-mobile-nav-welsh-2026-12-06`, commit
`106ff2a806eede31f95e19c7df4bdc3cff17ef31`.
Le commit de développement de la navigation est `fe905bf`.
La branche de livraison `release/mobile-nav-welsh-2026-12-06` reprend la base
OVH, le front Speak/Listen gallois et cette correction, sans les changements
indépendants des tâches Whisper du commit `0e6ae04`.

Les images portent les labels OCI de révision et de version. Les marqueurs
`DEPLOYED_FRONTEND_GIT_SHA` et `DEPLOYED_FRONTEND_TAG` de chaque slot désignent
cette livraison. `DEPLOYED_TRANSCRIBE_*` a aussi été actualisé.
Le marqueur global `DEPLOYED_GIT_SHA` reste sur `3d1ab0f` : le backend n’a pas
été reconstruit ni redémarré. Les identifiants, dates de démarrage et montages
du backend ont été comparés avant/après la bascule des fronts.

## Affichage

La navigation tient sur deux rangées : Record/Live, Speak/Listen et
Transcribe/Subtitles sont regroupés verticalement ; Play et les accès compte,
langue ou portail restent visibles. Speak/Listen conserve `audioLang` dans les
liens entre domaines. Le bandeau d’identité peut revenir à la ligne ; la largeur
minimale implicite des fieldsets a été supprimée sur mobile.

Le portail à 320 px et la grille mobile de Subtitles ont aussi été corrigés.
Les filtres de niveau de Speak/Listen conservent leur défilement horizontal
interne ; ils n’élargissent pas la page.

## Références galloises

Le propriétaire a autorisé la publication du lot local
`../datasets/exports/common_voice_cy_1300.zip` :

- SHA-256 : `30363e491a1370e963ed49d33e0db4dbf179d8d8d5487a4d78753889677219ad` ;
- 1 300 phrases distinctes et 1 300 audios ; 100 références dans chacun des
  13 thèmes ;
- simulations staging et production : 1 300 phrases et 1 300 audios à créer ;
- imports staging puis production avec `import_welsh_references.py`,
  `--expected-count 1300 --apply` ;
- secondes simulations : zéro phrase et zéro audio à créer ;
- audit des empreintes : aucune ligne préexistante modifiée ou supprimée.

Il s’agit d’une approbation en lot selon les critères Common Voice documentés,
sans écoute ni validation linguistique individuelle. Les thèmes restent à
relire ; traductions et niveaux CECRL ne sont pas renseignés. Les phrases et
audios ne sont pas inclus dans Git ni dans les images front.

## Sauvegardes et contrôles

Sauvegardes :
`/home/ubuntu/apps/keltiawave/shared/backups/mobile-nav-welsh-2026-12-06/`.
Chaque slot conserve le dump PostgreSQL, MinIO, les données backend hors cache
de modèles, la source, les empreintes des lignes et les rapports d’import.
Le cache de modèles avait déjà été sauvegardé intégralement lors de la
livraison Transcribe précédente du même jour. Les anciennes images front sont
conservées sous des tags de rollback. Le routage Caddy hôte et conteneur a été
sauvegardé et comparé, sans modification.

Vérifications :

- les sept builds front passent ; 13 tests Live, 18 tests corpus et quatre tests
  de l’import gallois passent ;
- navigateur : pages à 320, 384, 412 et 700 px ; menus de langue ouverts à
  320 px ; disposition des liens et conservation du gallois entre domaines ;
- Speak et Listen publics affichent le gallois et paginent 20 phrases par page ;
- chaque slot contient 100 phrases galloises par thème ; un MP3 par thème a été
  relu via l’origine Corpus avec contrôle SHA-256 ;
- smoke tests des sept fronts, backend, 1 436 phrases bretonnes, cinq leçons,
  cinq vidéos et requête Range vidéo de 1 024 octets réussis ;
- les sept conteneurs front de chaque slot sont sains et portent la révision
  `106ff2a`.

Les builds Corpus et Learning signalent des avertissements de budget CSS et
le build Corpus signale la feuille mobile chargée comme asset ; ces
avertissements ne bloquent pas les builds. Le rendu mobile a été contrôlé en
navigateur ; aucune validation physique sur le Samsung S24+ n’est revendiquée.
