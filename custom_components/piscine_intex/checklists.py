"""Checklists d'hivernage et de remise en route.

Tout le contenu vient des notices Intex, citées dans chaque étape :
- « piscine » : manuel Intex « Piscine Rectangulaire Ultra Frame » (119IO), qui
  couvre la 549 x 274 x 132 cm, section « Préparation pour l'hiver » p. 13 ;
- « filtre » : manuel Intex du combiné filtre à sable + stérilisateur au sel
  (261IO). C'est la génération précédente du combiné QX2600 (réf. 26680), dont
  la notice propre n'a pas été trouvée en ligne ;
- « analyseur » : notice Intex de l'analyseur d'eau 28607.

Rien n'est repris de sites de conseils. Les notices ne décrivent pas de remise
en route : cette liste-là reprend seulement leurs consignes de mise en service.
"""
from __future__ import annotations

from typing import NamedTuple

DOC_PISCINE = "https://www.piscine-center.net/pdf/telechargement/14398/piscine-tub-rect-grise-457x274cm-a-975x488cm-rectangular-ultra-frame.pdf"
DOC_FILTRE = "https://intexfaq.ch/wp-content/uploads/2019/03/261IO_A0_1905_FR-SAND-FILTER-PUMP-SALTWATER-SYSTEM-IO_28680_fr.pdf"
DOC_ANALYSEUR = "https://www.piscine-center.net/pdf/telechargement/76383/28607-notice-version-1-2--76383.pdf"


DOC_GUIDE_INTEX = "https://piscineinfoservice.com/hivernage/comment-hiverner-piscine-intex"
DOC_GUIDE_HORS_SOL = "https://www.guide-piscine.fr/hivernage-type-piscine/hivernage-piscine-hors-sol-entretien-252_A"


class Step(NamedTuple):
    key: str
    summary: str
    description: str


class Tip(NamedTuple):
    """Conseil d'un guide spécialisé, en complément de la notice (jamais à sa place)."""

    text: str
    source: str
    url: str


# Conseils par étape. Ils viennent de deux guides qui traitent ce matériel :
# le guide « hiverner une piscine Intex » de Piscine Info Service et le guide
# « hivernage d'une piscine hors-sol » de Guide-Piscine. Ils sont affichés à
# part de la notice, avec leur source.
TIPS: dict[str, Tip] = {
    "w_decision": Tip(
        "Hiverner quand il fait autour de 12 °C dehors : sous 13 °C, les algues ne se développent plus.",
        "Guide-Piscine et Piscine Info Service",
        DOC_GUIDE_HORS_SOL,
    ),
    "w_clean": Tip(
        "Écumer la surface, aspirer les côtés et le fond, puis équilibrer l'eau "
        "(alcalinité 100 à 150 ppm).",
        "Piscine Info Service",
        DOC_GUIDE_INTEX,
    ),
    "w_product": Tip(
        "Un kit d'hivernage, ou un traitement choc suivi d'un algicide, en filtrant une journée entière.",
        "Piscine Info Service",
        DOC_GUIDE_INTEX,
    ),
    "w_cover": Tip(
        "Pendant l'hiver, enlever l'eau qui stagne sur la bâche et regarder l'eau de temps en temps "
        "(couleur, algues).",
        "Piscine Info Service et Guide-Piscine",
        DOC_GUIDE_INTEX,
    ),
    "w_filter": Tip(
        "Stocker pompe, filtre et tuyaux à l'abri du gel, des intempéries et des rongeurs.",
        "Piscine Info Service",
        DOC_GUIDE_INTEX,
    ),
}


