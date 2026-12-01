# Analyse des échecs — quickstart SWE-bench

Dix exécutions de `make quickstart-swebench` ont été lancées. Cette analyse ne détaille que les exécutions échouées. Les journaux détaillés de l'agent ont permis d'identifier les blocages suivants.

| Exécution | Issue | Tests lancés par l'agent | Résultat |
|---|---|---:|---|
| 2 | `pydata__xarray-4629` | `pytest xarray/tests/test_merge.py` appelé ; nombre/résultat non conservé dans la trace disponible | Le changement proposé est appliqué, mais l'agent écrase le nom du tool `get_patch` avec le texte du patch (`get_patch := get_patch()`). Les appels suivants échouent par `TypeError: 'str' object is not callable`; l'agent boucle sur la récupération du patch et n'envoie pas de réponse finale exploitable. |
| 4 | `django__django-11433` | 144 tests, 8 échecs | La première modification utilise `form.changed_data` pour décider de garder le défaut. La suite montre 5 échecs sur les valeurs vides de la régression et 3 échecs existants liés aux défauts des champs optionnels/date/heure. L'agent tâtonne ensuite sur la condition, fait aussi une erreur de syntaxe (`keyword argument repeated: new_str`) et termine sans patch final. Dépassement du budget : 330 604 tokens d'entrée sur 300 000. |
| 9 | `django__django-10999` | 12 tests, 5 échecs | La modification de `parse_duration()` ne traite pas correctement le signe des composantes négatives. Échecs pour `-15:30`, `-1:15:30`, `-00:01:01`, `-01:01` et `-01:-01`. L'agent modifie aussi les attentes du fichier de tests, mais ne corrige pas la logique de parsing avant la limite de 30 itérations. |

Dans les trois cas, la moulinette a ensuite rejeté la sortie finale avec « Solution doesn't look like a git patch »; ses propres tests d'évaluation n'ont donc pas été lancés. Cela est distinct des commandes de tests que l'agent a lui-même exécutées : Django a rapporté les résultats ci-dessus; le résumé pytest d'xarray n'est pas visible dans la trace conservée.

## Améliorations suggérées d'après ces échecs

- **Ne pas réassigner les noms des outils.** Sur xarray, conserver le résultat dans une variable distincte (par exemple `patch`) et appeler `final_answer(patch)`; ne pas appeler à nouveau une variable contenant déjà une chaîne.
- **Corriger le comportement, pas les attentes de tests.** Sur les deux issues Django, analyser les cas échoués puis ajuster le code de production. Pour `django__django-11433`, préserver le défaut quand un champ est réellement omis, tout en honorant une valeur explicitement placée dans `cleaned_data`; éviter une condition redondante avec le filtre précédent `f.name not in cleaned_data`.
- **Arrêter l'exploration répétée après une première exécution de tests.** Utiliser les échecs pour apporter une correction ciblée, rerun les tests et demander le patch une seule fois après vérification. Cela éviterait le plafond de 30 itérations et, pour `django__django-11433`, de dépasser le budget d'entrée.

**Bilan de cette série : 3 validations échouées sur 10. Les suites lancées par les agents ont rapporté 8 échecs sur 144 tests pour Django 11433 et 5 sur 12 pour Django 10999; le résumé de la suite xarray n'est pas conservé. Aucune suite de validation finale n'a été lancée, car aucun des trois agents n'a fourni de patch reconnu. Aucun fichier de code n'a été modifié.**
