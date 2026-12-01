# Aquarium

*[English version](README.md)*

Un bureau isométrique animé qui montre en direct ce que fait votre agent, **conçu par Claude à partir de votre propre projet**.

Les autres outils dessinent le même bureau pour tout le monde. Aquarium demande à Claude Code de lire
d'abord votre projet (son métier, ses sources, ses outils, ses agents), puis de concevoir le bureau en
conséquence : fichier CRM et postes téléphoniques pour un agent commercial, armoires de bases et établi ETL
pour une équipe data, écrans de code et banc CI pour une application web. Quand le catalogue n'a pas le
meuble voulu, Claude le dessine, et un contrôle le vérifie avant affichage.

- **Conçu pour votre projet** : `/aquarium-init` écrit `.aquarium/scene.json` (thème, postes, meubles, règles) et,
  au besoin, un ou deux meubles dessinés. Relancez-le quand le projet évolue.
- **Sûr** : Claude génère des données, jamais la page. Les meubles dessinés sont nettoyés par liste blanche ; script,
  liens et événements sont refusés. Aucune IA au fonctionnement : Claude ne travaille qu'à la conception.
- **Confidentiel par construction** : le hook n'enregistre jamais une commande, une requête, un prompt
  ni un contenu de fichier. Seulement un poste, une action et une bulle au texte fixe. Ce qui ressemble
  à un secret est ignoré. Tout reste sur votre poste.
- **Léger** : bibliothèque standard Python et une page HTML. Aucune dépendance, aucun build, aucun réseau.
- **Une équipe, pas un agent seul** : chaque sous-agent de `.claude/agents/` a son personnage, au repos à son
  poste jusqu'à ce qu'on l'appelle ; les assistants intégrés entrent, travaillent et repartent.
- **Récit** : étapes du plan, résumé de fin de tour, tableau d'enquête des faits vérifiés, balance de
  contrôle avant / après, historique rejouable et démo.
- **Français et anglais.**

## Installation (Claude Code)

```
/plugin marketplace add Horace07/aquarium-
/plugin install aquarium@aquarium
```

Puis, dans votre projet :

```
/aquarium-init
```

Claude lit le projet, propose un bureau, écrit `.aquarium/scene.json`, le contrôle et l'ouvre. Ensuite, `/aquarium` le
rouvre (`--demo` pour un tour de démonstration, `--replay` pour revoir le dernier tour), et `/aquarium --shortcut`
met sur le Bureau un raccourci vers le bureau de ce projet.

Prérequis : Claude Code, Python 3.8+ dans le PATH (`python` ou `python3`), un navigateur Chromium pour
la fenêtre d'application (tout navigateur convient). Sous Windows, les hooks passent par Git Bash, comme
Claude Code par défaut.

## Fonctionnement

```
                /aquarium-init : Claude lit le projet ──> .aquarium/scene.json (+ furniture/*.svg)
                                                            │ contrôlé par aquarium/validate.py
appel d'outil ──> hooks/hooks.json ──> aquarium/hook.py ──> .aquarium/data/AAAA-MM-JJ.jsonl
navigateur <── aquarium/serve.py (127.0.0.1) <── aquarium/web/index.html : dispose le bureau, joue les événements
```

Le bureau a des postes fixes (boîte aux lettres, archives, table du plan, café, bureau, feu vert, rédaction,
livraison, balance, tableau d'enquête), renommables ou retirables, et les postes du projet : **sources** le long
du mur du fond et **ateliers** à leur suite. Le moteur les dispose ; la pièce s'élargit si besoin. Thèmes : `tech`,
`data`, `plateau` (commercial), `support`. Catalogue : 21 meubles.

## Configuration

Le bureau est décrit par `.aquarium/scene.json` ([format](aquarium/scene.schema.json)), modifiable à la main et
contrôlé par `python aquarium/validate.py <projet>`. Exemple dans le [README anglais](README.md#the-scene), règles
détaillées dans [skills/aquarium-init/SKILL.md](skills/aquarium-init/SKILL.md). Un `config.json` de la v0.1 reste lu.
Mettez `"lang": "fr"` pour un bureau en français. Nouveaux meubles : [tools/build_catalog.mjs](tools/build_catalog.mjs).

## Tests

```
python -m unittest discover tests
```

## Limites (v0.3)

- Claude Code seulement : les autres agents demandent chacun leur adaptateur de hooks.
- Un fichier d'événements par jour, jamais purgé.

## Licence

MIT, voir [LICENSE](LICENSE).
