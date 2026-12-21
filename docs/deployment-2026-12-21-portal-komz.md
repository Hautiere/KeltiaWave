# Livraison OVH du 21 décembre 2026 : accueil bleu et invitation Komz

## Révision livrée

Le portail staging puis le portail public ont reçu le commit
`4d60a6b973eaaf3fa3b244c942fb574a73900100`, tag annoté
`portal-komz-landscapes-2026-12-21`, poussé sur GitHub depuis
`fix/capacitor-cors`.

La livraison se limite au portail et à son proxy Nginx `/api/`. La même image
`kw-portal:portal-komz-landscapes-2026-12-21` fonctionne dans les deux slots :
`sha256:a768981569ad72302e4b03ce5667669d933ff73d1ffc2df2a4a531fa69e0e667`.
Ses labels OCI indiquent le commit et le tag ci-dessus.

Les sources de construction proviennent d’une archive Git limitée à
`apps/portal/` et `deploy/nginx-portal.conf`, extraite dans
`/home/ubuntu/apps/keltiawave/releases/portal-komz-landscapes-2026-12-21`.
Les sources correspondantes ont aussi été mises à jour dans chaque slot.
Les marqueurs `DEPLOYED_PORTAL_GIT_SHA`, `DEPLOYED_PORTAL_TAG` et
`DEPLOYED_PORTAL_SOURCE_PATH` identifient cette livraison partielle.
Les marqueurs globaux des autres services sont conservés.

## Comportement livré

- La Torche reste le paysage principal ; la chapelle de Menez Mikael an Are
  apparaît au cinquième affichage dans un même onglet, avec sa propre légende.
- Une phrase réelle change au rafraîchissement, sans répétition immédiate si
  une alternative est disponible. L’invitation Komz/Speak ouvre directement
  son exercice, avec `phraseId`, `audioLang` et la langue d’interface.
- Le sous-titre est contrasté, les icônes ont des fonds pastel et les outils
  occupent environ le tiers inférieur quand la hauteur le permet.
- Le footer reste visible sur les formats PC vérifiés. Il partage le fond clair
  du header ; « Brezhoneg gant Fañch » conserve ses trois couleurs.

Les [détails du portail](../apps/portal/README.md) décrivent les règles de
sélection et le développement local avec proxy API.

## Sauvegarde et préservation

Sauvegardes privées du VPS :
`/home/ubuntu/apps/keltiawave/shared/backups/portal-komz-landscapes-2026-12-21/`.
Elles contiennent les sources/configurations précédentes du portail par slot,
les marqueurs, les identifiants des images et conteneurs, le Caddyfile et les
rapports de vérification. Les archives source ont été relues avec `tar -tzf`.

Les images précédentes sont conservées sous
`kw-rollback-portal:staging-20261221` et
`kw-rollback-portal:production-20261221`. Chaque slot utilise son fichier
`deploy/ovh/portal-release.yml`, qui remplace uniquement l’image `portal`.
Le déploiement a utilisé `up -d --no-deps --no-build portal`, avec retour
automatique à l’image précédente en cas d’échec des contrôles.

Aucune migration, restauration, copie de base ou modification de compte n’a
été exécutée. Les 36 autres conteneurs ont conservé leurs identifiants ; Caddy
n’a été ni modifié ni rechargé. Cette livraison frontend conserve les volumes
et les secrets existants, sans nouvelle sauvegarde des bases ou des médias.
Les scripts vidéo indépendants du répertoire local sont exclus du commit.

## Vérifications réalisées

- `npm run build:portal`, syntaxe Python du proxy local, `bash -n` du lanceur et
  `git diff --check` réussis ; `nginx -t` valide dans les deux portails.
- Healthchecks sains et même image dans les deux slots. HTML et 12 assets de
  l’accueil strictement identiques aux sources du tag, contrôlés par empreinte.
- Depuis l’origine de chaque portail : 1 436 phrases bretonnes, 1 300 galloises,
  réponses de références approuvées et lecture de 1 024 octets d’un média.
- Navigateur sur staging via tunnel SSH : invitation Komz visible, cycle
  Torche/Torche/Torche/Torche/chapelle, aucun débordement horizontal à 390 px,
  cartes au-dessus des textes de bas de page.
- Navigateur sur `https://keltiawave.com/` : footer visible à 1 440 × 900,
  fond conforme au header et ouverture de la même phrase dans Komz public.
  Le passage au gallois produit `lang=cy&audioLang=cy` avec la phrase galloise.
- Portail, Komz, Voices, Learning, Record, Transcribe et Live publics : HTTP 200.
  Subtitles répond également HTTP 200 après sa redirection.

L’enregistrement au microphone et le calcul d’un nouveau score ne font pas
partie de ces contrôles de livraison du portail. La référence et le parcours
Komz existants sont réutilisés ; aucun backend ni APK n’a été livré.
