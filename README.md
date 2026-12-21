# RAG assurance : retrouver une règle dans les textes réglementaires

Projet en cours. Ce dépôt construit, étape par étape, un assistant qui répond à des questions sur la réglementation de l'assurance en s'appuyant uniquement sur des textes officiels, et qui indique toujours d'où vient sa réponse (document et page).

## Le problème

La réglementation de l'assurance est éparpillée dans des dizaines de documents longs et techniques : directives européennes, règlements délégués, recommandations et notices de l'ACPR, positions de la Médiation de l'assurance. Quand on cherche une règle précise, par exemple le délai de réponse à une réclamation ou les informations à recueillir avant de conseiller un contrat d'assurance vie, il faut souvent ouvrir plusieurs PDF et les parcourir à la main.

L'idée est simple : poser la question en français et obtenir une réponse courte, accompagnée des passages exacts qui la justifient, pour pouvoir vérifier en un clic.

## Pour qui

- **Un juriste ou un responsable conformité** qui veut retrouver vite l'article ou la recommandation applicable à une situation.
- **Un actuaire** qui cherche une définition ou une exigence de Solvabilité II (provisions techniques, SCR, rapports SFCR).
- **Un conseiller en assurance** qui veut vérifier ses obligations envers le client (devoir de conseil, traitement des réclamations, assurance emprunteur).

L'outil ne remplace pas la lecture des textes. Il sert à trouver le bon passage plus vite.

## Objectifs mesurables

| Objectif | Cible | Comment on le mesure |
|---|---|---|
| Le bon passage est retrouvé | recall@5 ≥ 0,8 | Sur un jeu de 30 questions de test, la page attendue fait partie des 5 passages récupérés |
| Les réponses sont toujours sourcées | 100 % | Chaque réponse cite au moins un document et une page ; sans source fiable, l'assistant répond qu'il ne sait pas |
| La réponse arrive vite | moins de 3 secondes | Temps mesuré de bout en bout sur l'endpoint `/ask` |

Le jeu de test mélangera des questions factuelles, des questions qui demandent de croiser deux documents, des questions sur des chiffres tirés de tableaux, et quelques questions dont la réponse n'est pas dans le corpus, pour vérifier que l'assistant sait le dire.

## Le corpus

Uniquement des documents publics et gratuits, en français. Le noyau de départ compte 20 PDF :

- **Textes européens** : directive Solvabilité II et sa révision de 2025, directive sur la distribution d'assurances (DDA), règlement PRIIPs, règlement européen sur l'IA (AI Act).
- **ACPR** : notices Solvabilité II (provisions techniques, rapports SFCR et RSR), recommandations 2024 sur la DDA, les réclamations et le devoir de conseil, position de décembre 2026 sur la loi Lemoine, documents sur la gouvernance et l'équité des algorithmes d'IA, chiffres du marché.
- **Médiation de l'assurance** : rapport annuel 2025 et cahiers thématiques (résiliation, exclusion de garantie, prescription biennale, déchéance de garantie).

La liste complète (44 documents, avec liens et raisons du choix) est dans `corpus.md`. Les PDF ne sont pas versionnés dans le dépôt : le script `src/utils/download_corpus.py` permet de les récupérer, automatiquement ou en mode manuel quand un site bloque les téléchargements.

## Structure du projet

```
RAG/
├── data/                     PDF du corpus (non versionnés), rangés par thème, et manifest.csv
├── src/
│   └── scripts/
│       └── download_corpus.py   téléchargement et rangement du corpus
├── corpus.md                 liste commentée des documents
└── README.md
```

Les dossiers des étapes suivantes (ingestion, API, évaluation, interface) seront ajoutés au fur et à mesure.

## Feuille de route

- [x] Choisir le corpus et écrire le script de téléchargement
- [x] Télécharger le noyau de 20 documents
- [ ] **Ingestion** : extraire le texte page par page, découper en passages en gardant le document et le numéro de page, calculer les embeddings
- [ ] **Base vectorielle** : stocker les passages dans pgvector ou Qdrant (choix à faire) et comparer recherche vectorielle seule et recherche hybride
- [ ] **API** : endpoint FastAPI `/ask` qui reçoit une question et renvoie la réponse, les passages cités et leur source
- [ ] **Évaluation** : écrire les 30 questions de test avec leurs pages attendues, mesurer recall@5, la présence des sources et la latence, et suivre ces chiffres à chaque changement
- [ ] **Interface** : petite application React pour poser une question et ouvrir les sources citées

Les résultats de l'évaluation seront publiés ici dès qu'ils existeront.

## Sources et licences

Les documents viennent de leurs éditeurs officiels (EUR-Lex et Office des publications de l'UE, ACPR, Banque de France, Médiation de l'assurance, France Assureurs) et restent leur propriété. Ce dépôt ne les redistribue pas : il indique seulement où les télécharger.
