#!/usr/bin/env python3
"""Togli Sparkle da questa copia del repo: l'app è firmata ad-hoc per uso locale e
dyld rifiuta un framework firmato da un'altra squadra. Le release ufficiali si
aggiornano da sole; questa build no, e l'appcast è per macOS 26 comunque.

Modifica solo file tracciati, e solo se ancora nel loro stato d'origine: rilanciarlo
non fa danni. Per tornare indietro: `git checkout -- Compositor`.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PBX = ROOT / "Compositor.xcodeproj/project.pbxproj"
APP = ROOT / "Compositor/CompositorApp.swift"
DELEGATE = ROOT / "Compositor/IO/CompositorApplicationDelegate.swift"
SETTINGS = ROOT / "Compositor/UI/CompositorSettingsView.swift"
DRIVER = ROOT / "Compositor/IO/UpdateDriver.swift"

changed = []


def edit(path, needle, repl, label, count=1):
    text = path.read_text(encoding="utf-8")
    if needle not in text:
        if repl in text:
            print("  già fatto: %s" % label)
            return
        print("  NON TROVATO (%s): %s" % (path.name, label))
        return
    path.write_text(text.replace(needle, repl, count), encoding="utf-8")
    changed.append(label)
    print("  fatto: %s" % label)


# ---------------------------------------------------------------- project.pbxproj
text = PBX.read_text(encoding="utf-8")

# 1. Dalla target app: il link al prodotto Sparkle e il pacchetto SPM.
build_files = re.findall(
    r"\n\t\t([0-9A-F]+) /\* Sparkle in Frameworks \*/ = \{isa = PBXBuildFile; productRef = [0-9A-F]+ /\* Sparkle \*/; \};",
    text)
if build_files:
    print("  fatto: rimuovo il PBXBuildFile di Sparkle")
    text = re.sub(
        r"\n\t\t[0-9A-F]+ /\* Sparkle in Frameworks \*/ = \{isa = PBXBuildFile; productRef = [0-9A-F]+ /\* Sparkle \*/; \};",
        "", text)
    for ident in build_files:
        text = re.sub(r"\n\t+%s /\* Sparkle in Frameworks \*/," % ident, "", text)
    text = re.sub(r"\n\t+[0-9A-F]+ /\* Sparkle \*/ = \{isa = XCSwiftPackageProductDependency;[^}]*\};", "", text)
    text = re.sub(r"\n\t+[0-9A-F]+ /\* Sparkle \*/,\n", "\n", text)
    text = re.sub(r"\n\t+packageReferences = \(\n\t+[0-9A-F]+ /\* XCRemoteSwiftPackageReference \"Sparkle\" \*/,\n\t+\);", "", text)
    text = re.sub(r"\n\t+packageProductDependencies = \(\n\t+[0-9A-F]+ /\* Sparkle \*/,\n\t+\);", "", text)
    # Il requisito del pacchetto contiene a sua volta graffe: non si può fermare alla prima "}".
    text = re.sub(
        r"\n\t\t[0-9A-F]+ /\* XCRemoteSwiftPackageReference \"Sparkle\" \*/ = \{\n.*?\n\t\t\};", "", text, flags=re.S)
    text = re.sub(
        r"\n\t\t[0-9A-F]+ /\* Sparkle \*/ = \{\n.*?\n\t\t\};", "", text, flags=re.S)
    text = re.sub(r"\n\t+[0-9A-F]+ /\* XCRemoteSwiftPackageReference \"Sparkle\" \*/,\n", "\n", text)
    text = re.sub(r"\n\t+XCRemoteSwiftPackageReference = \((\n\t+)\);", "", text)
else:
    print("  già fatto: pbxproj senza Sparkle")

# 2. Hardened runtime: con la firma ad-hoc fa rifiutare il caricamento dei framework.
if "ENABLE_HARDENED_RUNTIME = YES;" in text:
    text = text.replace("ENABLE_HARDENED_RUNTIME = YES;", "ENABLE_HARDENED_RUNTIME = NO;")
    print("  fatto: hardened runtime spento")
else:
    print("  già fatto: hardened runtime")

PBX.write_text(text, encoding="utf-8")

# ---------------------------------------------------------------- sorgenti
edit(APP, "import Sparkle\n", "", "CompositorApp: via import Sparkle")
edit(APP,
     """                        Button("Check for Updates…") { applicationDelegate.updater.checkForUpdates() }""",
     """                        // Sparkle non è in questa build: nessun aggiornamento da controllare.
                        Button("Check for Updates…") {}.disabled(true)""",
     "CompositorApp: voce di menu disattivata")
edit(APP,
     "CompositorSettingsView(updater: applicationDelegate.updater).roundedControls()",
     "CompositorSettingsView().roundedControls()",
     "CompositorApp: Settings senza updater")

edit(SETTINGS, "import Sparkle\n", "", "Impostazioni: via import Sparkle")
edit(SETTINGS, "    let updater: SPUUpdater\n    @State private var page = Page.general",
     "    @State private var page = Page.general", "Impostazioni: via la proprietà updater")
edit(SETTINGS, "UpdateSettings(updater: updater).opacity(", "UpdateSettings().opacity(",
     "Impostazioni: UpdateSettings senza argomento")
edit(SETTINGS, "private struct UpdateSettings: View {\n    let updater: SPUUpdater\n",
     "private struct UpdateSettings: View {\n", "UpdateSettings: via la proprietà updater")
edit(SETTINGS,
     """                    Toggle("Check for updates automatically", isOn: Binding(get: { checksAutomatically }, set: {
                        checksAutomatically = $0
                        updater.automaticallyChecksForUpdates = $0
                    }))
                    .toggleStyle(.checkbox)
                    Button {
                        updater.checkForUpdates()
                    } label: {""",
     """                    // Questa build non ha Sparkle: nessun controllo automatico e nessun download.
                    Text("Questa build non cerca aggiornamenti: le versioni ufficiali sono per macOS 26.")
                        .foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                    Button {
                        openURL(URL(string: "https://github.com/robbietilton/Compositor/releases")!)
                    } label: {""",
     "UpdateSettings: via toggle e check")
edit(SETTINGS,
     """        .onReceive(updater.publisher(for: \\.canCheckForUpdates)) { canCheck = $0 }
        .onReceive(updater.publisher(for: \\.automaticallyChecksForUpdates)) { checksAutomatically = $0 }
        .onReceive(updater.publisher(for: \\.lastUpdateCheckDate)) { lastChecked = $0 }
""", "", "UpdateSettings: via i publisher")
edit(SETTINGS, "    @State private var canCheck = false\n", "", "UpdateSettings: via canCheck")
edit(SETTINGS, "    @State private var checksAutomatically = false\n", "",
     "UpdateSettings: via checksAutomatically")
# `.disabled(!canCheck)` usava lo stato appena tolto: il pulsante ora apre le release,
# che va sempre bene.
edit(SETTINGS, "                    .disabled(!canCheck)", "                    .disabled(false)",
     "UpdateSettings: via il vincolo canCheck")

edit(DELEGATE, "import Sparkle\n", "", "Delegato: via import Sparkle")
edit(DELEGATE,
     """    private let updateDriver = UpdateDriver()
    private let updaterDelegate = UpdaterDelegate()
""", "", "Delegato: via driver e delegate")
edit(DELEGATE,
     """    lazy var updater: SPUUpdater = {
        let updater = SPUUpdater(hostBundle: .main, applicationBundle: .main, userDriver: updateDriver, delegate: updaterDelegate)
        updateDriver.updater = updater
        return updater
    }()
""", "", "Delegato: via l'updater")
edit(DELEGATE,
     """            do { try self?.updater.start() } catch { NSLog("Sparkle didn't start: \\(error)") }
            #if DEBUG
            // Trying an update against a local feed: check straight away.
            if UserDefaults.standard.string(forKey: "UpdateFeedURL") != nil { self?.updater.checkForUpdates() }
            #endif
""",
     """            // Questa build non ha Sparkle: nessun aggiornamento da avviare.
            _ = self
""", "Delegato: via l'avvio di Sparkle")

# UpdateDriver.swift è tutto Sparkle (SPUUserDriver, SPUUpdaterDelegate): senza il
# framework non compila. Lo si svuota, restando un file del progetto ma senza codice.
driver_stub = (
    "import AppKit\n\n"
    "// Sparkle non è in questa build (firma ad-hoc, niente auto-aggiornamento), quindi il\n"
    "// driver delle sue finestre e il suo delegate non servono. Restano il file e il gruppo\n"
    "// nel progetto, così riportare Sparkle è solo `git checkout -- Compositor`.\n"
)
if "SPUUserDriver" in DRIVER.read_text(encoding="utf-8"):
    DRIVER.write_text(driver_stub, encoding="utf-8")
    changed.append("UpdateDriver: svuotato (era solo Sparkle)")
    print("  fatto: UpdateDriver svuotato")
else:
    print("  già fatto: UpdateDriver")

print("\n%d modifiche." % len(changed))
if changed:
    print("Per tornare indietro: git checkout -- Compositor Compositor.xcodeproj")
sys.exit(0)
