# KeltiaWave Portal

Portail statique autonome du projet KeltiaWave. Il est servi localement sur le
port `4100` par `../../scripts/start-portal.sh` et construit dans Docker par le
service `portal`.

Deux pages d'accueil peuvent être testées sans remplacer l'historique :

- `index.html` : page d’accueil avec bannière marine, cartes compactes des sept applications et sélecteurs
  de langue ;
- `portal-simple.html` : proposition simplifiée avec cinq actions principales.
  Le lien « Explorer tous les outils » ramène au portail initial.

En local, ouvrir `http://127.0.0.1:4100/` pour la page initiale ou
`http://127.0.0.1:4100/portal-simple.html` pour la proposition. Les deux pages
sont incluses dans l'image Docker du portail.

Sur `localhost` ou `127.0.0.1`, les liens ciblent automatiquement les ports
locaux. Sur `staging.keltiawave.com`, ils restent dans les sous-domaines staging.
Sur les domaines publics, ils ouvrent Play, Komz, Library, Record, Transcribe et
Subtitles sur leurs domaines de production respectifs.

Le footer commun reste visible en bas de la vue PC sans nécessiter de défilement
vertical lorsque le contenu tient dans la hauteur disponible.

La vue mobile utilise une bannière immersive plus compacte, un surfeur discret,
une légende de lieu secondaire et un lanceur d'applications fixe. Les cartes et
le lanceur suivent l'ordre de parcours : Transcribe, Record, Subtitles, Play,
Komz puis Library.

Le surfeur de la bannière est fourni par
`assets/avatar_Keltiawave_surfer_transparent.png`. Ce fichier est un PNG RGBA à
fond réellement transparent ; il ne faut pas le remplacer par une image dont le
damier de transparence est intégré aux pixels.

Le projet source `portal-standalone` reste indépendant et inchangé.

Live est accessible depuis la grille complète des outils : port local `4800`,
`live.staging.keltiawave.com` en staging et `live.keltiawave.com` en production.
Le drapeau gallois affiche Speak, Listen, Transcribe, Record, Subtitles et Live.
Live transcrit l’audio d’un onglet partagé en breton via Vosk ou en gallois via
W2V sur le backend.
Voir `../live/README.md` pour les limites de capture et la configuration.

## Page d’accueil : présentation du 7 novembre 2026

La page principale présente une bannière marine, sa légende « Beg ar Dorchenn ·
Penn ar Bed » et un badge « We are in beta ». Le titre « What would you like to
do? » et le bouton « Get started » introduisent les cartes transparentes des
applications : Record, Transcribe, Speak, Listen, Subtitles, Play et Live.
La grille utilise trois colonnes sur ordinateur et deux sur petit écran.
Les cartes sont plus compactes sur mobile. Une seule image de vague est utilisée.

Le portail s’ouvre en anglais, sauf langue explicite dans `?lang=br` ou `?lang=cy`.
Les boutons d’interface en haut à droite sont ordonnés BR, CY, KW (indisponible),
puis EN. Ils adaptent aussi les applications proposées : sept outils en breton,
six en gallois. Le second sélecteur de drapeaux au milieu a été supprimé.
Les domaines et routes Komz restent utilisés pour Speak et le compte.

Les builds valident les sources ; ils n’actualisent pas à eux seuls les conteneurs
Docker déjà lancés. Une actualisation locale de leur contenu ne constitue pas
un déploiement staging ou production.

Depuis décembre 2026, les liens Speak/Listen transmettent aussi `audioLang=cy`
lorsque le gallois est sélectionné (ou `audioLang=br` pour le breton), tout en
conservant `lang` pour l’interface. Le lot gallois local fournit 100 références
par thème, soit 1 300 au total. Play n’est pas activé pour le gallois.
Voir [les données et l’import](../../docs/komz-themes.md).
