# KeltiaWave Learn

Application Angular autonome d’apprentissage du breton par vidéo ou MP3. Elle
réutilise le backend, les comptes et les rôles du Corpus sans modifier son
frontend.

Déploiements publics :

- production : `https://learning.keltiawave.com` ;
- staging : `https://play.staging.keltiawave.com`.

## Lancement local

Depuis la racine du dépôt :

```bash
./scripts/start-learning.sh
```

Le backend partagé doit être lancé séparément avec
`./scripts/start-backend.sh`. Le proxy Angular redirige `/api` vers FastAPI sur
`http://127.0.0.1:8100`.

Le script `start-learning.sh` lance uniquement le frontend ; le backend doit
donc déjà être actif.

## Parcours disponibles

- catalogue public avec recherche et filtres verticaux ;
- leçons accessibles sans connexion ;
- connexion facultative depuis **Sign in** ;
- progression locale pour un invité et synchronisée pour un compte connecté ;
- administration visible uniquement avec le rôle `admin` ;
- profils de test pour les parcours apprenant et admin ;
- interface FR, BR et EN ;
- accès direct depuis la progression au résultat, à la traduction, au
  vocabulaire et à la grammaire.

L’interface du lecteur utilise une mise en page à deux panneaux : le média reste
visible à gauche tandis que l’exercice, la correction ou les contenus de
révision s’affichent à droite. Les longs segments sont découpés en pages selon
la largeur de l’écran afin de conserver une zone de réponse lisible. Sur mobile,
la présentation de la leçon utilise une typographie compacte et les exercices
sont répartis sur plusieurs pages courtes, visibles immédiatement sous le média.

## Médias et jaquettes

Formats acceptés :

- vidéo : MP4, WebM et MOV ;
- audio : MP3 (`audio/mpeg`) ;
- jaquette : JPEG, PNG et WebP, 8 Mio maximum ;
- transcription : TXT, SRT et VTT.

La jaquette est affichée dans l’imagette 16:9 avec un recadrage proportionnel
centré. Pour un MP3, elle reste visible pendant l’écoute. La lecture locale
prend en charge HTTP `Range`, ce qui permet de se déplacer librement dans le
fichier audio.

## Transcription et synchronisation

Les timestamps SRT/VTT sont persistés en millisecondes et reconstruits au
format SRT lorsqu’une leçon est rouverte dans l’administration.

Pendant l’exercice :

- le texte est réparti en pages adaptées à la largeur de l’écran ;
- la page change automatiquement avec la position de lecture et affiche le
  segment actif après son rendu ;
- le segment correspondant au son est surligné ;
- le segment actif est automatiquement centré avec du contexte autour ;
- les retours internes des blocs SRT/VTT sont conservés ;
- le marqueur `[br]` force un retour à la ligne.
- la validation ignore la casse, les différences d’apostrophes et les espaces ;
- chaque trou peut accepter des variantes saisies par l’administrateur et,
  facultativement, les mutations bretonnes courantes.

Après la correction, le média peut être relu avec les sous-titres bretons ou,
lorsqu’elles existent, les traductions françaises. Dans l’onglet Traduction,
le segment courant est également surligné et recentré pendant la lecture.
Sur mobile, la vidéo reste centrée dans un cadre 16:9 et les indicateurs de
pages défilent horizontalement sans élargir la vue.

```text
Demat deoc'h holl.[br]Hiziv e vo kaoz eus an amzer.
```

## Authentification et rôles

- invité : progression conservée dans `localStorage` ;
- apprenant ou enseignant : progression synchronisée avec le backend ;
- administrateur : création, modification, publication, médias et jaquettes ;
- déconnexion disponible dans le menu du compte.

L’ouverture directe de `/admin` sans rôle `admin` n’affiche pas l’éditeur. Les
routes d’écriture sont également protégées côté backend.

Profils locaux de test, créés avec `BOOTSTRAP_CLASS_USERS=true` :

| Profil | Adresse | Mot de passe | Rôle |
|---|---|---|---|
| Annaig Le Roux | `emsav1@keltia.test` | `classe123` | apprenant |
| Admin Learning | `learning.admin@keltia.test` | `classe123` | administrateur |

## Administration

Un administrateur peut créer ou rouvrir une leçon, charger une vidéo ou un
MP3, charger une jaquette, importer une transcription TXT/SRT/VTT, sélectionner
les mots masqués, saisir les contenus pédagogiques, prévisualiser, enregistrer
un brouillon et publier. La durée détectée peut être corrigée manuellement et un
lien vers la source originale, avec un libellé facultatif, peut être associé au
média. Pour chaque mot masqué, l’administrateur peut ajouter des variantes
séparées par des virgules et activer la tolérance des mutations. L’aperçu
d’administration suit les timestamps de la transcription.

Pour retirer une leçon inachevée du catalogue sans la supprimer, ouvrir
**Administration → Leçons enregistrées**, sélectionner une leçon publiée, puis
cliquer sur **Dépublier**. Elle passe en **Brouillon** et reste modifiable par un
administrateur ; contenus, jaquette, médias et progressions sont conservés.
Le bouton est accessible même si la transcription n’a aucun mot masqué. Cette
action change uniquement le statut : les modifications du formulaire restent à
enregistrer séparément. **Publier** permet ensuite de remettre la même leçon en
ligne. L’API admin `POST /api/learning/lessons/{id}/unpublish` réutilise le statut
existant, sans migration. Les apprenants n’ont plus accès à la leçon ni à ses médias.

