"""French search pages: the method, and guides for the questions people ask after a storm.

Each guide answers one search intent in plain French and links to its sources. Facts used here come from the
research in docs/reports/France check - demand, competitors and data.md; keep them sourced and dated.
Wording: never call our report a certificate or official; say what it shows and where each value comes from.
"""
from datetime import date

from ..content import Page
from . import MIN_DATE, PREFIX, THRESHOLDS_KMH

UPDATED = date(2026, 12, 8)
T1, T2 = THRESHOLDS_KMH


def _a(href: str, text: str) -> str:
    return f'<a href="{href}" rel="noopener" target="_blank">{text}</a>'


METEO_DATA = _a("https://meteo.data.gouv.fr", "meteo.data.gouv.fr")
GEORISQUES = _a("https://www.georisques.gouv.fr", "Géorisques")
LEGIFRANCE_L122_7 = "article L122-7 du Code des assurances"
MEDIATION = _a("https://www.mediation-assurance.org", "La Médiation de l'Assurance")


def cta(price: str) -> str:
    return (f'<div class="cta-box"><div><b>Les rafales mesurées près de votre adresse, le jour du sinistre</b>'
            f'<span>Chaque station Météo-France à moins de 50 km, sa distance, sa direction, la rafale maximale et '
            f'l\'heure, avec les seuils de {T1} et {T2} km/h. {price}.</span></div>'
            f'<a class="btn btn-amber" href="{PREFIX}/commande">Obtenir mon relevé</a></div>')


def pages(price: str) -> tuple[list[Page], dict[str, Page]]:
    c = cta(price)
    methodology = Page(
        path=f"{PREFIX}/methodologie", title="Méthode : d'où viennent les mesures du relevé — Weather Evidence",
        h1="Comment le relevé est construit", eyebrow="Méthode", updated=UPDATED,
        description="Les sources et la méthode du relevé météo à l'adresse : stations Météo-France, distance et "
                    "direction, rafales, codes qualité, heure de Paris et empreintes des fichiers.",
        body=f"""<p>Le relevé répond à une question : <b>qu'ont mesuré les stations météo les plus proches de cette
adresse, ce jour-là ?</b> Il n'estime rien et ne mélange rien : chaque valeur vient d'une station nommée.</p>
<h2>Les sources</h2>
<ul><li><b>Météo-France, données climatologiques de base horaires</b>, publiées sur {METEO_DATA} sous Licence Ouverte
(Etalab 2.0). Une ligne par station et par heure : vent moyen sur 10 minutes, rafale instantanée maximale et son
heure, direction, pluie, température, et un code qualité pour chaque valeur.</li>
<li><b>Base Adresse Nationale</b> (Géoplateforme de l'IGN) pour placer l'adresse, ou le point que vous placez sur la
carte.</li>
<li><b>Géorisques</b> pour les arrêtés de catastrophe naturelle de la commune.</li></ul>
<h2>La méthode</h2>
<ol><li>L'adresse est placée sur la carte ; vous vérifiez le point avant de payer.</li>
<li>Toutes les stations Météo-France à moins de 50 km sont retenues, avec leur distance et leur direction depuis
l'adresse.</li>
<li>La journée est celle de l'heure de Paris, de 0 h à 24 h (23 ou 25 heures aux changements d'heure). La veille et
le lendemain sont ajoutés.</li>
<li>Pour chaque station : rafale maximale, heure, direction, vent moyen maximal et pluie. Les vitesses publiées en
m/s sont converties en km/h (x 3,6). Rien d'autre n'est recalculé.</li>
<li>Les seuils de {T1} et {T2} km/h, les plus courants dans les contrats, sont vérifiés station par station.</li>
<li>Chaque fichier utilisé est conservé avec son adresse, l'heure de récupération et son empreinte SHA-256 : le même
jeu de données produit toujours le même PDF et la même référence.</li></ol>
<h2>Les limites</h2>
<p>Aucune station n'est exactement à votre adresse : le vent peut y avoir été plus fort ou plus faible. Les données
récentes sont « brutes » jusqu'à leur validation par Météo-France, et le relevé l'indique. Le relevé n'est pas un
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
<p>Comptez environ 60 à 75 € chez Météo-France selon les options, avec un délai de quelques jours ; les prestataires
privés sont généralement entre 30 et 50 €. Certains contrats prévoient le remboursement du certificat si le sinistre
est indemnisé : vérifiez le vôtre. Il n'existe pas de certificat gratuit, mais les mesures elles-mêmes sont publiques
et gratuites sur {METEO_DATA}.</p>
<h2>Que doit-il contenir ?</h2>
<ul><li>La station de mesure, et sa distance par rapport au bien.</li>
<li>La date et l'heure des mesures.</li>
<li>La rafale maximale (vent instantané), pas seulement le vent moyen.</li>
<li>Pour la pluie : les cumuls horaires.</li></ul>
<h2>L'alternative : notre relevé à l'adresse</h2>
<p>Notre relevé n'est pas un certificat délivré par Météo-France. Il reprend les mesures officielles de toutes les
stations Météo-France à moins de 50 km de votre adresse, avec leur distance et leur direction, la rafale maximale,
son heure et les seuils de {T1} et {T2} km/h, pour {price}, en une minute environ. Il vous dit tout de suite si les
stations proches ont mesuré des vents de tempête, avant de commander un certificat ou de contester un refus.</p>{c}""")

    seuil = Page(
        path=f"{PREFIX}/guides/tempete-100-km-h-assurance", guide=True, parent=("Guides", f"{PREFIX}/guides"),
        title=f"Tempête et assurance habitation : le seuil de {T1} km/h et comment le prouver",
        h1=f"Tempête et assurance : le seuil de {T1} km/h", eyebrow="Guide", updated=UPDATED,
        description=f"Pourquoi l'assureur demande des vents de {T1} km/h, quelle station compte, et comment prouver la "
                    "tempête à votre adresse.",
        body=f"""<p>La garantie tempête est obligatoire dans les contrats qui couvrent l'incendie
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
<p>Notre relevé couvre toute date depuis {MIN_DATE.year} pour toute adresse en France métropolitaine.</p>{c}""")

    guides = [certificat, seuil, refus, station, historique]
    return guides, {p.path: p for p in [methodology, *guides]}


def related(path: str, guides: list[Page]) -> list[Page]:
    return [g for g in guides if g.path != path][:3]
