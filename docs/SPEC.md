# Aquarium — spécification v0.2 / v0.3

Statut : validée le 2026-12-01 (décisions de la section 14 acceptées telles que recommandées). Base de départ : la
v0.1 du dépôt (non commitée).

## 1. Objectif

Un plugin Claude Code qui, une fois installé, **demande à Claude de concevoir le bureau du projet** dans lequel il
tourne : décor, postes, meubles, personnages et règles sont déduits du projet et de ses agents. Le résultat doit être
propre à chaque projet (un agent de prospection n'a pas le bureau d'un agent data), joli à coup sûr, sûr et
confidentiel.

Ce qui distingue Aquarium des outils existants (Pixel Agents, Claude-Office, agent-office, nibbl…) : eux dessinent un
décor fixe ; ici, **Claude Code est le designer**, le dépôt ne fournit que le moteur et les briques.

## 2. Principe d'architecture

```
            ┌──────────── dépôt (plugin) ────────────┐
            │ moteur d'affichage (web/)               │
            │ format de description  (scene.schema)   │
            │ catalogue de meubles   (catalog/)       │
            │ skill de conception    (aquarium-init)  │
            │ script de contrôle     (validate.py)    │
            └─────────────────────────────────────────┘
                          │ lu par
Claude Code ── analyse le projet ──> écrit <projet>/.aquarium/scene.json (+ meubles SVG générés)
                          │ contrôlé par validate.py, corrigé jusqu'à passer
hook.py ── événements ──> .aquarium/data/  ──> moteur ──> bureau animé
```

**Règle d'or : Claude génère des données, jamais le moteur.** Il écrit une description (`scene.json`) et, au besoin,
des dessins SVG. Il ne réécrit jamais la page. Ainsi une mise à jour du plugin profite à tous les bureaux déjà
générés, et la sécurité se contrôle en un seul point.

Aucune IA au fonctionnement : Claude ne travaille qu'à l'init. Le hook et la page sont du code déterministe.

## 3. Le format de description : `.aquarium/scene.json`

Pièce maîtresse. Remplace `config.json` (v0.1), qui reste lu : le moteur le convertit à la volée.

```json
{
  "version": 2,
  "lang": "fr",
  "title": "Prospection B2B",
  "user": "Alex",
  "theme": "plateau",
  "palette": {"floor": "#5a4632", "wall": "#3a2f25", "accent": "#ef9f27"},
  "stations": [
    {"id": "crm", "label": "CRM", "desc": "Fiches clients", "role": "source", "furniture": "cabinet", "color": "#3f5f8a", "sound": "drawer"},
    {"id": "calls", "label": "APPELS", "desc": "Téléphonie", "role": "workshop", "furniture": "custom:phone_desk"},
    {"id": "inbox", "label": "CAMPAGNES", "role": "fixed"},
    {"id": "ship", "enabled": false}
  ],
  "characters": [
    {"id": "main", "name": "Agent", "color": "#d85a30", "home": "desk"},
    {"id": "qualif", "name": "Qualif", "color": "#5dcaa5", "match": "qualification", "home": "crm"}
  ],
  "rules": [
    {"match": "mcp__crm__", "station": "crm", "action": "write", "bubble": "Je mets à jour la fiche"},
    {"match": "mcp__telephony__", "station": "calls", "action": "read", "bubble": "Je passe un appel"}
  ]
}
```

| Champ | Contenu | Contrôle |
|---|---|---|
| `theme` | décor de base du catalogue : `tech`, `data`, `plateau` (commercial), `support` | valeur connue |
| `palette` | couleurs du sol, des murs, de l'accent | `#rrggbb` |
| `stations[]` | postes : `role` = `source`, `workshop` ou `fixed` ; `furniture` = id du catalogue ou `custom:<nom>` | id unique, `[a-z0-9_]`, libellé ≤ 12 caractères |
| `stations[].enabled` | `false` retire un poste fixe inutile (ex. livraison Git pour un commercial) | postes fixes seulement |
| `characters[]` | personnages : l'agent principal et un par sous-agent connu ; `match` = type de sous-agent | ≤ 6 personnages |
| `rules[]` | inchangé par rapport à la v0.1 | regex compilables |

Postes fixes, tous désactivables sauf `desk` et `plan` : `inbox`, `archive`, `plan`, `coffee`, `desk`, `light`,
`board`, `check`, `docs`, `ship`.

