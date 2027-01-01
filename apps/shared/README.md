# Vues web sur téléphone

Record, Transcribe, Live, Subtitles, Speak, Listen et Play partagent un en-tête mobile compact et un bouton **Outils**. Le menu regroupe Speak/Listen/Play sous « Pratiquer » et Record/Live/Transcribe/Subtitles sous « Créer et transcrire ». L’outil courant est signalé, le compte reste accessible et la langue d’interface se choisit dans le menu. La langue audio possède une ligne dédiée, sauf dans Play où elle dépend de la leçon. L’en-tête apparaît jusqu’à **700 px**, ou **900 px** pour l’explorateur Speak/Listen ; les en-têtes ordinateur sont conservés.

- `mobile-tools.css` : styles communs, importés dans les trois outils autonomes. Komz les reçoit comme asset via `angular.json` et un lien limité aux petits écrans ; ne pas recopier cette feuille dans le corpus.
- Les six Dockerfiles copient `apps/shared/` vers `/shared/` pour préserver les mêmes imports quand chaque frontend est construit sous `/app`.
- `mobile-tools.ts` : libellés et liens entre outils, adaptés à localhost, staging et production. Les aperçus locaux sur les ports 14xxx utilisent le même décalage de 10000 pour naviguer entre les outils sans toucher aux services Docker. Aucune dépendance Angular.
- `mobile-navigation.ts`, `mobile-navigation.component.html` et `.scss` : comportement, contenu et rendu communs du menu Outils. Une fenêtre native `dialog` gère le focus, Échap et le fond modal. La navigation est bloquée pendant les opérations signalées par l’app ; la langue audio reste désactivée pendant ces opérations. Speak/Listen conserve `audioLang` entre domaines, indépendamment de la langue d’interface.
- Chaque frontend possède un petit `mobile-navigation.component.ts` qui relie ces fichiers partagés à sa propre installation Angular. Le contrôleur partagé n’importe pas Angular : cela évite de charger deux instances du framework en développement. Play réutilise ses commandes de compte existantes dans l’en-tête commun et conserve ses onglets Leçons/Progression.
- Chaque composant conserve ses actions et ses règles métier. Les aides et actions existantes gardent leurs classes `kw-mobile-*` ; le nouvel en-tête gère son affichage mobile dans ses propres styles.
- L’icône `keltiawave-wave-icon.svg` dans les assets des six fronts est le symbole du logo du portail, sans avatar.

Aperçu local : démarrer les fronts avec leurs scripts `start`, puis ouvrir
`http://127.0.0.1:4400/mobile-navigation-preview.html`. Le sélecteur permet de
comparer les sept outils à 320/384/412 px. Cette page d’aperçu est limitée à
localhost et redirige vers l’accueil sur les autres hôtes.

La parité est visuelle : le web utilise le serveur et nécessite Internet ; Live web dépend du partage audio offert par le navigateur. Les capacités Android hors ligne et la capture inter-apps ne sont pas annoncées sur le web.

Vérifications : `npm run build:record`, `build:transcribe`, `build:live`, `build:corpus`, `build:subtitles`, `build:learning`, `npm --prefix apps/live test`, et `node --test apps/corpus/tests/*.test.mjs`. Comparer les vues à 320/393/640/700 px et les vues existantes à 768/1440 px. Vérifier aussi les menus ouverts, le maintien du gallois entre Speak et Listen, les états de résultat et le défilement ; ne pas lancer d’envoi réel pour un simple contrôle visuel.
