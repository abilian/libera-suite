---
date: 2026-11-30
description: Libera Suite 0.7.5 crea formularios PDF rellenables en Libera Words, divide palabras a final de línea e imprime documentos, presentaciones y libros mucho más cerca de Office, medidos contra el propio Office.
---

# Libera Suite 0.7.5: formularios, guiones y páginas como las de Office

Libera Suite 0.7.5 ya está disponible. Crea formularios PDF rellenables, divide palabras a final de línea en seis idiomas y, sobre todo, compone e imprime los documentos de Word, Excel y PowerPoint mucho más como lo hace Office. Cada corrección se ha medido contra Office para Windows, en documentos hechos por nosotros y en documentos encontrados en la red, como contó [la misma página que Word](2026-11-25-the-same-page-as-word.md).

[Instalar Libera Suite](../main/install.md){ .md-button .md-button--primary }

## Novedades

- **Formularios PDF rellenables, creados en Libera Words.** **Archivo > Nuevo > Formulario**, o *Formulario* en la ventana de inicio, abre un formulario en blanco con la pestaña **Formularios**: campos de texto, listas, casillas, botones de opción, imágenes y más. Se guarda como un PDF cuyos campos puede rellenar cualquier lector de PDF. Un formulario creado en Libera Suite o en Euro-Office se abre para rellenarlo, con **Campo siguiente** y **Eliminar campos**; **Archivo > Editar formulario** lo modifica. [Trabajar con documentos](../guide/documents.md#forms) da los detalles.
- **Guiones.** **Diseño > Guiones** funciona ahora en Libera Words, en inglés, francés, alemán, español, italiano y neerlandés, y un documento que los pide se muestra y se imprime con las palabras divididas, en columnas tan a menudo como en Word.

## Documentos de Word

- **Las páginas se cortan donde Word las corta** en más documentos: las columnas equilibradas terminan donde terminan las de Word, las páginas impares quedan en el anverso, las letras se ajustan como Word las ajusta, y las listas con viñetas son tan altas como las de Word.
- **Las imágenes y los cuadros de texto se quedan con su párrafo** en las columnas, las notas al pie bajo columnas se imprimen, y un pie de página que Word puso en una tabla está al final de la página.
- **El texto oculto está oculto**, los marcos conservan sus bordes y su fondo en toda su altura, los importes se alinean en una tabulación decimal, y los bordes dobles, discontinuos y punteados se dibujan como Word los dibuja.

## Libros, impresos como Excel los imprime

- **Las páginas se cortan y se ordenan como en Excel**: columnas y filas se imprimen a los tamaños de Excel, una hoja ancha se imprime primero hacia abajo y luego hacia la derecha, no se imprime ninguna página en blanco, y el texto ajustado tiene el espaciado de Excel. Una hoja que ocupaba páginas de más tiene ahora las mismas que en Excel.
- **Cada hoja está en el PDF de un libro**, los números y las fechas son los de tu región, y el texto girado en una celda se imprime.

## Presentaciones y gráficos

- **Los gráficos se ven como en Office**: área de trazado, título, leyenda, ejes y etiquetas de los gráficos circulares donde Office los pone, y las partes de un gráfico sin título propio nombradas como Office las nombra.
- **Las diapositivas** mantienen sus líneas donde PowerPoint las tiene, y un PDF deja fuera las diapositivas ocultas.

## Guardar conserva más

Lo que el editor no conoce se conserva al guardar: de las 6624 propiedades de los formatos de Office, probadas una a una, vuelve el 98 %. Las formas ocultas, las secciones de una presentación y los estilos de subrayado y de borde se mantienen; las diapositivas que nadie ha modificado se guardan tal como estaban; y un archivo OpenDocument solo cambia donde se ha modificado.

## Las fuentes

Georgia, Century Gothic, Verdana, Tahoma, Segoe UI y otras fuentes de Office tienen sustitutas libres con las mismas alturas de línea, de modo que las páginas se cortan como en Office donde esas fuentes no están instaladas. El árabe se dibuja aunque el equipo no tenga ninguna fuente árabe. Y un libro con tabulaciones en sus celdas ya no muestra mal algunas letras acentuadas donde Arial no está instalada.

[Qué funciona hoy](../main/status.md) indica qué está hecho, qué está a medias y qué no se ha empezado todavía, y [la hoja de ruta](/en/develop/roadmap/), en inglés, dice qué viene después.

## Cuéntanos

Cada informe cuenta. El más útil es un documento que sale mal, adjunto a tu mensaje con la salida de `libera --diagnose`. [Comentarios](../feedback.md) explica cómo contactar con nosotros.

*Abilian*
