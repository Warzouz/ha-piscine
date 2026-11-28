"""Checklists d'hivernage et de remise en route.

Rédigées pour une piscine tubulaire Intex Ultra XTR laissée montée l'hiver, avec
combiné filtre + stérilisateur au sel (cuve garnie de balles filtrantes), bâche
d'hiver, coussin d'air et analyseur d'eau WA510.

Chaque étape a un titre court (affiché dans la liste) et un détail (affiché sous
le titre). Sources des valeurs :
- notice Intex Ultra XTR (hivernage piscine montée, seuil de 5 °C, bâche) ;
- notice Intex du combiné filtre + stérilisateur au sel (pH 7,2 à 7,6, sel
  3 g/L, stockage hors gel, cellule au vinaigre blanc, mode Boost) ;
- notice de l'analyseur 28607 (pas sous 5 °C, recharge tous les 3 mois) ;
- piscineinfoservice.com et guide-piscine.fr (ordre des étapes, choc, produit
  d'hivernage, eau stagnante sur la bâche).
"""
from __future__ import annotations

from typing import NamedTuple


class Step(NamedTuple):
    key: str
    summary: str
    description: str


WINTERIZE: tuple[Step, ...] = (
    Step(
        "w_decision",
        "Décider : montée ou démontée",
        "La notice Intex demande de vider et démonter la piscine dès qu'il fait moins de 5 °C, "
        "et la garantie ne couvre pas le gel. La laisser montée est donc un choix à vos risques : "
        "cette liste est faite pour ce cas. En cas de gel fort annoncé, suivre les alertes.",
    ),
    Step(
        "w_supplies",
        "Réunir le matériel",
        "Bandelettes de test (pH, chlore), pH moins et pH plus, chlore choc en granulés, "
        "produit d'hivernage, vinaigre blanc pour la cellule, graisse silicone pour les joints, "
        "un seau, un balai doux pour la bâche. Vérifier que le coussin d'air tient gonflé.",
    ),
    Step(
        "w_temp",
        "Attendre le froid",
        "Commencer quand il fait environ 12 °C dehors et que l'eau est passée sous 13 °C : "
        "les algues ne poussent presque plus. Hiverner dans une eau plus chaude donne une eau verte au printemps.",
    ),
    Step(
        "w_clean",
        "Nettoyer le bassin",
        "Épuisette en surface, brosse sur les parois et la ligne d'eau, robot sur le fond. "
        "L'eau doit être claire avant de traiter.",
    ),
    Step(
        "w_ph",
        "Régler le pH (7,2 à 7,6)",
        "Mesurer avec des bandelettes (l'analyseur est éteint). Au-dessus de 7,6 : pH moins. "
        "En dessous de 7,2 : pH plus. Dose : celle de l'étiquette pour 17 m³, diluée dans un seau, "
        "versée devant le refoulement, filtration en marche. Remesurer après 4 h et corriger si besoin. "
        "À faire avant le choc : le chlore agit mal avec un pH trop haut.",
    ),
    Step(
        "w_shock",
        "Faire un chlore choc",
        "Chlore choc en granulés, dose de l'étiquette pour 17 m³, dissous dans un seau avant de verser "
        "(jamais de chlore non dissous sur le liner). Filtration en marche une journée entière. "
        "Le bouton Boost du stérilisateur fait aussi un choc, mais l'électrolyse produit peu en eau froide.",
    ),
    Step(
        "w_product",
        "Ajouter le produit d'hivernage",
        "Le lendemain du choc. Dose de l'étiquette pour 17 m³, versée autour du bassin, "
        "filtration en marche le temps indiqué sur le bidon (quelques heures) pour bien mélanger.",
    ),
    Step(
        "w_salt_off",
        "Arrêter le stérilisateur au sel",
        "Arrêter et débrancher. Ouvrir la cellule et regarder les plaques : s'il y a du calcaire, "
        "les laisser tremper 1 h dans du vinaigre blanc, puis rincer au jet.",
    ),
    Step(
        "w_valves",
        "Fermer les vannes, ôter les tuyaux",
        "Arrêter la filtration. Fermer les deux vannes d'arrêt sur la paroi, puis débrancher les tuyaux "
        "entre la piscine et le filtre. Retirer aussi tout accessoire branché sur les crépines.",
    ),
    Step(
        "w_filter",
        "Vider et ranger le filtre",
        "Dévisser la purge en bas de la cuve pour la vider. Mettre la vanne 6 voies entre deux positions "
        "(repère « N » s'il existe). Laisser sécher pompe, cuve et tuyaux, graisser les joints, "
        "puis ranger au sec et hors gel. Ne pas emballer le moteur dans du plastique. "
        "Le gel dans la cuve la casse et annule la garantie.",
    ),
    Step(
        "w_balls",
        "Laver les balles filtrantes",
        "Les sortir de la cuve, les rincer à l'eau claire en les pressant (machine à laver seulement "
        "si leur emballage l'autorise), les faire sécher complètement et les ranger au sec.",
    ),
    Step(
        "w_analyzer",
        "Rentrer l'analyseur",
        "Il ne doit pas rester dans une eau à moins de 5 °C. Le nettoyer, le charger à fond, "
        "remettre les capuchons des capteurs avec un peu d'eau dedans (les sondes ne doivent pas sécher), "
        "le ranger debout à l'intérieur.",
    ),
    Step(
        "w_accessories",
        "Ranger les accessoires",
        "Robot, échelle, diffuseur flottant, pédiluve et bâche à bulles : nettoyés, bien secs, "
        "rangés à l'abri entre 0 et 40 °C. Sans échelle, personne ne monte dans le bassin.",
    ),
    Step(
        "w_shade",
        "Démonter le voile d'ombrage",
        "Le sécher et le ranger : il ne supporte ni le vent d'hiver ni la neige.",
    ),
    Step(
        "w_cushion",
        "Poser le coussin d'air",
        "Gonflé sans excès, attaché au centre du bassin, sous la bâche : il fait bomber la bâche "
        "pour que la pluie s'écoule et il encaisse la poussée de la glace.",
    ),
    Step(
        "w_cover",
        "Poser la bâche d'hiver",
        "Tendue et serrée avec son cordon. Attention : ce n'est pas une bâche de sécurité, "
        "elle ne retient pas un enfant qui tombe dessus. Garder l'accès au bassin fermé.",
    ),
    Step(
        "w_winter_checks",
        "Suivi d'hiver (à garder)",
        "Tous les 15 jours et après chaque grosse pluie ou neige : enlever l'eau, les feuilles et la neige "
        "de la bâche, vérifier le cordon et le coussin, regarder la couleur de l'eau. "
        "Tous les 3 mois : recharger l'analyseur.",
    ),
)

