---
date: 2026-11-25
description: "Vos documents Microsoft Office dans Libera Suite : comment nous faisons en sorte que leurs pages restent les mêmes et qu'un enregistrement conserve tout."
---

# Comment nous assurons la compatibilité avec Microsoft Office

Si vous envisagez de quitter Microsoft Office, vous vous posez sans doute une question : que vont devenir mes documents ? Vous en avez des années, sans compter tous ceux que l'on continuera de vous envoyer.

Ouvrir un fichier est le plus facile. Le reste compte davantage. La page, la diapositive ou la feuille sont-elles telles que leur auteur les a laissées ? Et quand vous l'avez enregistré pour le renvoyer, n'y manque-t-il rien ?

Voici comment nous y veillons, en commençant par un simple espace blanc.

## L'espace au-dessus de la date

Une association de quartier écrit à sa mairie. Dans Word, la lettre tient sur une page. Dans Libera Suite 0.7, elle en prend deux.

Le coupable est un espace blanc au-dessus de la date. La lettre demande cet espace, mais Word ne le met pas : seule l'adresse précède la date et elle se trouve dans un cadre. Dans ce cas, Word fait commencer le texte tout en haut de la page. Rien dans le fichier ne le dit. Il faut le savoir.

| Word | Avant | Maintenant |
|---|---|---|
| [![Une lettre, par Word](/en/develop/fidelity/s06-word.webp)](/en/develop/fidelity/s06-word.webp) | [![La lettre avant](/en/develop/fidelity/s06-before.webp)](/en/develop/fidelity/s06-before.webp) | [![La lettre maintenant](/en/develop/fidelity/s06-after.webp)](/en/develop/fidelity/s06-after.webp) |

Maintenant que nous le savons, la lettre tient de nouveau sur une page dans la version 0.8. La compatibilité, c'est surtout cela : une longue liste d'habitudes que Word, Excel et PowerPoint ont prises au fil des ans et dont les documents de tout le monde ont fini par dépendre.

## Une question à la fois

Une règle devinée d'après une lettre peut être fausse pour la suivante. Nous écrivons donc de minuscules documents qui posent chacun une seule question à Word. L'emplacement du cadre sur la page change-t-il quelque chose ? Un document plus ancien suit-il la même règle ? Word ouvre chaque document et l'imprime, ce qui nous donne la réponse.

Nous avons commencé par Word. Nous lui avons posé soixante et une questions jusqu'ici. Quatre de nos suppositions se sont révélées fausses. Vingt-quatre de ces questions concernaient les pages blanches que Word ajoute. Pour les vingt-quatre, nos pages sont désormais les mêmes que les siennes.

## La note de chaque page

Trente documents plus longs (lettres, devis, CV, journaux de quartier, rapports) passent à la fois par Word et par Libera Suite, puis un programme compare les résultats page par page. En début de semaine, nous avions **69,8 sur 100**. Aujourd'hui, nous avons **84,6**. Tous les documents ont le bon nombre de pages. Les présentations et les classeurs passent la même comparaison avec PowerPoint et Excel, chacun avec sa propre note. Sur vingt-quatre présentations, douze sont déjà plus proches de PowerPoint qu'elles ne l'étaient.

Nous regardons aussi les pages nous-mêmes. Une correction de cette semaine, qui empêche une fiche d'exercices d'imprimer les réponses que son auteur avait masquées, valait un centième de point. Demandez à un enseignant ce qu'elle valait.

[Voir d'autres pages, avant et après, en anglais](/en/develop/fidelity/gallery/){ .md-button .md-button--primary }

## Enregistrer sans perte

Une page mal présentée se voit tout de suite. Un élément qui manque dans un fichier ne se voit pas, qu'il s'agisse d'une bordure dans Word, d'une hauteur de ligne dans Excel ou d'une transition dans PowerPoint. Une présentation, par exemple, peut être divisée en sections. Aucune de nos présentations de test n'en avait : aucune ne pouvait donc nous dire qu'elles se perdaient quand on enregistrait.

Nous en avons retenu qu'il ne fallait pas s'en remettre aux documents que l'on a sous la main. Nous sommes partis de la norme qui définit les fichiers Word, PowerPoint et Excel pour dresser la liste de ce qu'un fichier peut contenir : 6 624 propriétés et valeurs à ce jour. Nous les essayons désormais toutes, pour voir si elles sont encore là une fois le fichier enregistré. C'est le cas de **98 %** d'entre elles. L'objectif est de toutes les garder. Les sections, bien sûr, sont conservées elles aussi.

## Les prochaines étapes

Il reste beaucoup à faire, mais le travail avance vite. Ces améliorations seront dans Libera Suite 0.8. Nous venons aussi d'écrire 180 nouveaux documents de test en neuf langues, présentations et classeurs compris, pour trouver ce qu'il faudra améliorer ensuite.

Vous pouvez nous aider : si l'un de vos documents ne s'affiche pas ici comme dans Office, [envoyez-le-nous](../feedback.md). Pour le détail de nos mesures, voir [Fidelity to Word](/en/develop/fidelity/), en anglais.
