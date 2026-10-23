# 🗺️ Cartographie des Entrées / Sorties (I/O) — Projet Agent Smith

Ce document offre une vue visuelle, simple et directe de ce qui **entre** et de ce qui **sort** de chaque fichier du projet pour comprendre comment les données circulent d'un bout à l'autre.

---

## 🔄 1. Vue Globale du Flux de Données

```text
[task.json] + [.env]
       │
       ▼
┌──────────────────────────────┐
│ 1. CLI (agent_mbpp/swebench) │ ──(Initialise)──► [Serveur MCP] & [Sandbox]
└──────────────┬───────────────┘
               │ (Tâche validée + Config)
               ▼
┌──────────────────────────────┐     (Prompt + Historique)     ┌──────────────┐
│      2. orchestrator.py      │ ────────────────────────────► │   API LLM    │
│      (Boucle Centrale)       │ ◄──────────────────────────── │ (OpenRouter) │
└──────┬───────────────▲───────┘       (Réponse brute)         └──────────────┘
       │               │
(Réponse brute)  (Observation : stdout, stderr, final_answer)
       │               │
       ▼               │
┌──────────────────────┴───────┐
│     3. code_extractor.py     │
│    (Traducteur Universel)    │
└──────────────┬───────────────┘
               │ (Code Python pur)
               ▼
┌──────────────────────────────┐        (Requêtes MCP)         ┌──────────────┐
│        4. sandbox.py         │ ────────────────────────────► │ 5. MCP Tools │
│   (Exécution & Namespace)    │ ◄──────────────────────────── │ (MBPP / SWE) │
└──────────────────────────────┘      (Résultats outils)       └──────────────┘
               │
               ▼ (Si final_answer() appelé ou Max Iterations atteint)
        [solution.json]
```

---

## 🧩 2. Détail par Module (Entrées / Sorties)

### 📁 Module 0 : `models.py` (Le Contrat de Données)
> *Rôle : Définit la structure stricte des données échangées entre tous les modules (via Pydantic).*

