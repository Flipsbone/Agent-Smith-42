Openrouter : 


temperature  : This setting influences the variety in the model's responses. Lower values lead to more predictable and typical responses, while higher values encourage more diverse and less common responses

Top P : Le Top-P (souvent appelé nucleus sampling ou échantillonnage nucléaire) est un paramètre de réglage qui contrôle la créativité et la prédictibilité des réponses d'un modèle de langage (LLM).

Le modèle classe tous les mots suivants possibles du plus probable au moins probable.
Il additionne leurs probabilités cumulées.
Dès que la somme atteint le seuil P (par exemple, $0.9$ ou 90 %), seuls les mots de ce groupe sont conservés pour le tirage au sort. Tous les autres sont immédiatement rejetés, peu importe qu'il reste 2 ou 200 candidats valides.

Pour la génération de code, il est conseillé de régler le Top-P à une valeur basse, généralement entre 0.1 et 0.3


Frequency Penalty : laisser à 0 (pas de pénalité) pour qu'elle puisse écrire du code syntaxiquement correct et naturel.
Presence Penalty : Le Presence Penalty pénalise un mot dès qu'il a été utilisé au moins une fois



api : C'est le protocole de communication brut (généralement via HTTP). C'est la porte d'entrée universelle : elle définit comment envoyer des requêtes et recevoir des réponses, sans fournir de code prêt à l'emploi. Vous pouvez l'utiliser dans n'importe quel langage en écrivant vos propres requêtes HTTP à la main.

Le SDK : C'est une boîte à outils logicielle fournie par le service et écrite dans un langage spécifique. Elle "enveloppe" l'API brute pour vous mâcher le travail : elle gère les objets, le typage, la reconnexion, la gestion des erreurs et propose des fonctions prêtes à l'emploi pour que vous n'ayez pas à réinventer la roue


### Quick Overview: HTTP Requests

This project communicates with external APIs and servers using the HTTP protocol. Here are the core concepts powering our network interactions:

* **Client-Server Cycle:** Every interaction is based on a **Request / Response** flow. The client sends a request to an endpoint, and the server processes it to return a response.
* **Main HTTP Methods Used:**
  * `GET`: Fetches data from a server.
  * `POST`: Submits or creates new data (e.g., sending payloads to an API).
  * `PUT` / `PATCH`: Updates existing resources.
  * `DELETE`: Removes a resource.
* **Response Status Codes:**
  * **`2xx (Success)`**: The request was successfully received and processed (e.g., `200 OK`, `201 Created`).
  * **`4xx (Client Error)`**: The request contained bad syntax or cannot be fulfilled (e.g., `404 Not Found`, `401 Unauthorized`).
  * **`5xx (Server Error)`**: The server failed to fulfill a valid request (e.g., `500 Internal Server Error`).

### HTTP Requests Module

This snippet imports specific components from the `requests` library to handle HTTP communication cleanly and robustly:

* `post`: Directly imports the HTTP POST method function for sending data or interacting with REST APIs.
* `Response as HttpResponse`: Imports the HTTP response class with an alias to prevent naming collisions and improve code readability.
* `RequestException`: Imports the base exception class to catch and handle network-related errors gracefully within `try...except` blocks.



### Eliminating Pre-Check Requests
Making a preliminary **GET** request (such as a connection test) before sending a **POST** request to an API is an anti-pattern that presents several major drawbacks:
* **Protocol Compliance:** Prevents false negatives (e.g., `405 Method Not Allowed`) caused by using a `GET` method on an endpoint specifically built for `POST` requests.
* **Full Coverage:** The `requests` library natively handles all network failures, timeouts, and DNS errors directly when the request is executed, making pre-checks entirely redundant.


### 📦 What is a Payload?

In network communication and APIs, a **payload** refers to the actual data carried inside a request's body (usually formatted as JSON), distinct from headers or metadata. It represents the core content sent to the server for processing—such as user prompts, model parameters, or configuration data—while headers act merely as the delivery instructions.

Dans le contexte du web et des API

Dans une requête HTTP (notamment en POST), le payload correspond au corps (body) de la requête, c'est-à-dire les données au format JSON que tu envoies au serveur pour qu'il les traite.
{
  "model": "openrouter/free",
  "messages": [
    {"role": "user", "content": "Explique-moi les requêtes HTTP."}
  ],
  "top_p": 0.1
}

# 🔒 Secure Python Sandbox

La *sandbox* exécute du code non fiable dans un espace fermé et sécurisé.
Elle utilise trois barrières simples :
1. Une liste blanche (*whitelist*) des fonctions de base (`builtins`).
2. Un filtre d'importation sur mesure (`_secure_importer`).
3. Une analyse du code avant son lancement (AST).


## Architecture et Étapes d'Implémentation

Voici comment l'environnement d'exécution isolé est construit à travers la méthode `_create_restricted_env` :

### 1. Copie des fonctions natives de Python
On copie les fonctions de base de Python (`builtins`). On garde uniquement celles présentes dans notre liste blanche :
```python
orig_builtins = dict(builtins.__dict__)
```

