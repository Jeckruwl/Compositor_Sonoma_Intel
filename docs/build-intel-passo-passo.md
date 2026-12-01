# Compositor su MacBook Pro 2018 Intel — guida passo-passo

Ogni passo è **un comando su una riga** da incollare nel Terminale, seguito da **cosa devi leggere**
se è andato bene e da cosa fare se non torna.

Macchina di riferimento: MacBook Pro Intel (x86_64), **macOS 15.8.x**, solo Command Line Tools.

> Con le sole Command Line Tools (`swift --version` dice `Swift 6.1.x`) **nessun** comando `xcode*` funziona,
> `-runFirstLaunch` compreso: si fermano tutti sullo stesso errore. Prima si installa Xcode (passi 2 e 3).
Durata totale: **2–4 ore**, quasi tutta attesa di download e compilazione.

Apri il Terminale (⌘Spazio → "Terminale") e lavora da casa (`~`).

---

## PASSO 0 — Fotografia della macchina

Copia questi 4 comandi uno per uno.

```bash
sw_vers -productVersion
```

> **Devi leggere:** `15.8.3` (va bene qualunque `15.x`). Se leggi `26.x` sei su Tahoe: va ancora
> bene, ma non serve questa guida. Se leggi `14.x` o meno, fermati e dimmelo.

```bash
xcode-select -p
```

