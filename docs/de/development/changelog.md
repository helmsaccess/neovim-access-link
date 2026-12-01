# Changelog

Dieses Changelog fasst abgeschlossene Änderungen nach Produktversion zusammen.
Die [detaillierte Historie](changelog-history.md) bewahrt frühere Entwicklungs-
und Testbuild-Einträge bis zum 5. August 2026.

## Unveröffentlicht

### Behoben

- Der Tag-Workflow lädt beide Archive anhand der ID hoch, die GitHub beim Anlegen des
  Entwurfs liefert, und prüft ihre SHA-256-Prüfsummen, selbst wenn der Entwurf noch in
  der Release-Liste fehlt.

## [1.0.0-beta.1] - 2026-12-01

### Geändert

- F12 merkt sich die geprüfte Terminalzuordnung automatisch für die laufende
  NVDA- und Windows-Terminal-Sitzung. Die frühere Rückfrage und die Einstellung
  dazu entfallen. Der bestehende Befehl zum Vergessen löst die Zuordnung vorzeitig.
  Ein Wechsel der Anbieter-ID desselben Panes erhält die Zuordnung.
- Die NVDA-Integration verwendet die aktuellen Braille-APIs und behält den
  Kompatibilitätspfad für NVDA 2026.1. Das Manifest führt 2026.3.1 als zuletzt
  getestet auf und enthält die lokalisierten Änderungen seit dem GitHub-Release 0.98.0.
- Die Laufzeiten von NVDA und Neovim trennen Verbindung, Eingabe, Ausgabe und
  verzögerte Arbeit klar. Die öffentlichen Neovim-Ereignisse und -Operationen
  bleiben kompatibel.

### Behoben

- Das Ende einer entfernten Neovim-Sitzung löst über eine noch laufende SSH-Bridge
  keine wiederholten Verbindungsmeldungen mehr aus. Außerhalb der aktiven Sitzung
  übernimmt NVDA wieder die native Terminalausgabe. Neuverbindungen verwerfen
  veraltete Oberflächen-, Dialog- und Diagnoseereignisse.
- RPC-Verbindungsaufbau, Lesevorgänge und Protokolldaten sind begrenzt.
  Ungültige Nachrichten geben die Bedienung an NVDA und das Terminal zurück.
  Nicht mehr benötigte SSH-Prozesse und ausstehende Arbeit werden beendet.
- Lazy buchstabiert bei der Navigation kein zusätzliches Zeichen mehr, wenn
  eine Neuzeichnung die Cursorspalte wiederherstellt. Die geführten Python-Tests
  warten auf die vorgesehenen Ruff- und Pyright-Ergebnisse. Der geführte
  Quickfix-Test fokussiert den ersten Treffer.

### Build und Prüfung

- Die geführte Windows-Suite unterstützt Hyper-V mit einem Gastprotokoll
  über PowerShell Direct und PCM-Aufnahmen über VB-CABLE im Gast.
- Die Windows-Entwicklung verwendet einen sauberen lokalen Checkout.
  Windows- und Linux-Builds teilen einen isolierten SCons-Build,
  geprüfte NVDA-Manifestvorlagen und prüfsummengesichertes Pandoc für die
  installierte Dokumentation.
- Automatisierte Prüfungen decken Paketmetadaten, echte Neovim-Eingaben und
  Transporte, Windows-Terminal-Zuordnung und Fokus sowie alle 18 geführten
  Fälle in einem isolierten Windows-Gast ab. Sprache, Töne und Braille werden
  an ihrer digitalen Ausgabe geprüft.
- Nach dem Push eines annotierten Release-Tags baut GitHub Actions beide
  Dateien und prüft ihren SHA-256 im unveröffentlichten Entwurf. Die
  Veröffentlichung des Entwurfs erfordert eine eigene Freigabe.
- Add-on und Benutzerkomponenten teilen den Kopierpfad für die Neovim-Ressourcen
  und den reproduzierbaren ZIP-Bau. Der Einzelbefehl erzeugt dasselbe
  Linux-Archiv, das im Add-on steckt.

## 0.98.0

