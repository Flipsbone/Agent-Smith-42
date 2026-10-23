Le projet Agent Smith consiste à coder de zéro (sans framework comme LangChain ou SmolAgents) un Code Agent autonome capable de résoudre des exercices d'algorithmique et de réparer de vrais bugs dans des dépôts Git.

# Code Agent
A Code Agent is an AI system that can:
• Reason about a programming task
• Generate executable code
• Execute that code in a controlled environment
• Use tools to interact with files, tests, and repositories
• Observe the results and refine its approach

# Architecture et Fonctionnement du Code-Based Tool Calling

Le **Code-Based Tool Calling** repose sur une boucle centrale d'exécution où l'intelligence artificielle endosse le rôle d'un développeur. Elle planifie, écrit, exécute et corrige pour résoudre des tâches complexes.

La boucle centrale : Thought → Code → Observation : c'est du **Code-Based Tool Calling**
Le programme (l'Orchestrateur) fait tourner une boucle jusqu'à ce que le problème soit résolu :
*Thought (Réflexion) :* Vous envoyez l'énoncé du problème à un modèle d'IA (LLM) via une API (ex : Répare ce bug dans le fichier mail.py). L'IA réfléchit à la prochaine étape (ex: "Je dois d'abord chercher où est définie la fonction validate_email").
*Code (Action) :* Au lieu de répondre en JSON, l'IA écrit directement un bloc de code Python qui appelle des outils (ex: result = search_code("validate_email"); print(result)). 
*Observation (Résultat) :* Le programme extrait ce bloc de code Python, l'exécute dans un environnement sécurisé (la Sandbox), capture ce qui s'affiche (stdout / erreurs) et le renvoie à l'IA.
*Répétition & Fin :* L'IA lit le résultat, adapte sa stratégie, modifie les fichiers, lance les tests, et quand tout fonctionne, elle appelle la fonction spéciale final_answer() pour soumettre sa réponse et arrêter la boucle.

## Les 5 Composants Clés de l'Architecture

### 1. Agent / Orchestrator (La boucle centrale : Thought → Code → Observation)
C'est le chef d'orchestre qui fait tourner la boucle principale. Il envoie le problème à l'API de l'IA (étape *Thought*), l'IA réfléchit à sa stratégie dans sa réponse et récupère sa réponse brute. Ensuite il demande à l'extracteur de filtrer uniquement le code, l'envoie à la Sandbox, lit le résultat (*Observation*) et recommence jusqu'à la résolution du problème.

### 2. Code Extraction (L'étape de transformation : Action)
Il filtre la réponse brute du LLM (qui contient souvent du texte explicatif en langage naturel des balises). Il découpe la réponse pour ne garder que le code Python propre.

### 3. Sandbox (Le bac à sable sécurisé : Exécution & Observation)
Le code propre sorti de l'extracteur est envoyé dans la Sandbox. Elle l'exécute de manière isolée pour empêcher le code généré par l'IA d'endommager le système (PC, serveur) et capture ce qui s'affiche (`stdout` ou erreurs). La Sandbox contient un **Client MCP** : dès que le code de l'IA appelle un outil (ex: `read_file`), ce client envoie la demande à notre Serveur MCP.

### 4. final_answer() (Le signal de fin)
À la fin de chaque tour, l'Orchestrateur analyse l'Observation. Si la Sandbox indique que la fonction `final_answer()` a été appelée par l'IA, l'Orchestrateur coupe la boucle (`break`). Sinon, il renvoie l'Observation à l'IA et repart à l'étape 1. **Ce n'est pas un outil du serveur MCP**, mais une fonction interne directement intégrée à la Sandbox.

### 5. MCP Server(s) (Les serveurs d'outils)
C'est le serveur que nous développons nous-mêmes. Il tourne dans un processus séparé (en dehors de la Sandbox, via `stdio` ou `HTTP`) et héberge les vrais outils autorisés (lecture de fichiers, exécution de tests, recherche). Il reçoit les demandes du Client MCP de la Sandbox, exécute l'action demandée et lui renvoie le résultat.


# Résumé des approches d'interaction des IA avec des outils externes

## Tableau comparatif

| Approche | Comment l'IA formule sa demande ? | Cas d'usage principal | Caractéristiques clés |
| :--- | :--- | :--- | :--- |
| **JSON / Schema-Based Function Calling** | Un objet JSON structuré (remplissage de formulaires invisibles) | Chatbots, applications web, appels d'API simples | Le standard actuel de l'industrie (rapide, prévisible, sécurisé). Utilisé pour les connexions aux bases de données ou aux API de paiement. évite à l'IA d'écrire du code en lui faisant simplement remplir des structures de données strictes. |
| **Text-Based ReAct *(Reason + Act*)** | Du texte narratif brut alternant explicitement Thought (réflexion) et Action (commande textuelle) | Agents autonomes textuels et raisonnement séquentiel | Fonctionne par alternance de texte brut. De moins en moins exposé directement, ce mécanisme textuel a évolué pour se retrouver sous le capot ou transformé en Code-Based dans les frameworks modernes. |
| **Code-Based Tool Calling** | Un script complet (ex: Python) exécuté dans un bac à sable sécurisé | Analyse de données, ingénierie logicielle, automatisation complexe | L'IA gère les variables, résout des tâches complexes (comme corriger des bugs ou manipuler des fichiers). Les scripts sont exécutés dans des bacs à sable (comme Docker) |


# Benchmarks de programmation pour LLM
**MBPP** (Mostly Basic Python Problems): Il évalue les fondations du code sous forme de fonctions isolées à rédiger à partir d'une description textuelle.  
**SWE-bench** (Software Engineering Benchmark) : explorer un vaste répertoire de code source, comprendre un problème complexe signalé par un utilisateur, localiser le bug, modifier plusieurs fichiers si nécessaire (générer un patch) et valider que la correction passe les tests automatisés du projet.


# La Couche d'Extraction (`code_extractor.py`) : Le Traducteur Universel

Tous les modèles d'IA (LLM) ne parlent pas de la même façon. Selon leur entraînement, ils utilisent différentes **balises** (similaires à du HTML ou du XML) et structures pour formuler leurs réponses et appeler des outils. 
Pour que l'architecture fonctionne avec n'importe quel modèle, la couche d'extraction (*Extraction Layer*) agit comme un **traducteur universel** : elle intercepte ces différents formats et les convertit systématiquement en **code Python standard** avant de les envoyer dans le bac à sable (*Sandbox*).

---

## 1. Les 3 rôles clés de l'extracteur

* **Détection des formats du LLM :** L'extracteur analyse la réponse brute du modèle pour repérer la syntaxe utilisée (blocs de code Markdown, balises XML, objets JSON ou texte structuré).
* **Conversion en Python :** Il traduit les formats non-Python en appels de fonctions Python standards.
* **Isolation du Sandbox :** Grâce à cette transformation en amont, le Sandbox reste *indépendant du modèle* et ne reçoit que du code Python propre et valide à exécuter.

---

## 2. Les formats pris en charge

Lorsqu'on évalue ou utilise plusieurs modèles (benchmarking multi-providers), l'extracteur doit savoir parser les formats suivants :

* **(a) Python code blocks (Principal) :** ` ```python ... ``` <end_code> `
* **(b) XML tool calls (Style Anthropic) :** `<invoke name="..."><parameter>...</parameter></invoke>`
* **(c) JSON / Hermes tool calls :** `<tool_call>{"name": "...", "arguments": {...}}</tool_call>`
* **(d) Format ReAct :** `Action: tool_name` / `Action Input: {...}`
* **(e) IMPORTANT — Git Diff tool calls (Style Patch) :** `--- a/file.py` `+++ b/file.py` `@@ ... @@` `-old_line` `+new_line`

---

# Le Bac à Sable (`sandbox.py`) : L'Environnement d'Exécution Sécurisé

Son rôle consiste à **exécuter le code Python de l'IA en environnement isolé et contrôlé**, à **conserver son état d'avancement** au fil de l'exécution, et à **servir de passerelle sécurisée** avec les outils externes via le protocole **MCP** (*Model Context Protocol*). Il opère ainsi au sein d'un espace dédié, limité aux seules ressources strictement nécessaires.

---

## 1. Les 3 rôles clés du Sandbox

- **Moteur d'exécution persistant (Mémoire à court terme) :** La Sandbox exécute le code Python dans un espace contrôlé tout en conservant les variables créées d'une étape à l'autre, ce qui permet à l'IA de mener un raisonnement complexe en plusieurs étapes. Elle utilise pour cela un dictionnaire d'état appelé **`namespace`**, qui fait office de mémoire de travail d'un tour à l'autre de la boucle.

- **Isolation et Sécurité :** Toutes les barrières de sécurité sont construites uniquement avec les mécanismes natifs et la bibliothèque standard de Python Aucun paquet externe clé en main (comme `RestrictedPython`) n'est autorisé par le projet.

- **Pont MCP et contrôle de fin (`final_answer`) :** La Sandbox connecte l'agent au monde extérieur en exposant dynamiquement les outils du serveur MCP sous forme de simples fonctions Python. Elle fournit également la fonction native `final_answer()`, qui permet à l'IA de signaler qu'elle a terminé son travail.

---

## 2. Les contraintes de sécurité (`SandboxConfig`)

Les limites et protections sont configurables via un modèle de données (`SandboxConfig` avec Pydantic et JSON) et reposent sur **5 verrous**:

- **1 Restrictions d'imports (`authorized_imports`) :** Approche par liste blanche (*allowlist*). Seuls les modules explicitement autorisés (ex. `math`, `re`, `json`, `collections.*`, `itertools`, `datetime.*`) peuvent être importés, tout le reste est bloqué par défaut. (*Voir page 16 du sujet*)

- **2 Isolation des fichiers (`allowed_directories`) :** L'IA ne peut lire ou écrire des fichiers que dans des dossiers précis définis à l'avance (par défaut `/testbed` pour travailler et `/tmp/agent` comme brouillon). Toute tentative de fouiller ailleurs sur l'ordinateur est immédiatement refusée.

- **3 Blocage total du réseau :** Interdiction absolue d'établir des connexions Internet (entrantes ou sortantes) depuis le code généré par l'IA.  Le module `socket` est neutralisé car non autorise dans les imports.

- **4 Limites de temps et de mémoire (`max_execution_time_seconds` & `max_memory_mb`) :** Arrêt forcé du code s'il réfléchit trop longtemps (ex. **30 secondes** par défaut) ou s'il consomme trop de mémoire vive RAM (ex. **512 Mo** par défaut).
   > *Note importante :* Ce chronomètre (timeout) surveille uniquement les erreurs ou les boucles infinies du code écrit par l'IA dans la Sandbox. Il ne pénalise pas les outils externes (MCP) qui effectuent de longues actions en arrière-plan, comme lancer toute une batterie de tests *(voir `mcp_tools_mbpp.py` et `mcp_tools_swebench.py`)*.

- **5 Fonctions natives filtrées (`Builtins` restreints) & Exceptions :** Les fonctions Python natives dangereuses (`eval`, `exec`, etc.) sont supprimées pour éviter que l'IA ne contourne les règles. En revanche, les signaux d'arrêt système (`KeyboardInterrupt` quand on fait `Ctrl+C`, ou `SystemExit`) ne sont jamais bloqués afin de pouvoir toujours éteindre le programme proprement.

---

## 3. Le Rôle du Namespace (Mémoire et Outils)

Si la Sandbox est la pièce sécurisée, le **Namespace** est la **table de travail** posée au milieu de cette pièce. Techniquement, c'est un dictionnaire Python qui contient tout ce que l'IA a le droit de voir et d'utiliser:

* **La mémoire de travail :** Si l'IA calcule un résultat à l'étape 1 (`score = 42`), ce résultat est stocke dans le (`namespace`) pour qu'elle puisse le réutiliser à l'étape 2.

* **Les outils MCP (Dynamiques) :** Dès que la Sandbox se connecte à un serveur d'outils (`mcp_tools_mbpp.py` ou `mcp_tools_swebench.py`), elle dépose automatiquement ces outils sur la table (ex. `read_file`, `edit_file`, `search_code`, `run_tests`). Si l'on change de serveur MCP (même avec un serveur inconnu lors de l'évaluation), les outils disponibles et le mode d'emploi envoyé à l'IA s'adaptent tout seuls.

* **Le bouton de validation `final_answer(answer_string)` (Statique) :** Contrairement aux outils d'exploration, `final_answer` **n'est pas un outil MCP**. C'est un bouton intégré en permanence à la table de travail de la Sandbox. Lorsque l'IA l'appelle (en lui donnant son code final sur **MBPP** ou son correctif `git patch` sur **SWE-bench** voir page 14), il avertit le chef d'orchestre que le problème est résolu et génère le rapport final (`SolutionOutput`).

---

## 4. Les 2 modes d'utilisation

* **Mode Agentique (100 % Automatisé) :** C'est le mode normal de l'IA. L'orchestrateur envoie automatiquement le code de l'IA dans la Sandbox à chaque tour de la boucle de réflexion `Thought (Pensée) → Code (Action) → Observation (Résultat)`.

* **Mode Interactif CLI (`uv run sandbox`) :** Un mode manuel en ligne de commande de type **REPL** *(Read-Eval-Print Loop : « Lire - Exécuter - Afficher - Recommencer »)* destiné aux développeurs. Il ouvre une invite de commande `>>>`, permet de taper du code Python ligne par ligne pour tester soi-même les blocages de sécurité et les outils MCP en direct, puis se ferme proprement avec la commande `exit` ou le raccourci `Ctrl+D` (`EOF`). *(Voir page 13 du sujet)*

---

# L'Orchestrateur (orchestrator.py) : Le Chef d'Orchestre et la Boucle de Rétroaction
Si `code_extractor.py` est le traducteur et `sandbox.py` est l'environnement isolé et contrôlé. `orchestrator.py` est le lien qui relie toutes les briques entre elles.
C'est le chef d'orchestre (la boucle principale du programme) qui connecte l'IA (le cerveau), l'Extracteur et la Sandbox. Son rôle est de faire circuler l'information en boucle (Thought → Code → Observation) jusqu'à ce que l'exercice soit résolu.

---

## 1. Comment il relie toutes les briques (Un tour de boucle de A à Z)
* **Étape 0 :** Le Briefing de départ (Sandbox → Orchestrateur → IA) :
Avant de commencer, l'IA ne sait pas quels outils elle a le droit d'utiliser. L'Orchestrateur demande donc à la Sandbox la liste des outils disponibles sur sa table de travail (le Sandbox Manual contenant read_file, run_tests, etc.). Il assemble ce mode d'emploi avec l'énoncé du problème (MBPP ou SWE-bench) dans un grand message de départ appelé System Prompt, et l'envoie à l'IA.
* **Étape 1 :** La Réflexion / Thought (Orchestrateur ↔ API de l'IA) :
L'Orchestrateur interroge le modèle d'IA via Internet (API) et récupère sa réponse brute. Dans cette réponse, l'IA explique ce qu'elle veut faire et propose du code.
* **Étape 2 :** La Traduction / Code (Orchestrateur → code_extractor.py) :
Comme la réponse de l'IA mélange du texte explicatif et des balises (Markdown, XML ou JSON), l'Orchestrateur la donne à code_extractor.py. L'extracteur nettoie tout cela et rend à l'Orchestrateur un bloc de code Python pur.
* **Étape 3 :** L'Exécution (Orchestrateur → sandbox.py) :
L'Orchestrateur prend ce code Python propre et l'envoie dans sandbox.py. La Sandbox exécute le code en toute sécurité, appelle les outils MCP si nécessaire, et garde les variables en mémoire dans son namespace.
* **Étape 4 :** Le Retour d'information / Observation (sandbox.py → Orchestrateur → IA) :
C'est l'étape clé pour fermer la boucle. Une IA qui code sans voir le résultat travaille à l'aveugle. L'Orchestrateur récupère tout ce qui s'est affiché dans la Sandbox (le résultat d'un print(), le résultat d'un test, ou un message d'erreur) et le renvoie à l'IA comme un nouveau message dans la conversation. Grâce à ce retour, l'IA "voit" ce qui s'est passé : si un test a échoué, elle lit l'erreur et corrige son code au tour suivant.  
* **Étape 5 :** Le Signal de fin (final_answer()) :
À la fin de chaque tour, l'Orchestrateur vérifie si l'IA a appuyé sur le bouton final_answer() dans la Sandbox.     
    - Si NON : Il relance un nouveau tour à l'Étape 1 (tant qu'il n'a pas dépassé la limite maximale d'essais max_iterations).  
    - Si OUI : Le problème est résolu ! L'Orchestrateur arrête la boucle et sauvegarde la réponse finale.

---

## 2. Guider l'IA quand quelque chose tourne mal (Le Feedback explicite)
L'Orchestrateur joue donc le rôle de guide : à l'Étape 4 (Observation), il traduit les blocages de l'Extracteur et de la Sandbox en messages clairs pour l'IA dans 5 cas précis :
* **L'IA a oublié d'écrire du code :** Si `code_extractor.py` ne trouve aucun code dans la réponse de l'IA (elle a juste parlé), l'Orchestrateur lui répond : *"Attention, aucun bloc de code n'a été détecté, écris du code Python pour avancer."*
* **L'IA a mal fermé ses balises :** Si l'IA a fait une faute de formatage mais que `code_extractor.py` a réussi à réparer et extraire le code quand même, l'Orchestrateur prévient l'IA de la façon dont son code a été compris.
* **Le code tourne en rond (Timeout) :** Si la `sandbox.py` coupe le code parce qu'il a dépassé la limite de temps (ex: 30 secondes), l'Orchestrateur informe l'IA que son code a été interrompu pour cause de *Timeout* et lui montre ce qui a eu le temps de s'afficher avant la coupure.
* **Le texte renvoyé est trop long (Texte tronqué) :** Si l'IA lit un fichier immense avec un outil MCP, cela risque de saturer sa mémoire. L'Orchestrateur coupe le texte trop long et ajoute une note : *"Résultat coupé car trop long, lis plutôt le fichier par petites parties."*
* **Une modification casse le code :** Si l'IA modifie un fichier avec l'outil *edit_file* et introduit une faute de syntaxe Python, le système l'avertit immédiatement dans l'Observation pour qu'elle la corrige tout de suite.

---

## 3. Le Carnet de Bord de l'Orchestrateur (solution.json)
En plus de faire tourner la boucle, l'Orchestrateur tient un journal de bord très précis (via les modèles de données Pydantic dans `models.py` (contiendra les basemodels du projet)). C'est ce journal qui prouve lors de l'évaluation que l'IA a vraiment réfléchi et exploré le code sans tricher :
* **À chaque tour (class StepMetrics(BaseModel)) :** Il note le numéro du tour, ce que l'IA a répondu (`llm_output`), le code extrait par l'extracteur (`sandbox_input`), le résultat renvoyé par la Sandbox (`sandbox_output`), ainsi que le temps pris et le nombre de mots (`tokens`) consommés.
* **À la fin de la mission (class SolutionOutput(BaseModel):) :** Quand la boucle s'arrête, il rassemble toutes les notes de chaque tour et la réponse finale (le code de la fonction pour MBPP ou le patch Git pour SWE-bench) dans un fichier propre : `solution.json`.



# Résolution Autonome des Benchmarks (`agent_mbpp` & `agent_swebench`)

L'objectif final de la boucle d'agent est de **résoudre les tâches de benchmark en totale autonomie** (*Section V.1.5 : Solve benchmark tasks autonomously using the agent loop*), sans aucune intervention humaine entre le chargement de l'énoncé et la génération du fichier `solution.json`.

---

## 1. Le Cycle d'Évaluation Automatisé (`DUMP → RUN → VALIDATE`)

Lors de l'évaluation par la moulinette, chaque tâche suit un pipeline strict en ligne de commande :

1. **DUMP (Génération de la tâche) :** La moulinette extrait un exercice et le sauvegarde dans un fichier `task.json`.
   ```bash
   uv run moulinette_eval dump <mbpp|swebench> --output ../cache/task.json

2. **RUN (Exécution autonome de l'agent) :** l'agent_mbpp ou l'agent_swebench est lancé avec ce fichier task.json. Il initialise la Sandbox, se connecte au serveur MCP correspondant (mcp_tools_mbpp.py ou mcp_tools_swebench.py), lance la boucle Thought → Code → Observation et génère le fichier final solution.json

2. **VALIDATE (Vérification par la moulinette) :** La moulinette vérifie que la solution proposée dans solution.json passe tous les tests officiels et que l'agent n'a dépassé aucun plafond de ressources.


## 2. Les deux terrains d'application de l'agent:
1. **MBPP (Mostly Basic Python Problems) L'algorithmique isolée**

    Objectif : Écrire une fonction Python pure à partir d'une description textuelle et s'assurer qu'elle passe une batterie de tests unitaires.

    Fonctionnement : L'agent charge la tâche via le modèle *MBPPTaskInput(BaseModel)*, explore le problème, écrit le code et utilise l'outil MCP *run_tests(code, test_list)* pour vérifier ses assertions.

    Soumission : Lorsque les tests passent, l'agent appelle *final_answer(your_solution_code)* pour clore la boucle.

2. **SWE-bench — Le débogage de code réel dans Docker**

    Objectif : Résoudre de vrais bugs signalés sur des dépôts Open Source (ex: sympy, xarray) au sein de conteneurs Docker isolés.

    Fonctionnement : L'agent charge la tâche via le modèle *SWEBenchTaskInput*. Il explore ensuite le code source à l'aide des outils MCP dédiés (tels que *read_file*, *edit_file*, *list_files* et *search_code*), analyse l'anomalie, applique un correctif ciblé, puis valide sa solution en rejouant les tests de régression existants.

    Soumission : L'agent extrait un patch Git propre via l'outil *get_patch()* et le soumet via *final_answer(get_patch())*


## 3 Les limites strictes d'exécution (Hard Limits)

| Métrique / Contrainte | Limite pour MBPP | Limite pour SWE-bench |
| :--- | :---: | :---: |
| **Itérations maximales** | 10 tours | 30 tours |
| **Tokens d'entrée cumulés** | 6 000 tokens | 300 000 tokens |
| **Tokens de sortie cumulés** | 1 500 tokens | 10 000 tokens |
| **Timeout global** | 120 secondes | 900 secondes |
| **Exigence de réussite** | 4 tâches sur 5 | 2 tâches sur 3 |



## 4. Robustesse, Règles d'Éthique (AI Safety) et Nettoyage
Pour garantir l'intégrité de l'évaluation, chaque exécution génère un journal complet dans un fichier *solution.json* (basé sur le modèle *SolutionOutput*) contenant le prompt système et l'historique détaillé de chaque étape (*StepMetrics* : *llm_output*, *sandbox_input*, *sandbox_output*)

Cela garantit que :  
**L'exploration est authentique :** L'agent résout les problèmes par une véritable démarche de raisonnement et d'interaction avec la Sandbox, sans tricher ni récupérer des correctifs pré-enregistrés.
**La gestion des pannes est robuste :** En cas de surcharge des API (limites de débit / rate limits), le système gère les retries et la rotation des clés via le fichier .env pour éviter tout plantage inopiné.
**Le nettoyage des ressources est assuré :** Si un timeout survient, un gestionnaire de signaux intercepte l'arrêt (SIGTERM / SIGKILL) pour nettoyer proprement les environnements (notamment la fermeture des conteneurs Docker pour SWE-bench).   