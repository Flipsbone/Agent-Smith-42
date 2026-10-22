Openrouter : 


temperature  : This setting influences the variety in the model's responses. Lower values lead to more predictable and typical responses, while higher values encourage more diverse and less common responses

Top P : Le Top-P (souvent appelé nucleus sampling ou échantillonnage nucléaire) est un paramètre de réglage qui contrôle la créativité et la prédictibilité des réponses d'un modèle de langage (LLM).

Le modèle classe tous les mots suivants possibles du plus probable au moins probable.
Il additionne leurs probabilités cumulées.
Dès que la somme atteint le seuil P (par exemple, $0.9$ ou 90 %), seuls les mots de ce groupe sont conservés pour le tirage au sort. Tous les autres sont immédiatement rejetés, peu importe qu'il reste 2 ou 200 candidats valides.

Pour la génération de code, il est conseillé de régler le Top-P à une valeur basse, généralement entre 0.1 et 0.3