- Legt den offiziellen Pandoc-3.1.11.1-Binärbuild für den lokalen Referenz- und
  CI-Dokumentationsbuild fest. CI prüft das Archiv per SHA-256; das Buildskript
  lehnt abweichend paketierte Builds derselben Version ab, damit sie die
  eingecheckte installierte HTML-Hilfe nicht unterschiedlich erzeugen.
- Belegt den kontextbezogenen Aktivierungsbefehl standardmäßig mit
  `NVDA+Alt+N`. Die Geste bleibt im NVDA-Tastenbefehldialog änderbar und wird
  außerhalb eines passenden fokussierten Windows-Terminal-Controls wie bisher
  durchgereicht.
- Macht Neovims eingebauten `:Tutor` gezielt zugänglicher, ohne eine eigene
  Tutorial-Logik einzuführen. Ab Neovim 0.12 liefern eindeutig erkannte native
  Tutor-Extmarks lokalisierte Meldungen bei einer geänderten Bewertung, die
  Bewertung beim erneuten Lesen der Zeile und dauerhafte, nicht routbare
  Braillemarker. Andere Buffer und Extmarks bleiben unberührt. Ungültige
  Übergänge werden vor dem kanonischen Zustand verworfen; das gilt auch für
  strukturwidrige JSON-Werte.
  Vorhandene Braille-Routing- und Quellzuordnungen bleiben erhalten. Unter
  Neovim 0.10 ist der Tutor-Pfad ohne Beobachter vollständig inaktiv.
  Übergangsmeldungen bleiben an denselben Buffer-, Fenster- und Zeilenkontext
  gebunden. Isolierte Headless-Grenztests und ein echter
  0.12.3-TUI-Vertragstest decken den Umfang ab; der Tutor wurde unter
  Windows/NVDA stichprobenartig mit Sprache und physischer Braillezeile
  praktisch geprüft.
- Stellt nach dem Beenden einer entfernten Neovim-Instanz NVDAs normales
  Terminalverhalten sofort wieder her. Der SSH-Client behandelt den
  authentifizierten Bridge-Status `disconnected` jetzt als
  Verbindungslebenszyklus statt als gewöhnliches Editorereignis, auch wenn SSH
  und Bridge weiterlaufen. Ungültige Statuswerte werden verworfen und ein
  späterer Reconnect benötigt erneut ein gültiges `fullState`.
- Ergänzt im Komponenten-Dialog eine standardmäßig unveränderte
  Konfigurationsauswahl mit einer Grundkonfiguration aus Lazy, Oil, der
  gebündelten Access-Link-Kopie, echten Tabulatorzeichen in einem
  Zwei-Spalten-Raster auch nach dateitypspezifischen Vorgaben,
  ausgeschalteten Zeilennummern sowie Leader-Befehlen für Oil und
  Lazy. Ein isolierter Headless-Start mit lokalen Access-Link-, Lazy- und
  Oil-Verzeichnissen ist unter Neovim 0.10.1 geprüft. Vorhandene reguläre
  `init.lua` und `init.vim` werden vor dem atomaren Austausch in eindeutige
  Sicherungspfade verschoben und im Ergebnisdialog genannt; Fehler stellen die
  Originale aus den erhaltenen Sicherungen wieder her. Symlinks und
  ungewöhnliche Ziele bleiben unverändert, und die Komponentenentfernung
  löscht weder Konfiguration noch Sicherungen. Die lokale
  Windows-Grundkonfiguration wurde praktisch abgenommen.
- Ergänzt als zweiten Konfigurationsweg die sichere Übernahme des vollständigen
  lokalen Windows-Konfigurationsverzeichnisses auf ausgewählte
  Linux-Verbindungen. Eine begrenzte, linkfreie Momentaufnahme wird getrennt
  vom Komponentenpaket über SSH übertragen und auf dem Ziel erneut geprüft;
  vorhandene Konfigurationen werden als vollständige Verzeichnisse vor dem
  atomaren Austausch gesichert. Windows-spezifische Inhalte und
  Ausführbarkeitsrechte werden nicht geraten oder umgeschrieben. Lazy muss die
  installierte Access-Link-Kopie weiterhin ausdrücklich als lokales Plugin
  laden.
