---
date: 2026-11-25
description: "Libera Suite maqueta los documentos de Word mucho más cerca de Word: de 69,8 a 84,6 sobre 100 en nuestros documentos de prueba. Y al guardar conserva mucho más de lo que contiene un archivo."
---

# La misma página que Word, y el mismo archivo después de guardar

Envías una carta hecha en Word a alguien que usa Libera Suite. ¿Sigue cabiendo en una página? ¿Sigue la dirección en el lugar de la ventanilla del sobre? Y cuando esa persona cambia una fecha y te la devuelve, ¿sigue todo lo demás en el archivo?

Son dos buenas preguntas, y ahora medimos ambas.

- **En la página:** treinta documentos de prueba, cada uno comparado con el PDF que hace Word. La puntuación pasó de **69,8 a 84,6 sobre 100**. Los treinta tienen el número de páginas correcto.
- **En el archivo:** 6624 propiedades de archivos de Word, PowerPoint y Excel, guardadas y buscadas después una a una. **Se conservan 6484, el 98 %**, incluidas las 1065 que probamos en los gráficos.

[Ver las páginas antes y después, en inglés](/en/develop/fidelity/gallery/){ .md-button .md-button--primary }

!!! note "Trabajo en curso"

    Este trabajo está en curso y avanza de forma constante: cada paso se mide y después queda protegido por las pruebas. Las mejoras de esta página estarán en Libera Suite 0.8. Vendrán más.

## En la página

| Word | Antes | Ahora |
|---|---|---|
| [![Una carta, por Word](/en/develop/fidelity/s06-word.webp)](/en/develop/fidelity/s06-word.webp) | [![La carta antes](/en/develop/fidelity/s06-before.webp)](/en/develop/fidelity/s06-before.webp) | [![La carta ahora](/en/develop/fidelity/s06-after.webp)](/en/develop/fidelity/s06-after.webp) |

- **Una carta de una página se queda en una página**, con la dirección y la fecha donde las pone Word.
- **Los importes quedan alineados** por el separador decimal, en presupuestos y facturas.
- **El texto se divide con guiones**, en español, inglés, francés, alemán, italiano y neerlandés, cuando el documento lo pide.
- **Las letras llevan ajuste entre caracteres (kerning)**, como piden por defecto los documentos de Word desde 2023: las líneas se cortan donde las corta Word. También en las diapositivas.
- **Las columnas están equilibradas**: terminan donde terminan las de Word, un título sigue junto a su texto y una foto junto a su pie.
- **Los informes a doble cara conservan sus páginas en blanco**, para que las páginas impares sigan en el anverso.
- **El texto oculto está oculto**, por ejemplo las respuestas de un ejercicio.

Cuando no estábamos seguros de una regla de Word, se lo preguntamos a Word: sesenta y un documentos pequeños, una pregunta en cada uno, cuyas respuestas pasaron a ser nuestras reglas.

## En el archivo

La regla es que **al guardar no se pierde nada**. Para cumplirla, recorrimos la norma que define los archivos de Word, PowerPoint y Excel, y ahora probamos 6624 propiedades y valores, uno a uno. Muchas más cosas que antes se conservan al guardar:

- **Los gráficos** que no modificas quedan como estaban, incluidos los de burbujas y los 3D, con sus libros y sus colores.
- **Todos los estilos de borde y de subrayado**, del doble al punteado y al ondulado.
- **Las formas, imágenes y filas de tabla ocultas.**
- **Las secciones, transiciones y efectos** de una presentación.
- **Las ayudas de lectura** sobre los textos japoneses y chinos, los guiones opcionales y los símbolos.
- **Las imágenes TIFF y los libros incrustados**, como estaban.
- **Las fuentes incrustadas en un documento**, con los detalles de estilos, temas y ajustes.

Lo que el editor no conoce, ahora lo guarda y lo vuelve a escribir. Estas pruebas se ejecutan con todas las demás: lo que hoy se conserva se conservará mañana.

## Lo que viene

Añadiremos más documentos, en más idiomas. Las presentaciones y las hojas de cálculo se compararán con PowerPoint y Excel, y los archivos OpenDocument pasarán las mismas pruebas. Los gráficos, los SmartArt y las animaciones también están en la lista. Publicaremos las nuevas cifras a medida que lleguen.

Los treinta documentos y la herramienta de comparación de páginas vienen de [ElixirOffice](https://github.com/leag1234/elixiroffice), otra suite basada en Euro-Office; gracias a sus autores. [Fidelity to Word](/en/develop/fidelity/), en inglés, explica cómo se mide.
