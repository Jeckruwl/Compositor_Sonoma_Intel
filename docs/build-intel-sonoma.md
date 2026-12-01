# Compilare Compositor per Mac Intel (macOS 15 / Sonoma)

Compositor nasce per macOS 26 su Apple silicon. Questa guida spiega come ricompilarlo perché
giri **nativamente (x86_64) su un Mac Intel con macOS 15.8.x**, come un MacBook Pro 2018.

Il codice è già stato adattato in questo branch (`arena/12e9ae17-compositor-sonoma-intel`):
qui trovi i requisiti, i passaggi e le verifiche.

> Cerchi i comandi da incollare, uno per riga, con cosa leggere dopo ognuno?
> È [docs/build-intel-passo-passo.md](build-intel-passo-passo.md).

---

## 1. Cosa serve, in breve

| Voce | Requisito | Note |
|---|---|---|
| Mac | Intel x86_64, macOS **15.0 o successivo** | Il 2018 arriva a 15.x: perfetto |
| Xcode | **26.0 – 26.3** (build *Universal*) | Il tetto su macOS 15 è Xcode **26.3**; dalla 26.4 serve macOS Tahoe 26.2 |
| Spazio disco | ~40 GB liberi | Xcode ~12 GB + SDK + DerivedData + swap |
| RAM | 8 GB minimo, **16 GB consigliati** | La build su Intel è lenta: la prima può durare 15–40 min |
| Rete | Solo la prima volta | Per scaricare Xcode e il pacchetto SwiftPM di **Sparkle 2.10.0** |
| Homebrew / `create-dmg` | Non serve per compilare | Serve solo se vuoi creare il DMG di distribuzione |
| Certificato Apple | Non serve | Si usa la firma *ad-hoc* (`CODE_SIGN_IDENTITY=-`) |

> Nota: il file `README.md` dichiara ancora «macOS 26.0 o later, Mac with Apple silicon».
> Vale per le release ufficiali (`arm64`). Questo branch produce un'app universale che parte da macOS 15.

---

## 2. Cosa era bloccante e cosa è stato cambiato

Sei problemi, tutti risolti qui:

| # | Problema | Dove | Soluzione |
|---|---|---|---|
| 1 | Deployment target `26.0` | `Compositor.xcodeproj` | `15.0` su progetto, app e test |
| 2 | `ARCHS = arm64` | `Compositor.xcodeproj` | `ARCHS = $(ARCHS_STANDARD)` → `arm64` + `x86_64` |
| 3 | API solo macOS 26: `ToolbarSpacer`, `sharedBackgroundVisibility` | `Compositor/ContentView.swift` | `#available(macOS 26.0, *)` con ripiego (`Spacer`, nessun modificatore) |
| 4 | API solo macOS 26: `glassEffect`, `borderShape`, `toolbar(removing:)`, `toolbarBackgroundVisibility` | `AppSlider.swift`, `BlendModePicker.swift`, `TypeControls.swift`, `CompositorSettingsView.swift` | `#available` con aspetto precedente (knob opaco, bezel di sistema) |
| 5 | `isHighlightRecoverySupported/Enabled` (Core Image 26) | `Compositor/IO/RawImporter.swift` | Guardato: su macOS 15 il controllo resta spento e nascosto |
| 6 | **Texture Metal `.shared` = solo Apple silicon** | `GPUCanvas.swift`, `MetalWarp.swift`, `MetalDispersion.swift` | `MetalStorage`: `.shared` su arm64, `.managed` su x86_64 + `synchronize(resource:)` dove serve |

Il punto 6 non è cosmetico: su una GPU Intel o AMD la `.shared` non esiste, quindi il canvas, il
Liquify/Smudge e RGB Split non avevano memoria su cui lavorare. Ora la scelta è per architettura:
la build Apple silicon resta identica a prima, quella Intel usa `.managed` e allinea le due copie con
`synchronize` quando la CPU scrive una tile o rilegge i pixel (`synchronize` esce subito se la texture
non è `.managed`, quindi su Apple silicon non costa nulla).

### 2.1 I due ostacoli che sono venuti dopo, dal compilatore

Il codice compilava? No: `swift-frontend` (Swift 6.2.4 di Xcode 26.3) **andava in crash** su questo
progetto, con `EXC_BAD_ACCESS / SIGSEGV` e **nessun `error:` nel log** — quindi non un errore di
codice, ma il compilatore che cadeva. Tre cose lo hanno risolto:

| # | Cosa | Dove | Soluzione |
|---|---|---|---|
| 7 | Compilazione *whole-module* + *batch*: un solo processo per centinaia di file. Al crash non si sapeva **quale** file | `project.pbxproj` | `SWIFT_COMPILATION_MODE = singlefile`, `SWIFT_ENABLE_BATCH_MODE = NO` (un processo per file, e il crash nomina il file) |
| 8 | `SILGen` in SIGSEGV su `IndicatorlessScrollView.swift`: una **sottoclasse di `NSScrollView` generica** con dentro un `NSHostingView<Content>` generico | `UI/IndicatorlessScrollView.swift` | Rappresentabile e classe non generici: `AnyView` viene creato nell'`init`, l'hosting view non è più generica |
| 9 | Corpo `View` da 247 righe con uno `switch` a **25 rami** (albero di `_ConditionalContent` profondissimo) | `UI/FilterSheet.swift` | Spezzato in due `@ViewBuilder` (`filterControls` + `effectControls`), ognuno con `default: EmptyView()` |