- Härtet die Komponentenentfernung mit einer ausdrücklich zu bestätigenden,
  standardmäßig ablehnenden Warnung und einem wiederholten Ergebnishinweis.
  Plugin und Linux-Bridge werden entfernt; Neovim-Konfigurationen und
  Sicherungen bleiben unverändert, einschließlich ausdrücklich eingetragener
  Plugin-Ladeanweisungen, die der Nutzer bei Bedarf selbst entfernt.
- Ergänzt robuste Grundunterstützung für `lazy.nvim`: Access Link gibt dem
  echten Lazy-Puffer einen eindeutigen Kontextnamen und spricht beim Öffnen die
  vollständige Bedienleiste unabhängig von Leerzeile und fensterbreitenbedingtem
  Umbruch. Rein visuelle Rand- und Auffüll-Leerzeichen bleiben bei
  Zeilennavigation von der Sprachausgabe ausgenommen. Grafische Zeichen aus
  privaten Unicode-Bereichen bleiben im gesamten Lazy-Puffer einschließlich
  Sprachexploration stumm, während Braille den unveränderten Text behält.
  Ausschließlich dokumentierte
  Lebenszyklusereignisse liefern neutrale Start-/Endmeldungen über Sprache und
  Braille. Eindeutig über öffentliche Icon-Hervorhebungen erkannte Pluginzeilen
  melden beim Betreten und Umschalten NVDAs lokalisierte Zustände `eingeklappt`
  oder `ausgeklappt`; Braille zeigt die zugehörigen Baumansichtsmarker `+` und
  `-`, ohne sie beim Umschalten durch eine vorübergehende Meldung zu verdecken.
  Die vorhandene NVDA-Zeilenexploration liest die Bedienleiste bei Bedarf
  erneut. Unklare Darstellungen bleiben still. Synchronisierung fasst
  untergeordnete Vorgänge zusammen, ohne Fortschritt, Ergebnis oder Erfolg aus
  Lazys Darstellung zu erraten.
- Ergänzt vier geführte lazy.nvim-Praxistests für Fensterbedienung,
  Installation, Aktualisierung und Synchronisierung. Isolierte lokale
  Git-Fixtures und gepinnte Headless-Vertragstests prüfen die echten
  Endzustände, ohne Benutzerkonfiguration oder installierte Plugins zu ändern.
  Die Einzelauswahl führt diese Aufgaben unter Plugin-Verwaltung auf. Die
  technische Vorprüfung berücksichtigt, dass Lazy seine Oberfläche im
  Headless-Modus absichtlich nicht öffnet; lokale Fixture-Repositories laufen
  ohne Zeilenendenkonvertierung und störende Git-Fortschrittsausgaben.
  Die F5-Endprüfung behandelt eine leere optionale Pfadliste
  plattformübergreifend als Array statt als Lua-`vim.NIL` und nennt die
  tatsächlich bestätigten Revisionen und Entfernungen. Alle vier geführten
  Abläufe wurden im Windows-/NVDA-Referenzpfad praktisch bestätigt; ihre
  Abschlussmeldungen bleiben ausdrücklich neutral, bis F5 den Git-Endzustand
  belegt.
- Integriert alle acht deutschen und englischen HTML-Dokumente in das Add-on.
  Ein oberstes `Neovim Access Link`-Menü öffnet Einstellungen,
  Komponentenverwaltung und die zur NVDA-Sprache passende installierte Hilfe.
- Beschreibt im Handbuch die getrennten, frei belegbaren Befehle zum Kopieren
  von Visual-Auswahl oder Register 0 in die Windows-Zwischenablage und zum
  Einfügen der Windows-Zwischenablage in Neovim.
- Ergänzt im Manifest Standardhilfedatei und das aus dem aktuellen deutschen
  beziehungsweise englischen Changelogabschnitt erzeugte Änderungsprotokoll.
  Entwicklungsbuilds verwenden den unveröffentlichten Abschnitt; bei Releases
  wird er redaktionell in die Version überführt und anschließend zurückgesetzt.
- Prüft das gebaute Basis- und Lokalisierungsmanifest streng gegen die
  Feldmenge des offiziellen NVDA-AddonTemplates. Fehlende, leere, unbekannte
  oder fehlerhaft formatierte Angaben sowie eine fehlende englische
  Standardhilfe brechen den Paketbuild ab.
