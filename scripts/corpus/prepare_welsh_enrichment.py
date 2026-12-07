#!/usr/bin/env python3
"""Prepare draft Welsh reference metadata without changing a database.

Translations are supplied externally; lexical classifications are proposals.
Exact-text editorial overrides can correct a theme or resolve an ambiguity.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

RULES = {
'sante-bien-etre':[
('medecin-et-pharmacie',r'\b(doctor|nurse|hospital|medical|medicine|pharmacy|surgeon|surgery|treatment|clinic|physician|healthcare|health service)\b'),
('sommeil-et-repos',r'\b(sleep|sleeping|asleep|slept|bed|rest|hibernat\w*|pupat\w*)\b'),
('sante-et-symptomes',r'\b(pain|sick|ill|illness|disease|died|death|injur\w*|infection|cancer|symptom\w*|diabetes|fever|suffer\w*)\b'),
('forme-et-fatigue',r'\b(tired|fatigue|fitness|exercise|exhaust\w*|energy)\b'),
('corps-humain',r'\b(body|heart|liver|blood|stomach|head|leg|arm|brain)\b'),
('bien-etre',r'\b(health|well-being|wellbeing|mental|hygiene|sanitary)\b')],
'demarches-services':[
('prix-et-paiement',r'\b(ticket|fare|price|cost|pay|paid|payment|bank|financial)\b'),
('urgences-et-services',r'\b(police|library|libraries|post|postal|post-office|emergency|service|advice)\b'),
('horaires-et-dates',r'\b(time|date|hour|hours|opening|closed|weekend|holiday)\b'),
('administration',r'\b(council|councillor|authority|office|passport|government|department|governor|statutory|official|board)\b'),
('signalisation',r'\b(sign|signage|map|direction)\b'),
('lieux-et-directions',r'\b(where|address|location|place)\b')],
'numerique-technologies':[
('securite-en-ligne',r'\b(password|privacy|security|hack\w*|confidential|secure)\b'),
('messages-et-reseaux',r'\b(email|e-mail|message|facebook|twitter|social|tweet)\b'),
('telephone-et-applications',r'\b(phone|telephone|call|mobile|app|application)\b'),
('internet',r'\b(internet|website|web|online|browser|site)\b'),
('ordinateur',r'\b(computer|screen|keyboard|software|laptop|file|computing)\b'),
('services-numeriques',r'\b(technology|digital|video|data|download|program|programme|platform)\b')],
'culture-fetes':[
('traditions-et-fetes',r'\b(christmas|birthday|festival|eisteddfod|celebrat\w*|tradition\w*|easter|new year|holiday|party|festive)\b'),
('spectacles-et-cinema',r'\b(theat\w*|cinema|film|movie|actor|actress|stage|drama|opera|perform\w*)\b'),
('musique-et-arts',r'\b(music\w*|sing\w*|sang|song|choir|concert|band|album|orchestra|piano|guitar|recording|symphony|composer|composed|tune|jazz|art|dance|dancing)\b')],
'rencontres':[
('origine-et-lieu-de-vie',r'\b(where.*(live|from)|live in|living in|come from|from wales|born in|hometown)\b'),
('se-presenter',r'\b(my name|your name|his name|her name|introduc\w*|years old|pleased to meet|nice to meet)\b'),
('gouts-et-preferences',r'\b(like|prefer|favour\w*|favor\w*|love|hate|enjoy)\b'),
('saluer-et-prendre-conge',r'\b(hello|hi|goodbye|good morning|good evening|good night|good afternoon|thank|thanks|welcome|bye|cheers)\b'),
('poser-des-questions',r'\?|\b(who|what|when|where|why|how)\b'),
('parler-de-soi',r'\b(i|me|my|we|us|our|you|your|he|she|they|meeting|meet|met|conversation)\b')],
'deplacements':[
('train-et-gare',r'\b(train|trains|railway|railroad|rail|station)\b'),
('bus-et-transports-publics',r'\b(bus|buses|coach|tram|metro|public transport|taxi)\b'),
('hebergement',r'\b(hotel|hostel|accommodation|guesthouse|stay|staying)\b'),
('demander-son-chemin',r'\b(direction|lost|where is|how do i get|way to)\b'),
('voiture-et-route',r'\b(car|cars|road|roads|drive|driving|drove|bicycle|bike|cycling|cycle|vehicle|parking|motor|traffic|lorry|truck)\b'),
('se-deplacer',r'\b(travel|journey|trip|transport|arrive|departure|leave|left|walk|walking|went|go|going|come|came|airport|flight|flying|flew)\b')],
'loisirs-sport':[
('mer-et-activites-nautiques',r'\b(swim\w*|swam|fishing|fish|sailing|sail|surf\w*|boat|rowing|kayak|sea|nautical|pool)\b'),
('marche-et-randonnee',r'\b(walk\w*|hike|hiking|rambl\w*|stroll)\b'),
('musique',r'\b(music|song|concert|singing)\b'),
('lecture-et-medias',r'\b(book|read\w*|film|cinema|television|tv|media)\b'),
('sorties-et-vacances',r'\b(holiday|vacation|outing|weekend|festival)\b'),
('sports',r'\b(rugby|football|sport\w*|golf|tennis|hockey|cricket|basketball|baseball|ball|match|team|club|player|league|champion\w*|tournament|run\w*|ran|race|racing|gym|bowl\w*|cycl\w*|bik\w*|play\w*|game|goal|coach|cup|pitch|stadium|athlet\w*|medal|compet\w*|boxing|squash|badminton)\b')],
'alimentation-achats':[
('cafe-et-restaurant',r'\b(coffee|cafe|café|restaurant|waiter|menu|bar|pub)\b'),
('marche-et-commerces',r'\b(shop|shops|market|supermarket|store|butcher|bakery|shopping|retail|stall)\b'),
('cuisine-et-recettes',r'\b(cook\w*|recipe|bake\w*|baking|oven|kitchen|cake|boil|fried|fry|grill)\b'),
('acheter-et-payer',r'\b(buy|bought|purchase|pay|paid|price|money|cost|sale|sell|sold|selling)\b'),
('repas',r'\b(breakfast|lunch|dinner|meal|eat|eating|ate|hungry|hunger|supper|dining)\b'),
('aliments-et-boissons',r'\b(food|bread|milk|tea|water|drink|drinking|beer|wine|fruit|vegetable|meat|fish|cheese|apple|potato|salt|sugar|rice|egg|chocolate|butter|juice|sweet|beef|chicken|wheat|flour|toast|strawberry|ice cream|honey)\b')],
'histoire-patrimoine':[
('arts-et-litterature',r'\b(book|novel|poem|poet|writer|wrote|author|literature|painting|art|literary|biography)\b'),
('traditions-et-fetes',r'\b(tradition|christmas|festival|celebrat\w*|easter|ceremony)\b'),
('musique-et-danse',r'\b(music|dance|dancing|song|singing)\b'),
('langue-bretonne',r'\b(breton|welsh language|language)\b'),
('societe-et-vie-locale',r'\b(council|mayor|society|politic\w*|parliament|election|community|population)\b'),
('histoire-et-patrimoine',r'\b(history|histor\w*|castle|king|queen|monarch|museum|heritage|church|century|centuries|ancient|medieval|royal|prince|princess|duke|earl|abbey|palace|war|battle|reign|ruin|chapel|cathedral|bishop|roman|fort|archaeolog\w*|memorial|historian)\b')],
'maison-quotidien':[
('voisinage',r'\b(neighbor|neighbour|neighborhood|neighbourhood)\b'),
('taches-quotidiennes',r'\b(clean\w*|wash\w*|laundry|tidy|tidying|housework|cook\w*|chores)\b'),
('matin-et-soir',r'\b(morning|evening|night|sleep\w*|asleep|wake|woke|bedtime)\b'),
('pieces-et-mobilier',r'\b(room|rooms|kitchen|bedroom|bathroom|living room|lounge|bed|door|window|table|chair|furniture|stairs|staircase|ceiling|floor|roof|wall|fireplace|corridor)\b'),
('objets-du-quotidien',r'\b(key|keys|bag|lamp|phone|book|bottle|clock|mirror|blanket|towel|cup|plate)\b'),
('maison',r'\b(home|house|houses|housing|cottage|household|dwelling|residen\w*)\b')],
 'travail-etudes':[
('ecole-et-etudes',r'\b(school|university|student|pupil|college|class|exam|education|study|studies|studied|academic|curriculum|lecture|qualification)\b'),
('apprendre',r'\b(learn\w*|teach\w*|taught|read\w*|writ\w*|skill\w*|training)\b'),
('metiers',r'\b(job|jobs|teacher|professor|nurse|career|profession|employee|employ\w*|worker|occupation|post|position|lecturer)\b'),
('lieu-de-travail',r'\b(office|factory|workplace|company|business|workshop|firm)\b'),
('reunions-et-echanges',r'\b(meeting|discussion|exchange|conversation|colleague)\b'),
('projets-et-activites',r'\b(work|working|worked|project|activity|activities|task|job)\b')],
'nature-meteo':[
('animaux',r'\b(animal|bird|dog|cat|horse|sheep|cow|fish|insect|butterfly|species|wildlife|fox|wolf|rabbit|deer|otter|eagle|duck|beetle)\b'),
('plantes-et-jardin',r'\b(plant|plants|garden|flower|tree|trees|leaf|leaves|grass|seed|botanic|oak|woodland)\b'),
('mer-et-littoral',r'\b(sea|ocean|coast|coastal|beach|bay|shore|island|harbour|harbor|maritime|tide|wave|port)\b'),
('campagne-et-paysages',r'\b(mountain|hill|valley|river|lake|landscape|forest|woods|wood|countryside|field|stream|peak|waterfall|nature|natural|land)\b'),
('environnement',r'\b(environment|ecolog\w*|pollution|climate|recycl\w*|biodiversity|conserv\w*)\b'),
('meteo-et-saisons',r'\b(rain|raining|rainy|snow|snowing|sun|sunny|sunshine|weather|wind|storm|winter|summer|spring|autumn|season|cold|warm|hot|cloud|cloudy|frost|sunset|sunrise|dawn)\b')],
'famille-relations':[
('enfants-et-generations',r'\b(child|children|baby|babies|son|daughter|grandson|granddaughter|generation|boy|girl|teenager)\b'),
('couple-et-proches',r'\b(husband|wife|partner|marri\w*|wedding|spouse|couple|fiancé|fiance)\b'),
('amis',r'\b(friend|friends|friendship|companion)\b'),
('emotions-et-sentiments',r'\b(love|happy|sad|afraid|fear|anger|angry|emotion|feeling|feelings|smile|joy)\b'),
('famille',r'\b(family|families|mother|father|brother|sister|grandmother|grandfather|aunt|uncle|cousin|parent|parents|dad|mum|mom|sibling|grandparents|grandparent|relative|relatives|stepfather|stepmother)\b'),
('relations-humaines',r'\b(relationship|relations|together|meet|meeting|met|people)\b')],
}

def prepare(manifest, translations, overrides):
    if set(translations['fr']) != set(translations['en']) or len(translations['fr']) != len(manifest):
        raise ValueError('Translation selections do not match the manifest')
    items = []
    for index, row in enumerate(manifest, 1):
        key = str(index)
        english = translations['en'][key].strip()
        matches = [subdomain for subdomain, pattern in RULES[row['theme']] if re.search(pattern, english, re.I)]
        result = dict(text=row['text'], original_theme=row['theme'], theme=row['theme'],
                      subdomain=matches[0] if matches else None,
                      traduction_fr=translations['fr'][key].strip(), traduction_en=english,
                      classification_status='lexical-proposal', translation_status='machine-draft')
        override = overrides.get(key)
        if override:
            if override['text'] != row['text']:
                raise ValueError(f'Override {index}: original text changed')
            for field in ('theme','subdomain','traduction_fr','traduction_en','needs_linguistic_review'):
                if field in override:
                    result[field] = override[field]
            result['classification_status'] = 'semantic-proposal'
            if 'traduction_fr' in override or 'traduction_en' in override:
                result['translation_status'] = 'targeted-correction'
        if not result['traduction_fr'] or not result['traduction_en']:
            raise ValueError(f'Empty translation for phrase {index}')
        items.append(result)
    return dict(schema_version=1, language='cy', source='common-voice',
                translation_method=translations.get('source','unspecified'), items=items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('translations',type=Path)
    parser.add_argument('--overrides',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    manifest_bytes = args.manifest.read_bytes()
    result = prepare(json.loads(manifest_bytes),json.loads(args.translations.read_text()),
                     json.loads(args.overrides.read_text()) if args.overrides else {})
    result['manifest_sha256'] = hashlib.sha256(manifest_bytes).hexdigest()
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    rows = result['items']
    print(json.dumps(dict(phrases=len(rows),unclassified=sum(not row['subdomain'] for row in rows),
                         corrected_themes=sum(row['theme']!=row['original_theme'] for row in rows),
                         needs_linguistic_review=sum(bool(row.get('needs_linguistic_review')) for row in rows),
                         themes=dict(Counter(row['theme'] for row in rows)))))

if __name__ == '__main__':
    main()
