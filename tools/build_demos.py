#!/usr/bin/env python3
"""Build the sector demo pages from docs/index.html (the construction demo).

Usage: python3 tools/build_demos.py <folder with vNNNN.mp4 clips>
Each sector gets docs/<slug>/index.html plus its frame sequences in docs/<slug>/f/.
"""
import html, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
CLIPS = sys.argv[1] if len(sys.argv) > 1 else None
NF = 28  # frames per clip

# (fr, en) pairs everywhere. clips: hero, 3 chapters, end -> (clip id, start seconds, duration seconds)
S = {}
S["bateaux"] = dict(
    brand="ALBAN", accent="#7cc4ff", since="1962",
    kind=("Chantier naval", "Boatyard"),
    clips=[(27539, 0, 12), (4687, 0, 12), (4698, 0, 12), (4697, 0, 12), (4446, 0, 12)],
    h1=(["Nés à terre,", "faits pour", "le large."], ["Born ashore,", "built for", "open water."]),
    heroP=("Voiliers et vedettes construits à la main, un par un. Continuez à défiler : le bateau prend la mer avec vous.",
           "Sailboats and launches built by hand, one at a time. Keep scrolling: the boat goes to sea with you."),
    band1=("Voiliers / Vedettes / Refit / Hivernage /", "Sailboats / Launches / Refit / Winter storage /"),
    band2=("Bois / Composite / Gréement / Accastillage /", "Timber / Composite / Rigging / Deck gear /"),
    sayP=("Nous ne construisons jamais deux fois le même bateau. Chaque coque est tracée pour son propriétaire, bordée à la main, et mise à l'eau par ceux qui l'ont faite.",
          "We never build the same boat twice. Each hull is drawn for its owner, planked by hand, and launched by the people who made it."),
    facts=[(62, "années de chantier", "years in the yard"), (318, "bateaux mis à l'eau", "boats launched"), (24, "charpentiers de marine", "shipwrights"), (9, "mois pour une coque", "months per hull")],
    ch=[dict(tag=("Coque", "Hull"), t=("Tout part d'une latte.", "It starts with one plank."),
             p=("Chaque virure est ajustée à l'œil et au rabot. Rien n'est moulé, rien n'est pressé.", "Every strake is fitted by eye and by plane. Nothing is moulded, nothing is rushed."),
             m=("heures de bordage", "hours of planking"), a=0, b=1840),
        dict(tag=("Gréement", "Rigging"), t=("Puis le mât se lève.", "Then the mast goes up."),
             p=("Mât, bôme et haubans sont réglés à quai par l'équipe qui naviguera avec vous le premier jour.", "Mast, boom and shrouds are tuned at the dock by the crew who will sail with you on day one."),
             m=("mètres de cordage", "metres of line"), a=0, b=420),
        dict(tag=("Mise à l'eau", "Launch"), t=("Le premier bord est pour vous.", "The first tack is yours."),
             p=("Essais en mer, réglages, puis nous vous rendons la barre. Le bateau est prêt, vous aussi.", "Sea trials, tuning, then we hand you the helm. The boat is ready, and so are you."),
             m=("milles d'essais", "trial miles"), a=0, b=120)],
    endTag=("Livraison", "Handover"), end=(["Bon vent.", "Belle mer."], ["Fair winds.", "Calm seas."]),
)
S["lodge"] = dict(
    brand="KIBO", accent="#e8a13a", since="1994",
    kind=("Lodge de brousse", "Bush lodge"),
    clips=[(3876, 0, 12), (10998, 0, 12), (4045, 0, 10), (11319, 0, 12), (5278, 0, 12)],
    h1=(["Dormez là où", "la savane", "se réveille."], ["Sleep where", "the savanna", "wakes up."]),
    heroP=("Neuf tentes, vingt mille hectares, aucun voisin. Continuez à défiler : la journée commence.",
           "Nine tents, twenty thousand hectares, no neighbours. Keep scrolling: the day begins."),
    band1=("Safaris à pied / Survols / Nuits sous tente /", "Walking safaris / Scenic flights / Nights under canvas /"),
    band2=("Éléphants / Lions / Girafes / Silence /", "Elephants / Lions / Giraffes / Silence /"),
    sayP=("Ici, personne ne vous dira à quelle heure sortir. Le guide vous réveille quand les éléphants arrivent au point d'eau, et le dîner attend votre retour.",
          "Nobody here tells you when to go out. Your guide wakes you when the elephants reach the waterhole, and dinner waits for your return."),
    facts=[(9, "tentes seulement", "tents only"), (20000, "hectares privés", "private hectares"), (31, "années d'accueil", "years of hosting"), (14, "guides nés ici", "guides born here")],
    ch=[dict(tag=("Matin", "Morning"), t=("Ils passent devant votre tente.", "They walk past your tent."),
             p=("Le point d'eau est à quarante mètres de la terrasse. Le café est servi avant le lever du jour.", "The waterhole is forty metres from the deck. Coffee is served before sunrise."),
             m=("espèces observées", "species sighted"), a=0, b=186),
        dict(tag=("Midi", "Midday"), t=("Puis vient le calme.", "Then comes the quiet."),
             p=("Piscine, ombre, sieste. La brousse se repose aux heures chaudes, et vous aussi.", "Pool, shade, a nap. The bush rests through the heat, and so do you."),
             m=("degrés dans l'eau", "degrees in the water"), a=18, b=27),
        dict(tag=("Soir", "Evening"), t=("Le feu est déjà allumé.", "The fire is already lit."),
             p=("Dernière sortie au soleil couchant, puis dîner dehors, sans autre lumière que les lampes.", "One last drive at sunset, then dinner outdoors with no light but the lanterns."),
             m=("kilomètres de pistes", "kilometres of track"), a=0, b=340)],
    endTag=("Chaque soir", "Every evening"), end=(["Revenez", "demain."], ["Come back", "tomorrow."]),
)
S["machines"] = dict(
    brand="TERVA", accent="#a6d94a", since="1971",
    kind=("Constructeur de machines agricoles", "Agricultural machinery maker"),
    clips=[(17927, 0, 12), (17675, 0, 12), (25075, 0, 12), (15129, 0, 12), (7734, 0, 12)],
    h1=(["Faites pour", "les longues", "journées."], ["Built for", "the long", "days."]),
    heroP=("Des machines conçues, soudées et montées dans notre usine. Continuez à défiler : elles se mettent au travail.",
           "Machines designed, welded and assembled in our own plant. Keep scrolling: they get to work."),
    band1=("Travail du sol / Semis / Récolte / Transport /", "Tillage / Seeding / Harvest / Haulage /"),
    band2=("Acier / Hydraulique / Pièces 48 h / Service /", "Steel / Hydraulics / Parts in 48 h / Service /"),
    sayP=("Une machine en panne en pleine moisson coûte plus cher que la machine. Nous construisons pour que cela n'arrive pas, et nous livrons la pièce en 48 heures si cela arrive.",
          "A machine down in the middle of harvest costs more than the machine. We build so that it does not happen, and ship the part in 48 hours if it does."),
    facts=[(54, "années de construction", "years of building"), (12600, "machines en service", "machines in service"), (23, "pays livrés", "countries served"), (48, "heures pour une pièce", "hours for a part")],
    ch=[dict(tag=("Usine", "Plant"), t=("Chaque pièce sort de chez nous.", "Every part leaves our own floor."),
             p=("Découpe, usinage, soudure et peinture sous le même toit. Nous savons ce qu'il y a dans chaque machine.", "Cutting, machining, welding and paint under one roof. We know what goes into every machine."),
             m=("pièces usinées par jour", "parts machined per day"), a=0, b=3200),
        dict(tag=("Champ", "Field"), t=("Puis elle fait ses preuves.", "Then it proves itself."),
             p=("Chaque modèle passe deux saisons complètes chez des agriculteurs avant d'entrer au catalogue.", "Every model works two full seasons with farmers before it enters the catalogue."),
             m=("hectares d'essais", "hectares of trials"), a=0, b=8400),
        dict(tag=("Récolte", "Harvest"), t=("Et le grain rentre à l'heure.", "And the grain comes in on time."),
             p=("Débit constant, moins de pertes, moins d'arrêts. C'est tout ce qu'on demande à une machine.", "Steady flow, fewer losses, fewer stops. That is all anyone asks of a machine."),
             m=("tonnes à l'heure", "tonnes per hour"), a=0, b=62)],
    endTag=("Fin de journée", "End of day"), end=(["Encore là", "demain."], ["Still there", "tomorrow."]),
)
S["ebenisterie"] = dict(
    brand="ORME", accent="#e3b071", since="1958",
    kind=("Ébénisterie sur mesure", "Bespoke cabinetmakers"),
    clips=[(39696, 0, 11), (771, 0, 12), (39699, 0, 12), (772, 0, 12), (3090, 0, 10)],
    h1=(["Le bois", "se souvient", "de la main."], ["Wood", "remembers", "the hand."]),
    heroP=("Meubles et agencements dessinés, débités et finis dans notre atelier. Continuez à défiler : la planche devient meuble.",
           "Furniture and fitted interiors drawn, cut and finished in our workshop. Keep scrolling: the board becomes furniture."),
    band1=("Chêne / Noyer / Frêne / Merisier /", "Oak / Walnut / Ash / Cherry /"),
    band2=("Bibliothèques / Cuisines / Tables / Dressings /", "Libraries / Kitchens / Tables / Dressing rooms /"),
    sayP=("Nous choisissons chaque plateau sur pied, à la scierie. Un meuble commence par un arbre que l'on connaît, et finit par une pièce que l'on signe.",
          "We choose every board in person, at the sawmill. A piece begins with a tree we know and ends with work we sign."),
    facts=[(67, "années d'atelier", "years in the workshop"), (1420, "pièces livrées", "pieces delivered"), (11, "ébénistes", "cabinetmakers"), (6, "semaines de séchage", "weeks of drying")],
    ch=[dict(tag=("Tracé", "Marking out"), t=("Tout se décide au crayon.", "It is all decided in pencil."),
             p=("Le fil du bois dicte la coupe. Nous traçons chaque pièce à la main avant de toucher une machine.", "The grain dictates the cut. Every part is marked out by hand before a machine is touched."),
             m=("pièces tracées", "parts marked out"), a=0, b=212),
        dict(tag=("Débit", "Cutting"), t=("Une coupe, pas deux.", "One cut, not two."),
             p=("Au dixième de millimètre. Un assemblage juste n'a besoin ni de vis ni de mastic.", "To a tenth of a millimetre. A true joint needs no screws and no filler."),
             m=("assemblages à la main", "hand-cut joints"), a=0, b=96),
        dict(tag=("Finition", "Finishing"), t=("Puis la main repasse partout.", "Then the hand goes over it all."),
             p=("Ponçage, huile, cire. La dernière couche est toujours posée par celui qui a fait le meuble.", "Sanding, oil, wax. The final coat is always applied by the person who built the piece."),
             m=("heures de finition", "hours of finishing"), a=0, b=38)],
    endTag=("Chez vous", "At your home"), end=(["Fait pour", "durer."], ["Made to", "last."]),
)
S["vin"] = dict(
    brand="VIDAL", accent="#f0a3ad", since="1889",
    kind=("Domaine viticole", "Wine estate"),
    clips=[(8296, 0, 12), (17782, 0, 12), (26559, 0, 12), (22734, 0, 12), (8292, 0, 12)],
    h1=(["Le temps", "fait le reste."], ["Time", "does the rest."]),
    heroP=("Vingt-deux hectares, une seule famille, cinq générations. Continuez à défiler : de la vigne au verre.",
           "Twenty-two hectares, one family, five generations. Keep scrolling: from the vine to the glass."),
    band1=("Vendanges à la main / Élevage en fût / Mise au domaine /", "Hand harvest / Barrel ageing / Estate bottled /"),
    band2=("Rouge / Blanc / Rosé / Visites sur rendez-vous /", "Red / White / Rosé / Visits by appointment /"),
    sayP=("Nous ne pressons que nos propres raisins. Ce que vous buvez a poussé ici, a été cueilli à la main ici, et a dormi dans notre cave.",
          "We press only our own grapes. What you drink grew here, was picked by hand here, and slept in our cellar."),
    facts=[(136, "années de vendanges", "years of harvests"), (22, "hectares de vigne", "hectares of vines"), (5, "générations", "generations"), (18, "mois en fût", "months in barrel")],
    ch=[dict(tag=("Vigne", "Vine"), t=("Tout se joue en septembre.", "It all comes down to September."),
             p=("Nous goûtons les baies chaque matin. La date de vendange se décide au palais, pas au calendrier.", "We taste the berries every morning. The harvest date is set by the palate, not the calendar."),
             m=("jours de maturation", "days of ripening"), a=0, b=104),
        dict(tag=("Vendange", "Harvest"), t=("Une grappe, une main.", "One bunch, one hand."),
             p=("Chaque grappe est coupée et triée à la main, dans de petites caisses, pour arriver intacte au chai.", "Every bunch is cut and sorted by hand, in small crates, so that it reaches the winery intact."),
             m=("caisses par jour", "crates per day"), a=0, b=640),
        dict(tag=("Verre", "Glass"), t=("Et un jour, on le sert.", "And one day, it is poured."),
             p=("Dix-huit mois de fût, puis la bouteille. Nous ne mettons rien en vente avant de l'avoir bu nous-mêmes.", "Eighteen months in barrel, then the bottle. We sell nothing we have not drunk ourselves."),
             m=("bouteilles par an", "bottles a year"), a=0, b=84000)],
    endTag=("Au domaine", "At the estate"), end=(["Venez", "goûter."], ["Come", "and taste."]),
)
S["horlogerie"] = dict(
    brand="HELVA", accent="#d8cdb4", since="1973",
    kind=("Manufacture horlogère", "Watch manufacture"),
    clips=[(3673, 0, 11), (3650, 0, 10), (3672, 0, 11), (28896, 0, 12), (3653, 0, 12)],
    h1=(["Deux cent", "douze pièces.", "Un seul geste."], ["Two hundred", "twelve parts.", "One gesture."]),
    heroP=("Des mouvements conçus et assemblés dans notre atelier. Continuez à défiler : entrez dans le calibre.",
           "Movements designed and assembled in our own workshop. Keep scrolling: step inside the calibre."),
    band1=("Calibre maison / Remontage manuel / Réserve 72 h /", "In-house calibre / Hand-wound / 72 h reserve /"),
    band2=("Acier / Or / Saphir / Séries numérotées /", "Steel / Gold / Sapphire / Numbered series /"),
    sayP=("Ce qui fait une montre ne se voit pas. Nous avons donc ouvert le fond, pour que vous puissiez regarder travailler ce que vous portez.",
          "What makes a watch cannot be seen. So we opened the caseback, and you can watch what you wear at work."),
    facts=[(212, "composants par calibre", "parts per calibre"), (72, "heures de réserve", "hours of reserve"), (38, "horlogers", "watchmakers"), (600, "montres par an", "watches a year")],
    ch=[dict(tag=("Calibre", "Calibre"), t=("Tout tient dans trente millimètres.", "It all fits in thirty millimetres."),
             p=("Platine, ponts et rouages sont décorés à la main, y compris les faces que personne ne verra.", "Mainplate, bridges and wheels are finished by hand, including the faces nobody will see."),
             m=("alternances par heure", "beats per hour"), a=0, b=28800),
        dict(tag=("Cadran", "Dial"), t=("Puis le temps prend un visage.", "Then time gets a face."),
             p=("Index posés un à un, aiguilles bleuies à la flamme. Un cadran passe par onze mains.", "Indices set one by one, hands blued over a flame. A dial passes through eleven pairs of hands."),
             m=("opérations par cadran", "steps per dial"), a=0, b=64),
        dict(tag=("Poignet", "Wrist"), t=("Et elle part vivre.", "And off it goes to live."),
             p=("Chaque montre est portée et contrôlée quinze jours avant de quitter l'atelier.", "Every watch is worn and checked for fifteen days before it leaves the workshop."),
             m=("jours de contrôle", "days of testing"), a=0, b=15)],
    endTag=("Série numérotée", "Numbered series"), end=(["À l'heure,", "longtemps."], ["On time,", "for good."]),
)
S["piscines"] = dict(
    brand="AZUR", accent="#5fd6d0", since="1989",
    kind=("Constructeur de piscines", "Pool builders"),
    clips=[(4044, 0, 10), (47286, 0, 12), (4641, 0, 12), (3171, 0, 8), (4434, 0, 12)],
    h1=(["L'été", "commence", "chez vous."], ["Summer", "starts", "at home."]),
    heroP=("Piscines dessinées, construites et entretenues par la même équipe. Continuez à défiler : plongez.",
           "Pools designed, built and looked after by the same team. Keep scrolling: dive in."),
    band1=("Débordement / Couloir de nage / Intérieur / Spa /", "Infinity edge / Lap pool / Indoor / Spa /"),
    band2=("Étude / Terrassement / Maçonnerie / Entretien /", "Design / Excavation / Masonry / Maintenance /"),
    sayP=("Une piscine se regarde dix mois par an et se baigne deux. Nous la dessinons d'abord pour qu'elle soit belle depuis votre salon.",
          "A pool is looked at ten months a year and swum in for two. We design it first to look right from your living room."),
    facts=[(36, "années de métier", "years in the trade"), (900, "bassins livrés", "pools delivered"), (14, "semaines de chantier", "weeks on site"), (10, "ans de garantie", "year warranty")],
    ch=[dict(tag=("Jardin", "Garden"), t=("On part de votre terrain.", "We start from your plot."),
             p=("Orientation, vues, pente, voisinage. Le bassin est placé là où vous le regarderez le plus.", "Sun, views, slope, neighbours. The pool goes where you will look at it most."),
             m=("heures de soleil par jour", "hours of sun per day"), a=0, b=9),
        dict(tag=("Bassin", "Pool"), t=("Puis l'eau trouve sa place.", "Then the water finds its place."),
             p=("Structure béton, étanchéité contrôlée, filtration silencieuse. Ce qui ne se voit pas est ce qui dure.", "Concrete shell, tested waterproofing, silent filtration. What you cannot see is what lasts."),
             m=("litres filtrés par heure", "litres filtered per hour"), a=0, b=18000),
        dict(tag=("Baignade", "Swim"), t=("Et vous n'y pensez plus.", "And you stop thinking about it."),
             p=("Nous réglons l'eau à distance et passons avant que vous ayez besoin d'appeler.", "We balance the water remotely and come by before you ever need to call."),
             m=("degrés dans l'eau", "degrees in the water"), a=14, b=28)],
    endTag=("Premier bain", "First swim"), end=(["Elle est", "bonne."], ["Come", "on in."]),
)
S["atelier-moto"] = dict(
    brand="PISTON", accent="#ff7a4d", since="1981",
    kind=("Atelier de restauration", "Restoration workshop"),
    clips=[(41944, 0, 9), (4716, 0, 12), (41929, 0, 12), (41934, 0, 12), (39912, 0, 12)],
    h1=(["On rend", "la route", "aux anciennes."], ["We put", "old machines", "back on the road."]),
    heroP=("Motos et voitures de collection remises en état pièce par pièce. Continuez à défiler : le moteur repart.",
           "Classic motorcycles and cars rebuilt part by part. Keep scrolling: the engine starts again."),
    band1=("Moteur / Carrosserie / Sellerie / Chromes /", "Engine / Bodywork / Upholstery / Chrome /"),
    band2=("Restauration complète / Entretien / Recherche de pièces /", "Full restoration / Servicing / Parts sourcing /"),
    sayP=("Une restauration, ce sont des centaines d'heures que vous ne verrez jamais. Nous photographions chaque étape et vous recevez le dossier complet avec les clés.",
          "A restoration is hundreds of hours you will never see. We photograph every step, and you get the full record along with the keys."),
    facts=[(44, "années d'atelier", "years in the workshop"), (760, "machines restaurées", "machines restored"), (9, "mécaniciens", "mechanics"), (1, "dossier photo par projet", "photo record per project")],
    ch=[dict(tag=("Démontage", "Strip-down"), t=("Tout est mis à nu.", "Everything comes apart."),
             p=("Chaque pièce est démontée, étiquetée et mesurée. Nous savons ce qu'il faut refaire avant de commencer.", "Every part is removed, tagged and measured. We know what needs doing before we begin."),
             m=("pièces répertoriées", "parts catalogued"), a=0, b=1240),
        dict(tag=("Moteur", "Engine"), t=("Le cœur d'abord.", "The heart comes first."),
             p=("Rectification, rodage, réglage au banc. Un moteur ancien doit tourner mieux qu'à sa sortie d'usine.", "Machining, running-in, bench tuning. An old engine should run better than when it left the factory."),
             m=("tours par minute", "revs per minute"), a=0, b=7200),
        dict(tag=("Remontage", "Reassembly"), t=("Puis tout reprend sa place.", "Then it all goes back."),
             p=("Visserie d'origine, couples respectés, essais sur route. Rien ne sort sans cent kilomètres au compteur.", "Original fasteners, correct torques, road tests. Nothing leaves without a hundred kilometres on the clock."),
             m=("heures de main-d'œuvre", "hours of labour"), a=0, b=380)],
    endTag=("Sortie d'atelier", "Leaving the workshop"), end=(["Bonne", "route."], ["Enjoy", "the road."]),
)
S["velos"] = dict(
    brand="VELTA", accent="#c8f04a", since="2009",
    kind=("Cadres de vélo sur mesure", "Custom bicycle frames"),
    clips=[(40875, 0, 10), (40874, 0, 8), (44319, 0, 12), (40886, 0, 10), (40901, 0, 10)],
    h1=(["Un cadre.", "Un cycliste.", "Un numéro."], ["One frame.", "One rider.", "One number."]),
    heroP=("Cinquante vélos par an, soudés à la main à vos mesures. Continuez à défiler : montez en selle.",
           "Fifty bikes a year, welded by hand to your measurements. Keep scrolling: get on."),
    band1=("Route / Gravel / Voyage / Piste /", "Road / Gravel / Touring / Track /"),
    band2=("Acier / Titane / Inox / Peinture à la demande /", "Steel / Titanium / Stainless / Paint to order /"),
    sayP=("Nous prenons vos mesures avant de couper un seul tube. Votre vélo n'existe nulle part ailleurs, et son numéro est gravé sous le boîtier.",
          "We take your measurements before cutting a single tube. Your bike exists nowhere else, and its number is engraved under the bottom bracket."),
    facts=[(50, "vélos par an", "bikes a year"), (16, "années de soudure", "years of welding"), (9, "tubes par cadre", "tubes per frame"), (1, "numéro par vélo", "number per bike")],
    ch=[dict(tag=("Atelier", "Workshop"), t=("Au dixième de millimètre.", "To a tenth of a millimetre."),
             p=("Tubes coupés, ajustés et soudés à la main. La transmission est montée et réglée sur votre position.", "Tubes cut, mitred and welded by hand. The drivetrain is fitted and tuned to your position."),
             m=("heures par cadre", "hours per frame"), a=0, b=42),
        dict(tag=("Sentier", "Trail"), t=("Puis il sort de l'atelier.", "Then it leaves the workshop."),
             p=("Chaque vélo fait sa première sortie avec nous. Nous réglons ce qu'un banc ne montre pas.", "Every bike takes its first ride with us. We tune what a stand cannot show."),
             m=("kilomètres d'essai", "test kilometres"), a=0, b=80),
        dict(tag=("Route", "Road"), t=("Et vous oubliez qu'il est là.", "And you forget it is there."),
             p=("Un vélo à vos mesures ne se remarque pas. Il reste les jambes, le souffle et la route.", "A bike made to measure goes unnoticed. What remains is legs, breath and road."),
             m=("grammes le cadre", "grams per frame"), a=0, b=1480)],
    endTag=("Numéro gravé", "Engraved number"), end=(["À vous", "de rouler."], ["Your turn", "to ride."]),
)
S["dentaire"] = dict(
    brand="LUMEA", accent="#8fe3d0", since="2006",
    kind=("Clinique dentaire", "Dental clinic"),
    clips=[(33328, 0, 8), (12344, 0, 11), (6601, 0, 12), (8874, 0, 12), (4859, 0, 10)],
    h1=(["Vous saurez", "tout avant de", "vous asseoir."], ["You will know", "everything before", "you sit down."]),
    heroP=("Implants, facettes, alignement. Continuez à défiler : nous vous montrons chaque étape.",
           "Implants, veneers, alignment. Keep scrolling: we show you every step."),
    band1=("Implants / Facettes / Aligneurs / Blanchiment /", "Implants / Veneers / Aligners / Whitening /"),
    band2=("Devis clair / Plan de soins / Suivi à distance /", "Clear quote / Treatment plan / Remote follow-up /"),
    sayP=("Personne n'aime découvrir un soin une fois dans le fauteuil. Chez nous, vous voyez votre radio, votre plan et le résultat prévu avant de dire oui.",
          "Nobody likes to discover a treatment once in the chair. Here you see your scan, your plan and the expected result before you say yes."),
    facts=[(19, "années de pratique", "years of practice"), (8, "praticiens", "practitioners"), (2, "rendez-vous pour un plan", "visits for a plan"), (100, "% des devis écrits", "% of quotes in writing")],
    ch=[dict(tag=("Diagnostic", "Diagnosis"), t=("D'abord, on regarde.", "First, we look."),
             p=("Radio panoramique et empreinte numérique dès la première visite. Vous voyez ce que nous voyons.", "Panoramic scan and digital impression on the first visit. You see what we see."),
             m=("minutes d'examen", "minutes of examination"), a=0, b=40),
        dict(tag=("Soin", "Treatment"), t=("Puis on explique chaque geste.", "Then we explain every step."),
             p=("Le praticien décrit ce qu'il fait au moment où il le fait. Vous pouvez arrêter à tout instant.", "Your practitioner describes what they are doing as they do it. You can stop at any time."),
             m=("étapes expliquées", "steps explained"), a=0, b=12),
        dict(tag=("Contrôle", "Check-up"), t=("Et on ne vous lâche pas.", "And we stay with you."),
             p=("Contrôle à une semaine, un mois et un an. Les visites de suivi sont comprises dans le plan.", "Check-ups at one week, one month and one year. Follow-up visits are included in the plan."),
             m=("mois de suivi", "months of follow-up"), a=0, b=12)],
    endTag=("Dernier rendez-vous", "Last visit"), end=(["Souriez."], ["Smile."]),
)