* **📥 ENTRÉES :** Données brutes (dictionnaires Python ou chaînes JSON).
* **📤 SORTIES :** Objets validés prêts à l'emploi :
  * `MBPPTaskInput` / `SWEBenchTaskInput` *(Données de l'exercice)*
  * `SandboxConfig` *(Règles des 5 verrous de sécurité)*
  * `StepMetrics` *(Journal d'un tour de boucle : tokens, temps, inputs/outputs)*
  * `SolutionOutput` *(Structure finale pour générer `solution.json`)*

---

### 🚀 Module 1 : `agent_mbpp.py` & `agent_swebench.py` (Points d'Entrée CLI)
> *Rôle : Préparent le terrain (Docker, MCP, Config), lancent l'Orchestrateur et sauvegardent le résultat final.*

* **📥 ENTRÉES :**
  * **Fichier `task.json`** : Énoncé du problème, tests unitaires ou ID du dépôt Git/Docker.
  * **Fichier `.env`** : Clés d'API LLM (pour la rotation de clés) et configuration modèle.
  * **Signaux système** : `SIGTERM` / `SIGKILL` (en cas d'interruption forcée).
* **📤 SORTIES :**
  * **Instance `Orchestrator`** : Configurée avec les limites du benchmark (10 tours pour MBPP, 30 pour SWE-bench).
  * **Fichier `solution.json`** : Le rapport complet et la réponse finale générés en fin de course.
  * **Nettoyage (Cleanup)** : Extinction propre des conteneurs Docker et des sous-processus MCP.

---

### 🎼 Module 2 : `orchestrator.py` (Le Chef d'Orchestre)
> *Rôle : Gère la boucle `Thought → Code → Observation`, surveille les limites (tokens/temps) et guide l'IA avec des feedbacks explicites.*

* **📥 ENTRÉES :**
  * **Objet Tâche** (`MBPPTaskInput` ou `SWEBenchTaskInput`).
  * **Manuel de la Sandbox** : Liste dynamique des outils MCP disponibles et leurs signatures.
  * **Réponse brute du LLM** : Texte explicatif + code reçu depuis l'API OpenRouter/Mistral.
  * **Résultat d'exécution de la Sandbox** : Ce que le code a produit (`stdout`, `stderr`, drapeau `is_final_answer`).
* **📤 SORTIES :**
  * **Requête API LLM** : `System Prompt` + Historique des messages (`Thought` / `Observation`).
  * **Feedbacks d'erreurs formatés** : Messages d'aide injectés dans l'*Observation* (ex: *"Aucun code détecté"*, *"Timeout 30s dépassé"*, *"Sortie tronquée"*).
  * **Objet `SolutionOutput`** : Contenant la réponse finale + la liste complète des `StepMetrics` de chaque tour.

---

### 🔄 Module 3 : `code_extractor.py` (Le Traducteur Universel)
> *Rôle : Nettoie la réponse du LLM et convertit n'importe quel format d'appel d'outil en code Python standard.*

* **📥 ENTRÉES :**
  * **Texte brut du LLM (`str`)** contenant l'un des 5 formats :
    1. Blocs Markdown : ```` ```python ... ``` ```` (avec ou sans balise mal fermée)
    2. Balises XML : `<invoke name="..."><parameter>...</parameter></invoke>`
    3. Balises JSON/Hermes : `<tool_call>{"name": "...", "arguments": {...}}</tool_call>`
    4. Format ReAct : `Action: ...` / `Action Input: ...`
    5. Format Git Diff : `--- a/file.py` / `+++ b/file.py`
* **📤 SORTIES :**
  * **Code Python pur (`str`)** : Exécutable directement par `sandbox.py` (ex: `res = edit_file(...)`).
  * **Avertissement de parsing (`Optional[str]`)** : Alerte pour l'Orchestrateur si une balise était mal fermée ou absente.

---

### 🛡️ Module 4 : `sandbox.py` (Le Bac à Sable Sécurisé)
> *Rôle : Exécute le code Python de manière isolée (5 verrous), maintient la mémoire (`namespace`) et fait le pont avec le serveur MCP.*

* **📥 ENTRÉES :**
  * **Code Python propre (`str`)** (en provenance de `code_extractor.py` ou tapé au clavier en mode CLI `uv run sandbox`).
  * **`SandboxConfig`** : Liste blanche d'imports (`math`, `re`, `json`...), dossiers autorisés (`/testbed`, `/tmp/agent`), limites RAM (512 Mo) et Timeout (30s).
  * **Schémas des outils MCP** : Récupérés dynamiquement au démarrage du serveur MCP.
* **📤 SORTIES :**
  * **Observation d'exécution** :
    * `stdout` (`str`) : Ce que les `print()` de l'IA ont affiché.
    * `stderr` (`str`) : Les erreurs Python ou blocages de sécurité (`ImportError`, `PermissionError`, `TimeoutError`).
  * **État de fin** : Booléen indiquant si `final_answer(answer_string)` a été appelé + la valeur de `answer_string`.
  * **Manuel des outils (`str`)** : Documentation générée automatiquement pour le `System Prompt` de l'Orchestrateur.
  * **Appels clients MCP** : Requêtes envoyées au serveur MCP quand l'IA appelle une fonction outil.

---

### 🔧 Module 5 : `mcp_tools_mbpp.py` & `mcp_tools_swebench.py` (Serveurs d'Outils MCP)
> *Rôle : Tournent dans un processus séparé (en dehors des restrictions de la Sandbox) pour exécuter les vraies actions sur les fichiers, les tests et Git.*

* **📥 ENTRÉES (Requêtes du Client MCP de la Sandbox via `stdio` / `HTTP`) :**
  * **Sur MBPP (`mcp_tools_mbpp.py`) :**
    * `run_tests(code: str, test_list: list[str])`
  * **Sur SWE-bench (`mcp_tools_swebench.py` - 9 outils) :**
    * `read_file(path, start_line, end_line)`
    * `edit_file(path, old_str, new_str)` / `write_file(path, content)`
    * `list_files(directory)` / `search_code(query, path)`
    * `run_tests(test_command)` / `get_patch()` / `git_status()` / `reset_file(path)`
* **📤 SORTIES (Réponses renvoyées dans le `namespace` de la Sandbox) :**
  * **Pour `run_tests`** : Rapport de réussite/échec des assertions (`PASS` / `FAIL` + tracebacks).
  * **Pour les outils fichiers** : Contenu des fichiers, confirmation de modification ou erreur de syntaxe détectée après édition.
  * **Pour `get_patch()`** : Le diff Git propre (`str`) prêt à être envoyé dans `final_answer()`.

---

## 📊 3. Tableau Récapitulatif Express

| Fichier / Module | Entrée Principale (Input) | Action Clé | Sortie Principale (Output) |
| :--- | :--- | :--- | :--- |
| **`models.py`** | JSON / Dicts bruts | Validation Pydantic | Objets typés (`TaskInput`, `SolutionOutput`) |
| **`agent_*.py`** | `task.json` + `.env` | Initialisation & CLI | `solution.json` |
| **`orchestrator.py`** | Tâche + Réponses LLM + Observations | Boucle `Thought → Code → Obs` | Prompts LLM + Historique (`StepMetrics`) |
| **`code_extractor.py`** | Réponse brute LLM (MD, XML, JSON, Diff) | Traduction & Nettoyage | Code Python exécutable (`str`) |
| **`sandbox.py`** | Code Python + `SandboxConfig` | Exécution isolée + Mémoire `namespace` | `stdout` / `stderr` + Signal `final_answer` |
| **`mcp_tools_*.py`** | Appels d'outils MCP (`stdio`/`HTTP`) | Lecture/Écriture, Tests, Git dans Docker | Résultats d'outils (Texte, Patch Git, Logs) |