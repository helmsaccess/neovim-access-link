# Release-, Versions- und Buildprozess

## Zentrale Metadaten

`buildVars.py` ist die einzige gepflegte Quelle für Produktidentität und
Versionsdaten. Sie enthält:

- internen Add-on-Identifier und sichtbaren Produktnamen;
- Autor, numerische Manifestversion, optionale Vorabkennung und Update-Kanal;
- branchlokale Entwicklungsbuildnummer;
- minimale und zuletzt getestete NVDA-Version;
- Projektadresse, Standardhilfedatei und englisches Manifest-Changelog.
- Quelladresse, Lizenzkennung und Lizenzadresse für den NVDA Add-on Store.

`store_version()` liefert ausschließlich `MAJOR.MINOR.PATCH` für Manifest und
NVDA Add-on Store. `release_version()` ergänzt eine optionale Vorabkennung
wie `-beta.1` für das Tag, den Release-Titel und die Release-Dateinamen.
`artifact_version()` ergänzt bei Entwicklungsständen
`-dev.N` sowie nach Möglichkeit Branch- und Commitmetadaten für Dateinamen,
Diagnosebericht und gebündelte Komponenten. Das installierte Manifest wird
beim Build aus diesen Werten und den passenden Changelogabschnitten erzeugt
und nicht separat gepflegt. Das deutsche Lokalisierungsmanifest erhält
den entsprechenden Abschnitt aus dem deutschen Changelog. Bei Releases
verwenden beide Manifeste nur den neuen Changelog-Abschnitt. GitHub Actions
gleicht dessen Vorgänger in beiden Sprachen mit dem zuletzt veröffentlichten
GitHub-Release ab. Maßgeblich ist der Veröffentlichungszeitpunkt.
Vorabversionen zählen mit, Entwürfe bleiben unberücksichtigt.

Der Store akzeptiert keine Vorabkennung als Versionsbestandteil. Verwendet
eine Beta dort die numerische Version `1.0.0`, brauchen spätere
Store-Builds eine neue numerische Version, auch bei anderen GitHub-Tags
und Kanälen.

## Regeln für Version und Changelog