COMMON_EN = dict(pre="Opening", n3="Start a project", hint="Scroll, or click Next", auto="Auto tour", next="Next", stop="Stop", replay="Replay",
                 sayE="Who we are", k1="Your business", k2="can speak", k3="for itself.", again="Replay from the top", foot="Scroll-driven website demo")


def esc(t):
    return html.escape(t, quote=False)


def frames(slug, cfg):
    out = os.path.join(DOCS, slug, "f")
    os.makedirs(out, exist_ok=True)
    keys = ["h", "a", "b", "c", "e"]
    for key, (cid, ss, dur) in zip(keys, cfg["clips"]):
        src = os.path.join(CLIPS, "v%d.mp4" % cid)
        real = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip() or dur)
        dur = round(min(dur, real - ss - 0.4), 2)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", str(ss), "-t", str(dur), "-i", src,
                        "-vf", "fps=%d/%s,scale=854:480:force_original_aspect_ratio=increase,crop=854:480" % (NF, dur),
                        "-frames:v", str(NF), "-q:v", "6", os.path.join(out, key + "_%02d.jpg")], check=True)


def page(slug, cfg, base):
    head, rest = base.split('<div id="pre">', 1)
    script = rest[rest.index("<script>"):]
    b = cfg["brand"]
    en = dict(COMMON_EN)
    fr = {}

    def t(key, pair):
        fr[key], en[key] = pair
        return '<span data-i="%s">%s</span>' % (key, esc(pair[0]))

    def raw(key, pair, tag="span", cls=""):
        fr[key], en[key] = pair
        return '<%s%s data-i="%s">%s</%s>' % (tag, (' class="%s"' % cls) if cls else "", key, esc(pair[0]), tag)

    h1 = "".join('<span class="ln">%s</span>' % raw("h1%d" % i, (f, cfg["h1"][1][i] if i < len(cfg["h1"][1]) else ""))
                 for i, f in enumerate(cfg["h1"][0]))
    facts = "".join('<div><b data-count="%d">%d</b>%s</div>' % (n, n, raw("f%d" % i, (lf, le))) for i, (n, lf, le) in enumerate(cfg["facts"]))
    chs = ""
    for i, c in enumerate(cfg["ch"]):
        k = "abc"[i]
        chs += '''
<section class="stage ch%s" id="ch%d" data-seq="%s" data-n="%d">
  <div class="pin">
    <div class="win"><canvas></canvas></div>
    <div class="idx m"><span class="tag">0%d / 03</span>%s</div>
    <div class="copy">%s%s</div>
    <div class="fig">%s<b data-from="%d" data-to="%d">%d</b></div>
  </div>
</section>''' % (" r" if i % 2 else "", i + 1, k, NF, i + 1, raw(k + "0", c["tag"]), raw(k + "1", c["t"], "h2"), raw(k + "2", c["p"], "p"),
                 raw(k + "3", c["m"], "span", "m"), c["a"], c["b"], c["a"])
    endl = "".join('<span class="ln">%s</span>' % raw("e%d" % (i + 1), (f, cfg["end"][1][i] if i < len(cfg["end"][1]) else ""))
                   for i, f in enumerate(cfg["end"][0]))
    kp = ("Vous venez de comprendre notre métier en une minute, sans lire une brochure. Vos produits, votre atelier et votre méthode peuvent se montrer de la même façon.",
          "You just understood what we do in one minute, without reading a brochure. Your products, your workshop and your method can be shown the same way.")
    note = ("%s est une entreprise fictive : noms, chiffres et textes sont inventés pour cette démo. Les séquences sont des images d'exemple libres de droits. Sur votre site, ce seront les vôtres." % b,
            "%s is a fictional company: names, figures and copy are invented for this demo. The footage is royalty-free sample video. On your site, it will be your own." % b)
    body = '''<div id="pre"><div class="row m"><span>%(b)s</span><span data-i="pre">Ouverture</span></div><div class="x n" id="preN">000</div></div>

<nav>
  <div class="logo"><i></i>%(b)s</div>
  <span class="sp"></span>
  <button type="button" class="m" data-go="cta" data-i="n3">Lancer un projet</button>
  <button type="button" class="m" id="lang" aria-label="Changer de langue">EN</button>
</nav>
<div id="rail"><i></i></div>
<div id="bar">
  <button type="button" id="auto"><span data-i="auto">Visite automatique</span></button>
  <span id="step">1 / 7</span>
  <button type="button" id="next"><span data-i="next">Suivant</span><svg viewBox="0 0 14 14" aria-hidden="true"><path d="M7 1v11M2 7l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2"/></svg></button>
</div>

<section class="stage hero" id="hero" data-seq="h" data-n="%(nf)d">
  <div class="pin">
    <div class="win"><canvas></canvas></div>
    <div class="top m" data-fade="out">%(kind)s%(since)s</div>
    <div class="hint m" data-fade="out"><span data-i="hint">Faites défiler, ou cliquez sur Suivant</span></div>
    <div class="copy">
      <h1 class="x">%(h1)s</h1>
      <div class="sub" data-fade="in">%(heroP)s</div>
    </div>
  </div>
</section>

<section class="band x" aria-hidden="true">
  <div id="mq1">%(b1)s</div>
  <div id="mq2">%(b2)s</div>
</section>

<section class="say wrap" id="say">
  <div class="m" data-i="sayE">Qui nous sommes</div>
  %(sayP)s
  <div class="facts">%(facts)s</div>
</section>
%(chs)s

<section class="stage end" id="end" data-seq="e" data-n="%(nf)d">
  <div class="pin">
    <div class="win"><canvas></canvas></div>
    <div class="copy">%(endTag)s<h2 class="x">%(endl)s</h2></div>
  </div>
</section>

<section class="cta wrap" id="cta">
  <h2 class="x"><span data-i="k1">Votre métier</span><br><span data-i="k2">peut parler</span><br><span data-i="k3">tout seul.</span></h2>
  <div class="row">
    %(kp)s
    <div>
      %(note)s
      <button type="button" class="m" data-go="top" data-i="again">Revoir depuis le début</button>
    </div>
  </div>
  <div class="foot m"><span>%(b)s</span><span data-i="foot">Démo de site animé au défilement</span></div>
</section>
<noscript><p class="wrap">Cette démo nécessite JavaScript.</p></noscript>

''' % dict(b=b, nf=NF, kind=raw("h0a", cfg["kind"]), since=raw("h0b", ("Depuis " + cfg["since"], "Since " + cfg["since"])), h1=h1,
           heroP=raw("heroP", cfg["heroP"], "p"), b1=esc((cfg["band1"][0] + " ") * 4), b2=esc((cfg["band2"][0] + " ") * 4),
           sayP=raw("sayP", cfg["sayP"], "p").replace("<p ", '<p id="sayP" ', 1), facts=facts, chs=chs,
           endTag=raw("e0", cfg["endTag"], "span", "tag m"), endl=endl, kp=raw("kp", kp, "p"), note=raw("note", note, "p", "note"))
    script = re.sub(r"var EN=\{.*?\};\nvar FR=", lambda m: "var EN=" + json.dumps(en, ensure_ascii=False) + ";\nvar FR=", script, count=1, flags=re.S)
    script = script.replace('"KORVA"', json.dumps(b, ensure_ascii=False))
    head = head.replace("<title>KORVA Build Group</title>", "<title>%s</title>" % esc(b + " — " + cfg["kind"][0]).replace(" — ", " · "))
    head = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % html.escape("Démo : %s. Le site avance quand on fait défiler la page." % cfg["kind"][0]), head)
    head = head.replace("--signal:#ffc400", "--signal:" + cfg["accent"])
    head = head.replace(".hero h1{margin:0;font-size:clamp(2.9rem,11.4vw,12rem)}", ".hero h1{margin:0;font-size:clamp(2.3rem,7.6vw,7.6rem)}")
    os.makedirs(os.path.join(DOCS, slug), exist_ok=True)
    open(os.path.join(DOCS, slug, "index.html"), "w", encoding="utf8").write(head + body + script)


def main():
    base = open(os.path.join(DOCS, "index.html"), encoding="utf8").read()
    for slug, cfg in S.items():
        if CLIPS:
            frames(slug, cfg)
        page(slug, cfg, base)
        print("built", slug)


if __name__ == "__main__":
    main()
