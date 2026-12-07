# KeltiaWave Komz — Frontend Angular

## Lancement local

1. Installer les dépendances :
   npm install
2. Lancer le serveur de dev :
   ng serve
3. Accéder à l'app :
   http://localhost:4200

## Structure du projet

- `src/app/pages` : une page par fonctionnalité principale
- `src/app/core` : services, constantes, gestion API
- `src/app/shared` : composants UI réutilisables

## Parcours par rôle

- Élève : `Voix validées`, `My progress`, `Practice`, `Compte`.
- Professeur : `My class`, correction/écoute, `Écrire`, `Compte`.
- Administrateur : gestion des audios, phrases et comptes.

La bibliothèque publique ne présente que les audios dont la dernière décision
professeur ou administrateur est positive. Sa matrice est triable par phrase,
thème, niveau de prononciation, région/pays et date. Les filtres couvrent aussi
le niveau de phrase et la source. Une source Internet est affichée sous forme de
lien externe ; un niveau de prononciation absent est affiché `NA`.

Lors de la création d'une phrase, le professeur peut choisir `Internet` et doit
alors renseigner l'URL HTTP(S) d'origine. L'administration permet de modifier la
source et son URL, le domaine, le niveau de phrase et les métadonnées du locuteur
(région/pays, ville, accent, niveau et nom). Les valeurs historiques qui ne font
pas partie des listes prédéfinies sont conservées via les choix `Autre`.

L'onglet Données de l'administration peut importer un jeu de données validées à
partir d'un fichier de métadonnées et d'une archive contenant les MP3 associés.

`My progress` présente les enregistrements de l'élève avec leur dernier statut
et le commentaire du professeur. `My class` regroupe les enregistrements par
classe pour le professeur. Les lecteurs utilisent tous le composant visuel
compact bouton bleu + sinusoïde.

L'élève ne valide pas les enregistrements et ne voit pas le menu Admin. La
création de phrases est réservée aux professeurs et administrateurs ; thème et
niveau sont obligatoires.

Komz et Library utilisent le même frontend et le même backend, mais sont
exposées par deux domaines distincts. L'enregistrement associe explicitement
chaque fichier à son `phrase_id` ; le stockage ajoute un UUID pour éviter les
collisions. Sur l'écran d'évaluation, les réponses asynchrones devenues
obsolètes sont ignorées afin que le texte reste toujours celui de l'audio
sélectionné.

Les liens du logo ciblent automatiquement le portail local sur `127.0.0.1:4100`,
le portail staging sur `staging.keltiawave.com`, ou le portail de production.

Déploiements publics :

- production : `https://komz.keltiawave.com` et `https://voices.keltiawave.com` ;
- staging : `https://komz.staging.keltiawave.com` et
  `https://library.staging.keltiawave.com`.

## Vérification

```bash
node_modules/.bin/tsc -p tsconfig.app.json --noEmit
node_modules/.bin/ngc -p tsconfig.app.json --outDir /tmp/keltia-komz-ngc
```

## Comptes et récupération du mot de passe

Admin → Comptes permet d’ajouter des utilisateurs et de choisir leur rôle. Le mot de passe initial peut être affiché pendant la saisie.

« Mot de passe oublié ? » est disponible dans le menu de connexion et ouvre `/compte?auth=forgot`, une vue dédiée à la demande par email. Le lien reçu expire après 30 minutes et ouvre `/reinitialiser-mot-de-passe` pour choisir et confirmer un nouveau mot de passe. Sa validation invalide les anciennes sessions. Un compte déjà connecté peut changer son mot de passe dans Mon compte, sans ressaisir l’ancien.

Voir [la configuration email et le parcours complet](../../docs/password-recovery.md).

## Komz et Listen : explorateur partagé

Komz (`/lire`) et Listen (`/` ou `/home-bibliotheque`) utilisent les mêmes cartes de thèmes et sous-domaines, filtres de niveau, recherche et pagination. Komz garde la référence après enregistrement et analyse ; Listen propose son écoute immédiatement, puis ouvre Komz pour répéter et comparer après écoute complète. Les préférences de vue classique/moderne sont indépendantes. Voir [le guide des interfaces](../../docs/komz-interface.md).

Vérifications ciblées depuis la racine : `npm run build:corpus` et `node --test apps/corpus/tests/*.test.mjs`.

## Présentation Speak, Listen et Login — 7 novembre 2026

Le nom visible de Komz devient **Speak** dans l’explorateur partagé et sur le
portail ; les routes, identifiants internes et domaines Komz restent en place.
Speak et Listen présentent un bandeau de drapeaux : breton et gallois
sélectionnables ; le cornique reste grisé avec la mention « Bientôt ».

`/compte` affiche **KeltiaWave Login** : formulaire visible dès l’ouverture,
fond marin et panneau de comptes de démonstration élève/professeur. Ces boutons
utilisent les comptes de test existants ; ils nécessitent leur présence sur le
serveur et ne créent pas de compte. La création de compte et la récupération du
mot de passe restent accessibles. Les champs sont alignés, l’email est vide par
défaut côté application, et le mot de passe est masqué jusqu’au clic sur l’œil.
Un gestionnaire de mots de passe du navigateur peut remplir ses propres valeurs.
Le sélecteur de langue compact est à droite de l’en-tête.

## Corpus gallois local — décembre 2026

Le lot actif contient **1 300 phrases et 1 300 références**, soit **100 par thème**
sur les 13 thèmes partagés avec le breton. Le premier lot de 100 phrases au total
est inclus, sans doublons. Chaque référence est le meilleur enregistrement
admissible de sa phrase : au moins 2 votes positifs, aucun négatif, 0,5 à 20 s.
Les thèmes sont proposés par correspondance lexicale et restent à relire ;
traductions, niveaux CECRL et sous-domaines ne sont pas renseignés.

La langue audio est distincte de `?lang=`, qui règle l’interface :

- Listen : `http://127.0.0.1:4200/?audioLang=cy`.
- Speak : `http://127.0.0.1:4200/lire?audioLang=cy`.
- Le choix est mémorisé sous `kw-corpus-audio-language` ; `audioLang` explicite
  est prioritaire. Listen transmet cette langue avec `phraseId` vers Speak.

Speak reconnaît les mots gallois via W2V et les mots bretons via Vosk ; les
comparaisons de rythme et les scores restent expérimentaux. Les références
approuvées sont communes aux deux parcours. Le lot est approuvé en batch à la
demande du propriétaire, sans écoute ni validation linguistique individuelle.

[Préparation, critères et import idempotent](../../docs/komz-themes.md#lot-gallois-local--100-références-par-thème).
L’import est local ; aucun transfert OVH ou mobile n’est implicite.