### 2. Personnalisation de l'importation (`__import__`)
On remplace la fonction d'importation de Python par notre filtre `_secure_importer` :
```python
orig_builtins["__import__"] = self._secure_importer
```
Quand l'utilisateur tape `import math` :
1. `_secure_importer` vérifie le nom avec `fnmatch`.
2. Si le module est interdit, il lève une erreur `ImportError`.
3. Si le module est autorisé, il remet temporairement le vrai `__import__` de Python pour laisser le module charger ses outils internes sans blocage.

### 3. Analyse AST avant l'exécution (`_verify_code_security`)
L'AST (*Abstract Syntax Tree*) transforme le code texte en arbre logique avant de l'exécuter. Si un mot interdit est détecté, le code ne démarre même pas.

* **`ast.Attribute` (Les accès avec un point) :** Bloque les propriétés internes dangereuses.
C'est quand on utilise un point, comme `objet.propriété`. Le code vérifie si le nom après le point est dans la liste des interdictions.
```text
sandbox>>> print(obj.__globals__)
PermissionError: Use of attribute '__globals__' is forbidden by sandbox policy
```
* **`ast.Name` (Noms de variables ou fonctions) :** Bloque les fonctions qui exécutent du texte comme `eval` ou `exec`.
```text
sandbox>>> eval("print('hacked')")
PermissionError: Use of identifier 'eval' is forbidden by sandbox policy
```
* **`ast.FunctionDef` (Création de fonctions `def`) :** Empêche de nommer une fonction avec un nom réservé interdit.
```text
sandbox>>> def f_globals(): pass
PermissionError: Use of function definition 'f_globals' is forbidden by sandbox policy
```

### 4. Verrouillage avec name.startswith("__")
On enferme le dictionnaire des fonctions autorisées. L'utilisateur ne peut pas le modifier pendant que son code tourne.

```text
sandbox>>> __builtins__["FAKING_IT"] = "test"
TypeError: 'mappingproxy' object does not support item assignment
```

### 5. Création de l'environnement final
On renvoie le dictionnaire sécurisé avec la fonction `final_answer` pour que l'agent puisse donner sa réponse :
```python
return {
    "__builtins__": safe_builtins,
    "final_answer": self._final_answer
}
```
---
*Note : Étant donné que nous concevons un agent conversationnel, l'exposition de `"final_answer": self._final_answer` permet au code exécuté dans la sandbox de communiquer proprement son résultat final à l'application parente. Function Calling*

## Règles de sécurité (Configuration)

```python
self.safe_modules: list[str] = self.sandbox_config.sandbox.authorized_imports
self.white_list: list[str] = self.sandbox_config.builtins_policy.whitelist
self.forbidden_attributes: list[str] = self.sandbox_config.ast_policy.forbidden_attributes
self.dynamic_code_names: list[str] = self.sandbox_config.ast_policy.dynamic_code_names
self.allowed_dunders: list[str] = self.sandbox_config.ast_policy.allowed_dunders
```

* **`self.safe_modules`** : Liste des modules autorisés à l'import (ex: `math`, `collections.*`). Bloque `os` ou `sys`.  
**But :** empêcher l'accès aux modules système, aux fichiers, au réseau ou à des fonctions non validées.

```text
sandbox>>> import math
sandbox>>> import os
ImportError: Blocked import of os
```  

* **`self.white_list`** : Liste des fonctions de base autorisées (ex: `print`, `len`). Supprime `open`.  
**But :** fournir uniquement les outils nécessaires au code étudiant et retirer les fonctions dangereuses, comme `open`.

```text
sandbox>>> print(2 + 2)
4
sandbox>>> open("secret.txt")
NameError: name 'open' is not defined
```

* **`self.forbidden_attributes`** : Liste des attributs internes interdits (ex: `f_globals`, `gi_frame`).

**But :** empêcher l'exploration de l'environnement Python pour contourner les restrictions.
```text
sandbox>>> function.__globals__
PermissionError: Use of attribute '__globals__' is forbidden by sandbox policy
```

* **`self.dynamic_code_names`** : Liste des fonctions d'exécution dynamique interdites (`eval`, `exec`, `compile`).

**But :** empêcher le code d'échapper à l'analyse AST et de créer une nouvelle logique non contrôlée.
```text
sandbox>>> eval("2 + 2")
PermissionError: Use of identifier 'eval' is forbidden by sandbox policy
```

* **`self.allowed_dunders`** : Liste des seuls noms en `__` autorisés (`__init__`, `__name__`, `__doc__`). Tous les autres (comme `__subclasses__`) sont bloqués.

**But :** autoriser uniquement les métadonnées nécessaires et bloquer les mécanismes internes de Python.
```text
sandbox>>> print(__name__)
__main__
sandbox>>> print(object.__subclasses__())
PermissionError: Use of attribute '__subclasses__' is forbidden by sandbox policy
```
---


## Méthode `execute`

La méthode `execute(self, code_str: str) -> ExecutionResult` lance le code de l'utilisateur en trois étapes simples :

1. **Création de mémoires tampons (`io.StringIO`)** : Capture les `print` (`stdout`) et les erreurs (`stderr`) dans la mémoire RAM au lieu de les afficher dans le terminal.
2. **Vérification et lancement (`exec`)** : Vérifie la sécurité avec l'AST, puis lance le code dans `self.restrict_env`. S'il y a un bug, le statut passe à `ExitStatus.CRASH`.
3. **Retour du résultat** : Récupère le texte des tampons (`.getvalue()`) et renvoie un objet `ExecutionResult`.

