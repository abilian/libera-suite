---
date: 2026-11-30
description: Libera Suite 0.7.4 crée des formulaires PDF à remplir dans Libera Words, coupe les mots en fin de ligne, et imprime documents, présentations et classeurs bien plus près d'Office, mesurés contre Office lui-même.
---

# Libera Suite 0.7.4 : formulaires, coupure de mots, et des pages comme celles d'Office

Libera Suite 0.7.4 est disponible. Elle crée des formulaires PDF à remplir, coupe les mots en fin de ligne en six langues, et surtout met en page et imprime les documents de Word, Excel et PowerPoint bien plus comme Office le fait. Chaque correction a été mesurée contre Office pour Windows, sur des documents faits par nous et sur des documents trouvés en ligne, comme l'a raconté [la même page que Word](2026-11-25-the-same-page-as-word.md).

[Installer Libera Suite](../main/install.md){ .md-button .md-button--primary }

## Nouveautés

- **Des formulaires PDF à remplir, créés dans Libera Words.** **Fichier > Nouveau > Formulaire**, ou *Formulaire* dans la fenêtre d'accueil, ouvre un formulaire vierge avec un onglet **Formulaires** : champs texte, listes, cases à cocher, boutons radio, images et d'autres. Il s'enregistre en PDF dont n'importe quel lecteur de PDF sait remplir les champs. Un formulaire créé dans Libera Suite ou dans Euro-Office s'ouvre pour être rempli, avec **Champ suivant** et **Effacer les champs** ; **Fichier > Modifier le formulaire** le modifie. [Travailler avec des documents](../guide/documents.md#forms) donne le détail.
- **La coupure de mots.** **Mise en page > Coupure de mots** fonctionne désormais dans Libera Words, en anglais, français, allemand, espagnol, italien et néerlandais, et un document qui la demande s'affiche et s'imprime avec ses mots coupés, en colonnes aussi souvent que dans Word.

## Documents Word

- **Les pages se coupent là où Word les coupe** dans davantage de documents : les colonnes équilibrées s'arrêtent là où s'arrêtent celles de Word, les pages impaires restent au recto, les lettres sont crénées comme Word les crène, et les listes à puces sont aussi hautes que celles de Word.
- **Les images et les zones de texte restent avec leur paragraphe** dans les colonnes, les notes de bas de page sous des colonnes sont imprimées, et un pied de page que Word a placé dans un tableau est en bas de la page.
- **Le texte masqué est masqué**, les cadres gardent leurs bordures et leur fond sur toute leur hauteur, les montants s'alignent sur une tabulation décimale, et les bordures doubles, en tirets et en pointillés sont dessinées comme Word les dessine.

## Les classeurs, imprimés comme Excel les imprime

- **Les pages sont découpées et ordonnées comme dans Excel** : colonnes et lignes s'impriment aux tailles d'Excel, une feuille large s'imprime de haut en bas puis de gauche à droite, aucune page blanche n'est imprimée, et le texte renvoyé à la ligne est espacé comme Excel l'espace. Une feuille qui débordait sur des pages en trop a maintenant le même nombre de pages que dans Excel.
- **Chaque feuille est dans le PDF d'un classeur**, les nombres et les dates sont ceux de votre région, et le texte orienté dans une cellule est imprimé.

## Présentations et graphiques

- **Les graphiques ressemblent à ceux d'Office** : zone de traçage, titre, légende, axes et étiquettes des secteurs là où Office les met, et les parties sans titre d'un graphique nommées comme Office les nomme.
- **Les diapositives** gardent leurs lignes là où PowerPoint les place, et un PDF laisse de côté les diapositives masquées.

## L'enregistrement garde davantage

Ce que l'éditeur ne connaît pas est gardé à l'enregistrement : des 6 624 propriétés des formats d'Office, essayées une par une, 98 % reviennent. Les formes masquées, les sections d'une présentation, les styles de soulignement et de bordure restent ; les diapositives que personne n'a modifiées sont enregistrées telles quelles ; et un fichier OpenDocument ne change que là où il a été modifié.

## Les polices

Georgia, Century Gothic, Verdana, Tahoma, Segoe UI et d'autres polices d'Office ont des remplaçantes libres aux mêmes hauteurs de ligne, si bien que les pages se coupent comme dans Office là où ces polices ne sont pas installées. L'arabe est dessiné même quand la machine n'a pas de police arabe. Et un classeur dont les cellules contiennent des tabulations n'affiche plus certaines lettres accentuées de travers là où Arial n'est pas installée.

La page [État des lieux](../main/status.md) indique ce qui est terminé, ce qui est fait en partie et ce qui n'est pas encore commencé. [La feuille de route](/en/develop/roadmap/), en anglais, dit ce qui vient ensuite.

## Vos retours

Chaque signalement compte. Le plus utile est un document qui s'affiche mal, joint à votre message avec la sortie de `libera --diagnose`. La page [Vos retours](../feedback.md) explique comment nous écrire.

*Abilian*
