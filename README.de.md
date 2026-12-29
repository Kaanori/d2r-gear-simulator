# D2R Gear Simulator

[English](README.md) · **Deutsch**

Lokaler Ausrüstungsvergleich für **Diablo II: Resurrected** mit englischer und deutscher Oberfläche. Wähle beim Start das ungemoddete Spiel oder eine installierte Mod wie [ReimaginedKaan5x](https://github.com/Kaanori/reimagined-kaan5x). Ausrüstung, Charakterwerte, Skillbalken und die Vorschau eines Itemwechsels stehen gemeinsam im Fenster.

Das Programm liest Tabellen und Grafiken aus deiner eigenen Installation. Es startet das Spiel nicht, schreibt keine Spielstände und benötigt für die Simulation keinen Server. Im Repository liegen weder Spieldaten noch Charakterdateien.

![Figurenübersicht mit Pfeilen zum Laden einer Figur, zur Buildwahl, zur Ausrüstung, zu den Skillstufen und Kampfwerten](docs/start.png)

[Zur bebilderten Anleitung](#anleitung-in-bildern) · [Zum Download](https://github.com/Kaanori/d2r-gear-simulator/archive/refs/heads/main.zip)

## Start

Die öffentliche Version startet auf Englisch. Für Deutsch öffne im entpackten Ordner ein Terminal und nutze unter Windows in der Eingabeaufforderung `start.bat --lang de` oder unter Linux `sh start.sh --lang de`. Alternativ kannst du die Umgebungsvariable `D2R_LANG=de` setzen.

1. Lade das [ZIP der aktuellen Version](https://github.com/Kaanori/d2r-gear-simulator/archive/refs/heads/main.zip) herunter und entpacke es.
2. Installiere Python ab 3.10 mit Unterstützung für virtuelle Umgebungen. Für den optionalen Spielstandimport benötigst du außerdem Node.js mit npm.
3. Starte unter Windows **start.bat** mit installiertem Python-Launcher `py`. Unter Linux öffne im entpackten Ordner ein Terminal und führe `sh start.sh` aus. Beim ersten Start werden die benötigten Pakete über das Internet installiert.
4. Wähle den Installationsordner von Diablo II Resurrected, in dem das Verzeichnis `data` liegt. Wähle danach **Vanilla** oder eine Mod. Für einen abweichenden Pfad nutze **Anderer Mod-Ordner** und wähle den Ordner mit `data/global/excel`.

### Alternative mit eigener Python-Umgebung

```sh
python -m pip install -r requirements.txt
npm ci --ignore-scripts
python figur.py --lang de
```

Der npm-Schritt ist nur zum Lesen von Spielständen nötig. Ohne Pfadauswahl startet das Programm auch direkt mit diesen Argumenten. Ersetze die Beispielpfade durch deine eigenen.

```sh
python figur.py --lang de --game "/Pfad/Diablo II Resurrected"
python figur.py --lang de --game "/Pfad/Diablo II Resurrected" --mod "/Pfad/Mods/ReimaginedKaan5x"
python planner.py --game "/Pfad/Diablo II Resurrected" --report
```

## Klasse und Fertigkeit auswählen

Über der Ausrüstung wählst du **Amazone, Zauberin, Nekromant, Paladin, Barbar, Druide, Assassine oder Warlock**. Für eine Zauberin wählst du oben im Build-Menü **Freie Skillwahl** statt eines Nova-Profils. Wähle neben der Klasse eine Fertigkeit, passe bei Bedarf die **Gewichtung** an und klicke auf **Beste Ausrüstung simulieren**.

![Klasse und Skill wählen, Gewichte einstellen, Ausrüstung suchen und Skillstufen vergleichen](docs/classes.png)

Die Theoriefigur auf Stufe 90 erhält im freien Modus Punkte im Hauptskill und dessen Voraussetzungen. Eine andere Skillwahl verteilt diese Punkte neu. Bei Spielstandkopien gelten die gespeicherte Klasse, die Attribute und die erlernten Skills. **Zur Theorie** verlässt den Spielstandvergleich. Ein Klassenwechsel setzt Gewichtung und Ausrüstung zurück.

### Schaden, Diener und Doppelbewaffnung

In der freien Skillwahl zeigt **Schadensdetails und Gegner** die Werte der angelegten Ausrüstung und der Vorschau über zehn Sekunden. Gegnerresistenz, Trefferchance für Waffen und Diener sowie aktive Diener pro Typ sind einstellbar. Voreingestellt sind 50 % Resistenz, 100 % Trefferchance und die maximale Dienerzahl. Das kann den realen Schaden überschätzen. Die Suche verwendet dieselben Einstellungen.

- **Diener** beginnen bereits beschworen in Reichweite. Das Modell nutzt lokale Obergrenzen, Skillstufen, unterstützte Beherrschungs- und Synergieformeln, Angriffsanimationen und KI-Pausen. Es schätzt Grundangriffe von Skeletten, Magiern, Ton-, Blut- und Feuergolems, Wölfen, Bären, Raben, Walküre und drei Warlock-Dämonen. **Weitere erlernte Diener mitzählen** wählt zuerst den aktiven Typ und dann einen erlernten Typ je übriger Dienergruppe. Für Magier zählt der Mittelwert direkter Geschosse. Giftschaden über Zeit, Laufwege, Dienerverluste, KI-Sonderangriffe, vererbte Ausrüstung und kombinierte Auren fehlen.
- **Doppelbewaffnung** nutzt Waffe und **Schild / Zweitwaffe**. Barbaren können passende Einhandwaffen und beidhändig führbare Schwerter kombinieren, Assassinen zwei Klauen. Probiere Raserei, Doppelschwung, Doppelwurf, Wirbelwind oder Drachenklaue. Der Dialog zeigt Schaden und DPS pro Hand. Zweimal derselbe Kataloggegenstand setzt zwei Exemplare voraus. Importierte Einzelstücke lassen sich nicht verdoppeln. Ein Warlock kann neben einer Zweihandwaffe ein Grimoire behalten.
- **Zeitberechnung** berücksichtigt Zauberstufen der Klasse, verfügbare Waffenanimationen, Manakosten, Abklingzeiten und eigene Angriffsfolgen. Raserei gilt als voll aufgeladen, Wirbelwind als dauerhafter Kontakt. Fallenaufbau, Mehrfachtreffer, Projektilkontakte und Gestaltwechsel bleiben Näherungen. Gruppen setzen erreichbare Ziele voraus. **Teilmodell** markiert bekannte Näherungen oder fehlende Daten. Bei Skills mit **Stufe** vergleicht die Suche Skillstufe und Überleben ohne DPS-Schätzung.
- **Suche** prüft Klasse, Stufe und Grundattribute. Zwei Durchläufe mit einzelnen Wechseln können bessere Kombinationen übersehen. Munition gilt als vorhanden. Nova-Vorlagen und Kommandozeilenplaner behalten ihre bisherigen Modelle.

![Drachenklaue mit zwei Klauen und Knopf für die Schadensdetails](docs/dual.png)

Grundlagen sind die [Zaubergeschwindigkeiten](https://d2r.guide/) und [Formeln zur Angriffsgeschwindigkeit](https://d2r-tools.com/ias/calculations). Die [Skelettreferenz](https://theamazonbasin.com/wiki/index.php/Raise_Skeleton) beschreibt die klassischen Regeln. Die lokalen Kaan5x-Tabellen ändern Skelettschaden, Anzahl und Angriffspausen.

## Anleitung in Bildern

Die sechs Screenshots zeigen die Theoriefigur NovaOrb auf Stufe 90 mit ReimaginedKaan5x. Klicke auf ein Bild, um es zu vergrößern.

### 1. Figur und Ziel wählen

Die Übersicht ganz oben zeigt die wichtigsten Bedienelemente. Wähle **NovaOrb** oder **NovaES** und anschließend **Einzelziel** oder **Gruppe**. Für eine eigene Figur öffnest du über **Spielstand öffnen** eine lokale Kopie einer D2R-Datei im Format `.d2s`, Version 105. Wähle zuvor die passende Datenquelle. Die App liest Grundwerte, Skillpunkte und die Ausrüstung des ersten Waffensatzes. Sie übergibt die Kopie ausschließlich an den lokalen Node-Prozess. Verwende nur vertrauenswürdige Dateien.

### 2. Einen Helm vergleichen

Klicke links auf den Helm und gib rechts **Griffon's** ein. Wähle **Griffon's Eye** aus. Links zeigen die farbigen Balken deine vergebenen Punkte und die hellen Abschnitte die Ausrüstungsboni. Der Pfeil zeigt den Wechsel von der bisherigen Stufe zur Vorschau.

![Helm suchen und die Vorschau von Skillstufen und Schaden vor dem Anlegen lesen](docs/vergleich.png)

**Warum sinkt der Schaden trotz höherer Zauberrate?** Mit dem Wechsel fehlt ein Teil von Tal Rashas Set. Nova fällt von Stufe 31 auf 29. Die Zauberrate steigt von 105 auf 130 %, bleibt aber bei acht Bildern pro Zauber. Der berechnete Schaden sinkt um 3.979,71 pro Sekunde. Erst **Im Simulator anlegen** übernimmt den Wechsel für diese Sitzung. Für das folgende Beispiel bleibt der Helm in der Vorschau.

### 3. Fertigkeiten gewichten

Öffne **Gewichtung**. Setze **Schaden / s** auf 1 und **Nova** auf 500. Eine zusätzliche Nova-Stufe bringt damit 500 Punkte für die Auswahl. Mit **Überleben hat Vorrang** bevorzugt die Suche zunächst Sets, mit denen die Figur die zehn Sekunden übersteht.

![Gewichtung von Nova und Schaden pro Sekunde sowie Vorrang für Überleben](docs/gewichtung.png)

Du kannst die Werte direkt übernehmen oder vorher im zweiten Reiter noch Ausrüstungsboni einstellen.

### 4. Waffen- und Ausrüstungsboni auswählen

Wechsle zu **Waffen- und Ausrüstungsboni** und suche nach **Blitz**. In der Zeile **Blitzresistenz des Gegners senken** stehen 30 % für das angelegte Set und 20 % für die Vorschau. Bei 40 Punkten je Prozentpunkt verliert der Helmwechsel in dieser Zeile 400 Wertungspunkte. Negative Gewichte sind ebenfalls möglich. Klicke auf **Gewichtung übernehmen**.

![Filter für Blitzboni mit den Spalten Angelegt, Vorschau und Punkte je Einheit](docs/boni.png)

### 5. Ausrüstung suchen und Ergebnis lesen

Klicke auf **Beste Ausrüstung simulieren**. Die Suche prüft theoretisch mögliche Gegenstände, unabhängig von deinem Besitz. Sie ist heuristisch und garantiert kein globales Optimum. Unten steht der Vergleich mit deiner bisherigen Ausrüstung.

![Vorschlag mit Schaltflächen für Gewichtung, Suche und Zurücksetzen sowie Ergebniszeile](docs/ergebnis.png)

Im Beispiel steigt der Schaden von **9.986 auf 26.208,78 pro Sekunde**. Das Restleben sinkt von **978,5 auf 41,5**. Für mehr Reserve erhöhe das Gewicht von **Restleben** und starte die Suche erneut. **Zurücksetzen** stellt die Ausgangsausrüstung wieder her. Dein Spielstand bleibt unverändert.

### 6. Fundorte und Dropchancen

Wähle einen Gegenstand und klicke rechts direkt über **Im Simulator anlegen** auf **Fundorte und Dropchancen**. Oben siehst du, wie viel Magic Find (MF) jedes Item und die aktiven Setboni beitragen. Gib MF von Charms oder weiteren Quellen unter **Zusätzliches MF** ein. Der Wert gilt für beide Ausrüstungen und wird beim Laden einer Figur gelöscht. Die Spalte **0 MF** bleibt unverändert.

![Gegner und Gebiete für Griffon’s Eye mit Dropchancen ohne MF, mit aktueller Ausrüstung und in der Vorschau](docs/drops.png)

Mit ReimaginedKaan5x liefert die Beispielrüstung 100 % MF, der Gürtel 40 % und die Setboni 125 %. Für **Griffon’s Eye** bei Baal auf Hölle steigt die geschätzte Chance pro Kill von **0,0004195 % auf 0,00095643 %**. Das entspricht einem relativen Plus von rund 128 %. Der Helmwechsel selbst bringt hier kein weiteres MF. Bei der Harlekinskrone steigt die Vorschau dagegen auf 315 % MF. Die Angabe „1 zu 104.555“ ist ein Durchschnitt über viele Versuche, keine Garantie.

Bei Runenwörtern wählst du oben eine Rune oder die Basis. Für Basen zählt jede Qualität und Sockelzahl. Bei gespeicherten seltenen oder magischen Items gilt die Chance nur für die Basis. Die Gewichtung der Suche verändert keine Dropchance.

Die Schätzung berücksichtigt 13 ausgewählte Gegner auf Normal, Alptraum und Hölle bei wiederholten Solo-Kills. Sie nutzt lokale Drop-Tabellen, bis zu sechs Gegenstände, Qualitätswürfe und die Seltenheit konkurrierender Items. Die [Grundlagen der Gegenstandserzeugung](https://diablo2.diablowiki.net/Item_Generation_Tutorial) erklären den abnehmenden Nutzen von MF. Die Berechnung setzt voraus, dass das Unique noch verfügbar ist. Terrorzonen, besondere Quest- und Saisonbedingungen, weitere Spieler, individuelle Mod-Skripte und abweichende Monsterstandorte werden nicht simuliert. Ein fehlender Treffer schließt andere Quellen nicht aus.

## Unterstützung und Grenzen

| Bereich | Stand |
| --- | --- |
| Vanilla | Katalog, Oberfläche und Suche mit lokalem Steam-Archiv unter Linux getestet. Eigene Regeln für Beherrschung, Synergien, Energieschild, Attribute und Warmth. |
| ReimaginedKaan5x | Zusätzlich mit einer gespeicherten Zauberin und dem Import von getragenen Items und Sockeln getestet. |
| Andere Mods | Lose Tabellen im üblichen Ordneraufbau können die Basistabellen überschreiben. Abweichende Formeln, Klassen, Rezepte und Dateiformate können inkompatibel sein. |
| Installation | Unterstützt statische Archive mit `data/.build.config` und passenden `.data`-Dateien oder bereits lokal verfügbare lose Tabellen in `data/global/excel`. Ohne lokale Grafiken gibt es eine vereinfachte Anzeige. Andere Archivformate und gepackte Moddateien werden nicht direkt gelesen. |
| Plattformen | Linux getestet. Windows-Startskript enthalten, Windows und Battle.net nicht verifiziert. |
| Simulation | Ausrüstungs- und Skillvergleich für alle acht Klassen. NovaOrb und NovaES nutzen ihr eigenes Kampfmodell. |

Die Simulation nimmt zehn Sekunden, 25 Bilder/s, einen oder sechs Gegner mit 50 % Resistenz und 80 eingehenden Blitzschaden/s an. Sie schätzt die Trefferzahl der Frostsphäre. Eigene Widerstände beginnen bei −70. Die Schadenswerte sind Modellrechnungen. Söldner, Charms, Zweitwaffen, zufällige Fertigkeiten, Sonderaffixe und ausgelöste Effekte sind nicht vollständig berechnet. Auren und Auslöser lassen sich als Auswahlkriterien gewichten. Der theoretische Vergleich verwendet jeweils den ersten Tabellenwert. Automatische Rezeptketten im Kommandozeilenplaner sind auf die unterstützten Kaan5x-Rezepte beschränkt.

## Tests

`python -m unittest -v` führt die Tests aus. Für lokale Integrationstests setze `D2R_GAME` auf den Spielordner. Setze optional `D2R_MOD` auf den Mod-Ordner und `D2R_COPY` auf eine passende Spielstandkopie. Ohne diese Angaben werden die betreffenden Tests übersprungen.

Die Oberfläche nutzt PyQt6. Der optionale Spielstandimport verwendet [@d2runewizard/d2s](https://www.npmjs.com/package/@d2runewizard/d2s) mit einer lokalen Anpassung für Fundortdaten. Dies ist ein unabhängiges Fanprojekt.