---

## En résumé
* **Avant de tourner :** L'AST lit le code et bloque les mots interdits.
* **Pendant qu'il tourne :** Les fonctions dangereuses (`open`, `eval`) n'existent plus, l'environnement est en lecture seule (`MappingProxyType`), et les imports sont filtrés avec `fnmatch`.
* **À la sortie :** Les résultats et les erreurs sont capturés proprement en mémoire.


## 🔍 Qu'est-ce que `import fnmatch` ?

`fnmatch` (*Filename Matching*) est un module natif de Python. Il permet de comparer du texte avec des **jokers** (comme l'étoile `*`).

* **Avec `in` (classique) :** `"collections.abc" == "collections.*"` est **Faux**. Python pense que l'étoile est un caractère normal.
* **Avec `fnmatch` :** `fnmatch.fnmatch("collections.abc", "collections.*")` est **Vrai**. L'étoile remplace n'importe quelle suite de lettres.

```python
import fnmatch

# Vérifie si le module correspond à au moins un motif autorisé (ex: "collections.*")
is_allowed = any(
    fnmatch.fnmatch(module_name, pattern)
    for pattern in self.safe_modules
)
```

---

## 🛠️ Résumé des correctifs sur les imports (`authorized_imports`)

Au départ, même les modules autorisés étaient bloqués. Voici les 3 problèmes corrigés :

1. **Les sous-imports cachés de Python :**
   Quand on fait `import re`, Python importe d'autres modules en coulisses (comme `enum` ou `sys`). Notre filtre voyait ces modules cachés et bloquait tout.
   **Solution :** Une fois que le module demandé par l'utilisateur est validé, on laisse Python charger ses dépendances internes tranquillement.

2. **Le problème des étoiles (`math.*`, `collections.*`) :**
   La condition `if module_name in self.safe_modules` cherchait le texte exact. Elle ne comprenait pas que `*` voulait dire « tout ce qui suit ».
   **Solution :** On utilise le module `fnmatch` pour lire les jokers `*`.

3. **La structure de la configuration :**
   `Sandbox` attendait `SandboxConfig` mais cherchait `.sandbox.authorized_imports` (qui appartient à `EnvironmentConfig`). Il faut aligner le type avec la structure utilisée.

   ## Optimisation à prévoir pour réduire les tokens

Lorsqu'une réponse OpenRouter renvoie `"content": null`, vérifier si le modèle
a consommé toute la limite de sortie avec des tokens de raisonnement. Ces tokens
sont facturés même si aucun contenu visible n'est renvoyé. À prévoir :

- désactiver ou limiter le raisonnement pour les modèles qui le permettent ;
- détecter une réponse vide ou tronquée avant d'ajouter un nouveau prompt ;
- éviter les relances répétées qui augmentent inutilement la taille de l'historique ;
- mesurer séparément les tokens de raisonnement et les tokens de contenu.



optimisation : Tres important: /!\ 
traceback.format_exc(limit=-3) limitant aux 3 dernières étapes Se focaliser directement sur la source exacte du bug (ce qu'on cherche la plupart du temps).

complique
  "task_id": 95,


system : Les instructions globales données au modèle (ses règles de comportement).

user : Ce que tu écris (tes questions ou requêtes).

assistant : Ce que le modèle a répondu en retour.



Paye token output  :
Les tokens de réflexion (reasoning_tokens) : tout ce que le modèle consomme pour analyser, douter et structurer sa solution en interne.
Les tokens de contenu (content) : le texte ou le bloc de code final qu'il rédige pour vous.

max_tokens empêche un seul tour bavard de vider tout ton réservoir d'un coup, tandis que output_token_limit garantit que la somme de tous les tours reste sous les 1 500 tokens du benchmark.


# SUBPROCESS
Le module subprocess permet de lancer de nouveaux processus, d'interagir avec eux en envoyant des données, en lisant leur sortie et en récupérant leurs codes de retour.
Principalement utilisé pour exécuter des commandes système

## Main Function
### subprocess.run()
Exécute une commande, met tout ton script en pause, attend que la commande se termine, et renvoie un objet `CompletedProcess` contenant le code de retour et les éventuelles sorties.

#### Example : 
```
resultat = subprocess.run(["ls", "-l"], capture_output=True, text=True)
print("Code de retour :", resultat.returncode)
print("Sortie standard :\n", resultat.stdout)
```
#### Flag unique at Subprocess.run()
##### capture_output=True
Redirige et intercepte la sortie standard `(stdout)` et la sortie d'erreur `(stderr)` de la commande pour les stocker dans l'objet de retour `(CompletedProcess)`.
##### text=True
Convertir en chaînes de caractères

### subprocess.Popen()
Permet de lancer un processus en parallele (de manière asynchrone) et d'interagir avec ses flux d'entrées/sorties en temps réel.Pour cela il te rend la main 
immédiatement la main avec un objet télécommande (proc).

#### Flag unique at Subprocess.Popen()

##### Pipe
capture_output n existe pas il faut faire a la place : 
```
stdout=subprocess.PIPE
stderr=subprocess.PIPE
```
##### DEVNULL
renvoie de la donnees dans le trou noir de linux pour eviter le stockage en ram de donnes qui nest pas interesssant
```
stdout=subprocess.DEVNULL
stderr=subprocess.DEVNULL
```


# Processus zombie Z
Quand un processus enfant se termine, Linux libère sa mémoire mais garde son PID et son code de retour dans la table des processus jusqu'à ce que le parent vienne les lire. Sans cette lecture, l'enfant reste à l'état de zombie.
## Tester 
```
import subprocess
import time

proc = subprocess.Popen(["sleep", "1"])
print(f"PID de l'enfant : {proc.pid}")
time.sleep(30)
```

terminal : 
```
python3 zombie_test.py
ps aux | grep -E "PID|sleep"
```


# Context Manager
un objet conçu pour préparer une ressource avant utilisation, puis garantir son nettoyage à la sortie,
Un context manager remplace un bloc try ... finally verbeux en encapsulant directement l'ouverture et la fermeture sécurisée d'une ressource dans l'objet lui-même.

__enter__(self) : Exécutée au moment où Python entre dans le bloc with
__exit__(self, exc_type, exc_val, exc_tb) : Exécutée automatiquement dès que Python quitte l'indentation du bloc with (fin normale ou crash sur exception)
        exc_type: La classe de l'exception levée
        exc_val: L'instance exacte de l'erreur
        exc_tb: Traceback

DOCKER 

[ MACHINE HÔTE ]                                      [ CONTENEUR DOCKER (Image SWE-bench) ]

┌──────────────────────────┐                          ┌────────────────────────────────────────┐
│  1. Agent SWE-bench      │                          │  Processus principal : `cat`           │
│  (Orchestrateur + LLM +  │                          │  (maintenu en vie par stdin ouvert)    │
│   solution.json)         │                          │                                        │
│           │              │                          │  Montages read-only (-v ...:ro) :      │
│           ▼              │                          │   - /usr/local/bin/uv                  │
│  2. Sandbox Python       │                          │   - /tmp/mcp_tools_swebench.py         │
│  (locale, inchangée)     │                          │                                        │
│  ┌────────────────────┐  │  docker exec -i (STDIO)  │  ┌──────────────────────────────────┐  │
│  │    Client MCP      │◄═╪═════════════════════════►│  │ 3. Serveur MCP                   │  │
│  └────────────────────┘  │  -e TESTBED_PATH=/testbed│  │    uv run --python 3.10          │  │
└──────────────────────────┘                          │  │    --with mcp python -u          │  │
                                                      │  │    /tmp/mcp_tools_swebench.py    │  │
                                                      │  └───────────────┬──────────────────┘  │
                                                      │                  ▼                     │
                                                      │  /testbed (repo Git) + /eval.sh        │
                                                      └────────────────────────────────────────┘


## Gestion du conteneur Docker (`Popen` vs `run`)

Dans ce projet, le conteneur Docker doit rester ouvert pendant que l'agent réfléchit et discute avec le serveur MCP. On utilise deux outils Python différents selon le besoin :

### 1. `subprocess.Popen` : Pour garder le conteneur en vie
* **Action :** Lance le conteneur avec `docker run -i --rm ... cat`.
* **Pourquoi `Popen` et pas `run` ?** `subprocess.run` met tout le code en pause tant que le conteneur est allumé : l'agent ne pourrait donc jamais démarrer. `Popen` allume le conteneur en parallèle et passe immédiatement à la ligne suivante pour lancer l'agent.
* **La sécurité anti-crash (`kill -9`) :** `Popen` garde un lien direct (`stdin=PIPE`) avec le conteneur. Si l'agent dépasse les 900 secondes et se fait tuer brutalement, Linux coupe ce lien et Docker supprime automatiquement le conteneur (`--rm`).

### 2. `subprocess.run` : Pour les actions rapides
* **Action :** Vérifier l'image (`inspect`), la télécharger (`pull`) ou récupérer le code final (`git diff`).
* **Pourquoi `run` et pas `Popen` ?** Ici, l'agent doit obligatoirement attendre la fin de la commande pour lire le résultat avant de continuer. `subprocess.run` bloque le code le temps que l'action se termine.








# COMMANDE POUR SAVOIR SI TOUT EST PROPRE
docker ps -a --filter "name=agent_swe" 
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
ps aux | grep -E "defunct|docker run|agent_swe" | grep -v grep


## Commande Docker
"-i" (interactive) : Garde l'entrée standard (STDIN) du conteneur ouverte
"--rm" : Supprime automatiquement le conteneur et son système de fichiers dès qu'il s'arrête, évitant ainsi d'accumuler des conteneurs morts sur la machine.
"cat" : C'est la commande exécutée à l'intérieur du conteneur au démarrage. Comme cat sans argument attend indéfiniment des données sur son entrée standard (STDIN), cette astuce permet de maintenir le conteneur en vie en arrière-plan tant que stdin reste ouvert.


"sh" : shell
"-c" : lancer des commande sans cette argument il n excuterai pas de commande
"cat > /tmp/eval.sh", : lit et redirige


Envoi de commande a la sandbox : 
"docker", "exec", "-i"
Ouvre un tunnel interactif dans le conteneur déjà démarré. le protocole MCP (stdio) envoie ses requêtes JSON-RPC via stdin et lit les réponses sur stdout.
"-e", "TESTBED_PATH=/testbed"
"uv", "run", "--python", "3.10", "--with", "fastmcp"
uv run s occupe d aller telecharger python et le decompresse dans /root/.local/share/uv/python/ du conteneur
L'option --with demande à uv de fabriquer un environnement virtuel temporaire. si on relance une seconde fois dans le meme conteneur le cache réutilise le dossier déjà prêt.
"python", "-u", "/tmp/mcp_server.py"
lance ton script serveur. Le drapeau -u (unbuffered) force Python à vider immédiatement stdout et stderr à chaque message


cmd = docker.get_mcp_command()


Connect docker to our agent  :

agent_swebench/__main__.py  ──►  run_agent(..., mcp_context=swebench_mcp_context)
                                       ├──► parse_task() -> SWEBenchTaskInput
                                       └──► with swebench_mcp_context(task) as mcp_cmd:
                                                 ├── starts Docker + copies eval.sh & mcp_server.py
                                                 ├── yields shlex.join(docker.get_mcp_command())
                                                 ├── create_sandbox(mcp_cmd)  ← STDIO bridges into Docker!
                                                 └── agent.run(task)
                                            (exiting `with` always stops the container)


important  :
In Python, if __enter__ raises an exception, __exit__ is not called. If start_container() succeeds and copy_mcp_server() fails, the container would leak unless you stop it on error.


SystemExit(143) (et 128 + 15 = 143 pour SIGTERM)

Convention UNIX pour les codes de sortie liés aux signaux : $128 + \text{numéro du signal}$. Comme SIGTERM vaut 15, on obtient 128 + 15 = 143. 

intercepte le signal d'arrêt du système d'exploitation pour forcer ton programme Python à quitter proprement en déclenchant les mécanismes de nettoyage

# 1. Vérifie que le conteneur tourne bien
docker ps --filter "name=agent_swe"

# 2. Envoie SIGTERM au processus Python de l'agent
pkill -TERM -f "agent_swebench"

# 2. look log
receive_response_headers.started
response_closed.started      <-- Python a déroulé la pile (finally / __exit__) !
response_closed.complete


---

## Sandbox vs Docker & `allowed_directories`

### 1. Qui tourne où ?
* **La Sandbox (`sandbox/sandbox/sandbox.py`)** tourne **sur la machine hôte** : c'est elle qui exécute le code Python généré par le LLM (`exec()`).
* **Docker (`student/agent_swebench/docker.py`) + le serveur MCP (`mcp_tools_swebench.py`)** tournent **dans le conteneur** : c'est là que se trouve le dépôt Git (`/testbed`) et que s'exécutent les outils MCP (`read_file`, `edit_file`, `run_tests`, `run_command`...), reliés à la sandbox via `docker exec -i` (STDIO).

### 2. Pourquoi Docker ne remplace pas `allowed_directories`
* **Si le LLM appelle un outil MCP** (ex. `read_file(...)`) : la sandbox envoie la requête dans Docker via `docker exec -i` → l'outil s'exécute dans le conteneur, donc la machine hôte est isolée par Docker.
* **Si le LLM écrit du Python natif** (ex. `open(...)`) : le code s'exécute directement **sur la machine hôte** via `exec()`, sans jamais passer par Docker (et en mode MBPP / REPL / tests de sécurité de la sandbox, il n'y a pas de Docker du tout).
* C'est donc bien dans **`sandbox.py`** qu'il faut implémenter la restriction `allowed_directories` (via un `open` sécurisé qui fait `Path(path).resolve()` pour bloquer les `../` et symlinks, vérifie que le chemin appartient à `allowed_directories`, et lève `PermissionError` sinon).

### 3. Rôle des deux dossiers de `allowed_directories`
Définis dans `sandbox_template.json` et `SandboxConfig` :
* **`/testbed`** : le dossier du dépôt Git à corriger dans le conteneur SWE-bench.
* **`/tmp/agent`** : un dossier brouillon temporaire dédié à l'agent (créé au démarrage du conteneur via `mkdir -p /tmp/agent`). Il permet d'écrire des fichiers temporaires (scripts de reproduction, notes, logs...) sans polluer le dépôt Git `/testbed` et sans ouvrir l'accès à tout `/tmp` (où se trouvent notamment `/tmp/eval.sh` et `/tmp/mcp_server.py`).


---

## Sandbox vs Docker & `allowed_directories`

### 1. Qui tourne où ?
* **La Sandbox (`sandbox/sandbox/sandbox.py`)** tourne **sur la machine hôte** : c'est elle qui exécute le code Python généré par le LLM (`exec()`).
* **Docker (`student/agent_swebench/docker.py`) + le serveur MCP (`mcp_tools_swebench.py`)** tournent **dans le conteneur** : c'est là que se trouve le dépôt Git (`/testbed`) et que s'exécutent les outils MCP (`read_file`, `edit_file`, `run_tests`, `run_command`...), reliés à la sandbox via `docker exec -i` (STDIO).

### 2. Pourquoi Docker ne remplace pas `allowed_directories`
* **Si le LLM appelle un outil MCP** (ex. `read_file(...)`) : la sandbox envoie la requête dans Docker via `docker exec -i` → l'outil s'exécute dans le conteneur, donc la machine hôte est isolée par Docker.
* **Si le LLM écrit du Python natif** (ex. `open(...)`) : le code s'exécute directement **sur la machine hôte** via `exec()`, sans jamais passer par Docker (et en mode MBPP / REPL / tests de sécurité de la sandbox, il n'y a pas de Docker du tout).
* C'est donc bien dans **`sandbox.py`** qu'il faut implémenter la restriction `allowed_directories` (via un `open` sécurisé qui fait `Path(path).resolve()` pour bloquer les `../` et symlinks, vérifie que le chemin appartient à `allowed_directories`, et lève `PermissionError` sinon).

