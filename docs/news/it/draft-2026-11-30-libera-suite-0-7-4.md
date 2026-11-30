---
date: 2026-11-30
description: Libera Suite 0.7.4 crea moduli PDF compilabili in Libera Words, divide le parole a fine riga e stampa documenti, presentazioni e cartelle di lavoro molto più vicini a Office, misurati contro Office stesso.
---

# Libera Suite 0.7.4: moduli, sillabazione e pagine come quelle di Office

Libera Suite 0.7.4 è disponibile. Crea moduli PDF compilabili, divide le parole a fine riga in sei lingue e soprattutto impagina e stampa i documenti di Word, Excel e PowerPoint molto più come fa Office. Ogni correzione è stata misurata contro Office per Windows, su documenti fatti da noi e su documenti trovati in rete, come ha raccontato [la stessa pagina di Word](2026-11-25-the-same-page-as-word.md).

[Installare Libera Suite](../main/install.md){ .md-button .md-button--primary }

## Novità

- **Moduli PDF compilabili, creati in Libera Words.** **File > Nuovo > Modulo**, oppure *Modulo* nella finestra iniziale, apre un modulo vuoto con la scheda **Forme**: campi di testo, elenchi, caselle di controllo, pulsanti di opzione, immagini e altro. Si salva come PDF i cui campi qualsiasi lettore PDF sa compilare. Un modulo creato in Libera Suite o in Euro-Office si apre per essere compilato, con **Campo successivo** e **Cancella campi**; **File > Modifica modulo** lo modifica. [Lavorare con i documenti](../guide/documents.md#forms) spiega i dettagli.
- **La sillabazione.** **Schema > Trattini** ora funziona in Libera Words, in inglese, francese, tedesco, spagnolo, italiano e olandese, e un documento che la chiede viene mostrato e stampato con le parole divise, nelle colonne tanto spesso quanto in Word.

## Documenti Word

- **Le pagine si interrompono dove Word le interrompe** in più documenti: le colonne bilanciate finiscono dove finiscono quelle di Word, le pagine dispari restano sul fronte del foglio, le lettere hanno la crenatura di Word e gli elenchi puntati sono alti quanto quelli di Word.
- **Immagini e caselle di testo restano con il loro paragrafo** nelle colonne, le note a piè di pagina sotto le colonne vengono stampate e un piè di pagina che Word ha messo in una tabella sta in fondo alla pagina.
- **Il testo nascosto è nascosto**, le cornici mantengono bordi e sfondo per tutta la loro altezza, gli importi si allineano su una tabulazione decimale, e i bordi doppi, tratteggiati e punteggiati sono disegnati come li disegna Word.

## Cartelle di lavoro, stampate come le stampa Excel

- **Le pagine sono tagliate e ordinate come in Excel**: colonne e righe si stampano alle dimensioni di Excel, un foglio largo si stampa prima in verticale poi in orizzontale, nessuna pagina vuota viene stampata, e il testo a capo ha la spaziatura di Excel. Un foglio che finiva su pagine in più ora ha lo stesso numero di pagine che in Excel.
- **Ogni foglio è nel PDF di una cartella di lavoro**, numeri e date sono quelli della vostra regione, e il testo ruotato in una cella viene stampato.

## Presentazioni e grafici

- **I grafici appaiono come in Office**: area del tracciato, titolo, legenda, assi ed etichette delle torte dove li mette Office, e le parti di un grafico senza titolo proprio nominate come le nomina Office.
- **Le diapositive** mantengono le loro righe dove le ha PowerPoint, e un PDF lascia fuori le diapositive nascoste.

## Il salvataggio conserva di più

Ciò che l'editor non conosce viene conservato al salvataggio: delle 6.624 proprietà dei formati di Office, provate una per una, il 98 % ritorna. Forme nascoste, sezioni di una presentazione, stili di sottolineatura e di bordo restano; le diapositive che nessuno ha modificato vengono salvate com'erano; e un file OpenDocument cambia solo dove è stato modificato.

## I caratteri

Georgia, Century Gothic, Verdana, Tahoma, Segoe UI e altri caratteri di Office hanno sostituti liberi con le stesse altezze di riga, così le pagine si interrompono come in Office dove quei caratteri non sono installati. L'arabo viene disegnato anche quando la macchina non ha caratteri arabi. E una cartella di lavoro con tabulazioni nelle celle non mostra più alcune lettere accentate in modo sbagliato dove Arial non è installato.

[Cosa funziona oggi](../main/status.md) indica cosa è pronto, cosa è a metà e cosa non è ancora iniziato, e [la roadmap](/en/develop/roadmap/), in inglese, dice cosa viene dopo.

## Segnalateci i problemi

Ogni segnalazione conta. La più utile è un documento che viene fuori sbagliato, allegato al vostro messaggio con l'output di `libera --diagnose`. [Commenti](../feedback.md) spiega come contattarci.

*Abilian*
