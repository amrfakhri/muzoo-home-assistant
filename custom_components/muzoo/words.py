"""What the pet says and what the lists are called, in every language. The pages have their own list in www/lang.js."""

LANGS = ("en", "de", "ar", "es", "fr", "nl", "it", "pl")
ROWS = """
Oh no… the door is still open!|Oh nein… die Tür ist noch offen!|أوه لا… الباب ما زال مفتوحًا!|Oh, no… ¡la puerta sigue abierta!|Oh non… la porte est encore ouverte !|O nee… de deur staat nog open!|Oh no… la porta è ancora aperta!|O nie… drzwi są wciąż otwarte!
So tired… the battery is low.|So müde… die Batterie ist fast leer.|يا للتعب… البطارية ضعيفة.|Qué cansancio… queda poca batería.|Quelle fatigue… la pile est presque vide.|Zo moe… de batterij is bijna leeg.|Che stanchezza… la batteria è quasi scarica.|Ale zmęczenie… bateria jest słaba.
Smoke! Smoke! Check the house, now!|Rauch! Rauch! Schnell, sieh im Haus nach!|دخان! دخان! تفقّدوا البيت الآن!|¡Humo! ¡Humo! ¡Revisa la casa ahora mismo!|De la fumée ! De la fumée ! Vérifie la maison, vite !|Rook! Rook! Kijk snel in huis!|Fumo! Fumo! Controlla subito la casa!|Dym! Dym! Sprawdź dom, natychmiast!
Water! Oh no, water is leaking!|Wasser! Oh nein, hier läuft Wasser aus!|ماء! أوه لا، الماء يتسرّب!|¡Agua! ¡Oh, no, se sale el agua!|De l’eau ! Oh non, il y a une fuite !|Water! O nee, er lekt water!|Acqua! Oh no, c’è una perdita!|Woda! O nie, woda cieknie!
Ding! The laundry is done!|Ding! Die Wäsche ist fertig!|دينغ! الغسيل جاهز!|¡Ding! ¡La colada está lista!|Ding ! Le linge est prêt !|Ding! De was is klaar!|Din! Il bucato è pronto!|Dzyń! Pranie gotowe!
Ooh… who’s there?|Oh… wer ist denn da?|أوه… مَن هناك؟|Oh… ¿quién será?|Oh… qui est là ?|Oeh… wie is daar?|Ooh… chi sarà?|Ooo… kto tam?
Welcome home! I missed you!|Willkommen zu Hause! Ich hab dich vermisst!|مرحبًا بعودتكم! اشتقت إليكم!|¡Qué bien que estés en casa! ¡Te echaba de menos!|Bienvenue à la maison ! Tu m’as manqué !|Welkom thuis! Ik heb je gemist!|Bentornati a casa! Mi siete mancati!|Witaj w domu! Tęskno mi było!
Phew! The door is closed.|Puh! Die Tür ist zu.|أخيرًا! الباب مغلق.|¡Uf! La puerta está cerrada.|Ouf ! La porte est fermée.|Poeh! De deur is dicht.|Uff! La porta è chiusa.|Uff! Drzwi zamknięte.
Hi! I’m so happy to be here!|Hallo! Ich freu mich so, hier zu sein!|مرحبًا! كم يسعدني أن أكون هنا!|¡Hola! ¡Qué alegría estar aquí!|Coucou ! Quel bonheur d’être ici !|Hoi! Wat ben ik blij dat ik hier ben!|Ciao! Che gioia essere qui!|Cześć! Tak się cieszę, że tu jestem!
Happy birthday, {0}!|Alles Gute, {0}!|عيد ميلاد سعيد، {0}!|¡Feliz cumpleaños, {0}!|Joyeux anniversaire, {0} !|Gefeliciteerd, {0}!|Buon compleanno, {0}!|Wszystkiego najlepszego, {0}!
Hi, I’m {0}!|Hallo, ich bin {0}!|مرحبًا، أنا {0}!|¡Hola, soy {0}!|Coucou, c’est {0} !|Hoi, ik ben {0}!|Ciao, sono {0}!|Cześć, jestem {0}!
Window still open!|Fenster noch offen!|النافذة ما زالت مفتوحة!|¡La ventana sigue abierta!|La fenêtre est encore ouverte !|Raam staat nog open!|La finestra è ancora aperta!|Okno wciąż otwarte!
Door not locked!|Tür nicht abgeschlossen!|الباب غير مقفل!|¡Puerta sin cerrar con llave!|Porte non verrouillée !|Deur niet op slot!|Porta non chiusa a chiave!|Drzwi niezamknięte na klucz!
All good now!|Alles wieder gut!|كل شيء بخير الآن!|¡Ya está todo bien!|Tout va bien maintenant !|Alles weer goed!|Ora è tutto a posto!|Już wszystko dobrze!
Dangerous gas!|Gefährliches Gas!|غاز خطير!|¡Gas peligroso!|Gaz dangereux !|Gevaarlijk gas!|Gas pericoloso!|Niebezpieczny gaz!
{0} and {1} more|{0} und {1} weitere|{0} و{1} غيرها|{0} y {1} más|{0} et {1} de plus|{0} en nog {1}|{0} e altri {1}|{0} i jeszcze {1}
smart plug|smarte Steckdose|مقبس ذكي|enchufe inteligente|prise connectée|slimme stekker|presa smart|inteligentne gniazdko
All batteries|Alle Batterien|كل البطاريات|Todas las baterías|Toutes les piles|Alle batterijen|Tutte le batterie|Wszystkie baterie
People at home|Menschen im Haus|أهل البيت|Personas en casa|Personnes à la maison|Mensen thuis|Persone in casa|Domownicy
{0} devices, checked for you|Geräte, die ich für dich prüfe: {0}|أجهزة أتفقّدها لك: {0}|{0} dispositivos que reviso por ti|{0} appareils que je vérifie pour toi|{0} apparaten, voor jou bekeken|{0} dispositivi, controllati per te|Pilnowane urządzenia: {0}
{0} people|Personen: {0}|الأشخاص: {0}|{0} personas|{0} personnes|{0} personen|{0} persone|Osoby: {0}
1 device, checked for you|1 Gerät, das ich für dich prüfe|جهاز واحد أتفقّده لك|1 dispositivo que reviso por ti|1 appareil que je vérifie pour toi|1 apparaat, voor jou bekeken|1 dispositivo, controllato per te|Pilnowane urządzenia: 1
1 person|1 Person|شخص واحد|1 persona|1 personne|1 persoon|1 persona|Osoby: 1
I can’t move! Please help the robot.|Ich komme nicht weiter! Bitte hilf dem Roboter.|لا أستطيع الحركة! ساعدوا الروبوت من فضلكم.|¡No puedo moverme! Ayuda al robot, por favor.|Je n’arrive plus à bouger ! Aide le robot, s’il te plaît.|Ik kom niet meer vooruit! Help de robot, alsjeblieft.|Non riesco a muovermi! Aiuta il robot, per favore.|Nie mogę się ruszyć! Pomóż robotowi, proszę.
Phew… it is getting too warm in here!|Puh… hier drin wird es zu warm!|أوف… الجو هنا يصبح دافئًا أكثر من اللازم!|Uf… ¡aquí empieza a hacer demasiado calor!|Ouf… il commence à faire trop chaud ici !|Poeh… het wordt hier te warm!|Uff… qui comincia a fare troppo caldo!|Uff… robi się tu za ciepło!
So stuffy… please open a window.|So stickig… bitte mach ein Fenster auf.|الهواء خانق… افتحوا نافذة من فضلكم.|Qué aire tan cargado… abre una ventana, por favor.|On étouffe… ouvre une fenêtre, s’il te plaît.|Zo benauwd… zet alsjeblieft een raam open.|Che aria pesante… apri una finestra, per favore.|Ale duszno… otwórz okno, proszę.
It’s raining! Please close the window.|Es regnet! Bitte mach das Fenster zu.|إنها تمطر! أغلقوا النافذة من فضلكم.|¡Está lloviendo! Cierra la ventana, por favor.|Il pleut ! Ferme la fenêtre, s’il te plaît.|Het regent! Doe het raam dicht, alsjeblieft.|Piove! Chiudi la finestra, per favore.|Pada deszcz! Zamknij okno, proszę.
Wait! Something is still on or open.|Halt! Da ist noch etwas an oder offen.|لحظة! ما زال هناك شيء مفتوح أو مضاء.|¡Espera! Queda algo encendido o abierto.|Attends ! Quelque chose est encore allumé ou ouvert.|Wacht! Er staat nog iets aan of open.|Aspetta! C’è ancora qualcosa di acceso o aperto.|Czekaj! Coś jest jeszcze włączone lub otwarte.
Lock it|Abschließen|أقفله|Cerrar con llave|Verrouiller|Op slot doen|Chiudi a chiave|Zamknij na klucz
From now on I write to you here when something matters.|Ab jetzt schreibe ich dir hier, wenn etwas wichtig ist.|من الآن سأكتب لكم هنا عندما يحدث شيء مهم.|A partir de ahora te escribo aquí cuando pase algo importante.|À partir de maintenant, je t’écris ici quand quelque chose d’important arrive.|Vanaf nu schrijf ik je hier als er iets belangrijks is.|D’ora in poi ti scrivo qui quando c’è qualcosa di importante.|Od teraz napiszę tu, gdy stanie się coś ważnego.
Close it|Schließen|أغلقه|Cerrar|Fermer|Sluiten|Chiudi|Zamknij
Windows and rain|Fenster und Regen|النوافذ والمطر|Ventanas y lluvia|Fenêtres et pluie|Ramen en regen|Finestre e pioggia|Okna i deszcz
1 window|1 Fenster|نافذة واحدة|1 ventana|1 fenêtre|1 raam|1 finestra|Okna: 1
{0} windows|{0} Fenster|النوافذ: {0}|{0} ventanas|{0} fenêtres|{0} ramen|{0} finestre|Okna: {0}
When everyone leaves|Wenn alle weg sind|عندما يخرج الجميع|Cuando se van todos|Quand tout le monde part|Als iedereen weg is|Quando escono tutti|Gdy wszyscy wyjdą
Doors, windows and lights|Türen, Fenster und Licht|الأبواب والنوافذ والأضواء|Puertas, ventanas y luces|Portes, fenêtres et lumières|Deuren, ramen en lampen|Porte, finestre e luci|Drzwi, okna i światła
Door still open!|Tür noch offen!|الباب ما زال مفتوحًا!|¡La puerta sigue abierta!|La porte est encore ouverte !|Deur staat nog open!|La porta è ancora aperta!|Drzwi wciąż otwarte!
Low battery!|Batterie fast leer!|البطارية ضعيفة!|¡Batería baja!|Pile faible !|Batterij bijna leeg!|Batteria scarica!|Słaba bateria!
Smoke detected!|Rauch erkannt!|تم رصد دخان!|¡Humo detectado!|Fumée détectée !|Rook gemeld!|Fumo rilevato!|Wykryto dym!
Water leak!|Wasser läuft aus!|تسرّب ماء!|¡Fuga de agua!|Fuite d’eau !|Waterlek!|Perdita d’acqua!|Wyciek wody!
Laundry is done!|Wäsche ist fertig!|الغسيل جاهز!|¡La colada está lista!|Le linge est prêt !|De was is klaar!|Il bucato è pronto!|Pranie gotowe!
Who’s there?|Wer ist da?|مَن هناك؟|¿Quién es?|Qui est là ?|Wie is daar?|Chi è?|Kto tam?
Welcome home!|Willkommen zu Hause!|مرحبًا بعودتكم!|¡Te damos la bienvenida!|Bienvenue à la maison !|Welkom thuis!|Bentornati a casa!|Witaj w domu!
The robot is stuck!|Der Roboter steckt fest!|الروبوت عالق!|¡El robot está atascado!|Le robot est coincé !|De robot zit vast!|Il robot è bloccato!|Robot utknął!
Too warm in here!|Zu warm hier drin!|الجو دافئ جدًا هنا!|¡Hace demasiado calor!|Il fait trop chaud ici !|Te warm hier!|Fa troppo caldo qui!|Za ciepło tutaj!
Time for fresh air!|Zeit für frische Luft!|حان وقت الهواء النقي!|¡Hay que ventilar!|Il faut aérer !|Tijd voor frisse lucht!|È ora di arieggiare!|Czas przewietrzyć!
Rain! Window open!|Regen! Fenster offen!|مطر والنافذة مفتوحة!|¡Llueve! ¡Ventana abierta!|Il pleut ! Fenêtre ouverte !|Regen! Raam open!|Piove! Finestra aperta!|Pada! Okno otwarte!
You forgot something!|Etwas vergessen!|نسيتم شيئًا!|¡Olvidas algo!|Tu as oublié quelque chose !|Je bent iets vergeten!|Hai dimenticato qualcosa!|Coś zostało!
Washing machine|Waschmaschine|الغسالة|Lavadora|Lave-linge|Wasmachine|Lavatrice|Pralka
Dryer|Trockner|المجفف|Secadora|Sèche-linge|Droger|Asciugatrice|Suszarka
Before you sleep|Bevor du schläfst|قبل أن تناموا|Antes de dormir|Avant de dormir|Voor je gaat slapen|Prima di dormire|Zanim zaśniesz
Good night|Gute Nacht|تصبحون على خير|Buenas noches|Bonne nuit|Welterusten|Buonanotte|Dobranoc
Good night… sleep tight.|Gute Nacht… schlaf schön.|تصبحون على خير… نومًا هنيئًا.|Buenas noches… que descanses.|Bonne nuit… dors bien.|Welterusten… slaap lekker.|Buonanotte… sogni d’oro.|Dobranoc… śpij słodko.
Good morning!|Guten Morgen!|صباح الخير!|¡Buenos días!|Bonjour !|Goedemorgen!|Buongiorno!|Dzień dobry!
Have a look: {0}|Sieh mal nach: {0}|ألقوا نظرة على: {0}|Echa un vistazo: {0}|Jette un œil : {0}|Kijk even: {0}|Dai un’occhiata: {0}|Sprawdź: {0}
Please have a look|Bitte sieh mal nach|ألقوا نظرة من فضلكم|Echa un vistazo, por favor|Jette un œil, s’il te plaît|Kijk even, alsjeblieft|Dai un’occhiata, per favore|Sprawdź, proszę
Nothing needs you!|Alles in Ordnung!|لا شيء يحتاج إليكم!|¡Todo está en orden!|Tout est en ordre !|Alles in orde!|È tutto in ordine!|Wszystko w porządku!
I checked 1 device|1 Gerät geprüft|تفقّدت جهازًا واحدًا|He revisado 1 dispositivo|J’ai vérifié 1 appareil|1 apparaat bekeken|Ho controllato 1 dispositivo|Sprawdzone urządzenia: 1
I checked {0} devices|{0} Geräte geprüft|الأجهزة التي تفقّدتها: {0}|He revisado {0} dispositivos|J’ai vérifié {0} appareils|{0} apparaten bekeken|Ho controllato {0} dispositivi|Sprawdzone urządzenia: {0}
I watch nothing yet|Ich passe noch auf nichts auf|لا أراقب شيئًا بعد|Todavía no vigilo nada|Je ne surveille encore rien|Ik let nog nergens op|Non controllo ancora niente|Jeszcze niczego nie pilnuję
Dishwasher|Spülmaschine|غسالة الصحون|Lavavajillas|Lave-vaisselle|Vaatwasser|Lavastoviglie|Zmywarka
Timer|Timer|مؤقّت|Temporizador|Minuteur|Timer|Timer|Minutnik
Time’s up!|Zeit ist um!|انتهى الوقت!|¡Se acabó el tiempo!|C’est l’heure !|De tijd is om!|Tempo scaduto!|Czas minął!
Cooking|Kochen|الطبخ|Cocina|Cuisine|Koken|Cucina|Gotowanie
{0} min|{0} Min.|{0} دقيقة|{0} min|{0} min|{0} min|{0} min|{0} min
Not today|Heute nicht mehr|ليس اليوم|Hoy no|Pas aujourd’hui|Vandaag niet|Oggi no|Nie dzisiaj
Laundry|Wäsche|الغسيل|Colada|Linge|Was|Bucato|Pranie
Well done!|Gut gemacht!|أحسنتم!|¡Bien hecho!|Bravo !|Goed gedaan!|Ben fatto!|Dobra robota!
All done!|Alles erledigt!|أنجزتم كل شيء!|¡Todo hecho!|Tout est fait !|Alles gedaan!|Tutto fatto!|Wszystko zrobione!
Everything on the list is done.|Alles auf der Liste ist erledigt.|كل ما في القائمة أُنجز.|Todo lo de la lista está hecho.|Tout est fait sur la liste.|Alles op de lijst is klaar.|Tutto ciò che era in lista è fatto.|Wszystko z listy jest zrobione.
Time to pray|Zeit zum Gebet|حان وقت الصلاة|Hora de rezar|C’est l’heure de prier|Tijd om te bidden|È ora di pregare|Czas na modlitwę
Fajr|Fadschr|الفجر|Fajr|Fajr|Fajr|Fajr|Fadżr
Dhuhr|Zuhr|الظهر|Dhuhr|Dhuhr|Dhuhr|Dhuhr|Zuhr
Asr|Asr|العصر|Asr|Asr|Asr|Asr|Asr
Maghrib|Maghrib|المغرب|Magrib|Maghrib|Maghrib|Maghrib|Maghrib
Isha|Ischa|العشاء|Isha|Icha|Isha|Isha|Isza
Coming up|Gleich geht’s los|موعد قريب|Dentro de poco|C’est bientôt|Zo meteen|Tra poco|Już niedługo
It’s time|Es ist so weit|حان الوقت|Ya es la hora|C’est l’heure|Het is zover|È ora|Już czas
Tomorrow|Morgen|غدًا|Mañana|Demain|Morgen|Domani|Jutro
AM|AM|ص|a. m.|AM|AM|AM|AM
Yesterday|Gestern|أمس|Ayer|Hier|Gisteren|Ieri|Wczoraj
PM|PM|م|p. m.|PM|PM|PM|PM
Still to do|Noch zu tun|ما زال علينا|Queda por hacer|Encore à faire|Nog te doen|Ancora da fare|Jeszcze do zrobienia
That did not work. Please check it yourself.|Das hat nicht geklappt. Bitte sieh selbst nach.|لم ينجح ذلك. تحققوا بأنفسكم من فضلكم.|No ha funcionado. Compruébalo tú, por favor.|Ça n’a pas marché. Vérifie toi-même, s’il te plaît.|Dat lukte niet. Kijk het zelf even na.|Non ha funzionato. Controlla tu, per favore.|To się nie udało. Sprawdź to, proszę, osobiście.
I know, thank you|Ich weiß Bescheid|علمت بذلك، شكرًا|Ya lo sé, gracias|Je suis au courant|Ik weet het, dank je|Lo so, grazie|Wiem, dziękuję
Rooms|Räume|الغرف|Habitaciones|Pièces|Kamers|Stanze|Pokoje
Too cold or too hot|Zu kalt oder zu heiß|برد أو حرّ أكثر من اللازم|Demasiado frío o calor|Trop froid ou trop chaud|Te koud of te heet|Troppo freddo o troppo caldo|Za zimno lub za gorąco
While you are away|Während ihr weg seid|أثناء غيابكم|Mientras no estás|Pendant ton absence|Terwijl je weg bent|Mentre sei via|Gdy nikogo nie ma
Doors, windows and movement|Türen, Fenster und Bewegung|الأبواب والنوافذ والحركة|Puertas, ventanas y movimiento|Portes, fenêtres et mouvement|Deuren, ramen en beweging|Porte, finestre e movimento|Drzwi, okna i ruch
Devices that stop answering|Geräte, die nicht mehr antworten|أجهزة توقفت عن الاستجابة|Dispositivos que dejan de responder|Appareils qui ne répondent plus|Apparaten die niet meer reageren|Dispositivi che non rispondono più|Urządzenia, które przestały odpowiadać
Smoke detectors, locks, cameras and more|Rauchmelder, Schlösser, Kameras und mehr|كواشف الدخان والأقفال والكاميرات وغيرها|Detectores de humo, cerraduras, cámaras y más|Détecteurs de fumée, serrures, caméras et plus|Rookmelders, sloten, camera’s en meer|Rilevatori di fumo, serrature, telecamere e altro|Czujniki dymu, zamki, kamery i inne
Movement, and nobody is home!|Bewegung, und niemand ist zu Hause!|حركة، ولا أحد في البيت!|¡Movimiento, y no hay nadie en casa!|Du mouvement, et personne à la maison !|Beweging, en er is niemand thuis!|Movimento, e non c’è nessuno in casa!|Ruch, a nikogo nie ma w domu!
Something opened, and nobody is home!|Etwas ging auf, und niemand ist zu Hause!|فُتح شيء، ولا أحد في البيت!|¡Se ha abierto algo y no hay nadie en casa!|Quelque chose s’est ouvert, et personne à la maison !|Er ging iets open, en er is niemand thuis!|Si è aperto qualcosa, e non c’è nessuno in casa!|Coś się otworzyło, a nikogo nie ma w domu!
No answer for a day!|Seit einem Tag keine Antwort!|لا استجابة منذ يوم!|¡Un día sin responder!|Pas de réponse depuis un jour !|Al een dag geen reactie!|Nessuna risposta da un giorno!|Od doby brak odpowiedzi!
Too cold in here!|Zu kalt hier drin!|الجو بارد جدًا هنا!|¡Aquí hace demasiado frío!|Trop froid ici !|Te koud hier!|Troppo freddo qui!|Za zimno tutaj!
Time for medicine|Zeit für die Medizin|حان وقت الدواء|Hora de la medicina|C’est l’heure du médicament|Tijd voor je medicijn|È ora della medicina|Pora na lek
Feeding time|Fütterungszeit|حان وقت الإطعام|Hora de dar de comer|C’est l’heure de nourrir|Voertijd|È ora della pappa|Pora karmienia
Reminder|Erinnerung|تذكير|Recordatorio|Rappel|Herinnering|Promemoria|Przypomnienie
Not done yet|Noch nicht erledigt|لم يتم بعد|Aún sin hacer|Pas encore fait|Nog niet gedaan|Non ancora fatto|Jeszcze niezrobione
Nobody pressed “Done”|Niemand hat „Fertig“ gedrückt|لم يضغط أحد على «تم»|Nadie ha pulsado «Listo»|Personne n’a appuyé sur « Terminé »|Niemand drukte op “Klaar”|Nessuno ha premuto «Fatto»|Nikt nie nacisnął „Gotowe”
Up to {0} today|Heute bis {0}|حتى {0} اليوم|Hoy hasta {0}|Jusqu’à {0} aujourd’hui|Vandaag tot {0}|Oggi fino a {0}|Dziś do {0}
Take an umbrella!|Nimm einen Schirm mit!|خذوا مظلة معكم!|¡Llévate un paraguas!|Prends un parapluie !|Neem een paraplu mee!|Prendi un ombrello!|Weź parasol!
It will snow!|Es wird schneien!|سيتساقط الثلج!|¡Va a nevar!|Il va neiger !|Het gaat sneeuwen!|Nevicherà!|Będzie padał śnieg!
From: {0}|Von: {0}|من: {0}|De: {0}|De : {0}|Van: {0}|Da: {0}|Od: {0}
Done|Fertig|تم|Listo|Terminé|Klaar|Fatto|Gotowe
Today|Heute|اليوم|Hoy|Aujourd’hui|Vandaag|Oggi|Dzisiaj
24-hour clock|24-Stunden-Uhr|ساعة بنظام 24|Reloj de 24 horas|Horloge sur 24 heures|24-uursklok|Orologio a 24 ore|Zegar 24-godzinny
Alerts|Meldungen|التنبيهات|Avisos|Alertes|Meldingen|Avvisi|Alerty
Bunny|Häschen|أرنب|Conejito|Lapin|Konijntje|Coniglio|Króliczek
Cat|Katze|قطة|Gato|Chat|Kat|Gatto|Kot
Christmas|Weihnachten|عيد الميلاد المجيد|Navidad|Noël|Kerstmis|Natale|Boże Narodzenie
Cold and hot rooms|Kalte und heiße Räume|غرف باردة أو حارّة|Habitaciones frías y calientes|Pièces froides et chaudes|Koude en hete kamers|Stanze fredde e calde|Zimne i gorące pokoje
Dance to music|Zu Musik tanzen|أرقص على الموسيقى|Bailar con la música|Danser sur la musique|Dansen op muziek|Balla con la musica|Taniec do muzyki
Dino|Dino|ديناصور|Dino|Dino|Dino|Dino|Dino
Diwali|Diwali|ديوالي|Diwali|Diwali|Diwali|Diwali|Diwali
Doors and windows|Türen und Fenster|الأبواب والنوافذ|Puertas y ventanas|Portes et fenêtres|Deuren en ramen|Porte e finestre|Drzwi i okna
Dragon|Drache|تنين|Dragón|Dragon|Draak|Drago|Smok
Easter|Ostern|عيد الفصح|Pascua|Pâques|Pasen|Pasqua|Wielkanoc
Eid|Eid|العيد|Eid|Aïd|Eid|Eid|Eid
Feel the weather|Das Wetter spüren|أشعر بالطقس|Sentir el tiempo|Ressentir la météo|Het weer voelen|Senti il tempo|Odczuwanie pogody
Fluffy|Flauschi|فروي|Peludo|Peluche|Pluis|Batuffolo|Puszek
Fox|Fuchs|ثعلب|Zorro|Renard|Vos|Volpe|Lis
Fresh air|Frische Luft|الهواء النقي|Aire fresco|Air frais|Frisse lucht|Aria fresca|Świeże powietrze
Fridge and freezer|Kühl- und Gefrierschrank|الثلاجة والفريزر|Nevera y congelador|Frigo et congélateur|Koelkast en vriezer|Frigo e congelatore|Lodówka i zamrażarka
From|Von|من|Desde|De|Van|Dalle|Od
Greet who comes home|Begrüßen, wer nach Hause kommt|أرحّب بمن يعود إلى المنزل|Saludar a quien llega a casa|Accueillir ceux qui rentrent|Begroeten wie thuiskomt|Saluta chi torna a casa|Witanie, gdy ktoś wraca
Halloween|Halloween|هالوين|Halloween|Halloween|Halloween|Halloween|Halloween
Jelly|Wackelpudding|هلام|Gelatina|Gelée|Pudding|Gelatina|Galaretka
Language|Sprache|اللغة|Idioma|Langue|Taal|Lingua|Język
Lantern|Laterne|فانوس|Farol|Lanterne|Lantaarn|Lanterna|Latarenka
Less movement|Weniger Bewegung|حركة أقل|Menos movimiento|Moins de mouvement|Minder beweging|Meno movimento|Mniej ruchu
Look worried|Besorgt schauen|أبدو قلقًا|Mostrar preocupación|Montrer de l’inquiétude|Bezorgd kijken|Aria preoccupata|Zmartwiona mina
Low batteries|Leere Batterien|البطاريات الضعيفة|Baterías bajas|Piles faibles|Lege batterijen|Batterie scariche|Słabe baterie
Lunar New Year|Mondneujahr|رأس السنة القمرية|Año Nuevo lunar|Nouvel An lunaire|Chinees Nieuwjaar|Capodanno lunare|Księżycowy Nowy Rok
Messages between rooms|Nachrichten zwischen Räumen|رسائل بين الغرف|Mensajes entre habitaciones|Messages entre les pièces|Berichten tussen kamers|Messaggi tra le stanze|Wiadomości między pokojami
My character|Figur|شخصيتي|Mi personaje|Personnage|Mijn figuur|Personaggio|Moja postać
Mira|Mira|ميرا|Mira|Mira|Mira|Mira|Mira
Radio|Radio|الراديو|Radio|Radio|Radio|Radio|Radio
Detective|Detektiv|المحقّق|Detective|Détective|Detective|Detective|Detektyw
Three stones|Drei Steine|ثلاثة أحجار|Tres piedras|Trois pierres|Drie stenen|Tre pietre|Trzy kamienie
Suit of armour|Ritterrüstung|درع الفارس|Armadura|Armure|Harnas|Armatura|Zbroja
Cactus|Kaktus|صبّار|Cactus|Cactus|Cactus|Cactus|Kaktus
Espresso machine|Espressomaschine|آلة الإسبريسو|Cafetera exprés|Machine à expresso|Espressomachine|Macchina per espresso|Ekspres do kawy
New Year|Neujahr|رأس السنة|Año Nuevo|Nouvel An|Nieuwjaar|Capodanno|Nowy Rok
Nothing here yet|Hier ist noch nichts|لا شيء هنا بعد|Aquí aún no hay nada|Rien ici pour l’instant|Hier is nog niets|Qui non c’è ancora nulla|Nic tu jeszcze nie ma
Off|Aus|متوقف|Apagado|Désactivé|Uit|Spento|Wyłączone
On|An|يعمل|Activado|Activé|Aan|Sì|Włączone
On my phone|Am Handy|على هاتفي|En mi móvil|Sur mon téléphone|Op mijn telefoon|Sul mio telefono|Na telefonie
On this screen|Auf diesem Bildschirm|على هذه الشاشة|En esta pantalla|Sur cet écran|Op dit scherm|Su questo schermo|Na tym ekranie
On your phone, open Home Assistant and then Muzoo.|Öffne am Handy Home Assistant und dann Muzoo.|افتح Home Assistant على هاتفك، ثم Muzoo.|En el móvil, abre Home Assistant y luego Muzoo.|Sur ton téléphone, ouvre Home Assistant, puis Muzoo.|Open op je telefoon Home Assistant en dan Muzoo.|Sul telefono apri Home Assistant e poi Muzoo.|W telefonie otwórz Home Assistant, potem Muzoo.
Owl|Eule|بومة|Búho|Hibou|Uil|Gufo|Sowa
Panda|Panda|باندا|Panda|Panda|Panda|Panda|Panda
Astronaut|Astronaut|رائد الفضاء|Astronauta|Astronaute|Astronaut|Astronauta|Astronauta
Paper crane|Papierkranich|كركي ورقي|Grulla de papel|Grue en papier|Papieren kraanvogel|Gru di carta|Papierowy żuraw
Point your phone’s camera here to open all my settings.|Halte die Handykamera hierhin, dann öffnen sich alle Einstellungen.|وجّه كاميرا هاتفك إلى هنا لفتح كل إعداداتي.|Apunta aquí con la cámara del móvil para abrir todos mis ajustes.|Vise ce code avec ton téléphone pour ouvrir tous mes réglages.|Richt de camera van je telefoon hierop om al mijn instellingen te openen.|Inquadra il codice con il telefono per aprire tutte le mie impostazioni.|Skieruj tu aparat telefonu, aby otworzyć wszystkie ustawienia.
Prayer times|Gebetszeiten|مواقيت الصلاة|Horas de oración|Heures de prière|Gebedstijden|Orari di preghiera|Godziny modlitw
Puppy|Hündchen|جرو|Perrito|Chiot|Puppy|Cagnolino|Piesek
Quiet hours|Ruhezeit|ساعات الهدوء|Horas de silencio|Heures calmes|Stille uren|Ore di silenzio|Czas ciszy
Quiet now|Jetzt leise|هدوء الآن|Silencio ahora|Silence maintenant|Nu stil|Silenzio ora|Teraz cisza
Rain and open windows|Regen und offene Fenster|المطر والنوافذ المفتوحة|Lluvia y ventanas abiertas|Pluie et fenêtres ouvertes|Regen en open ramen|Pioggia e finestre aperte|Deszcz i otwarte okna
Ramadan|Ramadan|رمضان|Ramadán|Ramadan|Ramadan|Ramadan|Ramadan
Robot|Roboter|روبوت|Robot|Robot|Robot|Robot|Robot
Robot vacuum and mower|Saug- und Mähroboter|روبوت التنظيف وجز العشب|Robot aspirador y cortacésped|Robot aspirateur et tondeuse|Robotstofzuiger en robotmaaier|Robot aspirapolvere e tagliaerba|Robot sprzątający i koszący
Seasons|Feste|المواسم|Fiestas|Fêtes|Feestdagen|Feste|Święta
Settings|Einstellungen|الإعدادات|Ajustes|Réglages|Instellingen|Impostazioni|Ustawienia
Shadow|Schatten|ظِلّ|Sombra|Ombre|Schaduw|Ombra|Cień
Show what I say as text|Zeigen, was ich sage|إظهار كلامي مكتوبًا|Mostrar por escrito lo que digo|Afficher par écrit ce que je dis|Laat als tekst zien wat ik zeg|Mostra come testo ciò che dico|Pokazuj tekstem to, co mówię
Silent|Stumm|صامت|En silencio|Muet|Stil|Muto|Bez dźwięku
Sound|Ton|الصوت|Sonido|Son|Geluid|Suono|Dźwięk
Sounds only|Nur Klänge|نغمات فقط|Solo sonidos|Sons seulement|Alleen geluidjes|Solo suoni|Tylko dźwięki
Temperature beside the time|Temperatur neben der Uhrzeit|درجة الحرارة بجانب الوقت|Temperatura junto a la hora|Température à côté de l’heure|Temperatuur naast de tijd|Temperatura accanto all’ora|Temperatura obok godziny
To|Bis|إلى|Hasta|À|Tot|Alle|Do
To change them here, allow it first: on your phone, open Muzoo, then Screens.|Erlaube es zuerst: Öffne am Handy Muzoo, dann Bildschirme.|اسمح بذلك أولًا: افتح Muzoo على هاتفك، ثم الشاشات.|Primero permítelo: abre Muzoo en el móvil y ve a Pantallas.|Autorise-le d’abord : ouvre Muzoo sur ton téléphone, puis Écrans.|Sta het eerst toe: open Muzoo op je telefoon, dan Schermen.|Prima consentilo: apri Muzoo sul telefono, poi Schermi.|Najpierw na to pozwól: otwórz Muzoo w telefonie, potem Ekrany.
Visitors|Besuch|الزوار|Visitas|Visites|Bezoek|Visite|Goście
Voice|Stimme|صوت متكلم|Voz|Voix|Stem|Voce|Głos
Calendar reminders|Termine|تذكير بالمواعيد|Recordatorios del calendario|Rappels du calendrier|Agendaherinneringen|Promemoria del calendario|Przypomnienia z kalendarza
Chores and praise|Aufgaben und Lob|المهام والمديح|Tareas y elogios|Tâches et bravos|Klusjes en complimentjes|Faccende e complimenti|Obowiązki i pochwały
Good morning|Guten Morgen|صباح الخير|Buenos días|Bonjour|Goedemorgen|Buongiorno|Dzień dobry
Never|Nie|أبدًا|Nunca|Jamais|Nooit|Mai|Nigdy
At the start|Zum Beginn|عند البداية|Al empezar|Au début|Bij het begin|All’inizio|Na początku
10 min|10 Min.|10 دقائق|10 min|10 min|10 min.|10 min|10 min
30 min|30 Min.|30 دقيقة|30 min|30 min|30 min|30 min|30 min
1 hour|1 Stunde|ساعة|1 hora|1 heure|1 uur|1 ora|1 godzina
Remind us once a day|Einmal am Tag erinnern|ذكّرنا مرة في اليوم|Recuérdanoslo una vez al día|Nous le rappeler une fois par jour|Eén keer per dag herinneren|Ricordacelo una volta al giorno|Przypominaj raz dziennie
The evening before|Am Abend vorher|في مساء اليوم السابق|La tarde anterior|La veille au soir|De avond ervoor|La sera prima|Wieczorem dzień wcześniej
Remind us before it starts|Vorher erinnern|ذكّرنا قبل البداية|Avísanos antes de que empiece|Nous prévenir avant le début|Vooraf herinneren|Ricordacelo prima dell’inizio|Przypomnij przed rozpoczęciem
What is plugged in to {0}?|Was steckt in „{0}“?|ما الموصول بـ{0}؟|¿Qué hay enchufado en «{0}»?|Qu’est-ce qui est branché sur « {0} » ?|Wat zit er aan {0}?|Cosa è collegato a {0}?|Co jest podłączone do: {0}?
Something else|Etwas anderes|شيء آخر|Otra cosa|Autre chose|Iets anders|Altro|Coś innego
Weather|Wetter|الطقس|Tiempo|Météo|Weer|Meteo|Pogoda
Next prayer beside the time|Nächstes Gebet neben der Uhrzeit|الصلاة القادمة بجانب الوقت|Próxima oración junto a la hora|Prochaine prière à côté de l’heure|Volgend gebed naast de tijd|Prossima preghiera accanto all’ora|Następna modlitwa obok godziny
How to play with me|So spielst du mit mir|كيف تلعبون معي|Cómo jugar conmigo|Comment jouer avec moi|Zo speel je met mij|Come giocare con me|Jak się ze mną bawić
Volume|Lautstärke|مستوى الصوت|Volumen|Volume|Volume|Volume|Głośność
Weather on the screen|Wetter auf dem Bildschirm|الطقس على الشاشة|El tiempo en la pantalla|La météo à l’écran|Weer op het scherm|Il tempo sullo schermo|Pogoda na ekranie
Welcome home|Willkommen zu Hause|الترحيب بالعودة|Bienvenida a casa|Bienvenue à la maison|Welkom thuis|Bentornati a casa|Witaj w domu
What I do|Was ich mache|ماذا أفعل|Lo que hago|Ce que je fais|Wat ik doe|Cosa faccio|Co robię
{0} is on the way!|{0} ist unterwegs!|{0} في الطريق!|¡{0} está en camino!|{0} arrive !|{0} is onderweg!|{0} sta arrivando!|{0} już w drodze!
Yay! Your order is on its way!|Juhu! Deine Bestellung ist unterwegs!|ياي! طلبكم في الطريق!|¡Yupi! ¡Tu pedido está en camino!|Youpi ! Ta commande est en route !|Joepie! Je bestelling is onderweg!|Evviva! Il tuo ordine è in viaggio!|Hurra! Twoje zamówienie jest w drodze!
Ooh! Your order comes today!|Oh! Deine Bestellung kommt heute!|أوه! طلبكم سيصل اليوم!|¡Oh! ¡Tu pedido llega hoy!|Oh ! Ta commande arrive aujourd’hui !|Oeh! Je bestelling komt vandaag!|Ooh! Il tuo ordine arriva oggi!|Ooo! Twoje zamówienie będzie dzisiaj!
Your order is here! Open it, open it!|Deine Bestellung ist da! Mach auf, mach auf!|وصل طلبكم! افتحوه، افتحوه!|¡Ya llegó tu pedido! ¡Ábrelo, ábrelo!|Ta commande est là ! Ouvre-la, ouvre-la !|Je bestelling is er! Maak open, maak open!|Il tuo ordine è arrivato! Aprilo, aprilo!|Twoje zamówienie już jest! Otwórz, otwórz!
Oh no… something is wrong with your order.|Oh nein… mit deiner Bestellung stimmt etwas nicht.|أوه لا… هناك مشكلة في طلبكم.|Oh, no… algo va mal con tu pedido.|Oh non… il y a un souci avec ta commande.|O nee… er is iets mis met je bestelling.|Oh no… c’è un problema con il tuo ordine.|O nie… coś jest nie tak z twoim zamówieniem.
It’s on its way!|Es ist unterwegs!|إنه في الطريق!|¡Ya está en camino!|C’est en route !|Het is onderweg!|È in viaggio!|Już w drodze!
Out for delivery!|Kommt heute!|خرج للتوصيل!|¡En reparto!|En cours de livraison !|Wordt bezorgd!|In consegna!|W doręczeniu!
Ready to be picked up!|Bereit zum Abholen!|جاهز للاستلام!|¡Listo para recoger!|Prêt à être retiré !|Klaar om op te halen!|Pronto per il ritiro!|Gotowe do odbioru!
Your order is here!|Deine Bestellung ist da!|وصل طلبكم!|¡Tu pedido ha llegado!|Ta commande est là !|Je bestelling is er!|Il tuo ordine è qui!|Zamówienie już jest!
Trouble with an order!|Problem mit einer Bestellung!|مشكلة في أحد الطلبات!|¡Problema con un pedido!|Souci avec une commande !|Probleem met een bestelling!|Problema con un ordine!|Problem z zamówieniem!
An order|Eine Bestellung|طلب|Un pedido|Une commande|Een bestelling|Un ordine|Zamówienie
Coming today|Kommt heute|يصل اليوم|Llega hoy|Arrive aujourd’hui|Komt vandaag|Arriva oggi|Będzie dzisiaj
Coming tomorrow|Kommt morgen|يصل غدًا|Llega mañana|Arrive demain|Komt morgen|Arriva domani|Będzie jutro
Ordered|Bestellt|تم الطلب|Pedido hecho|Commandé|Besteld|Ordinato|Zamówione
On its way|Unterwegs|في الطريق|En camino|En route|Onderweg|In viaggio|W drodze
Out for delivery|In Zustellung|خرج للتوصيل|En reparto|En cours de livraison|Wordt bezorgd|In consegna|W doręczeniu
Ready to be picked up|Bereit zum Abholen|جاهز للاستلام|Listo para recoger|Prêt à être retiré|Klaar om op te halen|Pronto per il ritiro|Gotowe do odbioru
Delivered|Zugestellt|تم التوصيل|Entregado|Livré|Bezorgd|Consegnato|Doręczone
Problem|Problem|مشكلة|Problema|Problème|Probleem|Problema|Problem
Deliveries|Lieferungen|الطلبات|Pedidos|Livraisons|Bestellingen|Consegne|Przesyłki
Say what is inside|Sagen, was drin ist|ذكر ما بداخل الطلب|Decir qué hay dentro|Dire ce qu’il y a dedans|Zeggen wat erin zit|Dire cosa c’è dentro|Mówić, co jest w środku
A new version of me is here. To finish, Home Assistant has to restart once. You choose when.|Eine neue Version von mir ist da. Zum Abschluss muss Home Assistant einmal neu starten. Du entscheidest, wann.|وصل إصدار جديد مني. لإكماله يحتاج Home Assistant إلى إعادة تشغيل مرة واحدة. أنتم تختارون الوقت.|Ha llegado una versión nueva de mí. Para terminar, Home Assistant tiene que reiniciarse una vez. Tú eliges cuándo.|Une nouvelle version de moi est là. Pour finir, Home Assistant doit redémarrer une fois. Tu choisis quand.|Er is een nieuwe versie van mij. Om af te ronden moet Home Assistant één keer opnieuw starten. Jij kiest wanneer.|È arrivata una mia nuova versione. Per finire, Home Assistant deve riavviarsi una volta. Scegli tu quando.|Jest moja nowa wersja. Aby dokończyć, Home Assistant musi raz uruchomić się ponownie. Ty wybierasz kiedy.
Choose when|Zeitpunkt wählen|اختيار الوقت|Elegir cuándo|Choisir quand|Kies wanneer|Scegli quando|Wybierz kiedy
Nothing on its way|Nichts unterwegs|لا شيء في الطريق|Nada en camino|Rien en route|Niets onderweg|Niente in viaggio|Nic nie jest w drodze
"""
ALL = {row.split("|")[0]: row.split("|") for row in ROWS.strip().split("\n")}


# the large words of each alert, for messages on a phone
HEADS = {"door": "Door still open!", "battery": "Low battery!", "smoke": "Smoke detected!", "leak": "Water leak!", "washer": "Laundry is done!", "camera": "Who’s there?", "welcome": "Welcome home!",
         "stuck": "The robot is stuck!", "warm": "Too warm in here!", "air": "Time for fresh air!", "raining": "Rain! Window open!", "left": "You forgot something!", "sent": "It’s on its way!", "coming": "Out for delivery!", "parcel": "Your order is here!", "mishap": "Trouble with an order!", "relief": "All good now!", "night": "Good night"}


def say(lang: str, text: str, *values) -> str:
    """Give the text in this language. Anything unknown, such as a name, stays as it is."""
    at = LANGS.index(lang) if lang in LANGS else 0
    text = ALL.get(text, (text,) * len(LANGS))[at]
    for i, value in enumerate(values):
        text = text.replace(f"{{{i}}}", str(value))
    return text