### 3. Rôle des deux dossiers de `allowed_directories`
Définis dans `sandbox_template.json` et `SandboxConfig` :
* **`/testbed`** : le dossier du dépôt Git à corriger dans le conteneur SWE-bench.
* **`/tmp/agent`** : un dossier brouillon temporaire dédié à l'agent (créé au démarrage du conteneur via `mkdir -p /tmp/agent`). Il permet d'écrire des fichiers temporaires (scripts de reproduction, notes, logs...) sans polluer le dépôt Git `/testbed` et sans ouvrir l'accès à tout `/tmp` (où se trouvent notamment `/tmp/eval.sh` et `/tmp/mcp_server.py`).



---

## Comment fonctionne un serveur MCP (et comment tout est relié)

### 1. Qu'est-ce qu'un serveur MCP ?
Un serveur MCP (*Model Context Protocol*) est un programme Python séparé qui expose des fonctions (appelées **tools**, par exemple `read_file`, `edit_file`, `run_tests`, `run_command`).

Au lieu d'appeler ces fonctions directement en Python (avec un `import`), un autre programme (le **client MCP**) lui envoie des messages au format **JSON-RPC** :
* `list_tools` : demande la liste des fonctions disponibles, leurs paramètres et leurs descriptions.
* `call_tool` : demande d'exécuter une fonction précise avec des arguments, et attend le résultat en retour.

