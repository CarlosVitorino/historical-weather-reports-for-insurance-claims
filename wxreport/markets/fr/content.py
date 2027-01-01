"""French search pages: the method, and guides for the questions people ask after a storm, hail, frost, rain or a
road accident.

Each guide answers one search intent in plain French and links to its sources. Facts used here come from the
research in docs/reports/France check - demand, competitors and data.md; keep them sourced and dated.
Wording: never call our report a certificate or official; say what it shows and where each value comes from.
"""
from datetime import date

from ...content import Page
from . import MIN_DATE, PREFIX, THRESHOLDS_KMH
from . import check as fr_check

UPDATED = date(2026, 12, 9)
T1, T2 = THRESHOLDS_KMH


def _a(href: str, text: str) -> str:
    return f'<a href="{href}" rel="noopener" target="_blank">{text}</a>'


METEO_DATA = _a("https://meteo.data.gouv.fr", "meteo.data.gouv.fr")
GEORISQUES = _a("https://www.georisques.gouv.fr", "Géorisques")
LEGIFRANCE_L122_7 = "article L122-7 du Code des assurances"
MEDIATION = _a("https://www.mediation-assurance.org", "La Médiation de l'Assurance")


def cta(price: str, kind: str = "") -> str:
    """The free check box (every claim type); the order form for a kind outside CHECK_KINDS."""
    if kind in fr_check.CHECK_KINDS:
        return fr_check.box("fr", price, kind=kind)
    href = f"{PREFIX}/commande" + (f"?type={kind}" if kind else "")
    return (f'<div class="cta-box"><div><b>Le temps qu\'il faisait à votre adresse, le jour du sinistre</b>'
            f'<span>Vent, pluie à l\'adresse heure par heure, orage et grêle observés, gel, neige, verglas, '
            f'brouillard et vigilances Météo-France, station par station, avec distance et direction. '
            f'{price}.</span></div>'
            f'<a class="btn btn-amber" href="{href}">Obtenir mon relevé</a></div>')