REOPEN: tuple[Step, ...] = (
    Step(
        "r_cover",
        "Retirer la bâche d'hiver",
        "Vider d'abord l'eau sale qui est dessus, pour qu'elle ne tombe pas dans le bassin. "
        "Nettoyer la bâche, la sécher, la ranger. Retirer le coussin d'air.",
    ),
    Step(
        "r_inspect",
        "Contrôler la piscine",
        "Liner (trous, plis), tubes et jonctions (rouille, déformation), vannes et tuyaux (fissures, joints).",
    ),
    Step(
        "r_filter",
        "Remonter le filtre",
        "Remettre les balles filtrantes propres dans la cuve (les remplacer si elles sont tassées ou grises), "
        "revisser la purge, rebrancher les tuyaux, la pompe et le stérilisateur, vanne 6 voies sur Filtration.",
    ),
    Step(
        "r_level",
        "Refaire le niveau d'eau",
        "Compléter jusqu'au niveau habituel, puis ouvrir les deux vannes d'arrêt.",
    ),
    Step(
        "r_clean",
        "Nettoyer le bassin",
        "Épuisette, brosse sur les parois, robot sur le fond.",
    ),
    Step(
        "r_run",
        "Filtrer 48 h en continu",
        "Stérilisateur encore éteint. Laver les balles filtrantes si le débit baisse.",
    ),
    Step(
        "r_ph",
        "Régler le pH (7,2 à 7,6)",
        "Mesurer aux bandelettes. pH moins au-dessus de 7,6, pH plus en dessous de 7,2, "
        "dose de l'étiquette pour 17 m³, filtration en marche. Remesurer après 4 h.",
    ),
    Step(
        "r_salt",
        "Contrôler le sel (3 g/L)",
        "Cible 3 g/L (entre 2,5 et 3,5). Si de l'eau a été rajoutée, compter 3 kg de sel par m³ ajouté. "
        "Sel pour piscine pur à 99,8 %, jamais de sel iodé. Le stérilisateur affiche le code 91 "
        "s'il en manque, 92 s'il y en a trop.",
    ),
    Step(
        "r_shock",
        "Choc, puis stérilisateur",
        "Rallumer le stérilisateur et lancer un Boost (appui de 5 s) : il tourne 8 fois la durée programmée. "
        "Si l'eau est verte ou à moins de 15 °C, faire plutôt un chlore choc en granulés dissous dans un seau.",
    ),
    Step(
        "r_stabilizer",
        "Contrôler le stabilisant",
        "Cible 20 à 40 mg/L (bandelettes). Trop bas, le soleil détruit le chlore en quelques heures.",
    ),
    Step(
        "r_analyzer",
        "Remettre l'analyseur",
        "Le charger, étalonner les sondes pH et ORP (à refaire tous les 4 mois), "
        "puis le remettre à l'eau quand elle dépasse 10 °C.",
    ),
    Step(
        "r_accessories",
        "Remettre les accessoires",
        "Échelle, pédiluve, voile d'ombrage, bâche à bulles.",
    ),
)