Dans ce projet, le serveur MCP est le fichier `mcp_tools_swebench.py` (construit avec `FastMCP`).

### 2. Comment le client et le serveur communiquent (mode STDIO)
En mode **STDIO**, il n'y a pas de réseau ni de port HTTP. Le client lance le serveur comme un sous-processus et communique avec lui via deux flux standard :
* Le client écrit sa requête JSON sur l'entrée standard (`stdin`) du serveur.
* Le serveur lit `stdin`, exécute la fonction demandée, et écrit sa réponse JSON sur sa sortie standard (`stdout`).
* Le client lit `stdout` pour récupérer le résultat.

### 3. Lien entre toutes les parties du projet (de bout en bout)

Voici l'ordre exact dans lequel les fichiers se passent les informations :

1. **Démarrage (`student/agent_swebench/__main__.py` -> `student/agent_common/run.py`)**
   * `__main__.py` appelle `run_agent()` en lui donnant `mcp_script="../mcp_tools_swebench.py"` et `docker_cls=SWEBenchDockerManager`.

2. **Préparation de Docker (`student/agent_swebench/docker.py`)**
   * `SWEBenchDockerManager` tourne sur la machine hôte.
   * Il démarre le conteneur Docker contenant le dépôt Git dans `/testbed`.
   * Il copie le script de test dans `/tmp/eval.sh`, le binaire `uv` dans `/usr/local/bin/uv`, et le fichier `mcp_tools_swebench.py` dans `/tmp/mcp_server.py` à l'intérieur du conteneur.
   * Sa méthode `get_mcp_command()` construit la commande suivante :
     `docker exec -i -e TESTBED_PATH=/testbed <nom_conteneur> uv run --python 3.10 --with fastmcp python -u /tmp/mcp_server.py`