Produktversionen folgen [SemVer](https://semver.org/spec/v2.0.0.html).
PATCH steht für kompatible Korrekturen und MINOR für kompatible Funktionen
und angekündigte Abkündigungen. Ab 1.0.0 steht MAJOR für Brüche zugesagter
Kompatibilität, etwa bei unterstützten Plattformen, dauerhaft gespeicherten
Einstellungen oder dem Protokoll zwischen separat aktualisierbaren Komponenten.
Vor 1.0.0 einen bewussten Kompatibilitätsbruch mit MINOR kennzeichnen und in
den Release Notes erläutern. Vor der Freigabe von 1.0.0 unterstützte
Versionen und Upgrade-Verhalten festlegen.

Der Nutzer gibt Produktversion und Kanal frei. Die numerische Version muss
über alle Kanäle hinweg eindeutig sein. Vor der Freigabe Git-Tags,
GitHub-Releases und Einträge im NVDA Store abgleichen.
[Versions- und Kanalregeln des NVDA Stores](https://github.com/nvaccess/addon-datastore/blob/master/docs/design/jsonMetadata.md)

Relevante Änderungen im selben Stand in beide Changelogs unter
`Unveröffentlicht` und `Unreleased` aufnehmen. Auswirkungen beschreiben und
bei Bedarf nach Neu, Geändert, Veraltet, Entfernt, Behoben und Sicherheit
gliedern. Zum Release die Änderungen seit dem zuletzt veröffentlichten GitHub-Release unter `## [<release_version>] - YYYY-MM-DD` zusammenfassen, die Version mit ihrem
Tag verlinken und beide unveröffentlichten Abschnitte leeren. Ein leerer
Abschnitt ergibt einen lokalisierten Hinweis in Entwicklungsmanifesten.
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)

## Entwicklungsstände

`development_build` ist auf Featurebranches eine positive Ganzzahl. Der erste
geänderte installierbare Stand eines neuen Branches verwendet `1`; weitere
Änderungen an installierbarem Inhalt erhöhen den Wert innerhalb dieses
Branches. Ein unverändert reproduzierter Stand darf denselben Wert verwenden.

`development_build = None` kennzeichnet ausschließlich einen ausdrücklich
freigegebenen Releasezustand. Produktversion, Kanal, Tag und Pre-Release-Status
werden nicht aus Branchname oder bisherigem Verlauf abgeleitet.

## Prüfung und Build

Entwickelt wird im lokalen Windows-Checkout. Linux deckt zusätzlich Unix-Sockets,
PTY und SSH-Zielsysteme ab. Tests und Dokumentationsprüfungen verwenden temporäre
Ausgaben:

```bash
python3 tools/run_tests.py all
bash tools/build_documentation.sh --test-only
```

`all` führt sichere, SSH- und Socketphasen nacheinander aus; die Umgebung muss
Listener und kurzlebige Neovim-Prozesse erlauben. In eingeschränkten
Umgebungen werden `all-safe`, `ssh` und `socket` entsprechend der
[Teststrategie](testing.md) getrennt ausgeführt.

Der Build folgt dem offiziellen NVDA-AddonTemplate mit `sconstruct`, getrennten
Vorlagen für das Basismanifest und übersetzte Manifeste, dem Ziel `pot` und
Gettext-Katalogen unter `nvda-addon/addon/locale/`. Ein direkter Aufruf von
`python -m SCons` erzeugt ein Prüfarchiv unter `build/scons/` mit den im Checkout
vorhandenen HTML-Dateien. `build.cmd` und der Linux-Releasebuilder übergeben
SCons frisch gerenderte Dokumentation und halten ihre Zwischendateien getrennt.
[NVDA AddonTemplate](https://github.com/nvdaaddons/AddonTemplate/tree/30318eae085fa81fe3a39045956c7a0516a0f981)

Pakettests bauen das Add-on in ihrem temporären Testverzeichnis und prüfen
Manifest, acht installierte lokalisierte HTML-Dokumente,
gebündelte Komponenten, Abhängigkeiten und Archivinhalt. Der
Manifestvertrag folgt der Feldmenge des offiziellen NVDA-AddonTemplates:
Alle zutreffenden Felder müssen als getrimmte Skalare vorliegen; unbekannte,
leere oder fehlerhaft formatierte Angaben, eine fehlende englische
Standardhilfe und unvollständige Lokalisierungsmanifeste brechen den Build ab.
Ein Feld darf nur entfallen, wenn es für das Projekt tatsächlich nicht
zutrifft. Die temporäre Dokumentationsprüfung synchronisiert ausführbare Beispiele,
prüft Markdown- und HTML-Links, die deutsche und englische Struktur sowie
Sprache, Titel und Beschreibung der Ausgabedateien und erzeugt acht
HTML-Dokumente, bevor sie wieder gelöscht werden. CI veröffentlicht oder
aktualisiert dabei keine Endanwenderartefakte.

Normale Entwicklungsartefakte entstehen mit dem parameterlosen `build.cmd`
aus einem sauberen, lokal ausgecheckten Windows-Branch mit Entwicklungsbuildnummer.
Python 3, Git Bash und eine Internetverbindung für die gepinnten
Python-Abhängigkeiten werden benötigt. Git Bash über `PATH`, die
Standardinstallation von Git für Windows oder `NAL_GIT_BASH` bereitstellen.
Der Build verwendet ein lokales Pandoc 3.1.11.1 oder lädt den offiziellen
Windows-Binärbuild 3.1.11.1 temporär und prüft dessen SHA-256.

Windows-Entwicklungsbuild und Linux-Releasebuild rendern die acht HTML-Dateien
und verpacken sie über denselben isolierten Kern. Branch, Commit und Sauberkeit
der versionierten Dateien werden vor und nach dem Build geprüft. Erst danach
gelangen das Add-on und das Dokumentations-ZIP mit den erwarteten Namen nach
`dist`. Für den Abgleich mit einem vorhandenen Repository dient `git fetch origin`.

## Releasebuild auf Linux und GitHub-Workflow

Der Release-Workflow probt den Linux-Build in Pull Requests, die neue
Release-Metadaten und Release Notes vorbereiten. Der PR-Job hat Lesezugriff auf das Repository. Er rendert
alle acht HTML-Dateien und packt beide Dateien mit demselben
prüfsummengesicherten Pandoc und denselben festgelegten Python-Abhängigkeiten
wie beim Releasebuild. Der Lauf legt ein Kandidatenpaket zur Prüfung ab.
Ein sauberer Linux-Checkout kann denselben Build mit
`python3 tools/build_release.py --check` proben.

1. Freigegebene Version, Vorabkennung, Kanal und
   `development_build = None` in `buildVars.py` setzen. Die minimale
   NVDA-API entspricht der unterstützten Untergrenze. Die zuletzt getestete
   API richtet sich nach der tatsächlichen Prüfung. Beide direkten README-
   Downloadlinks auf die versionierten Dateien setzen. Beide Changelogs und
   `.github/release-notes/<version>.md` im selben PR vorbereiten.
2. Build, beide Manifeste, Dokumentation und Nachweise für die relevanten
   Installations- und Upgrade-Pfade prüfen. Den PR nach Freigabe und
   erfolgreichen Prüfungen zusammenführen. Den GitHub-`main`-Commit bestätigen.
3. Nach eigener Freigabe ein annotiertes Tag `v<version>` auf dem Commit
   setzen und pushen. Für diese Beta lautet das Tag `v1.0.0-beta.1`. Das
   neue Tag startet den Workflow. Er verlangt eine exakte Übereinstimmung
   mit der Quellversion und einen sauberen Tag-Checkout. Der Commit muss von
   GitHub-`main` erreichbar sein.
4. Der Workflow baut die beiden Dateien aus diesem Commit. Ein separater
   Job mit Schreibzugriff lädt sie in einen Entwurf für das vorhandene Tag
   und gleicht Namen und SHA-256 mit den bei GitHub gespeicherten Werten ab.
   Beta- und Dev-Entwürfe sind als Vorabversion markiert und erscheinen
   außerhalb von Latest. Ein neuer Versuch kann einen passenden Entwurf
   ergänzen. Ein bereits öffentliches Release, abweichende Hinweise oder
   Prüfsummen und unerwartete Dateien stoppen den Job.
5. Entwurf, Release Notes, Kompatibilität, Prüfgrenzen und Prüfsummen des
   Laufs kontrollieren. Den Entwurf erst nach eigener Freigabe veröffentlichen.
   Anschließend den öffentlichen Release und beide direkten README-Downloadlinks
   prüfen.

Der parameterlose Befehl `python3 tools/build_release.py` bleibt für
freigegebene Release-Metadaten auf einem sauberen Linux-`main` verfügbar.
Er baut die Dateien in `dist`. Beide Modi prüfen den Checkout vor und nach
dem Paketbau.

## GitHub und Add-on Store

Das englische Format der vorigen Releases mit Highlights, Kompatibilität
und Prüfung, Dokumentation und Downloads beibehalten. Die Dokumentation am
Release-Tag verlinken. Paketkorrekturen erhalten eine neue Version.
[GitHub-Release-Entwürfe und unveränderliche Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)

GitHubs Release-Unveränderlichkeit gilt für künftige Veröffentlichungen.
Ein vollständiges Release lässt sich weiterhin löschen. Sein Tagname bleibt
anschließend reserviert.

Der Maintainer reicht das Add-on manuell im Store ein. Dafür verwendet er
die direkte HTTPS-URL und den SHA-256 des geprüften veröffentlichten Pakets.
Die GitHub-Release-Notes und Manifest-Changelogs gehen immer vom vorigen
GitHub-Release aus, auch wenn der Store Versionen übersprungen hat.
Experimentelle NVDA-API-Versionen erfordern Beta oder Dev.
[NVDA-Einreichungsregeln](https://github.com/nvaccess/addon-datastore/blob/master/docs/submitters/submissionGuide.md)

## Veröffentlichungsartefakte

Eine GitHub-Veröffentlichung enthält genau zwei herunterladbare Dateien:

- `NeovimAccessLink-<version>.nvda-addon`;
- `neovim-access-link-<version>-documentation.zip` mit Quick Guide, Handbuch,
  Entwicklerdokumentation und geführten Praxistests in Deutsch und Englisch.

Die Releasebeschreibung fasst die Änderungen seit der vorherigen
Produktversion zusammen, nennt wichtige Grenzen und verlinkt bei Bedarf eine
dauerhafte technische Analyse. Release- und Zusammenarbeitstext ist Englisch.

Die unveränderte GPL-v2-Lizenz wird in Add-on und Benutzerkomponentenpaket
aufgenommen. Weitere Angaben stehen unter
[Lizenzierung und Beiträge](licensing-and-contributions.md) und
[Abhängigkeiten](dependencies.md).
