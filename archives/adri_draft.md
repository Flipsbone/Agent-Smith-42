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

*sandbox* permet d'exécuter du code non sécurisé dans un environnement contrôlé.
Il s'appuie sur une liste blanche (*whitelist*) stricte des fonctions natives (`builtins`), un intercepteur d'importation dynamique (`_secure_importer`) et une analyse AST. Ces contrôles bloquent l'accès non autorisé au système et aux modules sensibles.

## Architecture et Étapes d'Implémentation

Voici comment l'environnement d'exécution isolé est construit à travers la méthode `_create_restricted_env` :

### 1. Récupération des built-ins officiels de Python
On commence par dupliquer le dictionnaire des fonctions natives de Python pour pouvoir le filtrer sans modifier l'environnement global de l'application :
```python
orig_builtins = dict(builtins.__dict__)
```

### 2. Personnalisation de l'importation (`__import__`)
On remplace la fonction d'importation native par notre propre intercepteur sécurisé (`_secure_importer`) :
```python
orig_builtins["__import__"] = self._secure_importer
```
Cette étape vérifie si un module demandé appartient à la liste des modules autorisés (`self.safe_modules`). Un module absent de cette liste est bloqué.

### 3. Analyse AST avant l'exécution

L'AST (*Abstract Syntax Tree*) est la représentation structurée du code Python. `ast.parse()` transforme le texte en arbre syntaxique, puis `ast.walk()` parcourt chaque élément de cet arbre.

La méthode `_verify_code_security` inspecte les noms et les attributs avant l'appel à `exec`. Le code est donc refusé avant son exécution s'il contient un élément interdit.
* **`ast.Attribute` (Les accès avec un point) :** C'est quand on utilise un point, comme `objet.propriété`. Le code vérifie si le nom après le point est dans la liste des interdictions.
```text
sandbox>>> print(obj.__globals__)
PermissionError: Use of attribute '__globals__' is forbidden by sandbox policy
```
* **`ast.Name` (Les noms simples) :** C'est un nom de variable ou de fonction (comme `x` ou `eval`). Le code vérifie si ce nom est autorisé ou dangereux.
```text
sandbox>>> eval("print('hacked')")
PermissionError: Use of identifier 'eval' is forbidden by sandbox policy
```
* **`ast.FunctionDef` (La création de fonctions) :** C'est quand le code crée une nouvelle fonction avec `def ma_fonction()`. Le code récupère le nom choisi pour l'analyser.
sandbox>>> def f_globals():pass
PermissionError: Use of function definition 'f_globals' is forbidden by sandbox policy

Cette méthode est déterministe : le même code et la même configuration donnent le même résultat. L'AST ne remplace pas l'environnement restreint. Il ajoute une barrière contre la création de code, l'accès aux objets internes et le contournement de la sandbox.



### 4. Protection et Immuabilité avec `MappingProxyType`
Avant de finaliser l'environnement, on filtre les fonctions non désirées selon notre liste blanche, puis on encapsule le tout :
* **`MappingProxyType`** : Encapsule les dictionnaires internes en **proxies en lecture seule** (`safe_builtins`). Cela empêche le code sandboxé de réinjecter des fonctions dangereuses comme `open` ou de modifier les built-ins à la volée.


sandbox>>> __builtins__["FAKING_IT"] = "Je peux modifier l'environnement de la sandbox !"
TypeError: 'mappingproxy' object does not support item assignment

Le code sandboxé ne peut donc pas ajouter un nouveau built-in.


### 5. Création de l'environnement d'exécution final
Enfin, on retourne le dictionnaire d'exécution restreint combinant les built-ins sécurisés et les outils spécifiques à l'agent (comme le *Function Calling* pour récupérer la réponse finale) :

```python
return {
    "__builtins__": safe_builtins,
    "final_answer": self._final_answer
}
```
*Note : Étant donné que nous concevons un agent conversationnel, l'exposition de `"final_answer": self._final_answer` permet au code exécuté dans la sandbox de communiquer proprement son résultat final à l'application parente. Function Calling*

## Règles de sécurité

Les valeurs suivantes viennent de la configuration :

```python
self.safe_modules: list[str] = (
    self.sandbox_config.sandbox.authorized_imports)
self.white_list: list[str] = (
    self.sandbox_config.builtins_policy.whitelist)
self.forbidden_attributes: list[str] = (
    self.sandbox_config.ast_policy.forbidden_attributes
)
self.dynamic_code_names: list[str] = (
    self.sandbox_config.ast_policy.dynamic_code_names
)
self.allowed_dunders: list[str] = (
    self.sandbox_config.ast_policy.allowed_dunders
)
```

