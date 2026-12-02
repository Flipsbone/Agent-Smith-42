agentic framework :
cadre logiciel permettant de créer des agents d'intelligence artificielle capables d'exécuter des tâches avec une certaine autonomie.

Un chatbot classique attend une question et génère une réponse.

Un agent IA peut planifier des actions, utiliser des outils, observer les résultats et adapter son comportement pour atteindre un objectif.

sandbox : (concept de securité) environnement isolé dans lequel on peut exécuter du code ou des programmes en limitant leur accès au reste du système.

- Isoler l'exécution du code.
- Limiter les permissions sur les fichiers et le réseau.
- Tester du code potentiellement dangereux.
- Contrôler les ressources utilisées (mémoire, CPU, temps d'exécution).


noyau (kernel) : partie centrale du système d'exploitation qui fait notamment l'intermédiaire entre les logiciels et le matériel (hardware).

Un conteneur Docker partage généralement le noyau de son système hôte.


MCP signifie Model Context Protocol :
- Model : modèle d'intelligence artificielle, comme GPT ou Claude.
- Context : informations et ressources auxquelles le modèle peut accéder.
- Protocol : ensemble de règles permettant à différents systèmes de communiquer.

Le MCP est un protocole standardisé permettant à une application utilisant une IA de se connecter à des outils et à des sources de données externes.

Fonctionnalité		Rôle						Exemple
Tools				Exécuter des actions		Créer un événement dans un calendrier
Resources			Fournir des données			Lire un document
Prompts				Proposer des instructions 	réutilisables	Modèle de revue de code


MBPP Agent (Mostly Basic Python Problems) : agent IA autonome dont l'objectif est de générer du code Python pour résoudre des problèmes de programmation, puis de vérifier ses solutions avec des tests.


SWE-bench Agent : agent IA autonome conçu pour résoudre de vrais problèmes de développement logiciel dans des dépôts de code existants.


Il peut renvoyer du texte explicatif, du Markdown, du XML, du JSON ou des instructions structurées.

Ton programme doit donc être capable de repérer et extraire l'action demandée, indépendamment de sa présentation.
Exemple : quatre formats pour une même action
A. Bloc Python (format principal)
Prioritaire

Réponse du LLM :

I'll read the file.

```python
result = read_file("main.py")
```

Ton extracteur récupère uniquement result = read_file("main.py").


B. Format XML (style Anthropic)
<invoke name="read_file">
  <parameter name="filepath">main.py</parameter>
</invoke>


Ton extracteur identifie l'outil read_file et son paramètre filepath.


C. Format JSON/Hermes
<tool_call>
{"name": "read_file",
 "arguments": {"filepath": "main.py"}}
</tool_call>


Même action, mais encodée dans un objet JSON.


D. Format ReAct
Action: read_file
Action Input: {"filepath": "main.py"}


L'action et ses arguments sont indiqués séparément.


Ces quatre réponses expriment la même intention :
result = read_file("main.py")



Mais leur syntaxe est différente.

ton extracteur ne doit pas exécuter directement une réponse non vérifiée. Il faut notamment valider les noms d'outils, les arguments et les restrictions de la sandbox.


LLM → Extracteur → Sandbox → Outils MCP → Résultat


Your sandbox must provide explicit feedback to the LLM in all of
these situations:
• No valid code block was found in the model’s response
• A code block was malformed but was interpreted anyway (explain
how)
• Execution hit the timeout and output is partial
• Tool output was truncated due to size limits
• An edit introduced a syntax error or lint violation
The LLM should never be left guessing about what happened. Silent
failures lead to hallucinated observations and wasted iterations.


REPL signifie :
- R — Read : lire une instruction.
- E — Eval : évaluer ou exécuter l'instruction.
- P — Print : afficher le résultat.
- L — Loop : recommencer.
Un REPL est un programme interactif qui attend du code, l'exécute, affiche le résultat, puis attend une nouvelle instruction.

from code import InteractiveConsole ou boucle while avec input() dict pour les variables


questions : 
est-ce qu'on utilise Fire, argparse ?

classes :

Ochestrator (contient la boucle thought -> Code -> Observation) aussi en lien avec l'api du modele utilisé

SandboxConfig

StepMetrics/SolutionOutput

Extractor (connaitre le format et le transformer dans un code python executable)

SenderToSandbox

feat – a new feature is introduced with the changes
fix – a bug fix has occurred
chore – changes that do not relate to a fix or feature and don't modify src or test files (for example updating dependencies)
refactor – refactored code that neither fixes a bug nor adds a feature
docs – updates to documentation such as a the README or other markdown files
style – changes that do not affect the meaning of the code, likely related to code formatting such as white-space, missing semi-colons, and so on.
test – including new or correcting previous tests
perf – performance improvements
ci – continuous integration related
build – changes that affect the build system or external dependencies
revert – reverts a previous commit

https://www.freecodecamp.org/news/how-to-write-better-git-commit-messages/
https://regex-generator.olafneumann.org/
https://docs.python.org/3/library/re.html


git pull origin feat/m2-fondations

HTTP signifie HyperText Transfer Protocol, soit « protocole de transfert hypertexte ».
- HyperText : texte pouvant contenir des liens vers d'autres ressources.
- Transfer : transfert de données.
- Protocol : ensemble de règles permettant à deux machines de communiquer.
Une requête HTTP est donc un message envoyé par un client à un serveur pour lui demander une ressource ou une action.

proposition de modifications de la fonction run_asserts :

permet de ne pas avoir la dataclass :

	@dataclass
	class AssertOutput:
		code_check: str
		status: ExitStatus
		stderr: str | None = None

en utilisant :

class ExitStatus(Enum):
    VALID = "No error occurs."
    CRASH = "Error occurs"
    FINISHED = "Finished the whole exercise"

    def test_asserts(self, asserts: list[str]) -> dict[str, str]:
        results: dict[str, str] = dict()

        for a in asserts:
            _, stderr, _ = self.execute(a)
            status = stderr if stderr else Status.VALID
            results[a] = status.value

        return results

Dans OpenAI(...) : api_key, base_url, timeout, max_retries, default_headers, http_client.

Dans create(...) : model, messages, temperature, max_tokens (ou max_completion_tokens pour certains modèles), top_p, stop, seed, tools, response_format, stream, etc.

        from pprint import pprint
        pprint([m.model_dump() for m in self.history], width=100, sort_dicts=False)


1. Le nom échappé

C’est le nom dont les caractères spéciaux de regex ont été neutralisés par un antislash, pour qu’ils soient cherchés comme du texte ordinaire. C’est ce que fait re.escape (vu plus haut).

problemes latents:
total_requests does not count for retry with a single api key.
openai sdk may retry 1 time (self.max_retry), but total_requests count just one requests


https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-flash-lite

failed tasks mbpp: 77
faied tasks swebench:



1. sors 7 taches avec la commande make task-swebench, entre les appels renomme la tache pour pouvoir itérer sur ces 7 taches: make task_swebench
2. lance 10 modeles sur ces trois taches avec la commande :
cd student && uv run python -m agent_swebench --task-file TASK --output SOLUTION

3. voici la liste des modèles à tester :
- gemini-3.5-flash-lite
- gemma-4-31b-it
- gemma-4-26b-a4b-it

- openai/gpt-oss-120b
- qwen/qwen3.8-27
- baidu/ernie-5.5-flash-preview:free

- nvidia/nemotron-3.5-super-vl:free 
- particle-ai/particle-1:free
- recursive/flint-v1.0:free
- liquid/lfm-3-1.7b:free

4. a chaque test, si il y a eu un echec analyse les logs dans logs/agent.log, fais un resumé de ce qui n'a pas marché.
5. supprime les logs puis lance le test suivant.
6. output les solutions dans une structure de dossiers /solution avec un sous dossier par modele et les solutions outputs de trois tests à l'interieur.
7. a la racine du dossier solution, documente tous les tests

Campagne
[ ] 10 modèles ou plus
[ ] 3 providers ou plus
[ ] 7 tâches SWE-bench ou plus
[ ] Même ensemble de tâches pour tous les modèles
[ ] Justification de sélection des modèles et tâches

Résultats
[ ] Pass/Fail pour chaque tâche
[ ] Iterations par tâche
[ ] Input tokens et output tokens
[ ] Wall-clock time
[ ] Latence moyenne par requête
[ ] Retries, erreurs et disponibilité provider
[ ] 3 métriques intermédiaires collectées et analysées
Expériences

[ ] 3 ablations minimum
[ ] Ablations contrôlées : une variable modifiée à la fois
[ ] Comparaison baseline / variante
[ ] Analyse de l'impact sur solve rate, tokens, itérations et temps
[ ] Analyse statistique et variabilité

Qualité du rapport
[ ] Analyse des résultats et insights nouveaux
[ ] Analyse des coûts
[ ] Visualisations générées à partir des données
[ ] Conclusions pertinentes et recommandation de modèle
[ ] Limites et biais du benchmark documentés

Traçabilité
[ ] Données brutes conservées
[ ] solution.json disponible pour chaque exécution
[ ] Token counts du rapport vérifiables contre solution.json
[ ] task_id vérifiable
[ ] sandbox_input et sandbox_output renseignés
[ ] Configuration et instructions reproductibles

    {
      "name": "gemini-3.5-flash-lite",
      "provider": "Google"
    },
    {
      "name": "gemma-4-31b-it",
      "provider": "Google"
    },