Un fichier `scene.schema.json` (JSON Schema) dans le dépôt décrit ce format ; il sert au contrôle et d'aide à Claude.

## 4. Le catalogue de meubles

`aquarium/catalog/<id>.svg` + `aquarium/catalog/index.json` (empreinte, ancre, emplacement du libellé, animations).

Cible v0.2, environ 20 meubles :

| Famille | Meubles |
|---|---|
| Sources | armoire, baie de serveurs, classeur de fiches, boîte d'e-mails, nuage (API), coffre |
| Ateliers | écran de code, établi à engrenages, écran à barres, bureau téléphone + casque, tableau de campagne, table de rédaction, paillasse de labo |
| Postes fixes | les 10 actuels, extraits de la page en SVG |
| Décor | plantes, horloge, fenêtre, transpalette |

Les meubles actuels, dessinés en code dans `index.html`, sont convertis en fichiers SVG : c'est le premier travail
de la v0.2 et il valide le contrat ci-dessous.

## 5. Le contrat d'un meuble (catalogue ou généré)

- SVG autonome, `viewBox` normalisé, dessiné en projection isométrique 2:1 (même géométrie que la page : case de
  64 × 32 px), origine = coin arrière gauche de l'empreinte au sol.
- Métadonnées : empreinte en cases (`w` × `d`, de 0,5 à 2,5), hauteur max 150 px, point où se place l'agent, point du
  libellé.
- Animation : les éléments animés portent une classe du jeu fourni (`a-blink`, `a-spin`, `a-bounce`, `a-tap`,
  `a-type`, `a-grow`, `a-slide`, `a-spark`, `a-steam`, `a-glow`, `a-march`) ; la page les active quand l'agent est au
  poste. Pas de CSS ni de script propre au meuble. Les `id` sont réservés aux meubles fixes du catalogue (balance,
  boîte aux lettres), dont la page anime des parties précises.
- Interdits : `<script>`, `<foreignObject>`, attributs `on*`, `href` externes, `<image>`, `<style>`, polices
  externes. Taille max 20 Ko.

## 6. Meubles générés par Claude

Quand aucun meuble du catalogue ne convient, le skill demande à Claude de dessiner un `custom:<nom>` dans
`.aquarium/furniture/<nom>.svg` en respectant le contrat. Garde-fous :

1. Claude part d'un meuble du catalogue proche comme modèle (même géométrie, même style).
2. `validate.py` le **nettoie** (liste blanche d'éléments et d'attributs) et le refuse s'il sort du contrat.
3. Après deux échecs, Claude se rabat sur le meuble du catalogue le plus proche et le dit à l'utilisateur.
4. La page n'affiche que la version nettoyée, insérée comme données (pas de `innerHTML` brut).

## 7. Placement automatique

La v0.1 a des emplacements fixes (6 armoires, 3 ateliers). La v0.2 calcule la disposition :

- Pièce en cases, agrandie de 16 × 10 à 22 × 12 au plus si les postes ne tiennent pas.
- Zones : mur du fond (sources puis ateliers, dans l'ordre du pipeline), rangée de devant (contrôle, rédaction,
  livraison), mur gauche (feu vert, porte), coin bas gauche (bureau, café, plan).
- Algorithme simple et déterministe : on remplit chaque zone dans l'ordre, chaque meuble prend son empreinte + une
  marge ; une zone pleine déborde sur la suivante. Même `scene.json` = même bureau.
- L'allée centrale (tapis roulant) reste le chemin des personnages ; la page vérifie qu'aucun meuble ne la coupe.
- `scene.json` peut forcer une position (`"at": [x, y]`) ; le contrôle vérifie alors les chevauchements.

## 8. Personnages et mini-agents (v0.3)

- La page passe d'un robot unique à une liste de personnages : chacun a sa position, sa bulle, ses gestes et son poste
  d'attache.
- L'agent principal est toujours présent. Les sous-agents apparaissent sur `SubagentStart` et repartent sur
  `SubagentStop` (événements Claude Code confirmés).
- Ceux déclarés dans `.claude/agents/` reçoivent à l'init un personnage permanent (couleur, nom, poste d'attache) ;
  les autres prennent une apparence par défaut.
