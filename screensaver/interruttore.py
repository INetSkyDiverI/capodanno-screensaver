#!/usr/bin/env python3
"""Accende o spegne il salvaschermo di Capodanno (anche per i prossimi accessi).
Uso: interruttore.py          cambia stato
     interruttore.py --stato  aggiorna solo l'icona sulla scrivania"""
import hashlib,os,re,signal,subprocess,sys,time
from pathlib import Path

BASE=Path(__file__).resolve().parent
AUTOSTART=Path.home()/'.config/autostart'
NAME='Salvaschermo.desktop'

def watchers():
    """I processi 'capodanno.py --attesa' dell'utente."""
    found=[]
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            args=(proc/'cmdline').read_bytes().split(b'\0')
            if proc.stat().st_uid==os.getuid() and b'--attesa' in args and any(a.endswith(b'capodanno.py') for a in args):
                found.append(int(proc.name))
        except OSError:pass
    return found

def autostart(on):
    for path in AUTOSTART.glob('capodanno*.desktop'):
        text=re.sub(r'(?m)^Hidden=.*\n?','',path.read_text(encoding='utf-8'))
        if not on:text=text.rstrip('\n')+'\nHidden=true\n'
        path.write_text(text,encoding='utf-8')

def desktop():
    try:return Path(subprocess.run(['xdg-user-dir','DESKTOP'],capture_output=True,text=True).stdout.strip() or Path.home()/'Desktop')
    except OSError:return Path.home()/'Desktop'

def launcher(on):
    path=desktop()/NAME
    path.write_text(f'''[Desktop Entry]
Type=Application
Name=Salvaschermo {"ACCESO" if on else "SPENTO"}
Comment=Clic per {"spegnere" if on else "accendere"} il salvaschermo di Capodanno
Exec=/usr/bin/python3 "{Path(__file__).resolve()}"
Icon={BASE/("salvaschermo-acceso.png" if on else "salvaschermo-spento.png")}
Terminal=false
''',encoding='utf-8')
    path.chmod(0o755)
    # XFCE considera "fidato" un lanciatore solo se l'impronta corrisponde
    subprocess.run(['gio','set',str(path),'metadata::xfce-exe-checksum',hashlib.sha256(path.read_bytes()).hexdigest()],capture_output=True)

def main():
    if '--stato' in sys.argv:return launcher(bool(watchers()))
    running=watchers()
    if running:
        for pid in running:os.kill(pid,signal.SIGTERM)
        for _ in range(50):                          # aspetto che si chiuda davvero
            if not watchers():break
            time.sleep(.1)
        autostart(False)
    else:
        autostart(True)
        subprocess.Popen([sys.executable,str(BASE/'capodanno.py'),'--attesa'],start_new_session=True,
                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        time.sleep(1)
    on=bool(watchers())
    launcher(on)
    message='Salvaschermo acceso: parte dopo 5 minuti di inattività' if on else 'Salvaschermo spento'
    print(message)
    try:subprocess.run(['notify-send','-i',str(BASE/('salvaschermo-acceso.png' if on else 'salvaschermo-spento.png')),'Capodanno 2027',message])
    except OSError:pass

if __name__=='__main__':main()
