# ABAtech | PROJET DE FIN DE FORMATION
## CAHIER DES CHARGES GLOBAL
### AL-MOUSTACHAR — Assistant juridique intelligent
**Droit marocain • Écosystème multi-agents • LangGraph**

* **Université / Établissement :** ABAtech
* **Encadrante :** Mme Nihal Bouziane
* **Équipe :** Youssef Oumbarek, Younes, Samia, Amal et Ayman
* **Version :** 1.0 (Document de cadrage global)
* **Date :** 17 novembre 2026

---

### DOCUMENT DE RÉFÉRENCE : CONCEPTION, DÉVELOPPEMENT, INTÉGRATION ET ÉVALUATION
Ce document consolide le cahier des charges technique AL-MOUSTACHAR et la Grille d'Application Transversale fournis pour le projet. Les choix encore ouverts sont explicitement signalés comme points à valider par l'équipe et l'encadrante.

---

## Fiche de cadrage

| Élément | Description |
| :--- | :--- |
| **Nom du projet** | Assistant Juridique Intelligent AL-MOUSTACHAR |
| **Domaine** | LegalTech - Juridique & Compliance / droit marocain |
| **Établissement** | ABAtech |
| **Encadrement** | Mme Nihal Bouziane |
| **Équipe projet** | Youssef Oumbarek, Younes, Samia, Amal, Ayman |
| **Version documentaire** | 1.0 Cahier des charges global |
| **Statut** | Document de cadrage initial - à valider collectivement |

---

## Sommaire