> **Devi leggere:** `/Library/Developer/CommandLineTools` (è il tuo caso) oppure
> `/Applications/Xcode.app/Contents/Developer` (allora Xcode c'è già: salta al passo 3).

```bash
ls -d /Applications/Xcode*.app 2>/dev/null || echo "nessun Xcode in /Applications"
```

> **Devi leggere:** `nessun Xcode in /Applications` → serve scaricare Xcode (passo 2).
> Se stampa un percorso, Xcode c'è: vai al passo 3.

```bash
df -h / | tail -1
```

> **Devi leggere:** una riga con la colonna `Avail` (disponibile). **Servono almeno 40 GB.**
> Se ne hai meno: svuota il Cestino, `sudo rm -rf ~/Library/Developer/Xcode/DerivedData/*`,
> e cancella i `.xip` vecchi in `~/Downloads`.

---

## PASSO 1 — Verifica git (già presente con le Command Line Tools)

```bash
git --version
```

> **Devi leggere:** `git version 2.x.x (Apple Git-...)`. Se invece dice
> `xcode-select: note: no developer tools were found`, esegui `xcode-select --install`,
> accetta la finestra e ripeti.

---

## PASSO 2 — Scarica Xcode 26.3 **Universal** (unico passo col browser)

Non esiste un comando affidabile: Apple richiede il login. Apri questa pagina, entra con un
**Apple ID gratuito**, cerca `Xcode 26.3` e scarica il file che finisce in **`_Universal.xip`**:

<https://developer.apple.com/download/all/?q=Xcode%2026.3>

> **Devi scaricare:** `Xcode_26.3_Universal.xip`, circa **10–12 GB**. **Non** il file senza
> "Universal": quello è solo Apple silicon e su Intel non si avvia.
>
> **Perché la 26.3 e non la più recente:** da **26.4 in poi Xcode richiede macOS Tahoe 26.2** e su
> 15.8 non parte. La 26.3 è l'ultima che gira su Sequoia. L'App Store oggi offre la 27.x: **non** usarla.

Controlla che il file sia completo (il download di 12 GB a volte si interrompe):

```bash
ls -lh ~/Downloads/Xcode_26.3_Universal.xip
```

> **Devi leggere:** una dimensione intorno a **10–12 GB** (`-rw-r--r--@ ... 11G ...`).
> Se leggi 500 MB o 2 GB, il download è incompleto: riscaricalo.

---

## PASSO 3 — Scompatta e installa Xcode

```bash
cd ~/Downloads && xip --expand Xcode_26.3_Universal.xip
```

> **Devi leggere:** nessun messaggio per molti minuti (10–30), poi il prompt torna.
> Alla fine: `ls -d ~/Downloads/Xcode.app` deve stampare il percorso.
> **Se dice `xip: unable to expand`**: disco pieno, oppure `.xip` incompleto (torna al passo 2).

```bash
sudo mv ~/Downloads/Xcode.app /Applications/Xcode_26.3.app
```

> **Devi leggere:** la richiesta della password di amministratore, poi niente altro.
> Il nome con la versione serve a non confonderlo con eventuali Xcode futuri.

```bash
sudo xcode-select -s /Applications/Xcode_26.3.app/Contents/Developer
```

> **Devi leggere:** niente (nessun output = successo).

```bash
sudo xcodebuild -license accept
```

> **Devi leggere:** niente, oppure `xcodebuild: note: ...`. Se chiede di leggere la licenza, premi
> `q` e poi scrivi `agree`.

```bash
sudo xcodebuild -runFirstLaunch
```

> **Devi leggere:** qualche riga su componenti in installazione (2–10 minuti, serve rete).
> Se dice `xcodebuild: error: Failed to locate Xcode`: il passo `xcode-select` non è andato a buon fine.

**Verifica finale del passo:**

```bash
xcodebuild -version
```

> **Devi leggere:** due righe, `Xcode 26.3` e `Build version 17C529` (il build number può variare).
>
> Se invece leggi ancora `requires Xcode, but active developer directory ... is a command line
> tools instance`, rilancia `sudo xcode-select -s /Applications/Xcode_26.3.app/Contents/Developer`
> e riprova. Se leggi `requires macOS Tahoe 26.2`, hai installato una 26.4 o superiore: torna al passo 2.

```bash
swift --version
```

> **Devi leggere:** `Apple Swift version 6.2.x (swiftlang-...)` con `Target: x86_64-apple-macosx...`.

---

## PASSO 4 — Scarica il codice

```bash
git clone https://github.com/Jeckruwl/Compositor_Sonoma_Intel.git ~/Compositor_Sonoma_Intel
```

> **Devi leggere:** `Cloning into '/Users/tobia/Compositor_Sonoma_Intel'...` e poi
> `remote: Enumerating objects: ... done.` (circa 300 MB, 1–5 minuti).

```bash
cd ~/Compositor_Sonoma_Intel && git checkout arena/12e9ae17-compositor-sonoma-intel
```

> **Devi leggere:** `branch 'arena/12e9ae17-compositor-sonoma-intel' set up to track 'origin/...'`
> e `Switched to a new branch ...`.

```bash
git log --oneline -3
```

> **Devi leggere** in cima almeno queste due righe:
>
> ```
> 817a2b1 Guide: the missing-Xcode error and how to point the toolchain at Xcode
> 896828e Build Compositor for Intel Macs on macOS 15
> ```
>
> Se non ci sono, sei sul branch sbagliato: rifai il `git checkout` qui sopra.

---

## PASSO 5 — Scarica l'unica dipendenza (Sparkle)

```bash
cd ~/Compositor_Sonoma_Intel && xcodebuild -resolvePackageDependencies -project Compositor.xcodeproj -scheme Compositor
```

> **Devi leggere** alla fine:
>
> ```
> Resolved source packages:
>   Sparkle: https://github.com/sparkle-project/Sparkle @ 2.10.0
> ```
>
> **Se dice `Failed to resolve dependencies` / `unable to download`**: rete o proxy. Riprova; se hai
> un proxy aziendale, esporta `http_proxy`/`https_proxy` prima di rilanciare.

---

## PASSO 6 — Compila (il passo lungo: 20–45 minuti su Intel)

Comando unico, solo Intel (più veloce, è quello che ti serve):

```bash
cd ~/Compositor_Sonoma_Intel && xcodebuild build -project Compositor.xcodeproj -scheme Compositor -configuration Release -destination 'platform=macOS,arch=x86_64' -derivedDataPath DerivedData CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO DEVELOPMENT_TEAM="" ONLY_ACTIVE_ARCH=YES ARCHS=x86_64 REGISTER_APP_GROUPS=NO SWIFT_COMPILATION_MODE=singlefile SWIFT_ENABLE_BATCH_MODE=NO 2>&1 | tee ~/compositor-build.log | python3 scripts/build-live-filter.py
```

> **Devi leggere**, in fondo:
>
> ```
> ** BUILD SUCCEEDED **
> ```
>
> Vedrai centinaia di righe scorrere (compilazione di 312 file Swift e dei kernel C) e **decine di
> warning gialli**: sono normali, l'unica riga che conta è quella finale. Il log completo resta in
> `~/compositor-build.log`.
>
> **Se leggi `** BUILD FAILED **`**, estrai gli errori veri con questo comando e mandameli:
>
> ```bash
> grep -n "error:" ~/compositor-build.log | head -20
> ```

---

## PASSO 7 — Verifica che sia davvero Intel-nativa e per macOS 15

```bash
lipo -archs ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app/Contents/MacOS/Compositor
```

> **Devi leggere:** `x86_64` (con il solo-Intel). Se avessi compilato la versione universale del
> passo 9, leggeresti `x86_64 arm64`.

```bash
otool -l ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app/Contents/MacOS/Compositor | grep -A4 LC_BUILD_VERSION | head -6
```

> **Devi leggere:** una riga con **`minos 15.0`** (e `sdk 26.x`, è normale: SDK nuovo, minimo vecchio).

```bash
/usr/libexec/PlistBuddy -c 'Print :LSMinimumSystemVersion' ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app/Contents/Info.plist
```

> **Devi leggere:** `15.0`

```bash
codesign -dv --verbose=2 ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app 2>&1 | head -6
```

> **Devi leggere:** tra le righe, `Identifier=com.wonderassembly.compositor` e `Signature=adhoc`.
> La firma ad-hoc va benissimo: l'app è compilata sul tuo Mac e non ha quarantena.

---

## PASSO 7.5 — Se all'avvio muore subito: `Library not loaded: @rpath/Sparkle.framework`

Sintomo: doppio click e l'app non compare mai. In `~/Library/Logs/DiagnosticReports/` un report
`Compositor-*.ips` con `EXC_CRASH / SIGABRT` e, in `TERMINAZIONE`, una riga così:

```
Library not loaded: @rpath/Sparkle.framework/Versions/B/Sparkle
Reason: ... code signature ... not valid for use in process:
        mapping process and mapped file (non-platform) have different Team IDs
```

Non è un crash dell'app: **`dyld` la uccide prima che parta**. L'app è firmata *ad-hoc* (nessuna
identità), il framework Sparkle dentro di lei porta la firma della *Sparkle Project*: con
l'hardened runtime macOS rifiuta di caricare codice di un'altra squadra.

**Soluzione, se non ti serve l'aggiornamento automatico** (e non ti serve: l'appcast ufficiale
parte da macOS 26): togli Sparkle da questa copia del repo.