La dépublication agit uniquement sur la base de l’environnement utilisé :
la copie locale et OVH conservent leurs statuts indépendants.

## Vérifications

```bash
backend/.venv/bin/python -m pytest -q backend/tests
npm run build:learning
git diff --check
```

Voir aussi [`CHECKPOINT.md`](./CHECKPOINT.md) et
[`ROADMAP.md`](./ROADMAP.md), ainsi que le
[`GUIDE_PRATIQUE.md`](./GUIDE_PRATIQUE.md) illustré.

Les libellés du jeu, de la correction et des résultats sont regroupés dans `src/app/game-copy.ts` pour les interfaces FR, BR et EN.

## Présentation Play : ajustements locaux de décembre 2026

L’introduction « Écoutez et complétez les mots manquants » est placée dans
l’identité de l’en-tête. Les blocs d’introduction au-dessus du catalogue et des
exercices ont été retirés. La recherche du catalogue dispose d’une barre dédiée,
alignée à droite sur ordinateur et pleine largeur sur mobile. Ces ajustements
concernent la présentation ; ils n’ajoutent pas le corpus gallois à Play. Le lot
de références galloises appartient à Speak/Listen, dans `apps/corpus`.

## Couverture dynamique Play

La couverture et les crédits pendant la leçon utilisent le composant responsive
`lesson-cover.component.*`, avec la jaquette et le titre existants. L’URL et le
libellé de la source restent ceux du média (`LearningVideo`) ; ils ne sont pas
dupliqués dans les crédits. EN/FR sont des titres de traduction facultatifs,
distincts des traductions des segments pédagogiques.

Le style commun des jaquettes suit la référence visuelle fournie : image large
aux angles arrondis, panneau central vert sombre translucide, texte centré,
traduction française plus petite en gris italique et bouton de démarrage vert
en pilule. Pendant l’introduction, la jaquette occupe toute la largeur ; le
lecteur reste monté mais masqué, puis retrouve sa disposition habituelle dès
le démarrage. Le cadre reste borné à la largeur disponible et affiche l’image
entière. L’encart a été réduit de 30 %, puis de 20 % supplémentaires ; sa largeur
maximale par défaut est de 16,8 rem. Les crédits longs défilent dans le panneau, avec le bouton
toujours accessible. Ses libellés sont en anglais : « Source » remplace « Auteur »,
les lignes journaliste, contributeurs et « Adapté par KeltiaWave » sont masquées.
Les valeurs restent conservées en administration. La description pédagogique
reste enregistrée dans la leçon mais n’est pas affichée sur la jaquette.
Les bornes renseignées de
l’extrait s’affichent sous la forme « Extract · start 00:00 – end 02:05 » ; aucune
borne manquante n’est inventée.

Dans l’administration, **Apparence de l’encart** propose deux curseurs avec aperçu
immédiat : transparence du fond de 0 à 80 % (12 % par défaut) et taille de 70 à
150 % (100 % par défaut). Le texte reste opaque, les polices restent lisibles et
la largeur est bornée à l’écran. Le bouton de l’aperçu est désactivé : il ne lance
pas la leçon. **Rétablir les réglages par défaut** ne touche pas aux crédits.
Enregistrer la leçon conserve les valeurs pour cette seule leçon. Ces champs
facultatifs `panel_opacity` et `panel_scale` utilisent le JSON existant, sans
migration ; leur absence conserve l’apparence précédente. Les contrôles sont
enregistrés par environnement : la copie locale et OVH conservent leurs propres valeurs.

La section repliable **Source et crédits** de l’administration enregistre les
références, participants et temps d’extrait dans
`LearningLesson.cover_metadata`. Les temps d’extrait décrivent l’original ; ils
ne modifient ni la lecture du fichier préparé, ni les sous-titres ou les trous.
L’introduction attend une pression sur « Start » : aucun décompte
ni démarrage automatique. Les anciens paramètres d’introduction restent compatibles
en stockage mais ne déclenchent plus la leçon. Ouvrir la source met le média en pause.

Migration additive : `20261230_07`, après `20260822_06`, ajoute une colonne JSON
nullable, sans transformer les anciennes leçons. Appliquer `alembic upgrade head`
depuis `backend` avec l’environnement habituel avant de démarrer la nouvelle
version du backend. Le downgrade retire uniquement ces nouvelles métadonnées.
Aucune nouvelle dépendance n’est nécessaire.

Le titulaire des droits et leur statut sont internes : les lectures publiques
et apprenant les masquent, les lectures admin les conservent. La publication
d’une source tierce explicitement déclarée exige un éditeur, une URL source et
le statut « Droits vérifiés ». Ce statut doit être renseigné après vérification
humaine ; une date, un lien ou une transcription ne constituent pas une autorisation.
Les leçons anciennes sans ces métadonnées restent compatibles.

Pilote : **An taouareg**, B2, « The peat bog / La tourbière ». Les références
ICI Breizh Izel / Keleier / 22.12.2026 / 06:30 de la spécification sont utilisées
comme données de test, pas injectées dans le catalogue. La leçon « An taouareg » existe sur OVH au niveau B1 ; ses valeurs ont été
conservées lors de la [livraison du 31 décembre](../../docs/deployment-2026-12-31-play.md). Confirmer l’extrait exact,
les références, les participants et les droits avant toute publication.

Tests ciblés :

```bash
backend/.venv/bin/python -m pytest backend/tests/test_learning_api.py backend/tests/test_learning_cover_migration.py -q
npm run build:learning
```
