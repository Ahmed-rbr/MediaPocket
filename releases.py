import hashlib, re, os, tempfile
from pathlib import Path
from urllib.parse import urlsplit
import requests
from PySide6.QtCore import QThread, Signal

VERSION = (2,3,0)
REPO = 'Ahmed-rbr/MediaPocket'
API = f'https://api.github.com/repos/{REPO}/releases/latest'
HOSTS = {'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}

def select(data,current=VERSION):
    tag=data['tag_name']
    if data.get('draft') or data.get('prerelease'): return
    m=re.fullmatch(r'v?(\d+)\.(\d+)(?:\.(\d+))?',tag)
    if not m: return
    ver=tuple(map(int,m.groups('0')))
    if ver<=current: return
    names=['MediaPocket-Setup-'+'.'.join(map(str,ver))+'.exe']
    if not ver[2]: names.append(f'MediaPocket-Setup-{ver[0]}.{ver[1]}.exe')
    for a in data['assets']:
        if a['name'] not in names: continue
        url=f"https://github.com/{REPO}/releases/download/{tag}/{a['name']}"
        if (a['browser_download_url']==url and 0<a['size']<=600*1024**2
            and re.fullmatch('sha256:[0-9a-f]{64}',a.get('digest') or '')):
            return tag,url,a['size'],a['digest'][7:]
    raise ValueError('No verified Windows installer is available for this release.')

def fetch(info,progress,folder):
    tag,url,size,digest=info
    folder.mkdir(parents=True,exist_ok=True)
    for _ in range(4):
        parsed=urlsplit(url)
        if parsed.scheme!='https' or parsed.netloc not in HOSTS:
            raise ValueError('Unexpected download location.')
        with requests.get(url,stream=True,allow_redirects=False,timeout=(6,25)) as r:
            if r.is_redirect:
                url=r.headers['Location']
                continue
            r.raise_for_status()
            if r.status_code!=200: raise ValueError('Incomplete response.')
            h=hashlib.sha256()
            count=0
            with tempfile.NamedTemporaryFile(dir=folder,suffix='.part',delete=False) as out:
                tmp=Path(out.name)
                try:
                    for chunk in r.iter_content(262144):
                        count+=len(chunk)
                        if count>size: raise ValueError('Unexpected file size.')
                        h.update(chunk)
                        out.write(chunk)
                        progress(int(count*100/size))
                    if count!=size or h.hexdigest()!=digest:
                        raise ValueError('Installer verification failed.')
                except BaseException:
                    out.close()
                    tmp.unlink(missing_ok=True)
                    raise
            dest=folder/f'MediaPocket-Setup-{tag}.exe'
            tmp.replace(dest)
            return dest
    raise ValueError('Too many redirects.')

class ReleaseJob(QThread):
    progress=Signal(int)
    def __init__(self,parent,info=None):
        super().__init__(parent)
        self.info=info
        self.error=None
        self.result=None
    def run(self):
        try:
            if self.info:
                folder=Path(os.environ.get('LOCALAPPDATA',tempfile.gettempdir()))/'MediaPocket'/'Updates'
                self.result=fetch(self.info,self.progress.emit,folder)
            else:
                with requests.get(API,timeout=(4,7),allow_redirects=False) as r:
                    r.raise_for_status()
                    self.result=select(r.json())
        except Exception as e:
            self.error=str(e) if type(e) is ValueError else 'GitHub is unavailable. Try again later.'