## 0.97.0

- Ergänzt die HTTPS-Projektadresse im Add-on-Manifest.
- Ergänzt einen optionalen parameterlosen Windows-Build aus dem Quellcode. Ein
  temporäres Python-Environment schützt die Systeminstallation; das
  eingebettete Linux-Paket erhält portable Python-Module und reproduzierbare
  Unix-Metadaten.
- Ergänzt LSP-Parameteransagen im Insert-Modus sowie gehaltene, rein lesende
  Ansichten für Signaturen, Parameter und Diagnosen mit korrelierter Sprache
  und Braille.
- Härtet native Completion, `nvim-cmp` und `blink.cmp`, einschließlich
  Dokumentationsauflösung, Menüklängen und dem Zustand ohne ausgewählten
  Kandidaten. Behebt zudem die falsche Ablehnung der bewusst deaktivierten
  automatischen Blink-Menüöffnung durch die Praxistest-Vorprüfung.
- Macht native inkrementelle Suche, `inccommand`-Ersetzungsvorschauen,
  Quickfix-/Positionslisten, Ersetzungsabfragen, Mehrbuffer-Ersetzungen und
  LSP-Rename-Abschlüsse zugänglich. Neovim und der Sprachserver behalten die
  Ausführung; Access Link bündelt interne Buffer-, Cursor- und Kontextwechsel
  zu einer belegbaren Abschlussmeldung. Automatisierte Mehrdateitests decken
  Quickfix-Dateien, gelistete Buffer und Argumentdateien ab; die geführten
  L4- bis L6-Abläufe isolieren die verbleibende praktische NVDA-Prüfung.
- Vereinheitlicht Diagnosen aus LSP, `nvim-lint`, ALE und `none-ls.nvim`,
  erweitert Navigationsbefehle und ergänzt getrennte Fehler-, Warn- und
  Leerbestätigungsklänge. Der Clang-Tidy-Praxistest startet unter Windows
  direkt das gepinnte Programm, verwendet einen festgelegten C-Modus und die
  mitgelieferte Testkonfiguration und wertet beide Ausgabekanäle aus. Eine
  einheitliche begrenzte Wartezeit berücksichtigt kalte Providerstarts auf
  Windows und Netzlaufwerken. Markdownlint prüft die absolute Testdatei
  statt eines unzuverlässigen stdin-Kaltstarts. Die Einrichtung prüft reale
  Linterausgaben vorab und sammelt Fehler aller ausgewählten Profile in einem
  Lauf.
- Behebt Linux-Sitzungserkennung mit abweichenden Laufzeitumgebungen und ohne
  `XDG_RUNTIME_DIR` sowie Fokus- und Merkpfade nach der optionalen
  F12-Rückfrage.
- Trennt sichere, SSH- und Socket-Prüfungen in unabhängige Testphasen und
  erweitert die reproduzierbaren Completion-, LSP-, Linter- und geführten
  Praxistests. Kompakte Aufgabenkarten nennen Zweck, nummerierte Schritte und
  Bestehenskriterium; F2 wiederholt die Aufgabe, während F1 und F11 wegen der
  Standardbelegungen von Neovim und Windows Terminal frei bleiben.
- Aktualisiert Auswahl- und LSP-Test-APIs für Neovim 0.12, ohne die
  Kompatibilität mit Neovim 0.10 aufzugeben.
- Ordnet Quick Guide und Handbuch nach Leseraufgaben neu. Eine echte, getestete
  Lua-Beispielkonfiguration erzeugt identische Codeblöcke für GitHub und die
  deutschen und englischen HTML-Handbücher.
- Präzisiert nach erneutem Architekturaudit die verbleibende prozessweite
  Rolle des Global Plugins, ohne den AppModule-eigenen Ereignispfad zu
  verbreitern.
- Ordnet die Entwicklerdokumentation nach Einstieg, aktuellen Erklärungen,
  Aufgaben, Referenzen und Entscheidungen neu, entfernt veraltete
  Transportaussagen und ergänzt einen eigenen CI-Build mit automatischer
  Struktur- und HTML-Metadatenprüfung der deutschen und englischen Fassungen.

