# Dépôt vidéos Blocetrouage
Vidéos courtes (YouTube Shorts + TikTok) en français. Les fichiers sont servis en lien direct par raw.githubusercontent.com (pour Windsor → YouTube).

## Dossiers
- `calendrier/` : vidéos déjà validées, nommées « AAAA-MM-JJ HHhMM - titre.mp4 » (date et heure de publication).
- `a_valider/` : nouvelles vidéos (+ fiche .md du même nom) à contrôler.
- `valide/` : vidéos qui ont passé les 3 agents, en attente de l'OK de christophe.
- `pilotes/` : vidéos tests.
- `rapports/` : rapports de validation et contrôles automatiques.
- `outils/qc_auto.py` : contrôle technique automatique (ffmpeg + numpy).

## Validation automatique
Agents dans `.claude/agents/` : `chef-validation` lance `controle-qualite` (technique), `juge-interet` (rétention/viralité) et `gardien-charte` (éthique).
Commande : « valide les vidéos de a_valider » → agent chef-validation.

## Règles fixes
- Charte éthique obligatoire (voir gardien-charte).
- Jamais de publication en Public sans l'OK écrit de christophe.
- Exactement 5 hashtags à gros volume. Pas de publication le 25/12 ni le 01/01.
- Fichiers < 25 Mo (copie sur le PC) et < 100 Mo (Windsor).
- Commits : terminer par les lignes d'attribution demandées.