```bash
cd ~/Compositor_Sonoma_Intel && python3 scripts/no-sparkle-local.py
```

> **Devi leggere:** un elenco di `fatto: ...` e `17 modifiche`. Poi ricompila con il comando del
> passo 6. L'app si apre; in *Impostazioni › Updates* resta la versione installata e un pulsante
> che porta alle release su GitHub.

Per tornare al progetto originale con Sparkle:

```bash
cd ~/Compositor_Sonoma_Intel && git checkout -- Compositor Compositor.xcodeproj
```

> Se preferisci **tenere** Sparkle, l'alternativa è firmare l'app con un'identità vera (un Apple ID
> gratuito basta: `CODE_SIGN_IDENTITY="Apple Development" DEVELOPMENT_TEAM=XXXXXXX`), che però
> richiede Xcode › Settings › Accounts e una sessione con Apple. Lo script è più rapido e non tocca
> account.

---

## PASSO 8 — Avvia

```bash
open ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app
```

> **Devi leggere:** la finestra di Compositor con la schermata iniziale (tab del progetto).
> Se macOS dice «Impossibile aprire perché proviene da uno sviluppatore non identificato»:
> `xattr -dr com.apple.quarantine ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app`
> e riapri.

**Prova rapida, nell'ordine (5 minuti):**

1. Trascina un JPEG o PNG nella finestra → deve comparire un tab con l'immagine.
2. Premere **B** e disegnare → pennello (questo usa il canvas Metal: è la parte che ho corretto per Intel).
3. Filtro **RGB Split** e **Liquify** → se il canvas resta nero o l'app si chiude, dimmelo: è la GPU.
4. **Camera Raw** su un file RAW, poi **Export PNG** (⇧⌘E).
5. Salva il progetto con ⌘S, chiudi e riapri il `.comp`.

---

## PASSO 9 (opzionale) — Versione universale, per distribuirla ad altri Mac

```bash
cd ~/Compositor_Sonoma_Intel && xcodebuild build -project Compositor.xcodeproj -scheme Compositor -configuration Release -destination 'generic/platform=macOS' -derivedDataPath DerivedData-Universal CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO DEVELOPMENT_TEAM="" ARCHS="x86_64 arm64" ONLY_ACTIVE_ARCH=NO REGISTER_APP_GROUPS=NO 2>&1 | tee ~/compositor-universal.log | tail -5
```

> **Devi leggere:** `** BUILD SUCCEEDED **`, e poi `lipo -archs` sul nuovo `.app` deve dire
> `x86_64 arm64`. Richiede circa il doppio del tempo e dello spazio.

---