## 0.96.0

- Ergänzt strukturierte Braillezeilen, Cursor-Routing, Standardnavigation und
  einen pro Sitzung gespeicherten Braille-Explorationsmodus.
- Macht Neovims eingebaute `z=`-Rechtschreibvorschläge über Sprache,
  Braille und kontextbezogene NVDA-Befehle zugänglich.
- Gleicht Rechtschreibfeedback an NVDAs Dokumentformatierung an und stabilisiert
  Brailleausschnitte bei Fokus-, Sitzungs- und Textwechseln.

## 0.95.2

- Führt den Sprachexplorationsmodus für Zeichen, Wörter und Zeilen ein, ohne
  den echten Neovim-Cursor zu bewegen.
- Ergänzt Ursprungsklänge und getrennte Detailoptionen für normale Navigation
  und Explorationsabschluss.

## 0.95.1

- Verschlankt das Global Plugin zu einer Kompositionswurzel mit ausgelagerten
  Diensten für Fokus, Zuordnung, Editorzustand, Verbindungen, Einstellungen,
  Braille und Laufzeit.
- Erhält lokale und SSH-Sitzungen über mehrere Windows-Terminal-Fenster, Tabs
  und Panes einschließlich Zwischenablage und Komponentenverwaltung.

## 0.95.0 (Beta)

- Verlegt Windows-Terminal-Ereignisse, Overlayauswahl, `nextHandler` und frei
  belegbare Terminalbefehle in das AppModule.
- Begrenzt F12 auf die konkrete AppModule- und `TermControl`-Identität und
  verhindert ein eingefügtes `<F12>` bei einer Zuordnung im Insert-Modus.
- Verwendet NVDAs Windows-Bindings und Stilkonventionen im NVDA-seitigen Code.

## 0.94.2

- Strukturiert Anwender- und Entwicklerdokumentation von Grundbegriffen bis zu
  Architektur, aktuellem Status, Plan und Verlauf.
- Gleicht UI-Bezeichnungen mit Gettext-Katalog und NVDA-Quellcode ab und
  beschreibt Prüfung und Support als risikobasierten Best-Effort-Prozess.

## 0.94.1

- Liefert den vollständigen deutschen Gettext-Katalog samt reproduzierbaren
  Katalog-, MO- und Paketprüfungen aus.

## 0.94.0 (Vorabversion)

- Vereinheitlicht Produkt-ID, Paketnamen, Konfigurationsabschnitt und
  Artefaktpräfix unter `NeovimAccessLink`.

## 0.93.0 (Vorabversion)

- Härtet Terminal- und Bufferwechsel, strukturierte Kommandozeilen- und
  Prozessmeldungen sowie Fenster- und Tab-Kontextausgabe.
- Korrigiert die erneute F12-Zuordnung von einer beendeten lokalen zu einer
  SSH-Neovim-Sitzung.

## 0.92.0 (Beta-Vorabveröffentlichung)

- Ergänzt einstellbare Fokusausgabe, control-spezifische
  Windows-Terminal-Abschottung und ausdrückliche Zwischenablagebefehle für
  lokale und SSH-Verbindungen.

## 0.91.0 (Beta-Veröffentlichung)

- Führt control-spezifische Windows-Terminal-Zuordnung mit fail-open
  Fokuswechseln und einmaliger F12-Autorisierung ein.
- Bestätigt lokale und entfernte Verbindungen in mehreren Tabs und geteilten
  Panes praktisch.

## 0.90.0 (Beta-Veröffentlichung)

- Ergänzt die praktisch bestätigte Fokus-Kontextansage mit Datei, Modus und
  konfiguriertem Verbindungsnamen.

## 0.89.35 (Beta-Veröffentlichung)

- Härtet Sitzungsregistrierung und Windows-Terminal-Bindungen für lokale und
  entfernte Neovim-Sitzungen.
- Übernimmt Neovims externe UI erst nach authentifizierter Registrierung und
  gibt sie bei Fehlern fail-open an die native TUI zurück.

[1.0.0-beta.1]: https://github.com/helmsaccess/neovim-access-link/releases/tag/v1.0.0-beta.1
