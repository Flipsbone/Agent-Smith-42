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