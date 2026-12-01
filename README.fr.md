<p align="center">
  <img src="docs/assets/banner.svg" alt="Aquarium, un bureau animé pour votre agent IA" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-5dcaa5" alt="Licence MIT"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-ef9f27" alt="Plugin Claude Code">
  <img src="https://img.shields.io/badge/python-3.8%2B-f0c48a" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/d%C3%A9pendances-0-7fd9b8" alt="Aucune dépendance">
  <img src="https://img.shields.io/badge/langue-EN%20%C2%B7%20FR-c4bef5" alt="Anglais et français">
</p>

<p align="center"><b>Regardez votre agent travailler.</b> Chaque commande, fichier et sous-agent devient un petit robot<br>
qui circule dans un bureau isométrique conçu par Claude <i>à partir de votre propre projet</i>.</p>

<p align="center"><a href="README.md">English version</a></p>

<p align="center">
  <img src="docs/assets/office-social.gif" alt="Un agent au travail dans son bureau" width="760">
  <br><sub>Le bureau d'un agent de communication, conçu d'un seul coup par <code>/aquarium-init</code> : calendrier
  éditorial, brouillons, visuels, statistiques, et deux sous-agents (rédacteur, analyste) au repos à leur poste
  jusqu'à ce qu'on les appelle.</sub>
</p>

## Chaque projet a son bureau

Les autres outils dessinent la même pièce pour tout le monde. Aquarium demande à Claude de **lire d'abord votre
projet** (son métier, ses sources, ses outils, ses sous-agents) et de concevoir le bureau autour. Quand le
catalogue n'a pas le meuble voulu, Claude le dessine, et un contrôle le vérifie avant affichage.

<table>
  <tr>
    <td width="33%"><img src="docs/assets/office-web.png" alt="Bureau d'une application web"></td>
    <td width="33%"><img src="docs/assets/office-data.png" alt="Bureau d'une plateforme data"></td>
    <td width="33%"><img src="docs/assets/office-social.png" alt="Bureau réseaux sociaux"></td>
  </tr>
  <tr>
    <td align="center"><b>Application web</b><br><sub>Armoire Postgres, coffre des paiements, écrans front et API, banc CI, et un comptoir de caisse dessiné par Claude</sub></td>
    <td align="center"><b>Plateforme data</b><br><sub>Armoires entrepôt et ERP, nuage Salesforce, dbt, Airflow et tableaux de bord, balance « row counts »</sub></td>
    <td align="center"><b>Réseaux sociaux</b><br><sub>Charte, statistiques, calendrier éditorial, brouillons, visuels et analyse, avec ses deux sous-agents</sub></td>
  </tr>
</table>

## Installation

Dans Claude Code :

```
/plugin marketplace add Horace07/aquarium-
/plugin install aquarium@aquarium
```

Puis, dans votre projet :

```
/aquarium-init
```

Claude lit le projet, propose un bureau en quelques lignes, l'écrit, le contrôle et l'ouvre. Ensuite :

| Commande | Effet |
|---|---|
| `/aquarium` | ouvre le bureau du projet courant |
| `/aquarium --demo` | joue un tour de démonstration (rien n'est enregistré) |
| `/aquarium --replay` | rejoue le dernier tour terminé |
| `/aquarium --shortcut` | met sur le Bureau un raccourci vers le bureau de ce projet |
| `/aquarium-init` | reconçoit le bureau quand le projet a changé (vous êtes prévenu quand c'est le cas) |

Prérequis : Claude Code, Python 3.8+ (`python` ou `python3`), un navigateur (Edge ou Chrome donnent une fenêtre
d'application propre). Sous Windows, les hooks passent par Git Bash, comme Claude Code par défaut.

## Ce que vous voyez

- **Le pipeline devenu pièce** : les demandes arrivent dans la boîte aux lettres, les sources de données longent le
  mur du fond, les ateliers suivent, la rédaction, le contrôle et la livraison reviennent par le tapis roulant.
- **Une équipe, pas un agent seul** : chaque sous-agent de `.claude/agents/` a son personnage, au repos à son poste
  jusqu'à ce qu'on l'appelle ; les assistants intégrés entrent, travaillent et repartent.
- **Le récit du tour** : étapes du plan, résumé de fin de tour, tableau d'enquête des faits vérifiés, balance de
  contrôle avant / après, historique rejouable.
- **Les petits détails** : le jour et la nuit suivent l'heure, le robot s'endort après dix minutes sans rien, prend
  un café pendant les commandes longues, et chaque poste a son son (coupé par défaut).

## Confidentiel et sûr par construction

- Le hook **n'enregistre jamais** une commande, une requête, un prompt ni un contenu de fichier : seulement un
  poste, une action et une bulle au texte fixe. Ce qui ressemble à un secret est ignoré.
- Le contrôle refuse IP, URL, e-mails et noms de machines dans la scène.
- Claude génère **des données, jamais la page**. Les meubles dessinés sont nettoyés par liste blanche ; script,
  liens et événements sont refusés.
- Tout reste sur votre poste : un serveur local sur 127.0.0.1, aucun réseau, aucune télémétrie. Aucune IA au
  fonctionnement : Claude ne travaille que pour concevoir le bureau.

## Fonctionnement

```
/aquarium-init : Claude lit le projet ──> .aquarium/scene.json (+ furniture/*.svg)
                                           │ contrôlé par aquarium/validate.py
appel d'outil ──> hooks/hooks.json ──> aquarium/hook.py ──> .aquarium/data/AAAA-MM-JJ.jsonl
navigateur <── aquarium/serve.py (127.0.0.1) <── aquarium/web/index.html dispose le bureau et joue les événements
```

Le bureau a des postes fixes (boîte aux lettres, archives, table du plan, café, bureau, feu vert, rédaction,
livraison, balance, tableau d'enquête), renommables ou retirables, et les postes du projet : **sources** le long du
mur du fond et **ateliers** à leur suite. Le moteur les dispose et élargit la pièce si besoin.

Le bureau est décrit par `.aquarium/scene.json` ([format](aquarium/scene.schema.json)), modifiable à la main et
contrôlé par `python aquarium/validate.py <projet>`. Exemple dans le [README anglais](README.md#the-scene), règles
détaillées dans [skills/aquarium-init/SKILL.md](skills/aquarium-init/SKILL.md). Mettez `"lang": "fr"` pour un bureau
en français. Thèmes : `tech`, `data`, `plateau` (commercial), `support`. Catalogue : 21 meubles.

## Contribuer

- **Meubles** : dessinés dans [tools/build_catalog.mjs](tools/build_catalog.mjs) (`node tools/build_catalog.mjs`
  régénère les SVG et `index.json`). Un SVG fait main convient aussi s'il respecte le contrat de
  [docs/SPEC.md](docs/SPEC.md) ; les tests vérifient chaque meuble du catalogue.
- **Images de ce README** : `python tools/banner.py` et `python tools/capture.py <projet> <nom> [--gif]`
  (Edge ou Chrome, et Pillow).
- **Tests** : `python -m unittest discover tests`.

## Limites (v0.3)

- Claude Code seulement : les autres agents demandent chacun leur adaptateur de hooks.
- Un fichier d'événements par jour, jamais purgé.

## Licence

MIT, voir [LICENSE](LICENSE).