WINTERIZE: tuple[Step, ...] = (
    Step(
        "w_decision",
        "Montée ou démontée ?",
        "Sous 5 °C, Intex demande de vider, démonter et ranger la piscine. La laisser montée "
        "n'est prévu que si la région ne descend pas sous 5 °C. (Notice piscine, p. 13)",
    ),
    Step(
        "w_clean",
        "Nettoyer l'eau",
        "« Nettoyez l'eau de votre piscine minutieusement. » pH entre 7,2 et 7,6. "
        "(Notice piscine p. 13, notice filtre p. 28)",
    ),
    Step(
        "w_strainers",
        "Dégager les crépines",
        "Retirer tout accessoire branché sur les crépines, remettre la grille, ranger propre et sec. "
        "(Notice piscine, p. 13)",
    ),
    Step(
        "w_valves",
        "Fermer les vannes, ôter les tuyaux",
        "Fermer les vannes d'arrêt, puis retirer les tuyaux entre le filtre et la piscine. "
        "(Notice piscine, p. 13)",
    ),
    Step(
        "w_accessories",
        "Retirer l'échelle",
        "La ranger bien sèche dans un endroit tempéré. (Notice piscine, p. 13)",
    ),
    Step(
        "w_product",
        "Ajouter le produit d'hivernage",
        "Intex ne donne ni produit ni dose : suivre l'étiquette du bidon pour 17 m³. "
        "(Notice piscine, p. 13)",
    ),
    Step(
        "w_cover",
        "Poser la bâche Intex",
        "Attention, ce n'est pas une bâche de sécurité. (Notice piscine, p. 13)",
    ),
    Step(
        "w_filter",
        "Vider et ranger le filtre",
        "Débrancher. Dévisser la purge en bas de la cuve, vanne 6 voies sur « N », laisser sécher, "
        "graisser les joints, ranger au sec et hors gel. (Notice filtre, p. 29)",
    ),
    Step(
        "w_analyzer",
        "Rentrer l'analyseur",
        "Pas dans une eau à moins de 5 °C. Le ranger chargé, capuchons des sondes humides, "
        "et le recharger tous les 3 mois. (Notice analyseur)",
    ),
)

REOPEN: tuple[Step, ...] = (
    Step(
        "r_cover",
        "Retirer la bâche",
        "« Retirez complètement la bâche avant d'utiliser votre piscine. » (Notice piscine, p. 3)",
    ),
    Step(
        "r_filter",
        "Rebrancher le filtre",
        "Remettre les tuyaux, ouvrir les vannes d'arrêt, compléter l'eau jusque sous la ligne "
        "intérieure soudée. (Notice piscine, p. 10)",
    ),
    Step(
        "r_ph",
        "Régler le pH (7,2 à 7,6)",
        "Corriger avec le produit pH, à la dose de son étiquette. (Notice filtre, p. 28)",
    ),
    Step(
        "r_salt",
        "Contrôler le sel (3 g/L)",
        "Entre 2,5 et 3,5 g/L. Sel pur à 99,8 %, jamais iodé. Code 91 : pas assez, code 92 : trop. "
        "(Notice filtre, p. 24)",
    ),
    Step(
        "r_shock",
        "Lancer un Boost",
        "Appui de 5 s sur BOOST si l'eau est sale : le stérilisateur tourne 8 fois la durée programmée. "
        "(Notice filtre, p. 22)",
    ),
    Step(
        "r_analyzer",
        "Remettre l'analyseur",
        "Le charger, étalonner les sondes, le remettre à l'eau au-dessus de 5 °C. (Notice analyseur)",
    ),
)

# Produits à garder en stock : coché = en stock, décoché = à racheter.
SUPPLIES: tuple[Step, ...] = (
    Step("s_strips", "Bandelettes de test", "pH chaque jour, test complet chaque semaine en saison. (Notice filtre, p. 28)"),
    Step("s_ph_minus", "Correcteur de pH", "Pour tenir le pH entre 7,2 et 7,6. (Notice filtre, p. 28)"),
    Step("s_shock", "Chlore choc", "Remède de la notice contre les algues. À dissoudre avant de verser. (Notice piscine, p. 11)"),
    Step("s_winter", "Produit d'hivernage", "Un bidon par hiver. (Notice piscine, p. 13)"),
    Step("s_salt", "Sel pour piscine", "Pur à 99,8 %, jamais iodé. (Notice filtre, p. 24)"),
    Step("s_vinegar", "Vinaigre blanc", "Détartrage de la cellule : trempage 1 h, rinçage. (Notice filtre, p. 26)"),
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
