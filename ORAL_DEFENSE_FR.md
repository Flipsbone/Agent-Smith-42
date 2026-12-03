# Fiche de défense orale — 15 lignes
1. Gemini 3.5 Flash Lite est le choix principal observé : 6/7 Final Pass et le temps moyen le plus court (23,44 s).
2. Ernie 5.5 Flash Preview est le repli : 6/7 et 22 173,33 tokens par tâche résolue, mais OpenRouter a davantage de retries.
3. Gemini 3.1 reste compétitif (6/7), mais consomme 122 906,33 tokens par résolution.
4. Flint est gardé comme candidat secondaire (4/7) ; les quotas 429 empêchent d'attribuer tous ses échecs au modèle.
5. LFM (0/7) est suspendu : six tâches atteignent 30 itérations, avec la même réserve sur les quotas OpenRouter.
6. Nemotron n'est pas classé : les sept validations manquent, et trois exécutions épuisent 10 000 tokens de sortie.
7. Command-A n'est pas classé (validations absentes) et Gemma 31B n'est pas évalué (aucun artefact) : aucune décision modèle n'est justifiable.
8. Gemma 26B est provisoire (1/5 connu) : trois démarrages échouent sur la résolution du fournisseur.
9. Qwen est provisoire (1/7 selon les journaux Moulinette), mais les sept fichiers solution manquent.
10. M1 : sur les passes analysables, la première édition arrive à l'étape médiane 4 ; échantillon d'échecs trop petit pour conclure.
11. M3 : médiane de 2 itérations entre le premier test vert et final_answer ; garder un tour réservé à la soumission.
12. Ablation A1 proposée : vérifier le préfixe `diff --git` avant `final_answer` ; aucune exécution, donc aucun effet mesuré.
13. Cause dominante : retries/quota fournisseur, plus des soumissions finales absentes ou rejetées ; ce n'est pas une faiblesse modèle unique.
14. Correctifs prioritaires : réparer la configuration/URL, préserver chaque artefact, borner les retries et réserver un final_answer.