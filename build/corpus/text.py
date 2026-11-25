"""What the made documents say: invented, in nine languages, and CC0.

Plain sentences about a street's association that does not exist. Each language
is written for itself, so that lines break, hyphens fall and letters kern as
they do in it. Only letters that Arial, Times New Roman and the other fonts of
the corpus have.
"""

from __future__ import annotations

from typing import NamedTuple


class Language(NamedTuple):
    tag: str
    heads: tuple[str, ...]
    sentences: tuple[str, ...]
    words: tuple[str, ...]
    decimal: str = ","
    rtl: bool = False


ENGLISH = Language(
    "en-GB",
    ("The garden", "What we spent", "Who does what", "Dates to keep", "In short"),
    (
        "The garden opened five years ago on a piece of land nobody wanted.",
        "Since then, neighbours have planted three hundred trees and built a shed, a pond and a hen house.",
        "Anyone may come on Saturday mornings, with or without tools.",
        "The committee met twice in the spring and agreed on the work for the rest of the year.",
        "Water is the largest expense, because the summer was dry and the well is not deep enough.",
        "“We were six at the beginning,” says the gardener, “and none of us had ever sown a seed.”",
        "The street will be closed on 12 June from 9 a.m. to 6 p.m. for the party.",
        "Please send your remarks before the end of the month; they will be read at the next meeting.",
    ),
    (
        "Item",
        "Amount",
        "Water",
        "Tools",
        "Seeds",
        "Insurance",
        "Total",
        "North",
        "South",
    ),
    ".",
)
FRENCH = Language(
    "fr-FR",
    ("Le jardin", "Nos dépenses", "Qui fait quoi", "Les dates", "En résumé"),
    (
        "Le jardin a ouvert il y a cinq ans, sur un terrain dont personne ne voulait.",
        "Depuis, les habitants ont planté trois cents arbres et construit une cabane, une mare et un poulailler.",
        "Chacun peut venir le samedi matin, avec ou sans outils.",
        "Le comité s’est réuni deux fois au printemps et a décidé des travaux de l’année.",
        "L’eau est la première dépense : l’été a été sec et le puits n’est pas assez profond.",
        "« Au départ, nous étions six, raconte la jardinière, et aucun de nous n’avait jamais semé. »",
        "La rue sera fermée le 12 juin de 9 h à 18 h pour la fête.",
        "Envoyez vos remarques avant la fin du mois ; elles seront lues à la prochaine réunion.",
    ),
    (
        "Poste",
        "Montant",
        "Eau",
        "Outils",
        "Graines",
        "Assurance",
        "Total",
        "Nord",
        "Sud",
    ),
)
GERMAN = Language(
    "de-DE",
    ("Der Garten", "Unsere Ausgaben", "Wer macht was", "Termine", "Kurz gesagt"),
    (
        "Der Garten wurde vor fünf Jahren auf einem Grundstück eröffnet, das niemand haben wollte.",
        "Seitdem haben die Nachbarinnen und Nachbarn dreihundert Bäume gepflanzt und einen Schuppen, einen Teich und ein Hühnerhaus gebaut.",
        "Samstagvormittags darf jeder kommen, mit oder ohne Werkzeug.",
        "Der Vorstand traf sich im Frühjahr zweimal und beschloss die Arbeiten für das restliche Jahr.",
        "Wasser ist der größte Posten, denn der Sommer war trocken und der Brunnen ist nicht tief genug.",
        "„Am Anfang waren wir zu sechst“, sagt die Gärtnerin, „und keiner hatte je etwas ausgesät.“",
        "Die Straße wird am 12. Juni von 9 bis 18 Uhr für das Nachbarschaftsfest gesperrt.",
        "Bitte schicken Sie Ihre Anmerkungen bis zum Monatsende; sie werden in der nächsten Sitzung vorgelesen.",
    ),
    (
        "Posten",
        "Betrag",
        "Wasser",
        "Werkzeug",
        "Saatgut",
        "Versicherung",
        "Summe",
        "Nord",
        "Süd",
    ),
)
SPANISH = Language(
    "es-ES",
    ("El jardín", "Lo que gastamos", "Quién hace qué", "Fechas", "En resumen"),
    (
        "El jardín abrió hace cinco años en un terreno que nadie quería.",
        "Desde entonces, los vecinos han plantado trescientos árboles y han construido una caseta, un estanque y un gallinero.",
        "Cualquiera puede venir los sábados por la mañana, con o sin herramientas.",
        "El comité se reunió dos veces en primavera y acordó los trabajos del resto del año.",
        "El agua es el mayor gasto, porque el verano fue seco y el pozo no es bastante profundo.",
        "«Al principio éramos seis —cuenta la jardinera— y ninguno había sembrado nunca.»",
        "La calle se cerrará el 12 de junio de 9 a 18 horas por la fiesta.",
        "Envíen sus observaciones antes de fin de mes; se leerán en la próxima reunión.",
    ),
    (
        "Concepto",
        "Importe",
        "Agua",
        "Herramientas",
        "Semillas",
        "Seguro",
        "Total",
        "Norte",
        "Sur",
    ),
)
ITALIAN = Language(
    "it-IT",
    ("Il giardino", "Le spese", "Chi fa cosa", "Le date", "In breve"),
    (
        "Il giardino ha aperto cinque anni fa su un terreno che nessuno voleva.",
        "Da allora gli abitanti hanno piantato trecento alberi e costruito un capanno, uno stagno e un pollaio.",
        "Chiunque può venire il sabato mattina, con o senza attrezzi.",
        "Il comitato si è riunito due volte in primavera e ha deciso i lavori per il resto dell’anno.",
        "L’acqua è la spesa maggiore, perché l’estate è stata asciutta e il pozzo non è abbastanza profondo.",
        "«All’inizio eravamo in sei», racconta la giardiniera, «e nessuno aveva mai seminato nulla.»",
        "La strada sarà chiusa il 12 giugno dalle 9 alle 18 per la festa.",
        "Inviate le vostre osservazioni entro la fine del mese; saranno lette alla prossima riunione.",
    ),
    (
        "Voce",
        "Importo",
        "Acqua",
        "Attrezzi",
        "Semi",
        "Assicurazione",
        "Totale",
        "Nord",
        "Sud",
    ),
)
DUTCH = Language(
    "nl-NL",
    ("De tuin", "Wat we uitgaven", "Wie doet wat", "Data", "Kortom"),
    (
        "De tuin ging vijf jaar geleden open op een stuk grond dat niemand wilde hebben.",
        "Sindsdien hebben de buurtbewoners driehonderd bomen geplant en een schuur, een vijver en een kippenhok gebouwd.",
        "Iedereen mag op zaterdagochtend komen, met of zonder gereedschap.",
        "Het bestuur kwam in het voorjaar twee keer bijeen en besloot over het werk voor de rest van het jaar.",
        "Water is de grootste uitgave, want de zomer was droog en de put is niet diep genoeg.",
        "‘In het begin waren we met z’n zessen’, vertelt de tuinvrouw, ‘en niemand had ooit gezaaid.’",
        "De straat is op 12 juni van 9 tot 18 uur afgesloten voor het buurtfeest.",
        "Stuur uw opmerkingen voor het einde van de maand; ze worden op de volgende vergadering voorgelezen.",
    ),
    (
        "Post",
        "Bedrag",
        "Water",
        "Gereedschap",
        "Zaden",
        "Verzekering",
        "Totaal",
        "Noord",
        "Zuid",
    ),
)
GREEK = Language(
    "el-GR",
    ("Ο κήπος", "Τα έξοδα", "Ποιος κάνει τι", "Ημερομηνίες", "Με λίγα λόγια"),
    (
        "Ο κήπος άνοιξε πριν από πέντε χρόνια σε ένα οικόπεδο που δεν ήθελε κανείς.",
        "Από τότε οι γείτονες φύτεψαν τριακόσια δέντρα και έχτισαν μια αποθήκη, μια λιμνούλα και ένα κοτέτσι.",
        "Το πρωί του Σαββάτου μπορεί να έρθει όποιος θέλει, με ή χωρίς εργαλεία.",
        "Η επιτροπή συνεδρίασε δύο φορές την άνοιξη και αποφάσισε τις εργασίες της χρονιάς.",
        "Το νερό είναι το μεγαλύτερο έξοδο, γιατί το καλοκαίρι ήταν ξηρό.",
        "«Στην αρχή ήμασταν έξι», λέει η κηπουρός, «και κανείς δεν είχε σπείρει ποτέ.»",
        "Ο δρόμος θα είναι κλειστός στις 12 Ιουνίου από τις 9 έως τις 18 για τη γιορτή.",
        "Στείλτε τις παρατηρήσεις σας πριν από το τέλος του μήνα.",
    ),
    (
        "Είδος",
        "Ποσό",
        "Νερό",
        "Εργαλεία",
        "Σπόροι",
        "Ασφάλεια",
        "Σύνολο",
        "Βορράς",
        "Νότος",
    ),
)
RUSSIAN = Language(
    "ru-RU",
    ("Сад", "Наши расходы", "Кто что делает", "Даты", "Коротко"),
    (
        "Сад открылся пять лет назад на участке, который никому не был нужен.",
        "С тех пор соседи посадили триста деревьев и построили сарай, пруд и курятник.",
        "По субботам утром может прийти любой, с инструментами или без них.",
        "Комитет собирался весной дважды и утвердил работы на остаток года.",
        "Больше всего уходит на воду: лето было сухим, а колодец недостаточно глубок.",
        "«Сначала нас было шестеро, — рассказывает садовница, — и никто раньше не сеял.»",
        "Улица будет закрыта 12 июня с 9 до 18 часов из-за праздника.",
        "Присылайте замечания до конца месяца; их прочтут на следующем собрании.",
    ),
    (
        "Статья",
        "Сумма",
        "Вода",
        "Инструменты",
        "Семена",
        "Страховка",
        "Итого",
        "Север",
        "Юг",
    ),
)
ARABIC = Language(
    "ar-EG",
    ("الحديقة", "النفقات", "من يفعل ماذا", "المواعيد", "باختصار"),
    (
        "افتتحت الحديقة قبل خمس سنوات على أرض لم يكن أحد يريدها.",
        "ومنذ ذلك الحين زرع الجيران ثلاثمئة شجرة وبنوا مخزنا وبركة وحظيرة للدجاج.",
        "يمكن لأي شخص أن يأتي صباح السبت ومعه أدوات أو بدونها.",
        "اجتمعت اللجنة مرتين في الربيع واتفقت على أعمال بقية السنة.",
        "الماء هو أكبر النفقات لأن الصيف كان جافا والبئر ليست عميقة.",
        "قالت البستانية: كنا ستة في البداية ولم يسبق لأحد منا أن زرع بذرة.",
        "سيغلق الشارع يوم 12 يونيو من الساعة 9 إلى الساعة 18 بسبب الاحتفال.",
        "أرسلوا ملاحظاتكم قبل نهاية الشهر لتقرأ في الاجتماع القادم.",
    ),
    (
        "البند",
        "المبلغ",
        "الماء",
        "الأدوات",
        "البذور",
        "التأمين",
        "المجموع",
        "الشمال",
        "الجنوب",
    ),
    ".",
    rtl=True,
)

LANGUAGES = {
    "english": ENGLISH,
    "french": FRENCH,
    "german": GERMAN,
    "spanish": SPANISH,
    "italian": ITALIAN,
    "dutch": DUTCH,
    "greek": GREEK,
    "russian": RUSSIAN,
    "arabic": ARABIC,
}
