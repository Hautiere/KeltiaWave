# Livraison OVH du 7 décembre 2026 : menu Outils et traductions galloises

## Révision livrée

Staging puis production ont reçu la révision
`73e7f0967973e57a0bf491e2c435cc87d6c709df`, tag annoté
`prod-tools-menu-welsh-fr-en-br-2026-12-07`, poussé sur GitHub.
La branche `release/tools-welsh-translations-2026-12-07` reprend la base
`ovh-mobile-nav-welsh-2026-12-06` et le commit de développement `077b14e`.
Elle exclut les changements indépendants des tâches Whisper de la branche de
travail. Les conflits Play ont été résolus en conservant le périmètre du menu.

Les six images frontend modifiées et le backend sont identiques entre staging
et production, avec les labels OCI de révision et de version correspondants.
Le portail n'a pas été reconstruit : il conserve la précédente image validée.
Le backend réutilise les dépendances de son image précédente, avec le code et
les scripts versionnés de cette livraison ; les modèles et caches sont conservés.

Les marqueurs `DEPLOYED_GIT_SHA`, `DEPLOYED_TAG`, `DEPLOYED_FRONTEND_*` et
`DEPLOYED_TRANSCRIBE_*` des deux slots désignent cette livraison.
`DEPLOYED_SOURCE_PATH` indique la source de construction dédiée ; les sources
commitées ont également été extraites dans `releases/staging` et
`releases/production` avec leurs permissions Git.

## Comportement livré

- Record, Live, Transcribe, Subtitles, Speak, Listen et Play utilisent le menu
  mobile Outils, regroupé sous Pratiquer et Créer et transcrire.
- Les 1 300 références galloises Common Voice ont une traduction française,
  anglaise et bretonne, ainsi qu'un sous-domaine proposé.
- 134 thèmes et les domaines de 134 audios associés ont été corrigés.
  Les thèmes ne contiennent plus exactement 100 phrases chacun.
- Speak et Listen proposent Brezhoneg et l'utilisent avec l'interface bretonne.
  Le texte gallois reste affiché. Les traductions bretonnes portent une mention
  de proposition automatique à relire.
- API, administration et transferts de corpus conservent `traduction_br`.
  Les anciennes archives sans ce champ restent importables.

Les traductions sont des brouillons automatiques avec corrections ponctuelles,
sans validation linguistique individuelle. Sept phrases ambiguës restent signalées
pour relecture dans le paquet ; les statuts éditoriaux ne sont pas dans la base.
Le paquet versionné est
`backend/resources/corpus/welsh-enrichment-2026-12-07.json`, SHA-256
`769060afbf34e6c3466193909d1ff5ed231ec98655aa0bbe1ed25ac7e8ff3bca`.

## Sauvegarde et préservation

Dossier privé du VPS :
`/home/ubuntu/apps/keltiawave/shared/backups/prod-tools-menu-welsh-fr-en-br-2026-12-07/`.
Chaque slot conserve le dump PostgreSQL, MinIO, les données backend hors cache de
modèles inchangé, la source précédente, les empreintes des lignes, le snapshot
avant enrichissement et les rapports. Les archives gzip et la signature PGDMP
ont été vérifiées. Les images précédentes sont conservées sous
`kw-rollback-<service>:<slot>-tools-20261207`.

Les comptes ont été préservés en appliquant `production-preserve-users.yml`.
Aucun volume local ou staging n'a remplacé les volumes production. L'importeur
transactionnel a vérifié les textes exacts, la langue, la source et les thèmes
avant d'ajouter les traductions et sous-domaines manquants. Il refuse d'écraser
une traduction différente. La seconde simulation donne zéro changement.

L'audit des 16 tables ne relève aucune ligne initiale modifiée ou supprimée
hors champs explicitement prévus sur les 1 300 phrases et les 134 domaines audio.
Les textes, autres métadonnées, références de stockage, comptes, données privées,
leçons et progression sont conservés. Production : 2 736 phrases, 2 653 audios,
16 comptes, cinq leçons et cinq vidéos après livraison.
Caddy hôte et conteneur ont été sauvegardés et comparés après livraison : inchangés.

## Vérifications

- 60 tests backend ciblés et 13 tests Live passent ; 19 tests Corpus passent.
- Les six fronts modifiés ont été construits depuis la révision taguée.
- Les services backend et six fronts sont sains dans les deux slots.
- Les smoke tests retrouvent 1 436 phrases bretonnes, cinq leçons, cinq vidéos,
  Vosk breton disponible et une requête Range vidéo de 1 024 octets.
- L'API via l'origine Corpus retrouve exactement le paquet des 1 300 phrases,
  avec les trois traductions et le classement attendu.
- Un audio de chaque thème a été téléchargé via Corpus sur staging puis via
  Voices public ; les 13 SHA-256 correspondent au manifest Common Voice initial.
- Navigateur sur staging puis sur les sept domaines outils publics : ouverture
  et fermeture des menus, sept liens, outil courant, liens publics, absence de
  débordement à 320, 412 et 1 280 px. Affichage de 20 traductions par page en
  FR/EN/BR dans Speak et Listen, sans erreur de chargement des assets.

Le premier contrôle staging a détecté des assets en 403 : l'extraction sous un
umask restrictif avait retiré leurs droits de lecture. Les sources ont été
réextraites avec `tar --same-permissions`, les six fronts reconstruits et retestés
avant toute mise à jour production. Ce problème n'a pas été livré en production.
Les avertissements CSS connus de Corpus et Play ne bloquent pas les builds.
Aucune nouvelle reconnaissance vocale ni validation physique Samsung n'est
revendiquée par ces contrôles de navigation et de corpus.
