---
date: 2026-11-25
description: "Tus documentos de Microsoft Office en Libera Suite: cómo hacemos que sus páginas se vean igual y que al guardar se conserve todo."
---

# Cómo garantizamos la compatibilidad con Microsoft Office

Si estás pensando en dejar Microsoft Office, probablemente tienes una pregunta: ¿qué pasará con mis documentos? Los has ido acumulando durante años, y los demás te seguirán enviando los suyos.

Abrir el archivo es la parte fácil. Lo demás importa más. ¿La página, la diapositiva o la hoja se ven como las dejó su autor? Y cuando guardas el documento y lo devuelves, ¿sigue todo ahí?

Así nos aseguramos, empezando por un simple espacio en blanco.

## El espacio sobre la fecha

Una asociación de vecinos escribe a su ayuntamiento. En Word, la carta cabe en una página. En Libera Suite 0.7, ocupa dos.

El culpable es un espacio en blanco sobre la fecha. La carta lo pide, pero Word no lo pone: antes de la fecha solo está la dirección, que va en un marco. En ese caso, Word empieza el texto en lo alto de la página. El archivo no lo dice en ninguna parte. Hay que saberlo.

| Word | Antes | Ahora |
|---|---|---|
| [![Una carta, por Word](/en/develop/fidelity/s06-word.webp)](/en/develop/fidelity/s06-word.webp) | [![La carta antes](/en/develop/fidelity/s06-before.webp)](/en/develop/fidelity/s06-before.webp) | [![La carta ahora](/en/develop/fidelity/s06-after.webp)](/en/develop/fidelity/s06-after.webp) |

Ahora lo sabemos, y en la versión 0.8 la carta vuelve a caber en una página. La compatibilidad es sobre todo eso: una larga lista de costumbres que Word, Excel y PowerPoint han ido adquiriendo con los años y de las que han acabado dependiendo los documentos de todo el mundo.

## Las preguntas, de una en una

Una regla deducida de una carta puede ser falsa para la siguiente. Por eso escribimos documentos diminutos que le hacen a Word una sola pregunta. ¿Importa en qué lugar de la página está el marco? ¿Sigue la misma regla un documento más antiguo? Word abre cada uno y lo imprime, y así tenemos la respuesta.

Empezamos por Word. Le hemos hecho sesenta y una preguntas hasta ahora, y cuatro de nuestras suposiciones resultaron falsas. Veinticuatro de esas preguntas trataban de cuándo añade Word una página en blanco. En las veinticuatro, nuestras páginas son ahora iguales a las suyas.

## Una nota para cada página

Treinta documentos más largos (cartas, presupuestos, currículos, boletines, informes) pasan tanto por Word como por Libera Suite, y un programa compara los resultados página a página. A principios de semana teníamos **69,8 sobre 100**. Hoy tenemos **84,6**. Todos los documentos tienen el número de páginas correcto. Las presentaciones y los libros pasan la misma comparación con PowerPoint y Excel, cada tipo con su propia puntuación. De veinticuatro presentaciones, doce ya están más cerca de PowerPoint que antes.

También miramos las páginas nosotros mismos. Una corrección de esta semana, que evita que una ficha de ejercicios imprima las respuestas que su autor había ocultado, valía una centésima de punto. Pregunta a un profesor cuánto valía.

[Más páginas, antes y después, en inglés](/en/develop/fidelity/gallery/){ .md-button .md-button--primary }

## Guardar sin pérdidas

Una página mal compuesta salta a la vista. Lo que falta en un archivo no, ya sea un borde en Word, una altura de fila en Excel o una transición en PowerPoint. Las presentaciones, por ejemplo, pueden dividirse en secciones. Ninguna de nuestras presentaciones de prueba las tenía, así que ninguna podía decirnos que al guardar se perdían.

Aprendimos a no fiarnos de los documentos que tenemos a mano. Partimos de la norma que define los archivos de Word, PowerPoint y Excel e hicimos la lista de lo que puede contener un documento: 6624 propiedades y valores hasta ahora. Ahora los probamos todos, para ver si siguen ahí después de guardar. Así es en el **98 %** de los casos. El objetivo es conservarlos todos. Las secciones, por supuesto, también se conservan.

## Los próximos pasos

Queda mucho por hacer, pero el trabajo avanza deprisa. Estas mejoras estarán en Libera Suite 0.8. Además, acabamos de escribir 180 documentos de prueba nuevos en nueve idiomas, incluidas presentaciones y hojas de cálculo, para descubrir qué mejorar después.

Puedes ayudar: si uno de tus documentos se ve aquí distinto que en Office, [envíanoslo](../feedback.md). Para los detalles de cómo medimos, consulta [Fidelity to Word](/en/develop/fidelity/), en inglés.