3. **Passage de la commande à la Sandbox (`student/agent_common/run.py` -> `sandbox/sandbox/sandbox.py`)**
   * `run.py` passe cette commande texte à `create_sandbox()`, qui crée un `TransportData(TransportType.STDIO, commande)` et appelle `sandbox.setup(transport)`.
   * La Sandbox ne contient aucun code spécifique à Docker : elle reçoit simplement une commande à exécuter en STDIO.
   * Sans Docker (ex. MBPP), `run.py` passe `"python ../mcp_tools_mbpp.py"`. Avec Docker (SWE-bench), `run.py` passe `"docker exec -i ... /tmp/mcp_server.py"`.

4. **Connexion client MCP -> serveur MCP dans Docker (`sandbox/sandbox/mcp_client.py`)**
   * `McpClient` découpe la commande reçue (`cmd = "docker"`, `args = ["exec", "-i", ...]`) et la donne à `StdioTransport`.
   * Lorsque `McpClient` lance cette commande, `docker exec -i` relie le `stdin` et le `stdout` du processus sur la machine hôte au `stdin` et au `stdout` de `/tmp/mcp_server.py` dans le conteneur.
   * `McpClient` sur la machine hôte peut donc envoyer des requêtes JSON-RPC au serveur MCP qui tourne dans Docker.

