# Milestone 2 : Le "Hello World" de la Boucle Agentique

## 📖 Préambule Commun

1. **L'Orchestrateur** (`orchestrator.py` - Dev A) envoie la question à l'IA et gère la conversation.
2. **L'Extracteur** (`code_extractor.py` - Dev B) nettoie la réponse de l'IA (qui mélange du texte d'explication et du code) pour ne garder que le code Python pur.
3. **La Sandbox** (`sandbox.py` - Dev C) exécute ce code Python, garde les variables en mémoire d'un tour à l'autre, et capture ce qui s'affiche à l'écran pour le renvoyer à l'Orchestrateur.


Objectif : l ia doit nous donner la reponse a la question : Calcule 5 + 5, puis ajoute 5 au résultat, et appelle final_answer() quand tu as fini.

---

## 🎫 ISSUE 1.1 : la Boucle Principale (`orchestrator.py`)

* **Assigné à :** Dev A
* **Fichier à créer :** `orchestrator.py`

### 🌐 Contexte
Une IA (LLM) interrogée via une API travaille "à l'aveugle" : elle génère du texte, mais elle n'a pas d'ordinateur pour exécuter le code qu'elle écrit.  Le fichier (`orchestrator.py`) sert a tenir le fil de la discussion avec l'IA : tu lui donnes la consigne de départ, tu récupères sa réponse brute, tu passes le texte au Dev B pour qu'il en extraie le code Python, puis tu donnes ce code au Dev C pour qu'il l'exécute. Enfin, tu récupères le résultat de l'exécution et tu le renvoies à l'IA en lui disant : *"Voilà ce que ton code a affiché, que fais-tu maintenant ?"*.

### 🎯 Pour cela il faut
1. **Connexion à l'API d'un LLM (gratuit) :**
   * Charge une clé d'API depuis un fichier `.env` (ex: [OpenRouter](https://openrouter.ai/)) *Attention : ne mets jamais de clé API en dur dans le code !*
   * Crée une fonction qui envoie l'historique des messages (`messages = [{"role": "system", ...}, {"role": "user", ...}]`) à l'API et retourne le texte généré par l'IA.
   * **Astuce importante :** Configure le paramètre `stop` de l'API avec la balise `["<end_code>"]`. Cela force l'IA à s'arrêter de parler dès qu'elle a fini d'écrire son bloc de code, au lieu d'inventer elle-même le résultat de l'exécution.

2. **Le Message de Départ (System Prompt) :**
   Rédige un court message système qui explique les règles du jeu à l'IA :
   > *"Tu es un agent qui résout des problèmes en écrivant du code Python. À chaque étape, explique brièvement ta réflexion (Thought), puis écris ton code dans un bloc Markdown \`\`\`python ... \`\`\` suivi de `<end_code>`. Ton code sera exécuté et tu verras le résultat des print() au tour suivant. Les variables restent en mémoire d'un tour à l'autre. Quand tu as trouvé la réponse finale, appelle la fonction `final_answer(ta_reponse)` dans ton code Python pour terminer."*

3. **La Boucle Thought → Code → Observation :**
   * Crée une boucle limitée à 5 tours maximum (`max_iterations = 5`) pour éviter que le programme ne tourne à l'infini.
   * À chaque tour :
     * Appelle le LLM avec l'historique des messages et affiche sa réponse dans le terminal.
     * Appelle la fonction du Dev B : `code = extract_code(llm_response)`.
     * **Cas où l'IA a oublié de coder :** Si `code` vaut `None`, ajoute un message dans l'historique pour prévenir l'IA : `"Observation : Aucun bloc de code Python n'a été détecté. Écris du code dans un bloc \`\`\`python pour continuer."` et passe au tour suivant.
     * **Cas où du code est présent :** Envoie ce code dans la Sandbox du Dev C : `output, is_finished, final_val = sandbox.execute(code)`.
       * Si `is_finished` est `True` (l'IA a appelé `final_answer()`), affiche la réponse finale `final_val` et arrête la boucle (`break`).
       * Sinon, ajoute un nouveau message dans la conversation avec ce qu'a renvoyé la Sandbox (`f"Observation:\n{output}"`) pour que l'IA voie le résultat de son code au tour suivant.

### 🤝 Liens avec les autres
* Tu importes depuis le fichier du Dev B : `from code_extractor import extract_code`
* Tu importes depuis le fichier du Dev C : `from sandbox import Sandbox`

### ✅ Critères de validation
* Aucune clé API n'apparaît dans le code source (utilisation de `.env`).
* En simulant les fonctions de Dev B et Dev C (ou une fois fusionnées), la boucle affiche clairement chaque tour dans le terminal et s'arrêt dès que `is_finished` passe à `True`.

---

## 🎫 ISSUE 1.2 : Le Traducteur de Réponse (`code_extractor.py`)

si tu nest pas du python tu le force a utiliser du python ce qui evite de traiteer tout les different format .


* **Assigné à :** Dev B
* **Fichier à créer :** `code_extractor.py`

### 🌐 Contexte
Quand le Chef d'Orchestre (Dev A) pose une question à l'IA, celle-ci ne répond jamais uniquement avec du code. Elle est bavarde et mélange explications et balises. Si on envoie tout ce texte d'un coup à Python (Dev C), Python va planter avec une `SyntaxError`. l'idee est de construire le filtre de nettoyage (`code_extractor.py`). Tu reçois la réponse brute de l'IA, tu coupes tout le blabla autour, et tu rends uniquement les lignes de code Python pures pour que la Sandbox du Dev C puisse les exécuter sans erreur.

### 🎯 Pour cela il faut
1. **La fonction d'extraction :**
   Crée la fonction avec cette signature exacte :
   ```python
   def extract_code(llm_text: str) -> str | None:
   ```

2. **Détection du format Markdown Python :**
   * Utilise le module standard [re (expressions régulières)](https://docs.python.org/3/library/re.html) pour chercher un bloc délimité par ```python au début et ``` à la fin (qu'il soit suivi ou non de `<end_code>`).
   * Nettoie les espaces ou sauts de ligne inutiles au début et à la fin du code extrait (`.strip()`).
   * Si l'IA a écrit plusieurs blocs ```python dans le même message, extrait le premier ou concatène-les.

3. **Gestion de l'absence de code :**
   * Si l'IA a seulement discuté sans mettre de balises ```python, ou si le bloc est vide, ta fonction doit impérativement retourner `None`. C'est ce signal qui permettra au Dev A de relancer l'IA.

### 🤝 Liens avec les autres
* Dev A t'envoie une `str` (la réponse complète de l'IA).
* Tu lui retournes soit une `str` contenant du code Python prêt à être exécuté par Dev C, soit `None`.

### ✅ Critères de validation
* **Cas 1 (Nominal) :** Un texte contenant du blabla + un bloc ```python\na = 1\nprint(a)\n``` retourne exactement `"a = 1\nprint(a)"`.
* **Cas 2 (Oubli de code) :** Un texte sans balises retourne `None`.
* **Cas 3 (Avec `<end_code>`) :** Un bloc suivi de `<end_code>` n'inclut jamais le tag `<end_code>` dans le code Python retourné.

---

## 🎫 ISSUE 1.3 : Le Bac à Sable & la Mémoire de Travail (`sandbox.py`)

* **Assigné à :** Dev C
* **Fichier à créer :** `sandbox.py`

### 🌐 Contexte
Une fois que le Dev B a extrait le code propre, il faut l'exécuter et récupérer ce qui s'affiche. C'est le rôle de ta Sandbox (`sandbox.py`). Elle a 3 missions cruciales :
1. **Capturer l'affichage (stdout et erreurs) :** Intercepter les `print()` et les messages d'erreurs éventuels pour les renvoyer au Dev A (sans faire crasher le programme principal).
2. **Avoir une mémoire à court terme (le namespace) :** Conserver les variables créées d'un tour à l'autre grâce à un dictionnaire Python.
3. **Fournir le bouton d'arrêt `final_answer()` :** Injecter une fonction native dans l'espace d'exécution qui mémorise la solution finale et lève un drapeau `is_finished = True` pour stopper la boucle.

### 🎯 Pour cela il faut
1. **La classe Sandbox et le namespace :**
   * Crée une classe `Sandbox`.
   * Dans `__init__(self)` :
     * `self.is_finished = False`
     * `self.final_value = None`
     * `self.namespace = {}`
   * Définis une fonction `_final_answer(value)` qui met à jour `self.final_value` et passe `self.is_finished = True`.
   * Injecte-la dans le dictionnaire : `self.namespace["final_answer"] = self._final_answer`.

2. **La méthode execute(self, code: str) -> tuple[str, bool, str | None] :**
   * Redirige la sortie standard et d'erreur avec [contextlib.redirect_stdout](https://docs.python.org/3/library/contextlib.html#contextlib.redirect_stdout) et `contextlib.redirect_stderr`.
   * Exécute le code avec la fonction [exec()](https://docs.python.org/3/library/functions.html#exec) : `exec(code, self.namespace)`.
   * Capture les exceptions avec `except Exception:` et formate le message avec [traceback.format_exc()](https://docs.python.org/3/library/traceback.html#traceback.format_exc).
   * Ne bloque jamais `KeyboardInterrupt` (`Ctrl+C`) ni `SystemExit`.
   * Retourne `(output_string, self.is_finished, self.final_value)`.

### 🤝 Liens avec les autres
* Dev A instancie ta classe une fois (`sandbox = Sandbox()`) et appelle `output, is_finished, final_val = sandbox.execute(code)` à chaque tour.

### ✅ Critères de validation
* **Test de mémoire (namespace) :** `a = 10` au tour 1 puis `print(a + 5)` au tour 2 renvoie bien `"15\n"`.
* **Test d'erreur :** `1 / 0` renvoie l'erreur sous forme de chaîne sans crasher.
* **Test de fin :** `final_answer('42')` met `is_finished` à `True` et sauvegarde la valeur.
* **Test d'interruption :** `Ctrl+C` interrompt bien le script.