- **À vérifier avant de développer** : que l'entrée des hooks d'outils (`PreToolUse`…) indique quel sous-agent fait
  l'appel. Si oui, chaque personnage va à son propre poste. Sinon, les mini-agents se contentent d'apparaître, de
  travailler à leur poste d'attache et de repartir, et les actions restent attribuées à l'agent principal.
- Limite : 6 personnages à l'écran, les suivants sont regroupés (« +2 »).

## 9. Le skill de conception (`/aquarium-init`)

1. **Analyser** (lecture seule) : CLAUDE.md / AGENTS.md, README, `.claude/agents/`, `.claude/settings.json`,
   `.mcp.json`, fichiers de build, dossiers `scripts/` et `tools/`, arborescence. En déduire le métier, les sources,
   les ateliers, les agents et l'outil qui révèle chaque activité.
2. **Proposer** : résumé en 5 à 10 lignes (décor, postes, personnages, postes fixes retirés), validé une fois par
   l'utilisateur. Pas de question au-delà.
3. **Écrire** `scene.json`, en choisissant d'abord dans le catalogue.
4. **Dessiner** les meubles manquants (section 6).
5. **Contrôler** avec `validate.py`, corriger jusqu'à ce qu'il passe.
6. **Ouvrir** le bureau et dire en deux lignes ce qui a été fait.
7. **Ranger** : `.aquarium/data/` dans `.gitignore` ; `scene.json` et `furniture/` sont versionnables.

Le skill contient des exemples complets pour trois métiers (développeur web, data engineer, prospection) : c'est ce
qui donne des résultats réguliers.

## 10. Le script de contrôle : `aquarium/validate.py`

Standard Python seul. Sortie : liste d'erreurs lisibles par Claude, code retour 0 si tout passe.

- `scene.json` conforme au schéma ; ids uniques ; postes référencés par les règles et les personnages existants.
- Regex compilables ; aucune règle qui attrape tout (`.*`) avant les autres.
- Meubles : existants, conformes au contrat, nettoyés ; empreintes sans chevauchement après placement.
- Confidentialité : aucun libellé, description ou bulle qui ressemble à une IP, un nom d'hôte, une URL, un e-mail ou
  un secret (même motif que le hook).
- Avertissements (non bloquants) : poste jamais atteint par une règle, plus de 6 sources.

## 11. Fraîcheur du bureau

Un hook `SessionStart` calcule une empreinte de ce qui a servi à l'init (CLAUDE.md, `.claude/agents/`, `.mcp.json`,
fichiers de build), la compare à celle enregistrée dans `scene.json` et, si elle a changé, ajoute au contexte de
Claude une phrase courte : « le bureau Aquarium ne reflète plus le projet, proposer /aquarium-init ». Jamais de
régénération automatique.

## 12. Sécurité et confidentialité (inchangé, renforcé)

- Le hook n'enregistre jamais commande, requête, prompt ni contenu ; les secrets sont ignorés.
- Le serveur n'écoute que sur 127.0.0.1 et ne sert que `web/`, `catalog/` et `.aquarium/`.
- Les SVG générés passent par la liste blanche de `validate.py` puis sont rechargés en tant que données par la page.
- Rien ne sort du poste : pas de télémétrie, pas de CDN.

## 13. Découpage et critères d'acceptation

**v0.2 — bureau conçu par Claude**
1. Extraction des meubles actuels en SVG + `catalog/index.json`. Critère : le bureau v0.1 s'affiche à l'identique.
2. `scene.json` + schéma + conversion de `config.json`. Critère : un `config.json` v0.1 donne le même bureau.
3. Placement automatique et postes fixes désactivables. Critère : 1 à 8 sources et 0 à 4 ateliers s'affichent sans
   chevauchement.
4. Nouveaux meubles du catalogue (environ 10) et thèmes `tech`, `data`, `plateau`, `support`.
5. `validate.py` + tests. Critère : rejette un SVG avec script, un chevauchement, une IP dans un libellé.
6. Meubles générés (section 6). Critère : sur 3 projets d'essai, au moins 2 meubles générés passent le contrôle.
7. Nouveau skill `/aquarium-init`. Critère : 3 projets d'essai (dev web, data, prospection) donnent 3 bureaux
   visiblement différents et sans erreur de contrôle.