1. [Contexte et vision du projet](#1-contexte-et-vision-du-projet)
2. [Objectifs et proposition de valeur](#2-objectifs-et-proposition-de-valeur)
3. [Périmètre fonctionnel](#3-périmètre-fonctionnel)
4. [Utilisateurs et scénarios d'usage](#4-utilisateurs-et-scénarios-dusage)
5. [Architecture technique cible](#5-architecture-technique-cible)
6. [Écosystème multi-agents et orchestration](#6-écosystème-multi-agents-et-orchestration)
7. [Exigences fonctionnelles détaillées](#7-exigences-fonctionnelles-détaillées)
8. [Référentiel transversal : les 12 axes](#8-référentiel-transversal--les-12-axes)
9. [Données, RAG et gestion documentaire](#9-données-rag-et-gestion-documentaire)
10. [Sécurité, gouvernance et validation humaine](#10-sécurité-gouvernance-et-validation-humaine)
11. [Répartition des responsabilités](#11-répartition-des-responsabilités)
12. [Méthodologie et planning indicatif](#12-méthodologie-et-planning-indicatif)
13. [Livrables attendus](#13-livrables-attendus)
14. [Critères de validation et tests](#14-critères-de-validation-et-tests)
15. [Risques, limites et décisions à confirmer](#15-risques-limites-et-décisions-à-confirmer)

---

## 1. Contexte et vision du projet

L'accès au droit et la compréhension des textes juridiques marocains notamment la Moudawana, le droit civil et commercial ainsi que la jurisprudence peuvent être complexes et coûteux pour les citoyens et les professionnels. Les recherches documentaires demandent du temps et les réponses doivent être contextualisées, vérifiables et accompagnées de références fiables.

**AL-MOUSTACHAR** vise à concevoir une plateforme LegalTech d'assistance juridique reposant sur un écosystème d'agents spécialisés. Elle combine une recherche documentaire de type RAG/GraphRAG avec une orchestration contrôlée par LangGraph afin de traiter les demandes, d'appeler les outils appropriés, de vérifier les résultats et, lorsque nécessaire, de demander une validation humaine.

La solution doit être pensée comme un produit destiné à des usages réels : fiabilité face aux erreurs, latence maîtrisée, protection des données sensibles, traçabilité et ergonomie opérationnelle. Le système fournit une orientation juridique générale et ne se substitue pas à un professionnel du droit assermenté.

> **Vision cible**  
> Mettre à disposition un assistant bilingue arabe/français capable de comprendre une question, retrouver les passages juridiques pertinents, formuler une réponse explicable et signaler clairement les limites ou incertitudes. L'automatisation ne doit jamais masquer l'absence de source ni transformer une hypothèse en certitude.

---

## 2. Objectifs et proposition de valeur

### 2.1 Objectifs fonctionnels
* **Chatbot juridique multi-agents :** analyser les demandes en arabe et en français et orienter chaque requête vers l'agent spécialisé adapté.
* **Consultation documentaire et RAG :** rechercher dans le corpus juridique marocain, notamment les articles de la Moudawana et les références de jurisprudence disponibles, puis restituer les sources.
* **Calculateur d'héritage :** proposer un module de calcul des parts successorales conformément aux règles applicables et aux données fournies par l'utilisateur.
* **OCR et Vision :** extraire et analyser le texte de documents PDF ou d'images scannées, tels que contrats et jugements.
* **Human-in-the-loop (HITL) :** imposer une validation par un opérateur ou un juriste avant la finalisation d'actes ou de traitements sensibles.

### 2.2 Objectifs techniques
* **Architecture hybride :** plateforme Agentic AI pour concevoir les agents unitaires, les prompts et les pipelines de connaissance ; code Python/LangGraph pour l'orchestration avancée.
* **Coordination multi-agents :** suivant notamment les patterns Supervisor et Router, avec séparation entre décision, exécution et contrôle.
* **Intégration des outils et services externes :** via API et Model Context Protocol (MCP), avec validation des entrées et gestion des erreurs.
* **Boucles d'évaluation et d'auto-correction :** permettant de vérifier la cohérence, les sources et la qualité avant la réponse finale.
* **Industrialisation :** par tests automatisés, conteneurisation Docker, CI/CD, journalisation et protections inspirées d'OWASP pour les applications LLM.

### 2.3 Proposition de valeur
La valeur attendue repose sur la combinaison de la spécialisation juridique, de la recherche traçable, de l'orchestration contrôlée et de la validation humaine. L'agent doit expliquer d'où provient une information et reconnaître lorsqu'il ne dispose pas d'éléments suffisants.

---

## 3. Périmètre fonctionnel

| Module | Fonctions attendues | Résultat utilisateur |
| :--- | :--- | :--- |
| **Assistant juridique** | Chat en arabe/français, compréhension de l'intention, réponse structurée et références. | Réponse contextualisée avec articles/sources. |
| **Recherche juridique (RAG)** | Ingestion, nettoyage, indexation, recherche sémantique et structurée. | Extraits pertinents et références traçables. |
| **Analyse documentaire** | Téléversement PDF/image, OCR, extraction, synthèse et repérage de clauses. | Texte extrait, résumé et éléments à vérifier. |
| **Calculateur d'héritage** | Collecte des informations nécessaires, calcul des parts et restitution détaillée. | Simulation explicable et vérifiable. |
| **Validation humaine** | Mise en attente, consultation, approbation ou rejet par un rôle habilité. | Décision humaine journalisée. |
| **Administration & observabilité** | Suivi des sessions, erreurs, appels LLM, coûts et performances. | Visibilité opérationnelle et auditabilité. |

**Hors périmètre à ce stade :** représentation juridique, dépôt automatique d'actes auprès d'une administration, signature électronique juridiquement engageante ou garantie d'une décision judiciaire. Toute extension de ce type devra faire l'objet d'une validation juridique, fonctionnelle et sécuritaire spécifique.

---

## 4. Utilisateurs et scénarios d'usage

### 4.1 Profils d'utilisateurs
* Citoyen ou utilisateur général recherchant une première orientation juridique.
* Professionnel ou collaborateur souhaitant consulter rapidement des textes et références.
* Opérateur ou juriste chargé de contrôler les analyses et les actes sensibles.
* Administrateur technique chargé de la configuration, du suivi et de la sécurité.

### 4.2 Scénarios principaux

| Scénario | Déroulement cible |
| :--- | :--- |
| **Question juridique** | L'utilisateur pose une question $\rightarrow$ le système détecte la langue et l'intention $\rightarrow$ le Supervisor choisit l'agent $\rightarrow$ recherche des sources $\rightarrow$ vérification $\rightarrow$ réponse avec références et avertissement. |
| **Analyse d'un document** | L'utilisateur dépose un fichier $\rightarrow$ contrôle du format et de la taille $\rightarrow$ OCR/extraction $\rightarrow$ analyse structurée $\rightarrow$ signalement des incertitudes $\rightarrow$ validation humaine si nécessaire. |
| **Calcul d'héritage** | L'utilisateur renseigne les héritiers et informations requises $\rightarrow$ contrôle de cohérence $\rightarrow$ calcul $\rightarrow$ restitution des étapes et hypothèses $\rightarrow$ recommandation de vérification professionnelle. |
| **Demande sensible** | Le système identifie un niveau de risque élevé $\rightarrow$ suspend l'action finale $\rightarrow$ transmet le dossier au validateur $\rightarrow$ enregistre approbation/rejet et commentaire. |

---

## 5. Architecture technique cible

L'architecture sépare l'interface, l'API, l'orchestration, les agents spécialisés, la couche de connaissance et la persistance. Les échanges doivent utiliser des contrats de données explicites et versionnés.

| Couche | Technologies / composants proposés | Responsabilité |
| :--- | :--- | :--- |
| **Frontend** | React 18+, TypeScript, Tailwind CSS, Shadcn UI | Chat, upload, affichage des sources, espace HITL. |
| **API backend** | FastAPI (Python) | Endpoints REST, validation, sessions et sécurité API. |
| **Orchestration** | LangGraph / StateGraph | État partagé, Supervisor/Router, conditions, retries, loops et HITL. |
| **Agents unitaires** | Plateforme Agentic AI / Langflow | Prompts, agents juridiques et documentaires, pipelines RAG. |
| **Connaissance** | RAG / GraphRAG, embeddings, Chroma ou Qdrant | Indexation et récupération des documents juridiques. |
| **Persistance** | PostgreSQL | Sessions, historiques, métadonnées, états et audits. |
| **LLM** | Fournisseur configurable via API (ex. OpenRouter) | Génération, extraction et raisonnement selon les tâches. |
| **Déploiement** | Docker, CI/CD, hébergement à confirmer | Reproductibilité, tests et mise en service. |

> **Point de décision :** Le cahier technique mentionne Chroma/Qdrant comme options. Le choix définitif de la base vectorielle, du fournisseur LLM, de l'hébergement et des modalités de sauvegarde doit être acté après un prototype comparatif.

### 5.1 Flux logique simplifié
$$\text{Utilisateur} \rightarrow \text{Frontend React} \rightarrow \text{API FastAPI} \rightarrow \text{LangGraph Supervisor/Router} \rightarrow \text{Agent spécialisé} \rightarrow \text{Outils et base de connaissance} \rightarrow \text{Contrôle/Auto-évaluation} \rightarrow \text{Validation humaine (si nécessaire)} \rightarrow \text{Réponse et sources} \rightarrow \text{Persistance et journalisation}$$

---

## 6. Écosystème multi-agents et orchestration

L'écosystème doit être organisé autour d'un superviseur qui conserve la responsabilité du flux global. Les agents spécialisés exécutent des tâches limitées par leur mission, leurs outils autorisés et leurs contrats d'entrée/sortie.

| Agent / composant | Mission principale | Contrôle attendu |
| :--- | :--- | :--- |
| **Supervisor / Router** | Analyser l'intention, choisir l'agent et coordonner le parcours. | Routage explicable, fallback et gestion des erreurs. |
| **Legal Agent** | Rechercher et expliquer les règles juridiques à partir des sources disponibles. | Références vérifiables, langue adaptée, limites explicites. |
| **Document Agent** | OCR, extraction et analyse de documents PDF/images. | Qualité OCR, structure de sortie, détection d'incertitude. |
| **Inheritance Calculator** | Calculer les parts sur la base des données et règles implémentées. | Validation des entrées, cas limites et tests métier. |
| **Review / HITL** | Transmettre les opérations sensibles à un humain habilité. | Approbation/rejet tracé, identité/rôle et horodatage. |

### 6.1 Contrats d'échange
Chaque agent doit disposer d'une fiche *Agent Card* précisant son nom, sa mission, ses capacités, ses outils, ses entrées/sorties, ses protocoles d'interaction, ses limites, ses règles de sécurité et ses modalités d'erreur. Les schémas JSON doivent être partagés et validés avant l'intégration.

### 6.2 Exemple de contrat (Legal Agent)
* **Entrée indicative :** question, langue, identifiant de session et contexte autorisé.
* **Sortie indicative :** statut, réponse, sources (document, article, extrait), niveau de confiance et indicateur de revue humaine. Les champs exacts seront définis dans le schéma partagé.

---

## 7. Exigences fonctionnelles détaillées

| ID | Exigence | Priorité |
| :--- | :--- | :--- |
| **F-01** | Le système doit accepter des questions en arabe et en français. | Critique |
| **F-02** | Le système doit détecter l'intention et sélectionner un parcours adapté. | Critique |
| **F-03** | Toute affirmation juridique présentée comme fondée doit être reliée à une source récupérée. | Critique |
| **F-04** | Le système doit afficher les références et extraits disponibles sans inventer de citation. | Critique |
| **F-05** | Le système doit permettre l'envoi de documents PDF et d'images selon des limites configurées. | Haute |
| **F-06** | Le système doit extraire le texte et signaler les passages illisibles ou incertains. | Haute |
| **F-07** | Le calculateur doit vérifier les données avant tout calcul et afficher les hypothèses. | Haute |
| **F-08** | Les opérations sensibles doivent pouvoir être suspendues pour validation humaine. | Critique |
| **F-09** | Les décisions d'approbation/rejet doivent être historisées. | Haute |
| **F-10** | Les erreurs d'agents et d'outils doivent être contrôlées et journalisées. | Haute |
| **F-11** | L'application doit présenter un avertissement sur la portée informative des réponses. | Critique |
| **F-12** | L'administration doit pouvoir suivre les performances, erreurs et coûts LLM. | Moyenne |

---

## 8. Référentiel transversal : les 12 axes

La Grille d'Application Transversale demande de dépasser le prototype académique et de concevoir une solution orientée terrain. Les douze axes suivants doivent être pris en compte dans la conception, la réalisation et l'évaluation.

| Axe | Attendu pour AL-MOUSTACHAR |
| :--- | :--- |
| **1. Architecture / PRAO** | Structurer chaque agent autour de Perception, Raisonnement, Action et Observation. |
| **2. Multi-agents** | Mettre en œuvre des patterns Supervisor, Router ou Swarm et séparer décision et workflow. |
| **3. Tool Calling** | Connecter des outils avec schémas validés, permissions et gestion d'erreurs. |
| **4. Connaissance** | Mettre en place un RAG naïf, hybride, Agentic RAG ou GraphRAG adapté au corpus juridique. |
| **5. Extraction** | Utiliser OCR et modèles Vision pour l'analyse des documents. |
| **6. Mémoire** | Gérer la mémoire court terme (contexte) et long terme (capitalisation), selon les règles de confidentialité. |
| **7. Interopérabilité** | Prévoir MCP et A2A via Agent Cards pour standardiser les interactions. |
| **8. Gouvernance** | Cartographier les rôles, responsabilités et décisions ; assurer leur traçabilité. |
| **9. Sécurité** | Appliquer les protections OWASP pertinentes, protéger les données et intégrer HITL. |
| **10. LLMOps** | Monitorer, journaliser et évaluer performances, latence, consommation et coûts. |
| **11. Harness & Loop Engineering** | Automatiser les évaluations, mesurer réussite/précision métier et concevoir des boucles de rétroaction robustes. |
| **12. Documentation** | Maintenir la documentation d'architecture, les fiches agents et les Runbooks d'exploitation. |

---

## 9. Données, RAG et gestion documentaire

### 9.1 Corpus juridique
Le cahier technique de référence prévoit une consultation de la Moudawana (mentionnée comme comprenant 1 506 articles dans le document source) ainsi que de textes juridiques connexes et de jurisprudence marocaine. La disponibilité, l'exhaustivité, la version, la date d'effet et l'autorité de chaque document devront être vérifiées avant ingestion. Le nombre d'articles annoncé constitue un élément à contrôler sur le corpus réel, et non une garantie d'exhaustivité.

### 9.2 Pipeline de connaissance
1. Collecter les textes depuis des sources identifiées et conserver les métadonnées de provenance.
2. Nettoyer et normaliser les formats ; préserver les numéros d'articles, titres, dates et versions.
3. Découper en unités documentaires cohérentes (*chunking*) sans séparer les références de leur contexte.
4. Générer les embeddings et indexer dans la base vectorielle retenue.
5. Récupérer les passages pertinents, appliquer si nécessaire une recherche hybride et réordonner les résultats.
6. Contrôler que les sources citées correspondent réellement aux passages récupérés.

### 9.3 Métadonnées minimales recommandées
Identifiant du document, titre, type, source officielle, juridiction, date de publication, date d'entrée en vigueur si connue, version, langue, numéro d'article, contenu, date d'ingestion et empreinte de fichier.

### 9.4 OCR et documents utilisateurs
Le traitement documentaire doit contrôler le type et la taille du fichier, isoler les fichiers reçus, limiter les formats autorisés, signaler la qualité d'extraction et ne pas exécuter de contenu actif embarqué. Les documents peuvent contenir des données personnelles ou confidentielles ; leur conservation et leur suppression doivent être définies.

---

## 10. Sécurité, gouvernance et validation humaine

### 10.1 Principes de sécurité
* Secrets et clés API stockés dans des variables d'environnement ou un gestionnaire de secrets ; fichiers `.env` exclus du dépôt Git.
* Authentification et autorisation adaptées aux rôles ; contrôle d'accès aux documents, sessions et actions de validation.
* Protection contre les injections de prompt, les instructions malveillantes contenues dans les documents, l'exfiltration et l'usage abusif des outils.
* Validation stricte des entrées/sorties, limitation des tailles, quotas, timeouts, retries maîtrisés et traitement sécurisé des erreurs.
* Journalisation avec minimisation des données ; ne pas enregistrer inutilement des données sensibles ou des secrets.
* Sauvegardes, politique de rétention et procédure de suppression à définir et tester.

### 10.2 Confidentialité et anonymisation
Le cahier technique initial vise l'absence de stockage permanent de données personnelles nominatives et l'usage d'identifiants de session éphémères (UUID). Cette exigence doit être traduite en politique concrète de rétention, de journalisation et de suppression. Toute donnée nécessaire à une revue humaine doit être limitée, protégée et accessible uniquement aux rôles autorisés.

### 10.3 Human-in-the-loop
Lorsqu'un acte ou une opération est sensible, l'orchestrateur doit interrompre le parcours automatique et créer une demande de revue. Le validateur doit pouvoir consulter les éléments utiles, approuver ou rejeter, ajouter un commentaire et laisser une trace horodatée. L'IA ne doit pas simuler une approbation humaine.

### 10.4 Avertissement légal
L'interface doit indiquer clairement que l'application fournit une orientation juridique générale et ne remplace pas l'avis d'un professionnel assermenté.

---

## 11. Répartition des responsabilités

La répartition ci-dessous traduit les responsabilités de travail convenues pour l'équipe projet. Chaque membre reste responsable de la qualité, des tests et de la documentation de son périmètre ; les contrats d'intégration sont validés collectivement.

| Membre | Rôle | Responsabilités principales |
| :--- | :--- | :--- |
| **Youssef Oumbarek** | Technical Lead & LangGraph Engineer | Architecture globale ; StateGraph et Main Workflow ; Supervisor/Router ; boucles PRAO et auto-correction ; orchestration HITL ; contrats d'intégration ; coordination des PR et intégration. |
| **Younes** | Langflow Legal Agent Engineer | Construction de l'agent juridique ; configuration LLM et prompts ; intégration RAG avec le service de recherche ; tests bilingues ; export du flow et Agent Card. |
| **Samia** | Frontend & Functional Design | Interface React/TypeScript ; chatbot ; dépôt de documents ; affichage des sources ; écran de validation humaine ; modélisation BPMN/UML et parcours utilisateurs. |
| **Amal** | Document Intelligence / OCR Engineer | Agent documentaire ; OCR et extraction PDF/images ; analyse structurée ; schémas de sortie ; tests de qualité d'extraction ; Agent Card et documentation. |
| **Ayman** | Backend / RAG / DevOps & Integration Lead | FastAPI ; PostgreSQL ; base vectorielle et ingestion du corpus ; endpoints ; Docker Compose ; CI/CD ; tests d'intégration et coordination de l'infrastructure. |

> **Règle de coordination :** Un propriétaire principal par module, des contrats partagés versionnés, des branches de fonctionnalité et des revues de code avant fusion. Les modifications d'infrastructure et de dépendances communes doivent être annoncées à l'équipe.

---

## 12. Méthodologie et planning indicatif

La grille transversale exige une phase de conception initiale avant le développement. Le planning ci-dessous est une proposition de séquencement ; les durées sont à ajuster selon la date de soutenance et la disponibilité des membres.

| Phase / Étape | Travaux / Activités | Sortie / Livrable / Jalon |
| :--- | :--- | :--- |
| **1. Cadrage** | Clarifier les besoins, utilisateurs, étude de l'existant, proposition de valeur, limites et risques. | Cahier des charges validé. |
| **2. Conception** | BPMN, architecture, contrats d'agents, Agent Cards, schémas API et choix technologiques. | Dossier de conception. |
| **3. Socle technique** | Dépôt Git, environnement, FastAPI, frontend initial, PostgreSQL, configuration LLM. | Application squelette exécutable. |
| **4. Connaissance & agents** | Ingestion, indexation, RAG, Legal Agent, Document Agent et OCR. | Agents unitaires testés. |
| **5. Orchestration** | LangGraph Supervisor/Router, état, outils, PRAO, loops et HITL. | Workflow de bout en bout. |
| **6. Intégration UI** | Chat, upload, sources, résultats et espace de revue humaine. | Parcours utilisateur intégré. |
| **7. Qualité & sécurité** | Tests unitaires/intégration, jeux d'évaluation, OWASP LLM, monitoring et charge. | Rapport de validation. |
| **8. Livraison** | Docker, CI/CD, documentation, Runbooks, démonstration et soutenance. | Version candidate et dossier final. |

Avant chaque intégration, les équipes doivent partager les schémas d'entrée/sortie, les variables de configuration nécessaires, les exemples de requêtes/réponses et les cas d'erreur attendus.

---

## 13. Livrables attendus

* Cahier des charges global et dossier de conception fonctionnelle/technique.
* Diagrammes BPMN des parcours principaux, diagrammes d'architecture et séquences d'interaction.
* Code source versionné : frontend, backend, orchestration et agents.
* Flows exportés de la plateforme Agentic AI/Langflow et Agent Cards détaillées.
* Corpus préparé, pipeline d'ingestion, métadonnées et documentation de provenance.
* Contrats JSON et documentation des APIs.
* Suite de tests automatisés, jeux de tests métier et rapport d'évaluation.
* Configuration Docker et pipeline CI/CD reproductibles.
* Documentation utilisateur, documentation technique et Runbooks d'exploitation.
* Support de démonstration et présentation de soutenance.

---

## 14. Critères de validation et tests

La validation doit porter sur les fonctionnalités mais aussi sur la robustesse, la sécurité et la qualité métier. Aucun score de performance ne doit être annoncé avant mesure sur un jeu de test documenté.

| Domaine | Critère de validation |
| :--- | :--- |
| **Chat juridique** | Réponses en français et arabe ; bonne orientation ; références retrouvables ; refus ou signalement lorsque les sources sont insuffisantes. |
| **RAG** | Pertinence des passages récupérés, exactitude des citations, traçabilité des documents et gestion des versions. |
| **OCR** | Taux d'extraction mesuré sur un jeu représentatif ; détection des pages illisibles ; conservation de la structure utile. |
| **Calcul héritage** | Cas de référence validés par une personne compétente ; tests des cas limites ; explication des données et hypothèses. |
| **HITL** | Blocage effectif des opérations sensibles ; approbation/rejet par rôle autorisé ; audit de la décision. |
| **Orchestration** | Routage correct, gestion des timeouts/erreurs, retries bornés, reprise et absence de boucles infinies. |
| **Sécurité** | Tests d'injection, accès non autorisé, fuite de secrets, fichiers malveillants et validation des entrées. |
| **LLMOps** | Logs utiles, latence, coût/consommation, taux d'erreur et suivi de versions de prompts/modèles. |
| **Déploiement** | Installation reproductible, configuration documentée, tests CI et procédures de restauration. |

*Les seuils quantitatifs (précision minimale, latence cible, taux de réussite, budget par requête, taille maximale des documents) doivent être définis par l'équipe et l'encadrante après établissement d'une baseline mesurée. Ils ne sont pas présumés dans ce document.*

---

## 15. Risques, limites et décisions à confirmer

| Point / Risque / Point ouvert | Impact / Conséquence possible | Action recommandée / Mesure de maîtrise / Décision attendue |
| :--- | :--- | :--- |
| **Qualité et actualité du corpus** | Réponse obsolète ou citation erronée. | Identifier les sources officielles, versions, dates d'effet et responsable de mise à jour. |
| **Hallucination du LLM** | Information juridique non fondée. | RAG avec citations, vérification, seuils de confiance et abstention. |
| **OCR imparfait** | Mauvaise interprétation d'un document scanné. | Score/indicateur de qualité, revue des passages incertains. |
| **Calcul successoral complexe** | Résultat erroné dans un cas particulier. | Règles formalisées, tests de référence et validation experte. |
| **Données sensibles** | Atteinte à la confidentialité. | Minimisation, contrôle d'accès, chiffrement et politique de rétention. |
| **Coût et latence LLM** | Expérience utilisateur dégradée ou coût excessif. | Mesure, routage selon complexité, limites de tokens et suivi des coûts. |
| **Choix techniques ouverts** | Retards d'intégration ou incompatibilités. | Valider base vectorielle, fournisseur LLM, hébergement et protocole A2A. |

### Décisions à faire valider avant implémentation
1. Confirmer les sources juridiques autorisées et le processus de mise à jour du corpus.
2. Confirmer le périmètre exact du calculateur d'héritage et les règles métier à implémenter.
3. Choisir la base vectorielle (Chroma ou Qdrant) et définir l'environnement cible.
4. Définir les rôles et permissions pour l'espace HITL.
5. Définir les formats, tailles et règles de conservation des documents.
6. Fixer les seuils de qualité, latence et coûts après les premiers tests.
7. Préciser les fonctions effectivement livrées dans la version de soutenance.

---

## Conclusion

**AL-MOUSTACHAR** est conçu comme un assistant juridique multi-agents qui associe recherche documentaire, orchestration contrôlée, analyse de documents et validation humaine. La réussite du projet dépendra autant de la qualité du corpus et des règles métier que de la robustesse technique, de la sécurité et de la traçabilité. Le présent cahier des charges constitue une base commune de travail ; les décisions ouvertes et les seuils mesurables devront être confirmés avant d'être considérés comme des engagements définitifs.

---

### Signatures et Validation

| Role | Nom / Signature | Date |
| :--- | :--- | :--- |
| **Encadrante** | Mme Nihal Bouziane | |
| **Représentant de l'équipe** | Youssef Oumbarek | |

*Fin du document — AL-MOUSTACHAR | ABAtech*