5. **Exposition des outils dans la Sandbox (`sandbox/sandbox/sandbox.py`)**
   * Dans `sandbox.setup()`, la Sandbox appelle `self.mcp_client.get_tools()`. Le serveur MCP dans Docker renvoie la liste de ses 9 outils et leurs signatures.
   * `Transformator` convertit cette liste en texte pour l'envoyer au LLM dans le prompt système.
   * `_register_tools()` / `_add_tool()` ajoute dans le dictionnaire d'exécution `self.restrict_env` une fonction Python pour chaque outil (ex. `env["read_file"]`, `env["run_tests"]`). Chaque fonction appelle `self.mcp_client.call_tool(nom_outil, arguments)`.

### 4. Ce qui se passe quand le LLM appelle un outil (exemple avec `run_tests()`)

1. Le LLM génère du code Python contenant `res = run_tests()`.
2. Sur la machine hôte, `sandbox.execute()` exécute ce code avec `exec(code, self.restrict_env)`.
3. L'appel à `run_tests()` exécute la fonction enregistrée dans `self.restrict_env`, qui appelle `mcp_client.call_tool("run_tests", {})`.
4. `McpClient` lance `docker exec -i ... /tmp/mcp_server.py` et écrit la requête JSON `call_tool("run_tests")` sur `stdin`.
5. Dans le conteneur Docker, `/tmp/mcp_server.py` reçoit la requête, exécute `MCPServer.run_tests()` (qui lance `bash /tmp/eval.sh` dans `/testbed`), et écrit le résultat JSON sur `stdout`.
6. `docker exec -i` renvoie ce `stdout` vers `McpClient` sur la machine hôte.
7. `run_tests()` retourne le résultat dans la variable `res` de la Sandbox, et le texte affiché est renvoyé au LLM.

### 5. Schéma des liens entre les composants

```text
[ MACHINE HÔTE ]                                      [ CONTENEUR DOCKER ]

__main__.py -> run.py
   ├── lance SWEBenchDockerManager (docker.py) ──────► démarre le conteneur
   │                                                   copie /tmp/eval.sh et /tmp/mcp_server.py
   └── donne docker.get_mcp_command() à Sandbox
          │
          ▼
   Sandbox (sandbox.py)
   - exécute le code du LLM via exec()
   - expose les outils (read_file, run_tests...)
          │
          ▼
   McpClient (mcp_client.py)
   - envoie/reçoit du JSON-RPC en STDIO
          │
          └── docker exec -i (stdin / stdout) ───────► /tmp/mcp_server.py (FastMCP)
                                                       - exécute les outils dans /testbed
                                                       - renvoie les résultats sur stdout
```


---

## Cycle complet de `MBPPAgent` (du LLM à `final_answer`)

À chaque itération (`max_iterations`), le statut repart à `NEUTRAL` et traverse 4 étapes :

### 1. `thought()` — Appel au LLM
* Appelle l'API LLM avec `self.history`.
* **Fallback :** Si `content` est vide, récupère `reasoning`.
* **Cas `NO_ANSWER` :** Si la réponse est `None` ou vide.

### 2. `extracting()` — Extraction du code
* Ignoré si le statut n'est plus `NEUTRAL` (`NO_ANSWER`).
* Extrait le dernier bloc ```` ```python ... ``` ```` et le nettoie via `ast`.
* **Cas `NO_CODE` :** Aucun bloc Python trouvé dans la réponse.

