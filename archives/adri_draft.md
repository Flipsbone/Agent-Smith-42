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