# Produits et petit matériel à garder en stock. Dans la liste, une ligne cochée
# veut dire « en stock », une ligne décochée « à racheter ».
SUPPLIES: tuple[Step, ...] = (
    Step("s_strips", "Bandelettes de test", "pH, chlore, alcalinité, stabilisant. Regarder la date de péremption : périmées, elles donnent des valeurs fausses."),
    Step("s_ph_minus", "pH moins", "Pour redescendre le pH sous 7,6. Le produit le plus utilisé avec un stérilisateur au sel, qui fait monter le pH."),
    Step("s_ph_plus", "pH plus", "Pour remonter un pH passé sous 7,2."),
    Step("s_shock", "Chlore choc (granulés)", "Eau verte, gros orage, mise en hivernage et remise en route. À dissoudre dans un seau avant de verser."),
    Step("s_winter", "Produit d'hivernage", "Un bidon par hiver, dose de l'étiquette pour 17 m³."),
    Step("s_salt", "Sel pour piscine", "Pur à 99,8 %, jamais iodé. Environ 3 kg par m³ d'eau rajoutée ; code 91 sur le stérilisateur quand il en manque."),
    Step("s_stabilizer", "Stabilisant", "Acide cyanurique, cible 20 à 40 mg/L : protège le chlore du soleil."),
    Step("s_vinegar", "Vinaigre blanc", "Détartrage de la cellule du stérilisateur : trempage 1 h, puis rinçage."),
    Step("s_grease", "Graisse silicone", "Pour les joints de la pompe et du filtre avant le rangement d'hiver."),
    Step("s_balls", "Balles filtrantes de rechange", "À remplacer quand elles restent grises ou tassées après lavage."),
    Step("s_calibration", "Solutions d'étalonnage", "Pour les sondes pH et ORP de l'analyseur, à étalonner tous les 4 mois en saison."),
    Step("s_patch", "Rustines pour liner", "Kit de réparation pour une fuite du liner ou du coussin d'air."),
)

# Titres de la version 1.0 (sans détail ni clé) → clé de l'étape actuelle.
# Sert à garder les cases déjà cochées quand la checklist est mise à jour.
LEGACY_KEYS: dict[str, str] = {
    "Attendre une eau à moins de 12 °C": "w_temp",
    "Nettoyer le bassin : épuisette, brosse, robot (fond": "w_clean",
    "Régler le pH entre 7,0 et 7,4": "w_ph",
    "Faire un chlore choc, filtration": "w_shock",
    "Ajouter le produit d'hivernage": "w_product",
    "Arrêter et débrancher le stérilisateur": "w_salt_off",
    "Baisser le niveau d'eau": "w_valves",
    "Vider la pompe": "w_filter",
    "Sortir les balles filtrantes": "w_balls",
    "Sortir l'analyseur": "w_analyzer",
    "Ranger au sec le robot": "w_accessories",
    "Démonter et ranger le voile": "w_shade",
    "Poser le coussin d'air": "w_cushion",
    "Tendre et fixer la bâche": "w_cover",
    "Retirer la bâche d'hiver": "r_cover",
    "Retirer le coussin d'air": "r_cover",
    "Contrôler le liner": "r_inspect",
    "Remettre les balles filtrantes": "r_filter",
    "Retirer les bouchons": "r_filter",
    "Remettre le niveau d'eau": "r_level",
    "Nettoyer le bassin : épuisette, brosse, robot": "r_clean",
    "Lancer la filtration en continu": "r_run",
    "Contrôler le taux de sel": "r_salt",
    "Faire un chlore choc, puis rallumer": "r_shock",
    "Étalonner les capteurs": "r_analyzer",
    "Remettre l'analyseur": "r_analyzer",
    "Remonter le voile": "r_accessories",
}


def legacy_key(summary: str) -> str | None:
    """Clé de l'étape actuelle pour un titre de l'ancienne checklist."""
    for prefix, key in LEGACY_KEYS.items():
        if summary.startswith(prefix):
            return key
    return None


def items_for(winter_mode: bool) -> tuple[Step, ...]:
    """Checklist à dérouler quand on entre dans le mode donné."""
    return WINTERIZE if winter_mode else REOPEN


def title_for(winter_mode: bool) -> str:
    return "Mise en hivernage" if winter_mode else "Remise en route"
