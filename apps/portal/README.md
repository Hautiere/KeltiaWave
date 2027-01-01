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

## Page d’accueil : présentation du 21 décembre 2026

La page principale présente une bannière marine, sa légende « Beg ar Dorchenn ·
Penn ar Bed » et un badge « We are in beta ». Le titre « What would you like to
do? » et le bouton « Get started » introduisent les cartes transparentes des
applications : Record, Transcribe, Speak, Listen, Subtitles, Play et Live.
La grille utilise trois colonnes sur ordinateur et deux sur petit écran.
Sur ordinateur, la bannière occupe environ deux tiers de la hauteur disponible ;
les outils et le footer occupent le tiers restant quand le contenu tient à l’écran.
Le bandeau s’ajuste pour garder le footer visible. Les cartes restent dans le flux
sur les petits écrans, sans chevauchement avec les textes de bas de page.
La terre et le surfeur de La Torche restent visibles. Le sous-titre utilise un
texte blanc sur fond bleu sombre ; les icônes ont un carré pastel contrasté.
Le bloc des outils est bleu doux. Header et footer partagent le fond clair
`#e2f1fc` ; le footer utilise un gris bleu, sauf la signature : « Brezhoneg »
reprend le bleu de « Share », « gant » est jaune et « Fañch » orange.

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

## Invitation Komz depuis le corpus

L’accueil reprend une palette bleu doux et propose deux paysages.
La carte « Komz / Speak » sélectionne une phrase réelle de 10 à 26 mots, de préférence
B1 à C2, choisie au hasard à chaque chargement. La phrase précédente est exclue
si une autre est disponible (mémoire de l’onglet, séparée par langue). Elle dispose
d’une référence approuvée selon les règles de Listen et Komz. Elle suit la langue audio breton/gallois et reste masquée si aucune
référence éligible n’est disponible ou si le corpus est inaccessible.
Le bouton, aligné avec la phrase, ouvre directement son exercice Komz
(`/lire?phraseId=…`),
avec la langue audio et la langue d’interface sélectionnées. L’utilisateur peut
y enregistrer sa voix puis lancer l’évaluation ; la référence s’écoute après le score.

Le portail utilise `/api/phrases/` et `/api/audios/?status=approved`
via son origine. Nginx relaie `/api/` au backend en Docker.
En local, `scripts/start-portal.sh` utilise `dev-server.py` pour servir la page et
relayer les GET de `/api/` vers le backend local ; démarrer celui-ci pour tester
le chargement de la phrase. Aucun enregistrement du corpus n’est copié dans les assets.

## Paysage de l’accueil

La Torche (« Beg ar Dorchenn · Penn ar Bed ») apparaît quatre fois sur cinq.
Au cinquième affichage de l’accueil dans un même onglet, la chapelle
(« Menez Mikael an Are · Penn-ar-Bed ») apparaît à sa place. L’image fournie
est conservée dans `assets/menez-mikael-an-are.png`. Le compteur de session
avance au chargement, au rafraîchissement et au retour via l’historique.
Si le stockage de session est indisponible, la chapelle a une probabilité de 20 %.
Pour ajouter des lieux du Finistère, compléter `landscapes` dans `index.html`
et adapter la sélection et la règle CSS de fond correspondant à son identifiant.

## Livraison OVH

La [livraison du 21 décembre 2026](../../docs/deployment-2026-12-21-portal-komz.md)
détaille le tag, les sauvegardes et les contrôles staging/production du portail.