## PASSO 10 (opzionale) — Test automatici (30–90 minuti su Intel)

Un solo file di test, per un controllo veloce:

```bash
cd ~/Compositor_Sonoma_Intel && xcodebuild test -project Compositor.xcodeproj -scheme Compositor -destination 'platform=macOS,arch=x86_64' -derivedDataPath DerivedData CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO DEVELOPMENT_TEAM="" -only-testing:CompositorTests/LayerTests 2>&1 | tail -15
```

> **Devi leggere:** `** TEST SUCCEEDED **` oppure `TEST FAILED` con il nome del test.
> Togli l'opzione `-only-testing:` per tutte le 854 prove.
>
> Se i test UI si bloccano con un avviso sull'automazione:
> `sudo automationmodetool enable-automationmode-without-authentication`

---

## PASSO 11 (opzionale) — Mettere l'app in Applicazioni

```bash
cp -R ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app /Applications/ && open /Applications/Compositor.app
```

> **Devi leggere:** l'app si apre da `/Applications`. Se la ricompili, ripeti questo comando per
> sostituire la copia vecchia (`rm -rf /Applications/Compositor.app` prima, se serve).

---

## Riepilogo: le righe che contano

```bash
sudo xcode-select -s /Applications/Xcode_26.3.app/Contents/Developer
sudo xcodebuild -license accept && sudo xcodebuild -runFirstLaunch
git clone https://github.com/Jeckruwl/Compositor_Sonoma_Intel.git ~/Compositor_Sonoma_Intel
cd ~/Compositor_Sonoma_Intel && git checkout arena/12e9ae17-compositor-sonoma-intel
xcodebuild -resolvePackageDependencies -project Compositor.xcodeproj -scheme Compositor
xcodebuild build -project Compositor.xcodeproj -scheme Compositor -configuration Release -destination 'platform=macOS,arch=x86_64' -derivedDataPath DerivedData CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO DEVELOPMENT_TEAM="" ONLY_ACTIVE_ARCH=YES ARCHS=x86_64 REGISTER_APP_GROUPS=NO
open ~/Compositor_Sonoma_Intel/DerivedData/Build/Products/Release/Compositor.app
```

---

## Se qualcosa non torna

Mandami **tre cose**: il comando che hai lanciato, le ultime 20 righe di output, e
`xcodebuild -version`. Le cause più probabili, già viste:

| Messaggio | Significato | Rimedio |
|---|---|---|
| `requires Xcode, but active developer directory ... is a command line tools instance` (anche con `sudo` e anche su `-runFirstLaunch`) | Xcode non è installato: le CLT non hanno `xcodebuild`, `-runFirstLaunch` né l'SDK macOS 26 | Passo 2 e 3. `swift --version` che dice `Swift 6.1.x` conferma che ci sono solo le CLT |
| `Xcode 26.x requires macOS Tahoe 26.2` | Xcode 26.4+ su Sequoia | Installa la 26.3 Universal |
| `Signing for "Compositor" requires a development team` | manca `DEVELOPMENT_TEAM=""` nel comando | Ripeti il passo 6 completo |
| `No such module 'Sparkle'` | pacchetti non risolti | Passo 5 |
| `the compiler is unable to type-check this expression in reasonable time` | espressione Swift troppo grande per il type-checker | Mandami file e riga: la spezzo io |
| `'...' is only available in macOS 26.0 or newer` | API sfuggita al controllo di disponibilità | Mandami file, riga e simbolo: la guardo io |
| Canvas nero, o crash aprendo RGB Split / Liquify | texture Metal sulla GPU Intel | Mandami il crash report: è la parte che sto seguendo |
| `BUILD FAILED` con `Command CodeSign failed` | firma | Aggiungi `CODE_SIGNING_ALLOWED=NO` al passo 6 (l'app parte lo stesso in locale) |
| `BUILD FAILED` ma `grep "error:"` non trova **nulla**, e in `~/Library/Logs/DiagnosticReports/` c'è uno `swift-frontend-*.ips` | il **compilatore** è crashato, non il codice (SIGSEGV in SILGen) | Trova il file con `grep -o "\-primary-file [^ ]*\.swift" ~/compositor-build.log`. Se è un corpo `View` enorme, va spezzato; se è una classe generica che eredita da AppKit, va tolto il generico. Nel repo entrambi i casi sono già risolti |

Il file `docs/build-intel-sonoma.md` nello stesso repository ha la parte discorsiva: requisiti,
perché serve ogni modifica al codice e i limiti noti su Intel.