### 3. `acting()` & `_update_status()` — Exécution Sandbox et tri des cas
* Ignoré si le statut n'est plus `NEUTRAL`.
* Exécute le code dans la sandbox (`stdout`, `stderr`, `solution`).
* Évalue `rules` **dans un ordre strict** (s'arrête au 1er `True`) :
  1. **`ASSERT_CRASH`** (`"success": false` dans `stdout`) : Au moins un assert a échoué.
  2. **`FINISHED`** (`solution` et tests validés avant ou maintenant) : Succès, arrêt de la boucle.
  3. **`FINAL_ANSWER_CRASH`** (`validated_code` présent) : Tests déjà OK, mais soumission ratée/oubliée.
  4. **`CRASH`** (`stderr` non vide) : Exception Python ou timeout dans la sandbox.
  5. **`TESTS_PASSED`** (`"success": true` dans `stdout`) : Tests OK mais `final_answer` oublié ; sauvegarde `validated_code`.
  6. **`NO_FINAL_ANSWER`** (`True`, fallback) : Aucun résultat de test affiché ni `final_answer` valide.
* Si le statut retenu n'est pas `FINISHED`, `self.solution` est vidé (`""`).

### 4. `observation()` — Retour d'erreur au LLM
* Ignoré si `FINISHED` (sortie directe vers `generate_solution()`).
* Remplace la fin de `self.history` par un message ciblé selon le statut :
  * `NO_ANSWER` / `NO_CODE` *(avec `validated_code`)* ──► redemande uniquement `final_answer`.
  * `NO_ANSWER` ──► erreur réponse vide.
  * `NO_CODE` ──► erreur bloc manquant + rappel du code/erreur précédent.
  * `FINAL_ANSWER_CRASH` ──► rappelle que les tests sont déjà passés + `stderr`.
  * `CRASH` ──► renvoie le code + `stderr` + `stdout`.
  * `ASSERT_CRASH` ──► renvoie le code + l'assert échoué (`stdout`).
  * `TESTS_PASSED` ──► confirme les tests et demande d'appeler `final_answer`.
  * `NO_FINAL_ANSWER` ──► signale que `run_tests` n'a pas été affiché.

---

### Schéma de tous les cas gérés

```text
                        ┌──────────────────────┐
                        │  Début d'itération   │
                        │  status = NEUTRAL    │
                        └──────────┬───────────┘
                                   ▼
                         [ 1. thought() : LLM ]
                                   │
              ┌────────────────────┴────────────────────┐
        Réponse vide                              Texte reçu
              │                                         │
              ▼                                         ▼
       Status.NO_ANSWER                     [ 2. extracting() : Regex ]
              │                                         │
              │                        ┌────────────────┴────────────────┐
              │                  Pas de bloc                       Bloc Python
              │                        │                                 │
              │                        ▼                                 ▼
              │                 Status.NO_CODE              [ 3. acting() : Sandbox ]
              │                        │                    stdout / stderr / solution
              │                        │                                 │
              │                        │                                 ▼
              │                        │                  [ _update_status() : rules ]
              │                        │                                 │
              │                        │        1. "success": false ? ───┼──► Status.ASSERT_CRASH
              │                        │                                 │
              │                        │        2. solution + tests OK ? ┼──► Status.FINISHED ──► Break !
              │                        │                                 │                           │
              │                        │        3. validated_code ? ─────┼──► Status.FINAL_ANSWER_CRASH
              │                        │                                 │                           │
              │                        │        4. stderr non vide ? ────┼──► Status.CRASH           │
              │                        │                                 │                           │
              │                        │        5. "success": true ? ────┼──► Status.TESTS_PASSED    │
              │                        │           (sauve validated_code)│                           │
              │                        │                                 │                           │
              │                        │        6. Sinon (fallback) ─────┼──► Status.NO_FINAL_ANSWER │
              │                        │                                 │                           │
              └────────────────────────┴─────────────────────────────────┤                           │
                                                                         ▼                           │
                                                          [ 4. observation() : Writer ]              │
                                                          Met à jour history et boucle               │
                                                                         │                           │
                                                        (Si max_iterations atteint : fin)            │
                                                                         │                           │
                                                                         ▼                           ▼
                                                                 ┌───────────────────────────────────────┐
                                                                 │         generate_solution()           │
                                                                 │  Écrit mbpp_solution.json             │
                                                                 │  success = True si solution non vide  │
                                                                 └───────────────────────────────────────┘
```


---

### Pourquoi cet ordre précis dans `rules` ?

La boucle `for` fait un `return` au **premier `True`**. L'ordre suit un **entonnoir (du plus spécifique au plus général)** : si deux conditions sont vraies en même temps, la plus précise doit être au-dessus.

1. **`ASSERT_CRASH` avant `FINISHED` (1 avant 2)**
   * *Conflit :* Un assert échoue (`"success": false`), mais le LLM appelle quand même `final_answer`.
   * *Si inversé :* `FINISHED` gagne et valide un code faux.

2. **`FINISHED` avant `FINAL_ANSWER_CRASH` et `TESTS_PASSED` (2 avant 3 et 5)**
   * *Conflit Tour 1 (`run_tests` OK + `final_answer`) :* `FINISHED` et `TESTS_PASSED` sont vrais en même temps. Si 5 est avant 2, l'agent redemande `final_answer` alors qu'il a déjà été appelé.
   * *Conflit Tour 2 (`validated_code` + `final_answer`) :* `FINISHED` et `FINAL_ANSWER_CRASH` sont vrais en même temps. Si 3 est avant 2, `FINAL_ANSWER_CRASH` boucle à l'infini et empêche de terminer.

3. **`FINAL_ANSWER_CRASH` avant `CRASH` (3 avant 4)**
   * *Conflit :* Tests déjà validés (`validated_code`), mais erreur Python (`stderr`) lors de l'appel à `final_answer`.
   * *Si inversé :* `CRASH` demande au LLM de réécrire sa fonction au lieu de juste corriger l'appel à `final_answer`.

4. **`CRASH` avant `TESTS_PASSED` (4 avant 5)**
   * *Conflit :* `run_tests` affiche `"success": true`, puis la ligne suivante plante (`stderr`).
   * *Si inversé :* `TESTS_PASSED` masque l'exception Python au LLM.

5. **`NO_FINAL_ANSWER: True` en tout dernier (6)**
   * C'est le `else` par défaut : placé plus haut, tout ce qui suit devient du code mort.

> **En résumé :** on bloque le **faux succès** (`ASSERT_CRASH`), on capte le **vrai succès** (`FINISHED`), puis on descend du cas d'erreur/succès partiel le plus précis (`FINAL_ANSWER_CRASH` → `CRASH` → `TESTS_PASSED`) jusqu'au **cas par défaut** (`NO_FINAL_ANSWER`).




outils (@mcp.tools)  = comment il peut agir 
Ressource (@mcp.resource) = les données du projet (la carte des fichiers repo_tree).
Prompt (@mcp.prompt) = les consignes de travail (comment l'agent doit réfléchir ou agir).

message llm : system = comment travailler ; user = sur quoi travailler.