**v0.3 — mini-agents**
8. Vérification des champs des hooks pour les sous-agents (section 8).
9. Plusieurs personnages dans la page.
10. Personnages permanents depuis `.claude/agents/`, apparition / départ des sous-agents.
11. Hook `SessionStart` de fraîcheur.

**Plus tard** : adaptateurs pour d'autres agents (Codex…), thèmes communautaires, purge des événements, code de la
page traduit en anglais.

## 14. Décisions (validées le 2026-12-01)

| # | Question | Décision |
|---|---|---|
| 1 | Claude peut-il dessiner des meubles (section 6) dès la v0.2, ou catalogue seul d'abord ? | Dès la v0.2, avec le nettoyage et le repli sur le catalogue |
| 2 | Validation du plan par l'utilisateur à l'init (étape 2 du skill) ? | Oui, une seule fois |
| 3 | `scene.json` versionné dans le projet de l'utilisateur ? | Oui, c'est ce qui rend le bureau reproductible |
| 4 | Garder la compatibilité `config.json` v0.1 ? | Oui, conversion à la volée (coût faible) |
| 5 | Publier la v0.1 en l'état, ou attendre la v0.2 ? | Attendre la v0.2 : la v0.1 ne tient pas encore la promesse « ton bureau à toi » |

## 15. Risques

- **Qualité des dessins générés** : variable. Parade : modèle imposé, contrat strict, repli sur le catalogue.
- **Coût de l'init** : quelques minutes et des tokens une fois par projet. Acceptable si on le dit dans le README.
- **Attribution des actions aux sous-agents** : dépend des champs des hooks (section 8), à vérifier en premier en v0.3.
- **Charge de dessin** : le catalogue est le plus gros poste de travail. Il peut s'enrichir par contributions
  après publication.

## 16. Écarts de réalisation (v0.2, 2026-12-01)

- **Positions forcées (`"at"`, section 7) non réalisées** : le placement est entièrement automatique. `validate.py`
  vérifie donc la capacité de la rangée du fond (22 cases) plutôt que des chevauchements.
- **Postes fixes** : position fixe sur la rangée de devant ; `archive` ouvre la rangée du fond. `light` et `board`
  restent peints sur les murs par le moteur (pas de meuble). Le tableau d'enquête se décale pour ne jamais
  recouvrir le haut des armoires.
- **Meubles du catalogue** : générés par `tools/build_catalog.mjs` (Node, pour les contributeurs seulement) ;
  21 meubles, dont 8 nouveaux (baie de serveurs, classeur de fiches, bacs à courrier, nuage API, coffre,
  bureau téléphone, tableau de campagne, paillasse de labo).
- **Recoloration** : les faces marquées `data-tint` prennent la couleur de la source.
- **Empreinte** (`--stamp`) écrite dès la v0.2 ; le hook `SessionStart` qui la compare reste en v0.3.

## 17. Réalisation v0.3 (2026-12-01)

- **Champs des hooks vérifiés** dans la documentation Claude Code : les appels d'outils faits dans un sous-agent
  portent `agent_id` et `agent_type` ; `SubagentStart` / `SubagentStop` donnent `agent_id` et `agent_type`.
  Le hook ajoute `agent` aux événements ; sans ce champ, l'action reste à l'agent principal. L'absence du champ
  pour l'agent principal est déduite, pas documentée : un vieux Claude Code sans ces champs garde le comportement v0.2.
- **Personnages** : ceux de `characters` sont dessinés au repos à leur poste d'attache et s'animent quand leur
  sous-agent démarre ; tout autre sous-agent devient un assistant gris qui entre par la boîte aux lettres et repart.
  6 à l'écran au plus, les suivants sont comptés (« +N »). La démo montre un sous-agent au travail.
- **Fraîcheur** : hook `SessionStart` (startup, resume, clear, compact) ; si l'empreinte enregistrée par
  `validate.py --stamp` ne correspond plus, une phrase est ajoutée au contexte de Claude, qui propose
  `/aquarium-init` seulement si l'utilisateur parle du bureau. Jamais de régénération automatique.
- **validate.py** signale (WARN) les sous-agents de `.claude/agents/` sans personnage.
- Non testé en conditions réelles : une session Claude Code avec le plugin installé et de vrais sous-agents
  (simulation par appels directs du hook seulement).
