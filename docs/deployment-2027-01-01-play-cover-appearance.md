# Livraison Play — transparence et taille de l’encart — 1er janvier 2027

Révision applicative : `b2cebb11b2117219503b18e27ea0d3029dcec0a4`.
Tag : `play-cover-opacity-size-controls-2026-12-31`.
Staging livré le 31 décembre 2026 ; production livrée le 1er janvier 2027 après
reprise de la vérification et nouvelle sauvegarde de production.

## Fonctionnement

Administration → sélectionner une leçon → **Apparence de l’encart**.
Deux curseurs affichent immédiatement le résultat dans la jaquette : transparence
du fond de 0 à 80 % et taille de 70 à 150 %. Le texte reste opaque, les polices
conservent leurs tailles minimales lisibles et le panneau reste borné à l’écran.
Le bouton de démarrage de l’aperçu est désactivé. Enregistrer la leçon conserve
les valeurs pour cette leçon ; le reset ne touche pas aux crédits.

Les champs facultatifs `panel_opacity` et `panel_scale` utilisent le JSON existant,
sans migration. Valeurs absentes : apparence précédente (opacité 0,88, taille 100 %).
Aucune apparence ni aucun statut de leçon n’a été modifié automatiquement.

## Images et périmètre

Le front Learning est construit depuis l’archive du tag poussé. Le backend reprend
l’image active de la dépublication, avec seulement `app/learning/schemas.py`
remplacé par celui du tag : deux champs optionnels validés, sans nouvelle dépendance.
Les autres modules, les ports, les variables d’environnement et les montages restent
inchangés. Les volumes PostgreSQL/MinIO et la protection des comptes sont conservés ;
Caddy est inchangé. Les marqueurs backend et Learning indiquent cette livraison
partielle ; les autres marqueurs ne sont pas modifiés.

| Service | Image identique sur les deux slots |
| --- | --- |
| backend | `sha256:1c8e8758ba6e645272ab1403c27d73c3a0b5480a6a78a709015aa277292d64c6` |
| learning | `sha256:5c84bb4c89ed58ac2f94b5bc69a7211de1db4583d344be8c15d8bd813283bc49` |

Bundle public `main-CP343OH6.js`, SHA-256
`ae46b27696c6d58baeb256829abe0f140e932a9d4a1414e1f1f236eee1042645`,
identique au bundle de l’image validée sur staging.

## Vérifications

- 33 tests API/migration réussis : bornes des réglages, aller-retour, reset,
  conservation du contenu, compatibilité et fonctionnalités précédentes.
- Build Learning réussi ; avertissement CSS connu : 55,09 kB pour un budget de 52 kB.
- Audit des 16 tables de chaque slot : aucune ligne modifiée, supprimée ou ajoutée.
  Staging : 5 leçons, 5 médias, 1 progression. Production : 8 leçons, 8 médias,
  4 progressions, 213 segments et 105 trous conservés.
- Lecture HTTP Range de 1 024 octets et empreintes conformes pour les 5 médias
  staging et les 8 médias production ; les huit domaines publics répondent HTTP 200.
- Les 44 autres conteneurs conservent leur identifiant. Le rechargement Nginx
  actualise seulement leur adresse backend après recréation de celui-ci.
- Schéma d’apparence vérifié dans le conteneur staging sans écriture de données.
  La route de dépublication reste authentifiée via le domaine public.
- Scénario navigateur sur données simulées, sans mutation de vraies leçons :
  aperçu immédiat, texte opaque, tailles 70/150 %, sauvegarde/relecture et reset
  avec crédits conservés, sans débordement à 320, 390 et 1280 px.

## Sauvegardes et retour à l’interface précédente

Dossier privé VPS :
`/home/ubuntu/apps/keltiawave/shared/backups/play-cover-opacity-size-controls-2026-12-31/`.
Pour chaque slot : PostgreSQL, MinIO, backend_data hors cache, sources et inspections,
empreintes avant/après, index `pg_restore -l` et `SHA256SUMS` vérifiés.
La production dispose en plus d’une sauvegarde fraîche
`production/preapply-20270101T095210Z/`, désignée par `LATEST_PREAPPLY_BACKUP`.
Son empreinte de base sert à l’audit après livraison ; l’empreinte initiale de
préparation du 31 décembre est conservée séparément.

Les scripts opératoires restent avec les sauvegardes. Aucun secret ni média dans Git.
Les images précédentes sont conservées sous
`kw-rollback-appearance-{backend,learning}:{staging,production}-20261231`.

Le retour à l’ancienne interface doit **conserver le nouveau schéma backend** :
l’ancien validateur strict ne connaît pas les nouveaux champs JSON si des réglages
ont été enregistrés depuis la livraison. Le `rollback-images.yml` préparé conserve
donc l’image backend compatible et restaure uniquement l’ancienne image Learning.
Reprendre les fichiers Compose actifs du slot (`state.json` privé), son `.env`,
ajouter cette surcharge en dernier et exécuter
`up -d --no-deps --no-build --wait learning`.
Ne pas restaurer une ancienne base ni retirer les réglages enregistrés.