def pages(price: str) -> tuple[list[Page], dict[str, Page]]:
    c = cta(price)
    methodology = Page(
        path=f"{PREFIX}/methodologie", title="Méthode : d'où viennent les mesures du relevé — Weather Evidence",
        h1="Comment le relevé est construit", eyebrow="Méthode", updated=UPDATED,
        description="Les sources et la méthode du relevé météo à l'adresse : stations Météo-France, pluie radar à "
                    "1 km, phénomènes observés, vigilances, distance et direction, codes qualité et empreintes.",
        body=f"""<p>Le relevé répond à une question : <b>quel temps a-t-il fait à cette adresse, ce jour-là ?</b> Il
n'invente rien : chaque valeur vient d'une source publique nommée, et chaque mesure de station indique sa station,
sa distance et sa direction.</p>
<h2>Les sources</h2>
<ul><li><b>Météo-France, données climatologiques de base horaires</b>, publiées sur {METEO_DATA} sous Licence Ouverte
(Etalab 2.0). Une ligne par station et par heure : vent moyen sur 10 minutes, rafale instantanée maximale et son
heure, direction, pluie, température, visibilité, température de la chaussée, neige au sol, et un code qualité pour
chaque valeur.</li>
<li><b>Météo-France, données climatologiques quotidiennes</b> : la pluie et les températures de tous les postes,
y compris ceux qui ne mesurent qu'une fois par jour, et les <b>phénomènes observés</b> par les stations principales :
orage, grêle, grésil, neige, verglas, brouillard, gelée.</li>
<li><b>Météo-France, réanalyse COMEPHORE</b> : la pluie de chaque heure sur une grille de 1 km, calculée à partir
des radars et recalée sur les pluviomètres, depuis 1997. C'est la pluie à votre adresse même ; elle est publiée
environ un à deux mois après chaque mois.</li>
<li><b>Météo-France, archive des bulletins de vigilance</b> (depuis le 28 novembre 2022) : les couleurs en vigueur
dans le département, phénomène par phénomène, heure par heure.</li>
<li><b>Base Adresse Nationale</b> (Géoplateforme de l'IGN) pour placer l'adresse, ou le point que vous placez sur la
carte.</li>
<li><b>Géorisques</b> pour les arrêtés de catastrophe naturelle de la commune.</li></ul>
<h2>La méthode</h2>
<ol><li>L'adresse est placée sur la carte ; vous vérifiez le point avant de payer.</li>
<li>Toutes les stations Météo-France à moins de 50 km sont retenues, avec leur distance et leur direction depuis
l'adresse.</li>
<li>La journée est celle de l'heure de Paris, de 0 h à 24 h (23 ou 25 heures aux changements d'heure). La veille et
le lendemain sont ajoutés.</li>
<li>La première page répond en une phrase pour le type de sinistre (par exemple : seuil de 100 km/h atteint ou non à
la station la plus proche), avec la carte, les chiffres clés et la courbe du jour. La deuxième page donne les
constatations utiles au sinistre, avec la station et la distance de chacune ; les phénomènes sans rien de notable tiennent
en une ligne. Les annexes techniques donnent le détail heure par heure, les sources et les lignes Météo-France telles
que publiées. Les vitesses publiées en m/s sont converties en km/h (× 3,6). Rien d'autre n'est recalculé.</li>
<li>Le type de sinistre choisi à la commande décide de ce que les deux premières pages mettent en avant : chaque relevé
contient toutes les données.</li>
<li>Les seuils de {T1} et {T2} km/h, les plus courants dans les contrats, sont vérifiés station par station.</li>
<li>Chaque fichier utilisé est conservé avec son adresse, l'heure de récupération et son empreinte SHA-256 : le même
jeu de données produit toujours le même PDF et la même référence.</li></ol>
<h2>Les limites</h2>
<p>Aucune station n'est exactement à votre adresse : le vent peut y avoir été plus fort ou plus faible. La grêle et
les orages ne sont notés que par quelques stations principales : leur absence aux stations ne prouve pas leur absence
chez vous. Les données de foudre et de radar grêle détaillées sont commerciales et ne sont pas dans le relevé. Les
données récentes sont « brutes » jusqu'à leur validation par Météo-France, et le relevé l'indique. Le relevé n'est pas un
certificat délivré par Météo-France, ni une expertise ; Weather Evidence n'est pas affilié à Météo-France.</p>{c}""")

    certificat = Page(
        path=f"{PREFIX}/guides/certificat-intemperie", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Certificat d'intempérie : à quoi il sert, prix et comment l'obtenir",
        h1="Certificat d'intempérie : à quoi il sert et comment l'obtenir", eyebrow="Guide", updated=UPDATED,
        description="Le certificat d'intempérie atteste du vent, de la pluie ou de la grêle à une date et un lieu. "
                    "Qui le délivre, combien il coûte, et l'alternative en une minute.",
        body=f"""<p>Après une tempête, l'assureur peut demander de prouver que le vent a atteint le seuil prévu par le
contrat, souvent {T1} km/h. Le <b>certificat d'intempérie</b> (aussi appelé attestation d'intempérie ou attestation
météo) est le document qui rapporte les mesures d'une station météo à une date donnée.</p>
<h2>Qui le délivre ?</h2>
<p>Météo-France délivre des certificats payants, commandés en ligne sur son site de services. Des prestataires privés
en établissent aussi, à partir des mêmes données publiques. Ni la mairie ni la préfecture ne délivrent de certificat
d'intempérie.</p>
<h2>Combien coûte-t-il ?</h2>
<p>Comptez environ 75 à 80 € chez Météo-France (66,50 € HT), avec un délai de quelques jours ; les prestataires
privés sont généralement entre 30 et 50 €. Certains contrats prévoient le remboursement du certificat si le sinistre
est indemnisé : vérifiez le vôtre. Il n'existe pas de certificat gratuit, mais les mesures elles-mêmes sont publiques
et gratuites sur {METEO_DATA}.</p>
<h2>Que doit-il contenir ?</h2>
<ul><li>La station de mesure, et sa distance par rapport au bien.</li>
<li>La date et l'heure des mesures.</li>
<li>La rafale maximale (vent instantané), pas seulement le vent moyen.</li>
<li>Pour la pluie : les cumuls horaires.</li></ul>
<h2>L'alternative : notre relevé à l'adresse</h2>
<p>Notre relevé n'est pas un certificat délivré par Météo-France. Il reprend les données publiques de Météo-France
autour de votre adresse : rafales de chaque station à moins de 50 km avec leur distance et leur direction et les
seuils de {T1} et {T2} km/h, pluie à l'adresse heure par heure, températures, orage, grêle, neige ou brouillard
observés, vigilances du jour, pour {price}, en une minute environ. Il vous dit tout de suite si les
stations proches ont mesuré des vents de tempête, avant de commander un certificat ou de contester un refus.</p>{c}""")

    seuil = Page(
        path=f"{PREFIX}/guides/tempete-100-km-h-assurance", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title=f"Prouver le vent à son assurance après une tempête : le seuil de {T1} km/h",
        h1=f"Tempête et assurance\u00a0: comment prouver le vent ({T1} km/h)", eyebrow="Guide", updated=date(2027, 1, 1),
        description=f"Pourquoi l'assureur demande des vents de {T1} km/h, quelle station compte, et comment prouver la "
                    "tempête à votre adresse.",
        body=f"""<p><b>Pour prouver à votre assureur la force du vent, joignez à votre déclaration la rafale maximale
mesurée par les stations Météo-France proches de chez vous, le jour du sinistre.</b> La plupart des contrats demandent
au moins {T1} km/h. Deux documents donnent cette mesure :</p>
<table class="ctable"><thead><tr><th></th><th>Certificat d'intempérie de Météo-France</th><th>Notre relevé à l'adresse</th></tr></thead>
<tbody><tr><td>Qui l'établit</td><td>Météo-France</td><td>Weather Evidence, à partir des données publiques de Météo-France</td></tr>
<tr><td>Stations</td><td>Celle que Météo-France retient</td><td>Toutes celles à moins de 50 km, avec distance et direction</td></tr>
<tr><td>Délai</td><td>Quelques jours</td><td>Une minute environ, dès le lendemain de la tempête</td></tr>
<tr><td>Prix</td><td>Environ 75 à 80 €</td><td>{price}</td></tr>
<tr><td>À choisir si</td><td>Votre assureur exige un document délivré par Météo-France</td><td>Votre assureur demande une
preuve des mesures, ou vous voulez vérifier un refus</td></tr></tbody></table>
<p>Aucun assureur n'est obligé d'accepter l'un ou l'autre : demandez-lui ce qu'il attend avant de payer.</p>
<h2>Ce que dit la loi</h2>
<p>La garantie tempête est obligatoire dans les contrats qui couvrent l'incendie
({LEGIFRANCE_L122_7}). Mais c'est le <b>contrat</b> qui définit ce qu'est une tempête.</p>
<h2>Ce que disent la plupart des contrats</h2>
<p>La plupart des assureurs retiennent des vents d'au moins <b>{T1} km/h</b>, certains {T2} km/h, d'autres aucun
chiffre. Beaucoup acceptent une seconde preuve : des dommages à plusieurs bâtiments de bonne construction dans le
voisinage, souvent dans un rayon de quelques kilomètres. Relisez la définition de votre contrat : c'est elle qui
s'applique.</p>
<h2>Quelle mesure compte ?</h2>
<p>En pratique, l'assureur regarde la <b>rafale maximale</b> mesurée par la station Météo-France la plus proche. Le
piège : cette station peut être à 15 ou 20 km, dans une zone où la rafale a été plus faible. Une rafale de plus de
{T1} km/h ailleurs en France ne prouve rien pour votre commune.</p>
<h2>Comment le prouver</h2>
<ol><li>Notez la date et, si possible, l'heure des dégâts.</li>
<li>Regardez les mesures de <b>toutes</b> les stations proches, pas seulement la plus proche : si plusieurs ont
mesuré plus de {T1} km/h autour de vous, c'est un argument.</li>
<li>Rassemblez les preuves de dégâts chez les voisins (photos datées, attestations) si votre contrat retient ce
critère.</li>
<li>Déclarez le sinistre dans le délai du contrat (au moins 5 jours ouvrés, article L113-2 du Code des assurances ;
les assureurs l'allongent parfois après une grande tempête).</li></ol>
<p>Notre relevé donne en une page la rafale maximale de chaque station à moins de 50 km, sa distance et sa direction,
et combien de stations ont dépassé {T1} et {T2} km/h.</p>{c}""")

    refus = Page(
        path=f"{PREFIX}/guides/refus-assurance-tempete", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Refus de l'assurance après une tempête : vent insuffisant, que faire ?",
        h1="L'assureur refuse votre sinistre tempête : que faire ?", eyebrow="Guide", updated=UPDATED,
        description=f"L'assureur dit que le vent n'a pas atteint {T1} km/h ? Les étapes pour vérifier les mesures, "
                    "contester et saisir le médiateur.",
        body=f"""<p>Le motif le plus fréquent : « le vent n'a pas atteint {T1} km/h ». Il repose presque toujours sur la
mesure d'<b>une</b> station, parfois éloignée.</p>
<h2>1. Demandez sur quoi repose le refus</h2>
<p>Demandez par écrit la station utilisée, sa distance et la valeur retenue, ainsi que le rapport de l'expert.</p>
<h2>2. Vérifiez les autres stations</h2>
<p>Si une autre station plus proche, ou plusieurs stations autour de vous, ont mesuré plus de {T1} km/h, le refus
est contestable. Vérifiez aussi l'heure : la plus forte rafale a pu être mesurée la veille ou le lendemain si la
tempête a passé minuit.</p>
<h2>3. Utilisez l'autre critère du contrat</h2>
<p>Beaucoup de contrats retiennent aussi les dommages à plusieurs bâtiments de bonne construction dans le voisinage.
Ce critère suffit à lui seul quand le contrat le prévoit, même si la station n'a pas mesuré {T1} km/h.</p>
<h2>4. Contestez par écrit, puis saisissez le médiateur</h2>
<p>Adressez une réclamation écrite au service réclamations de l'assureur, avec vos pièces. Sans réponse satisfaisante,
vous pouvez saisir gratuitement {MEDIATION}. Vous pouvez aussi demander une contre-expertise. L'action contre
l'assureur se prescrit par deux ans (article L114-1 du Code des assurances).</p>
<p>Notre relevé liste toutes les stations à moins de 50 km avec leur rafale maximale, leur distance et l'heure : une
base pour vérifier la mesure retenue par l'assureur.</p>{c}""")

    station = Page(
        path=f"{PREFIX}/guides/station-meteo-la-plus-proche", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Station météo la plus proche : retrouver le vent et la pluie d'un jour passé",
        h1="Trouver la station météo la plus proche et ses relevés d'un jour passé", eyebrow="Guide",
        updated=UPDATED,
        description="Où trouver les mesures horaires des stations Météo-France pour une date passée, comment lire "
                    "rafales et vent moyen, et quelle station est la plus proche.",
        body=f"""<p>Météo-France publie gratuitement les mesures de ses stations sur {METEO_DATA} : un fichier par
département et par période, une ligne par station et par heure.</p>
<h2>Lire les mesures de vent</h2>
<ul><li><b>FF</b> : vent moyen sur 10 minutes, en m/s.</li>
<li><b>FXI</b> : rafale instantanée maximale de l'heure, en m/s, et <b>HXI</b> son heure (UTC).</li>
<li>Pour passer en km/h, multipliez par 3,6 : 27,8 m/s = 100 km/h.</li>
<li>Les heures sont en UTC : ajoutez 1 heure en hiver et 2 heures en été pour l'heure de Paris.</li></ul>
<h2>Les limites</h2>
<p>Les fichiers sont lourds (des millions de lignes), toutes les stations ne mesurent pas le vent, et les données
récentes ne sont pas encore validées. Il faut aussi calculer soi-même la distance de chaque station à l'adresse.</p>
<p>Notre relevé fait ce travail pour vous : toutes les stations à moins de 50 km, triées par distance, avec leur
direction, leurs rafales et l'heure de Paris.</p>{c}""")

    historique = Page(
        path=f"{PREFIX}/guides/historique-meteo-date", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Historique météo d'une date et d'une commune : où trouver les relevés",
        h1="Historique météo : le temps qu'il a fait à une date passée", eyebrow="Guide", updated=UPDATED,
        description="Quel temps faisait-il tel jour dans votre commune ? Les sources publiques gratuites, leurs "
                    "limites, et un relevé à l'adresse en une minute.",
        body=f"""<p>Pour savoir quel temps il faisait à une date passée, trois sources publiques existent.</p>
<ul><li><b>Les données Météo-France</b> sur {METEO_DATA} : mesures horaires et quotidiennes de chaque station
depuis des décennies.</li>
<li><b>Les bulletins de vigilance</b> de Météo-France, qui disent si votre département était en vigilance orange ou
rouge.</li>
<li><b>{GEORISQUES}</b> : les arrêtés de catastrophe naturelle de chaque commune (inondations, coulées de boue…).</li></ul>
<h2>Pour une déclaration de sinistre</h2>
<p>L'assureur s'intéresse à une mesure précise : la rafale maximale près du bien, le jour des dégâts. Un historique
« de la ville » ne suffit pas toujours : il faut savoir quelle station a mesuré quoi, et à quelle distance.</p>
<p>Notre relevé rassemble ces trois sources pour toute date depuis {MIN_DATE.year} et toute adresse en France
métropolitaine : mesures des stations proches, pluie à l'adresse, phénomènes observés, vigilances et arrêtés.</p>{c}""")


    grele = Page(
        path=f"{PREFIX}/guides/grele-assurance-preuve", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Grêle : prouver l'orage de grêle pour l'assurance habitation ou auto",
        h1="Dégâts de grêle : comment prouver l'orage à votre adresse", eyebrow="Guide", updated=UPDATED,
        description="Toiture, véranda ou voiture abîmées par la grêle : ce que couvre l'assurance, ce que "
                    "Météo-France observe, et comment documenter l'orage du jour.",
        body=f"""<p>La grêle est couverte par la garantie « tempête, grêle, neige » des contrats habitation qui
couvrent l'incendie ({LEGIFRANCE_L122_7}, pour les toitures). Pour une voiture, c'est la garantie « événements
climatiques » ou « tous risques » du contrat auto qui joue, selon votre formule.</p>
<h2>Ce que l'assureur regarde</h2>
<p>Pour la grêle, il n'y a pas de seuil comme les {T1} km/h du vent : l'assureur vérifie surtout que l'épisode a bien
eu lieu ce jour-là, près du bien, et que les dégâts y correspondent. Un orage confirmé, des rafales et une pluie
intense au même moment rendent la déclaration cohérente.</p>
<h2>Ce que Météo-France publie gratuitement</h2>
<ul><li>Les <b>phénomènes observés</b> chaque jour par les stations principales : grêle, grésil, orage, éclairs.
Elles sont peu nombreuses (quelques-unes par département).</li>
<li>Les <b>rafales et la pluie heure par heure</b> de toutes les stations, et la <b>pluie à votre adresse</b> sur une
grille de 1 km (radar et pluviomètres).</li>
<li>La <b>vigilance orages</b> du département, si elle était jaune, orange ou rouge.</li></ul>
<p>La grêle tombe en couloirs de quelques kilomètres : une station voisine peut ne rien avoir vu. Les données de
foudre et de grêle détaillées (radar, impacts) sont commerciales.</p>
<h2>Que faire</h2>
<ol><li>Photographiez les dégâts et les grêlons le jour même (avec une pièce ou une règle pour l'échelle).</li>
<li>Déclarez le sinistre dans le délai du contrat : au moins 5 jours ouvrés (article L113-2 du Code des assurances).</li>
<li>Joignez un relevé des conditions du jour : orage observé, rafales, pluie intense et vigilance.</li></ol>{cta(price, "grele")}""")

    gel = Page(
        path=f"{PREFIX}/guides/gel-canalisations-assurance", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Canalisations gelées, neige, verglas : prouver le gel pour l'assurance",
        h1="Gel, neige et canalisations gelées : prouver les températures du jour", eyebrow="Guide",
        updated=UPDATED,
        description="Canalisation éclatée par le gel, toiture sous la neige : ce que couvre l'assurance, et comment "
                    "retrouver les températures heure par heure près de chez vous.",
        body=f"""<p>Une canalisation qui gèle puis éclate relève en général de la garantie <b>dégâts des eaux</b> ou
d'une garantie « gel » du contrat habitation. Le poids de la neige sur la toiture relève de la garantie « tempête,
grêle, neige » ({LEGIFRANCE_L122_7}).</p>
<h2>Les conditions à vérifier dans votre contrat</h2>
<p>Beaucoup de contrats excluent le gel si le logement n'était pas chauffé, ou s'il était inoccupé sans que l'eau ait
été coupée et les canalisations vidées. Relisez ces clauses : ce sont elles que l'assureur appliquera.</p>
<h2>Ce que montrent les données Météo-France</h2>
<ul><li>La <b>température heure par heure</b> aux stations proches, le minimum de la nuit et le nombre d'heures à
0 °C ou moins.</li>
<li>Les minima de tous les thermomètres à moins de 30 km, y compris les postes qui ne relèvent qu'une fois par jour.</li>
<li>La <b>neige au sol</b>, et la neige, le verglas et la gelée observés par les stations principales.</li>
<li>La <b>vigilance</b> « neige-verglas » ou « grand froid » du département.</li></ul>
<p>Une nuit à -6 °C après plusieurs jours de gel explique une canalisation éclatée ; un minimum de +3 °C appelle une
autre explication. Les températures sont mesurées sous abri, à 1,5 m du sol : les surfaces exposées peuvent être plus
froides.</p>{cta(price, "gel")}""")

    eau = Page(
        path=f"{PREFIX}/guides/pluie-degat-des-eaux-inondation", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Fortes pluies, dégât des eaux, inondation : combien de pluie est tombée chez vous ?",
        h1="Fortes pluies et inondation : la pluie tombée à votre adresse", eyebrow="Guide", updated=UPDATED,
        description="Infiltration, dégât des eaux, inondation ou coulée de boue : quelle garantie s'applique, la "
                    "catastrophe naturelle, et la pluie mesurée heure par heure à votre adresse.",
        body=f"""<p>Après de fortes pluies, trois garanties peuvent jouer, et la pluie tombée ce jour-là aide à
savoir laquelle.</p>
<h2>Quelle garantie ?</h2>
<ul><li><b>Dégâts des eaux</b> : fuite, débordement, infiltration par la toiture selon les contrats. Les infiltrations
par les murs ou les remontées sont souvent exclues.</li>
<li><b>Tempête</b> : la pluie qui entre par un toit abîmé par le vent relève de la garantie tempête (voir
<a href="{PREFIX}/guides/fuite-toiture-forte-pluie-assurance">fuite de toiture après de fortes pluies</a>).</li>
<li><b>Catastrophe naturelle</b> : inondation, ruissellement, coulée de boue d'une intensité anormale, lorsqu'un
<b>arrêté</b> reconnaît l'état de catastrophe naturelle pour la commune. Vous avez alors 30 jours après la
publication de l'arrêté au Journal officiel pour déclarer le sinistre, s'il n'est pas déjà déclaré ; la franchise
légale est de 380 € pour les biens d'habitation.</li></ul>
<h2>Combien a-t-il plu ?</h2>
<p>Le pluviomètre le plus proche peut être à 10 km, et un orage peut déverser 40 mm sur un quartier et 5 mm sur le
suivant. Météo-France publie la réanalyse <b>COMEPHORE</b> : la pluie de chaque heure sur une grille de 1 km, à partir
des radars et des pluviomètres. C'est la meilleure estimation publique de la pluie tombée à une adresse précise. Elle
est publiée environ un à deux mois après chaque mois ; en attendant, les pluviomètres proches donnent l'ordre de
grandeur.</p>
<p>Pour la catastrophe naturelle, la commune dépose la demande ; les arrêtés sont publiés sur {GEORISQUES}.</p>
{cta(price, "eau")}""")

    toiture = Page(
        path=f"{PREFIX}/guides/fuite-toiture-forte-pluie-assurance", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Fuite de toiture après de fortes pluies : l'assurance paie-t-elle ?",
        h1="Fuite de toiture après de fortes pluies : ce que l'assurance couvre", eyebrow="Guide", updated=UPDATED,
        description="Toit qui fuit après un orage ou de fortes pluies : garantie tempête ou dégât des eaux, refus pour "
                    "défaut d'entretien, et le vent et la pluie mesurés près de chez vous ce jour-là.",
        body=f"""<p>Le toit a fui pendant de fortes pluies. L'assureur va d'abord chercher <b>pourquoi</b> l'eau est
entrée : c'est la cause qui décide de la garantie, et souvent du refus.</p>
<h2>Trois situations, trois réponses</h2>
<ul><li><b>Le vent a abîmé le toit</b> (tuiles envolées, faîtage arraché, arbre tombé), puis la pluie est entrée :
c'est la garantie <b>tempête</b> ({LEGIFRANCE_L122_7}). Elle couvre en général la toiture et les dégâts de la pluie
à l'intérieur, si le vent a atteint le seuil du contrat (souvent {T1} km/h) ou si plusieurs bâtiments voisins ont
été touchés.</li>
<li><b>La grêle a percé la couverture</b> (tuiles cassées, velux, panneaux) : même garantie, « tempête, grêle,
neige ».</li>
<li><b>Le toit a fui sans être abîmé</b>, sous une pluie forte ou longue : c'est la garantie <b>dégâts des
eaux</b>, si votre contrat couvre les infiltrations par la toiture. Elle paie alors les dégâts à l'intérieur, pas la
réparation du toit lui-même.</li></ul>
<h2>Le motif de refus le plus fréquent : l'usure</h2>
<p>Tuiles poreuses, solins décollés, gouttières bouchées : l'assureur peut retenir un <b>défaut d'entretien</b> et
refuser. Face à cet argument, la météo du jour compte : des rafales fortes ou une pluie exceptionnelle au moment de
la fuite montrent qu'un événement extérieur l'a provoquée. À l'inverse, si les stations proches n'ont mesuré qu'un
vent modéré et une pluie ordinaire, mieux vaut le savoir avant de contester.</p>
<h2>Que faire</h2>
<ol><li>Limitez les dégâts (bâche, seaux, couper l'électricité de la pièce) sans monter sur le toit par mauvais
temps.</li>
<li>Photographiez le toit vu du sol, les tuiles tombées, les traces à l'intérieur, avec la date.</li>
<li>Déclarez le sinistre dans le délai du contrat : au moins 5 jours ouvrés (article L113-2 du Code des assurances).
Locataire, prévenez aussi le propriétaire ; en copropriété, le syndic.</li>
<li>Notez l'heure de la fuite, et joignez un relevé des conditions du jour : vent et pluie.</li></ol>
<h2>Ce que montre notre relevé, et ce qu'il ne montre pas</h2>
<ul><li>La <b>rafale maximale</b> de chaque station Météo-France à moins de 50 km, son heure, sa distance et sa
direction, et combien ont dépassé {T1} km/h.</li>
<li>La <b>pluie heure par heure</b> aux pluviomètres proches et, une fois publiée, <b>à votre adresse</b> sur une
grille de 1 km (réanalyse COMEPHORE, publiée un à deux mois après chaque mois). Pour une date récente, le relevé le
dit et donne les pluviomètres.</li>
<li>La grêle et les orages observés par les stations principales, et la vigilance du département.</li></ul>
<p>Le relevé ne dit pas dans quel état était votre toit : ce point relève de l'expert. Il dit ce que le temps a
fait autour de chez vous ce jour-là.</p>
{cta(price, "eau")}""")

    vigilance = Page(
        path=f"{PREFIX}/guides/vigilance-orange-rouge-assurance", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Vigilance orange ou rouge le jour du sinistre : retrouver l'historique et ce qu'elle prouve",
        h1="Vigilance orange ou rouge : retrouver celle du jour du sinistre", eyebrow="Guide", updated=UPDATED,
        description="Votre département était-il en vigilance orange ou rouge ce jour-là ? Où retrouver l'historique "
                    "des vigilances Météo-France, et ce qu'elles prouvent pour l'assurance.",
        body=f"""<p>La carte de vigilance de Météo-France signale chaque jour, par département, les phénomènes
dangereux : vent violent, pluie-inondation, orages, crues, neige-verglas, canicule, grand froid, avalanches,
vagues-submersion. Jaune : soyez attentif ; orange : soyez très vigilant ; rouge : vigilance absolue.</p>
<h2>Retrouver la vigilance d'un jour passé</h2>
<p>Météo-France publie en données ouvertes tous ses bulletins de vigilance depuis le <b>28 novembre 2022</b>, avec
les heures de début et de fin de chaque couleur. Plusieurs bulletins se succèdent dans la journée : la couleur en
vigueur à une heure donnée est celle du dernier bulletin publié avant.</p>
<h2>Ce qu'elle prouve, et ce qu'elle ne prouve pas</h2>
<p>Une vigilance est une <b>prévision</b> pour tout un département : elle ne prouve pas qu'il y a eu des vents de
{T1} km/h ou une inondation chez vous, et elle ne déclenche aucune garantie à elle seule. Elle situe en revanche
votre sinistre dans un épisode reconnu par Météo-France, et elle accompagne utilement les mesures des stations
proches.</p>{c}""")

    route = Page(
        path=f"{PREFIX}/guides/accident-verglas-brouillard-meteo", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title="Accident de la route : prouver le verglas, le brouillard ou la pluie à l'heure de l'accident",
        h1="Accident de la route : les conditions météo à l'heure et au lieu de l'accident", eyebrow="Guide",
        updated=UPDATED,
        description="Verglas, brouillard, pluie, vent : comment documenter la météo au lieu et à l'heure d'un "
                    "accident, et ce que cela change pour l'assurance.",
        body=f"""<p>Après un accident, il est utile de documenter les conditions : visibilité, verglas, pluie, vent.
Elles se décrivent dans le constat amiable, et des mesures datées les appuient ensuite.</p>
<h2>Ce que la météo change, et ce qu'elle ne change pas</h2>
<p>Le Code de la route impose d'adapter sa vitesse aux conditions (article R413-17) : la météo n'exonère en général
pas le conducteur de sa responsabilité. Elle compte en revanche pour reconstituer les circonstances, pour un litige
sur le déroulement de l'accident, ou pour un dommage causé par un élément extérieur (arbre tombé par grand vent,
chaussée inondée).</p>
<h2>Les mesures utiles</h2>
<ul><li><b>Visibilité</b> heure par heure aux stations qui la mesurent, et le brouillard observé.</li>
<li><b>Température de l'air</b> et, sur certaines stations, <b>de la chaussée</b>, pour le verglas.</li>
<li><b>Pluie</b> heure par heure, à l'adresse même (grille de 1 km) et aux pluviomètres proches.</li>
<li><b>Rafales</b> et la <b>vigilance</b> « neige-verglas » du département.</li></ul>
<p>Indiquez à la commande le lieu de l'accident (adresse ou point sur la carte) et la date : le relevé donne les
mesures heure par heure, à vous de lire l'heure de l'accident.</p>{cta(price, "route")}""")

    guides = [certificat, seuil, refus, toiture, grele, eau, gel, vigilance, route, station, historique]
    return guides, {p.path: p for p in [methodology, *guides]}


def related(path: str, guides: list[Page]) -> list[Page]:
    return [g for g in guides if g.path != path][:3]
