# Capodanno 2027 — salvaschermo

Fuochi d'artificio sul mare di Terracina, con audio, auguri in 30 lingue e finale a cuore.
Per Linux con X11, pensato per due monitor affiancati (3840×1080).

![Finale su due monitor](screenshots/finale-due-monitor.jpg)

## Cosa si vede

- cielo stellato, luna che ruota, mare mosso e luci della città che brillano
- conto alla rovescia; a mezzanotte il 2026 diventa 2027
- auguri in 30 lingue
- ultimi fuochi a cuore con la firma «Auguri da Armando Grossi»

![Conto alla rovescia](screenshots/conto-alla-rovescia.jpg)
![Auguri su due monitor](screenshots/auguri-due-monitor.jpg)

| | |
|---|---|
| ![Attesa](screenshots/attesa.jpg) | ![Mezzanotte](screenshots/mezzanotte.jpg) |
| ![Finale](screenshots/finale-cuore.jpg) | |

Versione verticale per il telefono:

<img src="screenshots/verticale-auguri.jpg" width="270"> <img src="screenshots/verticale-finale.jpg" width="270">

## Installare il salvaschermo

Servono `mpv`, `python3-gi` (GTK 3), `xprop`, `xset` e le librerie X11/XScreenSaver (`libXss.so.1`).

1. Scaricare `capodanno.mp4` dalla pagina [Releases](../../releases/latest).
2. Copiare `capodanno.mp4` e `screensaver/capodanno.py` in `~/.local/share/capodanno/`.
3. Nei due file `.desktop` di `screensaver/` sostituire `UTENTE` con il proprio nome utente.
4. Copiare `Capodanno.desktop` sulla scrivania e `capodanno-autostart.desktop` in `~/.config/autostart/`.

`capodanno.py` parte subito; `capodanno.py --attesa` aspetta 5 minuti di inattività o la mezzanotte.
Con mouse o tastiera si esce. La data di mezzanotte è la costante `MIDNIGHT` nel file.

## Accendere e spegnere

`screensaver/interruttore.py` accende o spegne il salvaschermo, anche per i prossimi accessi.
Copialo con le due icone `salvaschermo-*.png` in `~/.local/share/capodanno/`, poi lancia
`python3 ~/.local/share/capodanno/interruttore.py --stato`: sulla scrivania compare l'icona
**Salvaschermo ACCESO / SPENTO**, e ogni clic cambia stato.

<img src="screensaver/salvaschermo-acceso.png" width="96"> <img src="screensaver/salvaschermo-spento.png" width="96">

## Rigenerare i video

`sh genera.sh` crea le versioni a due monitor (`pano`), 16:9 (`wide`) e verticale (`vert`) in `uscita/`.
Lo script raccoglie in una forma generica i passaggi usati per i video pubblicati, ma la codifica
non è stata provata così com'è. Con poca memoria: `CAPO_PROC=4 sh genera.sh`.

## Materiali

- Suoni: registrazioni CC0 da [Freesound](https://freesound.org) (il nome del file è il numero del suono).
- Luna: mappa NASA LRO.
- Fondale: `terracina.png`, immagine notturna di Terracina.
