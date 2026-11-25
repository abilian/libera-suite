---
date: 2026-11-25
description: "Libera Suite met en page les documents Word bien plus près de Word : de 69,8 à 84,6 sur 100 sur nos documents de test. Elle conserve aussi bien davantage de ce que contient un fichier quand elle l'enregistre."
---

# La même page que Word, et le même fichier après un enregistrement

Vous envoyez une lettre écrite dans Word à quelqu'un qui utilise Libera Suite. Tient-elle toujours sur une page ? L'adresse est-elle toujours en face de la fenêtre de l'enveloppe ? Et quand cette personne change une date et vous la renvoie, tout le reste est-il encore dans le fichier ?

Ce sont deux bonnes questions, et nous mesurons désormais les deux.

- **Sur la page :** trente documents de test, chacun comparé au PDF qu'en fait Word. Le score est passé de **69,8 à 84,6 sur 100**. Les trente ont le bon nombre de pages.
- **Dans le fichier :** 6 624 propriétés de fichiers Word, PowerPoint et Excel, enregistrées puis recherchées une à une. **6 484 sont conservées, soit 98 %**, dont les 1 065 que nous essayons sur les graphiques.

[Voir les pages avant et après, en anglais](/en/develop/fidelity/gallery/){ .md-button .md-button--primary }

!!! note "Travail en cours"

    Ce travail est en cours et avance régulièrement : chaque étape est mesurée, puis protégée par les tests. Les améliorations ci-dessous seront dans Libera Suite 0.8. D'autres suivront.

## Sur la page

| Word | Avant | Maintenant |
|---|---|---|
| [![Une lettre, par Word](/en/develop/fidelity/s06-word.webp)](/en/develop/fidelity/s06-word.webp) | [![La lettre avant](/en/develop/fidelity/s06-before.webp)](/en/develop/fidelity/s06-before.webp) | [![La lettre maintenant](/en/develop/fidelity/s06-after.webp)](/en/develop/fidelity/s06-after.webp) |

- **Une lettre d'une page reste sur une page**, l'adresse et la date là où Word les met.
- **Les montants sont alignés** sur leur séparateur décimal, dans les devis, les factures et les budgets.
- **Les mots sont coupés** en fin de ligne, en français, anglais, allemand, espagnol, italien et néerlandais, quand le document le demande.
- **Les lettres sont crénées**, comme les documents de Word le demandent par défaut depuis 2023 : les lignes s'arrêtent là où Word les arrête. Les diapositives aussi.
- **Les colonnes sont équilibrées** : elles finissent là où finissent celles de Word, un titre reste avec son texte et une photo avec sa légende.
- **Les rapports recto verso gardent leurs pages blanches**, pour que les pages impaires restent au recto.
- **Le texte masqué est masqué**, les réponses d'un exercice par exemple.

Quand nous n'étions pas sûrs d'une règle de Word, nous avons interrogé Word : soixante et un petits documents, une question chacun, dont les réponses sont devenues nos règles.

## Dans le fichier

La règle est qu'**un enregistrement ne perd rien**. Pour nous y tenir, nous sommes partis de la norme qui définit les fichiers de Word, PowerPoint et Excel, et nous essayons 6 624 propriétés et valeurs, une par une. Beaucoup plus de choses passent un enregistrement qu'avant :

- **Les graphiques** que vous ne modifiez pas restent tels quels, à bulles et en 3D compris, avec leurs classeurs et leurs couleurs.
- **Tous les styles de bordure et de soulignement**, du double au pointillé et à l'ondulé.
- **Les formes, images et lignes de tableau masquées.**
- **Les sections, les transitions et les effets** d'une présentation.
- **Les aides à la lecture** au-dessus des textes japonais et chinois, les traits d'union conditionnels et les symboles.
- **Les images TIFF et les classeurs incorporés**, tels quels.
- **Les polices incorporées au document**, avec les détails des styles, des thèmes et des réglages.

Ce que l'éditeur ne connaît pas, il le garde désormais et l'écrit à nouveau. Ces tests tournent avec tous les autres : ce qui est conservé aujourd'hui le sera demain.

## La suite

Nous allons ajouter d'autres documents, dans d'autres langues. Les présentations et les classeurs seront comparés à PowerPoint et à Excel, et les fichiers OpenDocument passeront les mêmes tests. Les graphiques, les SmartArt et les animations sont aussi au programme. Nous publierons les nouveaux chiffres au fur et à mesure.

Les trente documents et l'outil de comparaison des pages viennent d'[ElixirOffice](https://github.com/leag1234/elixiroffice), une autre suite fondée sur Euro-Office ; merci à ses auteurs. [Fidelity to Word](/en/develop/fidelity/), en anglais, explique comment se fait la mesure.
