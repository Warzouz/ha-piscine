"""Checklists d'hivernage et de remise en route.

Rédigées pour une piscine tubulaire Intex avec filtre garni de balles filtrantes
(à la place du sable), stérilisateur
au sel, bâche d'hiver, coussin d'air et analyseur d'eau WA510.
"""
from __future__ import annotations

WINTERIZE: tuple[str, ...] = (
    "Attendre une eau à moins de 12 °C avant de commencer",
    "Nettoyer le bassin : épuisette, brosse, robot (fond et parois)",
    "Régler le pH entre 7,0 et 7,4",
    "Faire un chlore choc, filtration en marche 24 h",
    "Ajouter le produit d'hivernage, filtration en marche 4 h",
    "Arrêter et débrancher le stérilisateur au sel, rincer et contrôler la cellule",
    "Baisser le niveau d'eau sous la buse de refoulement et poser les bouchons",
    "Vider la pompe, la cuve du filtre et les tuyaux, les ranger hors gel",
    "Sortir les balles filtrantes, les laver (à la main ou en machine à 30 °C dans un filet), les faire sécher et les ranger au sec",
    "Sortir l'analyseur : le nettoyer, le charger, humidifier les capuchons des capteurs, le ranger debout à l'intérieur",
    "Ranger au sec le robot, l'échelle, le diffuseur, le pédiluve et la bâche à bulles",
    "Démonter et ranger le voile d'ombrage",
    "Poser le coussin d'air au centre du bassin",
    "Tendre et fixer la bâche d'hiver",
    "Noter un rappel : recharger l'analyseur tous les 3 mois",
)

REOPEN: tuple[str, ...] = (
    "Retirer la bâche d'hiver, la nettoyer, la sécher et la ranger",
    "Retirer le coussin d'air",
    "Contrôler le liner, la structure et les tuyaux",
    "Remettre les balles filtrantes propres dans la cuve (les remplacer si elles sont tassées ou grises)",
    "Retirer les bouchons, rebrancher la pompe, le filtre et le stérilisateur",
    "Remettre le niveau d'eau à mi-skimmer",
    "Nettoyer le bassin : épuisette, brosse, robot",
    "Lancer la filtration en continu pendant 48 h",
    "Régler le pH entre 7,0 et 7,4",
    "Contrôler le taux de sel (environ 3 g/L) et en ajouter si besoin",
    "Faire un chlore choc, puis rallumer le stérilisateur au sel",
    "Étalonner les capteurs pH et ORP de l'analyseur (début de saison)",
    "Remettre l'analyseur dans l'eau quand elle dépasse 10 °C",
    "Remonter le voile d'ombrage et la bâche à bulles",
)


def items_for(winter_mode: bool) -> tuple[str, ...]:
    """Checklist à dérouler quand on entre dans le mode donné."""
    return WINTERIZE if winter_mode else REOPEN


def title_for(winter_mode: bool) -> str:
    return "Mise en hivernage" if winter_mode else "Remise en route"
