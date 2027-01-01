# Copie locale des données OVH — 31 décembre 2026

La copie production est active aux adresses locales habituelles : portail
`http://127.0.0.1:4100`, Corpus `http://127.0.0.1:4200`, Play
`http://127.0.0.1:4300`, Record `4400`, Transcribe `4500`, Subtitles `4600`, Live `4800`.
Chaque front utilise le backend de la copie via son proxy `/api`.

## Périmètre et contrôles

Instantané ponctuel de la production, sans modification des données OVH :
16 tables, 16 comptes, 2 736 phrases, 2 653 audios, 8 leçons, 213 segments,
105 trous, 4 progressions et tous les autres enregistrements applicatifs.
Les 2 668 objets actifs MinIO (470 125 602 octets), leurs types MIME, métadonnées
et tags ont été exportés. Les fichiers persistants backend sont aussi copiés,
hors cache de modèles. Aucun secret serveur ni poids de modèle n’est importé.

Le dump PostgreSQL utilise un instantané exporté, partagé avec les empreintes des
tables. L’inventaire MinIO est comparé avant/après l’export ; chaque objet est
contrôlé par SHA-256 à l’export, au transfert et après restauration locale.
La restauration retrouve les 16 tables sans ligne modifiée ou supprimée, ni ajout.
Les sept fronts renvoient le catalogue des 8 leçons ; leurs médias supportent
les plages HTTP de 1 024 octets et les jaquettes répondent. Les 2 736 phrases
et deux audios Corpus sont vérifiés via le proxy, avec empreintes conformes.

Les comptes et leurs mots de passe sont conservés dans le dump ; une nouvelle
connexion locale est nécessaire car les clés de session sont propres à cette copie.
Les identifiants PostgreSQL/MinIO sont également propres au local ; les envois SMTP
sont désactivés. Les modèles et dépendances locaux restent utilisés : cette opération
synchronise les données, pas tous les binaires ou réglages d’OVH. Les changements
ultérieurs sur OVH ou en local ne sont pas synchronisés automatiquement.

## Emplacement privé et lancement

Les exports, rapports, scripts, configurations et identifiants techniques restent
dans `backend/backups/ovh-production-20261231/`, ignoré par Git et protégé localement.
Ne pas publier ce dossier : il contient notamment les comptes et données privées.

Projet Compose actif : `keltiawave-ovh-local-20261231` ; volumes distincts
`keltiawave-ovh-local-20261231_{postgres_data,minio_data,backend_data}`.
Le fichier `compose.json` privé permet de redémarrer cette copie :

```bash
docker compose -f backend/backups/ovh-production-20261231/compose.json up -d --wait
```

Les images des autres fronts locaux sont réutilisées. Learning utilise le build
local du correctif de jaquette du 31 décembre ; le backend local reçoit uniquement
la compatibilité des crédits Learning et sa migration additive.
Le `.env` du projet et la base SQLite locale ne sont pas modifiés. Les scripts
historiques `start-*` ou `deploy/docker-compose.yml` ne sélectionnent pas cette
copie : utiliser son fichier Compose pour éviter de redémarrer l’ancien environnement
sur les mêmes ports.

## Ancien local conservé et bascule

L’ancienne pile `deploy` est conservée. Ses fronts et son backend sont arrêtés,
mais ses conteneurs, images et volumes n’ont pas été supprimés. Ses PostgreSQL et
MinIO restent séparés de la copie OVH. Avant bascule, son dump PostgreSQL, son
volume MinIO et ses données backend hors cache ont été sauvegardés dans
`backend/backups/ovh-production-20261231/previous-local/` ; archives gzip vérifiées.

Pour revenir à l’ancien local, depuis la racine du dépôt :

```bash
python3 backend/backups/ovh-production-20261231/switch-environment.py previous
```

Pour réactiver ensuite la copie OVH :

```bash
python3 backend/backups/ovh-production-20261231/switch-environment.py ovh
```

La bascule arrête une pile avant de démarrer l’autre, sans réimporter de dump ni
effacer les modifications effectuées dans chacune. Ne pas supprimer les volumes.