Come si riconosce un crash del compilatore, in pratica:

1. `grep "error:" ~/compositor-build.log` **non stampa nulla**, ma il build è `FAILED`.
2. In `~/Library/Logs/DiagnosticReports/` c'è uno `swift-frontend-*.ips` con `EXC_BAD_ACCESS SIGSEGV`.
3. Il nome del file sta in `Program arguments` dello stack dump:
   `grep -o "\-primary-file [^ ]*\.swift" ~/compositor-build.log`
4. Si tocca **quel** file: corpo enorme → si spezza; classe generica di una classe AppKit → si toglie il generico.

Nessun'altra API di macOS 26 risultava usata senza guardia: `onGeometryChange`,
`onScrollGeometryChange`, `pointerStyle`, `onKeyPress`, `defaultWindowPlacement`, `NSCursor.frameResize`
sono tutte disponibili da macOS 15 o prima.

---

## 3. Passaggi

### 3.1 Prendi il codice

```bash
git clone https://github.com/Jeckruwl/Compositor_Sonoma_Intel.git
cd Compositor_Sonoma_Intel
git checkout arena/12e9ae17-compositor-sonoma-intel
```

### 3.2 Installa Xcode 26.3 (Universal)

**Se `xcodebuild -version` risponde** `xcode-select: error: tool 'xcodebuild' requires Xcode, but active
developer directory ... is a command line tools instance`, i Command Line Tools non bastano: manca Xcode
oppure è installato ma non selezionato. Le sole CLT non compilano un `.xcodeproj` (SwiftPM per Sparkle,
`actool` per l'icona, `ibtool`, i target di test). Diagnosi:

```bash
ls -d /Applications/Xcode*.app 2>/dev/null   # c'è già Xcode, magari solo da selezionare?
xcode-select -p                              # dove punta il toolchain attivo
sw_vers -productVersion                      # deve essere 15.x
df -h /                                      # servono ~40 GB liberi per Xcode + DerivedData
```

Se Xcode c'è già ma il toolchain punta alle CLT:

```bash
sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
```

Su macOS 15.8.3 la versione più recente che **si avvia** è la 26.3. Scarica il file **Universal**
(`Xcode_26.3_Universal.xip`), non quello solo Apple silicon, da
<https://developer.apple.com/download/all> (serve un Apple ID gratuito).

```bash
# scompatta (doppio clic sul .xip oppure:)
xcodebuild -version -checkFirstLaunchStatus 2>/dev/null || true
xip --expand ~/Downloads/Xcode_26.3_Universal.xip     # crea ~/Downloads/Xcode.app
sudo mv ~/Downloads/Xcode.app /Applications/Xcode_26.3.app
sudo xcode-select -s /Applications/Xcode_26.3.app
sudo xcodebuild -runFirstLaunch
xcodebuild -version        # → Xcode 26.3
swift --version            # → Swift 6.2.x
```

> Se hai già Xcode 26.0–26.2 va bene lo stesso. **Non** installare 26.4 o successive: richiedono
> macOS Tahoe 26.2 e rifiutano l'installazione o l'avvio su 15.x. Non servono account a pagamento né
> certificati.

### 3.3 Risolvi il pacchetto Sparkle

```bash
xcodebuild -resolvePackageDependencies \
  -project Compositor.xcodeproj -scheme Compositor
```

Scarica `Sparkle 2.10.0` (già fissato in `Package.resolved`). È l'unica dipendenza esterna.

### 3.4 Compila

Da riga di comando, firma ad-hoc (nessun team richiesto):

```bash
xcodebuild build \
  -project Compositor.xcodeproj \
  -scheme Compositor \
  -configuration Release \
  -destination 'platform=macOS,arch=x86_64' \
  -derivedDataPath DerivedData \
  CODE_SIGN_IDENTITY=- \
  CODE_SIGNING_REQUIRED=NO \
  DEVELOPMENT_TEAM=""
```

In alternativa da Xcode: apri `Compositor.xcodeproj`, seleziona lo scheme **Compositor**,
in *Signing & Capabilities* scegli **Sign to Run Locally** (o lascia vuoto il Team — la
configurazione Debug è già impostata così) e premi ⌘B.

La configurazione **Debug** è già pronta per l'esecuzione locale (`CODE_SIGN_IDENTITY = "-"`,
`DEVELOPMENT_TEAM` vuoto). La **Release** invece contiene il team dell'autore: per la Release passa
sempre `DEVELOPMENT_TEAM="" CODE_SIGN_IDENTITY=-`, come sopra.

### 3.5 Avvia

```bash
open DerivedData/Build/Products/Release/Compositor.app
```

Un'app compilata in locale non ha l'attributo di quarantena, quindi si apre subito. Se l'hai
copiata da un'altra macchina:

```bash
xattr -dr com.apple.quarantine /Applications/Compositor.app
```

### 3.6 Verifica che sia davvero Intel-nativa e con minimo 15.0

```bash
APP=DerivedData/Build/Products/Release/Compositor.app
lipo -archs "$APP/Contents/MacOS/Compositor"          # → x86_64 arm64
otool -l "$APP/Contents/MacOS/Compositor" | grep -A3 LC_BUILD_VERSION   # → minos 15.0
/usr/libexec/PlistBuddy -c 'Print :LSMinimumSystemVersion' "$APP/Contents/Info.plist"
```

Smoke test consigliato, in ordine:

1. Apri un JPEG/PNG, disegna col pennello (canvas GPU: è il punto 6),
2. Liquify/Smudge (Liquify su `MetalWarp`), RGB Split (Dispersion),
3. Camera Raw su un RAW, Export PNG e Export As,
4. Salva e riapri un progetto `.comp`,
5. Se ti serve: Settings → *Allow MCP control*.

### 3.7 Test (opzionale, lento)

Ci sono 854 test in 202 test suite. Su Intel aspettati 30–90 minuti:

```bash
xcodebuild test \
  -project Compositor.xcodeproj -scheme Compositor \
  -destination 'platform=macOS,arch=x86_64' \
  -derivedDataPath DerivedData \
  CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO
```

Per girare solo una suite: aggiungi `-only-testing:CompositorTests/LayerTests`.

---

## 4. Limiti noti su Intel / macOS 15

- **Aggiornamenti automatici**: `appcast.xml` dichiara `minimumSystemVersion 26.0` e le release
  ufficiali sono `arm64`. Sparkle non offrirà aggiornamenti (corretto: sovrascriverebbe la build
  Intel). Disattivalo in Settings → Updates se non vuoi il controllo periodico.
- **Volumetric Light / Remove Background**: usano il modello DepthMini via Core ML, scaricato al
  primo uso. Su Intel gira su CPU/GPU senza Neural Engine: più lento (secondi, non decimi).
- **Filtri GPU**: con `.managed` c'è una copia in più tra CPU e GPU rispetto a Apple silicon.
  Corretto ovunque, leggermente più lento su GPU discreta.
- **Memoria**: le superfici si dimensionano su `physicalMemory / 16` (vedi `DocumentLimits.swift`).
  Con 8 GB i documenti grandi restano limitati; 16 GB cambiano molto.
- **UI**: su macOS 15 mancano il Liquid Glass e i capsule dei toolbar: pulsanti, slider e pop-up
  usano l'aspetto di sistema precedente. Nessuna funzione è disabilitata.
- **Camera Raw**: *Highlight Recovery* esiste solo da macOS 26 e su 15 resta nascosto.

---

## 5. Problemi comuni

| Sintomo | Causa | Rimedio |
|---|---|---|
| `xcodebuild` → `requires Xcode, but active developer directory ... is a command line tools instance` | Solo Command Line Tools, o Xcode non selezionato | Installa la 26.3 Universal e `sudo xcode-select -s /Applications/Xcode.app/Contents/Developer` (vedi 3.2) |
| `requires macOS Tahoe 26.2` all'avvio di Xcode | Xcode 26.4+ | Installa la 26.3 Universal e `xcode-select` su quella |
| `'glassEffect' is only available in macOS 26.0` | Guardia mancante | Usa il pattern `if #available(macOS 26.0, *)` già presente nei file citati |
| `no shared texture support` / canvas nero / crash Metal | `storageMode = .shared` su GPU Intel | Già risolto: `.managed` + `synchronize`. Controlla di essere sul branch giusto |
| `Signing for "Compositor" requires a development team` | Config Release | Passa `DEVELOPMENT_TEAM="" CODE_SIGN_IDENTITY=-` |
| `Missing package product 'Sparkle'` | SwiftPM non risolto / rete | `xcodebuild -resolvePackageDependencies …` e riprova |
| `unable to type-check this expression in reasonable time` | Espressioni SwiftUI/Core Image troppo grandi sul solver | Isola la sotto-espressione in una `var`/funzione (è già stato fatto una volta in `ContentView`) |
| Test UI bloccati («automation not allowed») | macOS chiede l'autorizzazione | `sudo automationmodetool enable-automationmode-without-authentication` |
| Build lentissima / swap | 8 GB di RAM + DerivedData | Chiudi altre app, `-derivedDataPath` su disco libero, `-parallelizeTargets` NO |

---

## 6. Alternative

- **Solo Command Line Tools** (senza Xcode completo): è possibile — `swiftc` per Swift e i kernel C,
  `iconutil` per l'icona, `Info.plist` scritto a mano, `codesign` ad-hoc. Non è una strada
  supportata per 312 file sorgente e 118 test suite; usala solo se non puoi installare Xcode.
- **Distribuzione ad altri**: per un DMG firmato e notarizzato serve un certificato *Developer ID
  Application* e `xcrun notarytool store-credentials`, come in `scripts/release.sh`; per uso
  personale non serve. Con `ARCHS_STANDARD` l'archivio è universale: lo stesso `.app` va su Intel e
  Apple silicon (da macOS 15).
