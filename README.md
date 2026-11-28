# Piscine Intex pour Home Assistant

Intégration Home Assistant pour l'analyseur d'eau Intex WA510 (réf. 28607), avec mode hivernage, conseils d'entretien et checklists.

## Pourquoi

L'analyseur fonctionne sur batterie : il mesure une fois par heure, envoie ses valeurs au cloud Intex Link (Tuya) puis se rendort. Quand il cesse d'émettre (batterie vide, sorti de l'eau, Wi-Fi perdu), le cloud continue de renvoyer la dernière valeur connue. Cette intégration date chaque mesure : passé un délai réglable (4 h par défaut), les valeurs deviennent indisponibles au lieu de rester figées.

## Entités

| Entité | Rôle |
| --- | --- |
| pH, chlore libre, ORP, température, batterie | Mesures, indisponibles si trop vieilles |
| Dernière mesure | Heure du dernier envoi de l'analyseur |
| Connexion | L'analyseur est-il vu en ligne par le cloud |
| Mesures périmées | Problème à signaler (jamais en hivernage) |
| Mode hivernage | Interrupteur basculé par la famille |
| Checklist | Liste de tâches, remplie à chaque changement de mode |
| Conseils | Nombre de conseils ; détail, liens et météo de la semaine en attributs |
| État | `ok`, `info`, `conseil`, `action`, `urgent` ou `hivernage` |

Le chlore libre est calculé par l'analyseur à partir de l'ORP et du pH : c'est une valeur indicative.

## Conseils

Calculés par des règles, sans IA et sans coût, à partir des mesures, du mode hivernage et des prévisions de l'entité météo choisie :

- pH trop haut ou trop bas, chlore trop bas ou trop haut, chlore choc quand l'eau est chaude ;
- analyseur muet, batterie faible, eau trop froide pour l'analyseur (moins de 5 °C) ;
- gel annoncé dans la semaine, avec la liste des points à vérifier ;
- moment de passer en hivernage (eau sous 12 °C ou semaine froide) ou d'en sortir.

L'option « Piscine traitée au sel » adapte les consignes (durée d'électrolyse, taux de sel, cellule).

## Installation

1. HACS, menu « Dépôts personnalisés » : ajouter `https://github.com/Warzouz/ha-piscine`, catégorie Intégration.
2. Installer « Piscine Intex », redémarrer Home Assistant.
3. Paramètres, Appareils et services, Ajouter une intégration, « Piscine Intex ».
4. Saisir le compte Intex Link. Si l'ancienne intégration `intex_pool` est présente, son compte est proposé d'office.

Le mot de passe n'est pas conservé en clair.

## Tests

```
pip install -r requirements_test.txt
pytest -q
```
