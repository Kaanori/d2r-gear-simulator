# D2R Gear Simulator

Lokaler Ausrüstungsvergleich für **Diablo II: Resurrected** mit deutscher Oberfläche. Wähle beim Start das ungemoddete Spiel oder eine installierte Mod wie [ReimaginedKaan5x](https://github.com/Kaanori/reimagined-kaan5x). Ausrüstung, Charakterwerte, Skillbalken und die Vorschau eines Itemwechsels stehen gemeinsam im Fenster.

Das Programm liest Tabellen und Grafiken aus deiner eigenen Installation. Es startet das Spiel nicht, schreibt keine Spielstände und benötigt für die Simulation keinen Server. Im Repository liegen weder Spieldaten noch Charakterdateien.

## Start

1. Lade das [ZIP der aktuellen Version](https://github.com/Kaanori/d2r-gear-simulator/archive/refs/heads/main.zip) herunter und entpacke es.
2. Installiere Python ab 3.10 mit Unterstützung für virtuelle Umgebungen. Für den optionalen Spielstandimport benötigst du außerdem Node.js mit npm.
3. Starte unter Windows **start.bat** mit installiertem Python-Launcher `py`. Unter Linux öffne im entpackten Ordner ein Terminal und führe `sh start.sh` aus. Beim ersten Start werden die benötigten Pakete über das Internet installiert.
4. Wähle den Installationsordner von Diablo II Resurrected, in dem das Verzeichnis `data` liegt. Wähle danach **Vanilla** oder eine Mod. Für einen abweichenden Pfad nutze **Anderer Mod-Ordner** und wähle den Ordner mit `data/global/excel`.

### Alternative mit eigener Python-Umgebung

```sh
python -m pip install -r requirements.txt
npm ci --ignore-scripts
python figur.py
```

Der npm-Schritt ist nur zum Lesen von Spielständen nötig. Ohne Pfadauswahl startet das Programm auch direkt mit diesen Argumenten. Ersetze die Beispielpfade durch deine eigenen.

```sh
python figur.py --game "/Pfad/Diablo II Resurrected"
python figur.py --game "/Pfad/Diablo II Resurrected" --mod "/Pfad/Mods/ReimaginedKaan5x"
python planner.py --game "/Pfad/Diablo II Resurrected" --report
```

## Ausrüstung vergleichen

- Klicke einen der zehn Plätze an. Suche nach Name, Basis, Rune oder ID. Die Charaktertafel zeigt die Vorschau. Unter den bisherigen Kampfwerten erscheint die Differenz.
- Farbige Abschnitte der Skillbalken zeigen vergebene Punkte, helle Abschnitte die Ausrüstungsboni. Der Pfeil zeigt den Wechsel vom bisherigen zum neuen Wert.
- **Im Simulator anlegen** übernimmt den gewählten Gegenstand für diese Sitzung. **Zurücksetzen** stellt die Ausgangsausrüstung wieder her.
- **Gewichtung** erlaubt eigene Prioritäten für Attribute, Skillstufen, Waffen- und Ausrüstungsboni. Bei einem Gewicht von 1 für Schaden/s und 5 für Angriffsgeschwindigkeit bringt ein Bonus von 20 % Angriffsgeschwindigkeit 100 Wertungspunkte. Negative Gewichte sind für Itemboni möglich.
- **Beste Ausrüstung simulieren** sucht eine Kombination im theoretischen Katalog. Standardmäßig zählt zuerst das Überleben im Modell und dann der Schaden pro Sekunde. Die Vorauswahl ist heuristisch. Sie garantiert kein globales Optimum und prüft nicht, ob du die Gegenstände besitzt.
- **Spielstand öffnen** liest eine lokale Kopie einer D2R-Datei im Format `.d2s`, Version 105. Wähle zuvor die passende Datenquelle. Eingelesen werden Grundwerte, Skillpunkte und die Ausrüstung des ersten Waffensatzes. Das Programm übergibt die Kopie ausschließlich an den lokalen Node-Prozess. Verwende nur vertrauenswürdige Dateien.

## Unterstützung und Grenzen

| Bereich | Stand |
| --- | --- |
| Vanilla | Katalog, Oberfläche und Suche mit lokalem Steam-Archiv unter Linux getestet. Eigene Regeln für Beherrschung, Synergien, Energieschild, Attribute und Warmth. |
| ReimaginedKaan5x | Zusätzlich mit einer gespeicherten Zauberin und dem Import von getragenen Items und Sockeln getestet. |
| Andere Mods | Lose Tabellen im üblichen Ordneraufbau können die Basistabellen überschreiben. Abweichende Formeln, Klassen, Rezepte und Dateiformate können inkompatibel sein. |
| Installation | Unterstützt statische Archive mit `data/.build.config` und passenden `.data`-Dateien oder bereits lokal verfügbare lose Tabellen in `data/global/excel`. Ohne lokale Grafiken gibt es eine vereinfachte Anzeige. Andere Archivformate und gepackte Moddateien werden nicht direkt gelesen. |
| Plattformen | Linux getestet. Windows-Startskript enthalten, Windows und Battle.net nicht verifiziert. |
| Simulation | Zauberin mit Nova, Frostsphäre oder Energieschild, Einhandwaffe und Schild. Theorieprofile auf Stufe 90. Andere Klassen haben eine Leseansicht. |

Die Simulation nimmt zehn Sekunden, 25 Bilder/s, einen oder sechs Gegner mit 50 % Resistenz und 80 eingehenden Blitzschaden/s an. Sie schätzt die Trefferzahl der Frostsphäre. Eigene Widerstände beginnen bei −70. Die Schadenswerte sind Modellrechnungen. Söldner, Charms, Zweitwaffen, zufällige Fertigkeiten, Sonderaffixe und ausgelöste Effekte sind nicht vollständig berechnet. Auren und Auslöser lassen sich als Auswahlkriterien gewichten. Der theoretische Vergleich verwendet jeweils den ersten Tabellenwert. Automatische Rezeptketten im Kommandozeilenplaner sind auf die unterstützten Kaan5x-Rezepte beschränkt.

## Tests

`python -m unittest -v` führt die Tests aus. Für lokale Integrationstests setze `D2R_GAME` auf den Spielordner. Setze optional `D2R_MOD` auf den Mod-Ordner und `D2R_COPY` auf eine passende Spielstandkopie. Ohne diese Angaben werden die betreffenden Tests übersprungen.

Die Oberfläche nutzt PyQt6. Der optionale Spielstandimport verwendet [@d2runewizard/d2s](https://www.npmjs.com/package/@d2runewizard/d2s) mit einer lokalen Anpassung für Fundortdaten. Dies ist ein unabhängiges Fanprojekt.