### `self.safe_modules`

Liste des modules que le code peut importer. L'importateur sécurisé bloque tout module absent de cette liste.

**But :** empêcher l'accès aux modules système, aux fichiers, au réseau ou à des fonctions non validées.

```text
sandbox>>> import math
sandbox>>> import os
ImportError: Blocked import of os
```

### `self.white_list`

Liste des fonctions et types natifs disponibles dans `__builtins__`. Les built-ins absents de cette liste sont supprimés.

**But :** fournir uniquement les outils nécessaires au code étudiant et retirer les fonctions dangereuses, comme `open`.

```text
sandbox>>> print(2 + 2)
4
sandbox>>> open("secret.txt")
NameError: name 'open' is not defined
```

### `self.forbidden_attributes`

Liste des attributs interdits sur les objets. Elle contient notamment des attributs donnant accès aux frames, au code ou aux variables internes.

**But :** empêcher l'exploration de l'environnement Python pour contourner les restrictions.

```text
sandbox>>> function.__globals__
PermissionError: Use of attribute '__globals__' is forbidden by sandbox policy
```

### `self.dynamic_code_names`

Liste des noms qui permettent de créer ou d'exécuter du code dynamiquement, comme `eval`, `exec` et `compile`.

**But :** empêcher le code d'échapper à l'analyse AST et de créer une nouvelle logique non contrôlée.

```text
sandbox>>> eval("2 + 2")
PermissionError: Use of identifier 'eval' is forbidden by sandbox policy
```

### `self.allowed_dunders`

Liste des noms spéciaux commençant par `__` qui restent autorisés, comme `__name__` et `__doc__`. Les autres noms de cette forme sont bloqués.

**But :** autoriser uniquement les métadonnées nécessaires et bloquer les mécanismes internes de Python.

```text
sandbox>>> print(__name__)
__main__
sandbox>>> print(object.__subclasses__())
PermissionError: Use of attribute '__subclasses__' is forbidden by sandbox policy
```

Ces règles sont complémentaires : les imports, les built-ins, les noms dynamiques et les attributs sont contrôlés séparément. La sandbox réduit ainsi les possibilités du code avant son exécution.

### Méthode `execute`
Ensuite on permet a utilisateur de pouvoir executer son code dans un environement securise juste a laide d une simple chaine de caractere STR . grace a la methode :
``def execute(
    self,
    code_str: str
) -> tuple[str, str, ExitStatus]:``


Cette méthode permet d'exécuter du code Python dynamique de manière sécurisée et d'en capturer les résultats.

1. **Création de tampons virtuels (`io.StringIO`)** : 
   Des fichiers temporaires en mémoire (RAM) sont créés pour intercepter les affichages (`print`) et les erreurs (`stderr`) du code, évitant qu'ils ne s'impriment directement dans la console.
2. **Redirection et exécution (`exec`)** : 
   Le code est exécuté dans un environnement restreint (`self.restrict_env`) et ses sorties sont redirigées vers nos tampons. Si une erreur survient, elle est interceptée et stockée comme un plantage (`CRASH`).
3. **Récupération des résultats** : 
   Le contenu des tampons est lu sous forme de texte brut (`.getvalue()`) pour être retourné dans un tuple avec le statut final de l'exécution.



Le filtrage strict des fonctions (builtins)
Seules les fonctions de base indispensables et sans danger sont autorisées (via une liste blanche)
Les fonctions jugées dangereuses sont tout simplement supprimées.
L'environnement est verrouillé en lecture seule (MappingProxyType) pour empêcher le code exécuté de modifier les règles en plein milieu.

Le contrôle des importations (_secure_importer)
Il est impossible d'importer n'importe quel module système sensible : seuls les modules explicitement autorisés ont le droit d'être chargés.
L'analyse de sécurité en amont (AstSecurityPolicy)
Avant même de lancer le code, l'outil analyse le script comme un vigile.
Il traque les ruses de sioux (comme l'utilisation de mots-clés cachés ou de fonctions dynamiques risquées comme eval ou exec) et bloque tout net le programme à la moindre alerte.   

Le code est contrôlé avant d'entrer (analyse AST), enfermé dans une cage étanche pendant qu'il tourne (fonctions filtrées et imports surveillés), et ses résultats sont récupérés proprement en isolant les sorties (print et erreurs)