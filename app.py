import os, sys, subprocess, threading, queue, tempfile, shutil
from pathlib import Path
from urllib.parse import urlsplit
from html.parser import HTMLParser
import tkinter as tk
from tkinter import ttk, filedialog

def site(url):
    u=urlsplit(url)
    h=u.hostname or ''
    if u.scheme=='https' and not u.username and not any(c.isspace() for c in url):
        for domain in ('youtube.com','youtu.be','facebook.com','fb.watch','instagram.com'):
            if h==domain or h.endswith('.'+domain):
                return domain
    raise ValueError('Paste a full HTTPS link from YouTube, Facebook or Instagram.')

class Preview(HTMLParser):
    src=''
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta' and a.get('property')=='og:image' and not self.src:
            self.src=a.get('content','')

def facebook(url,d):
    import requests
    from PIL import Image
    r=requests.get(url,timeout=25)
    r.raise_for_status()
    p=Preview()
    p.feed(r.text)
    u=urlsplit(p.src)
    if u.scheme!='https' or not (u.hostname or '').endswith(('.fbcdn.net','.facebook.com','.fbsbx.com')):
        raise ValueError('No accessible Facebook preview. Try the individual public photo link.')
    with requests.get(p.src,stream=True,timeout=30) as r:
        r.raise_for_status()
        with tempfile.TemporaryFile() as f:
            for chunk in r.iter_content(65536):
                f.write(chunk)
                if f.tell()>30000000: raise ValueError('Preview too large.')
            f.seek(0)
            with Image.open(f) as im:
                im.verify()
                ext={'JPEG':'jpg','PNG':'png','WEBP':'webp'}[im.format]
            f.seek(0)
            with tempfile.NamedTemporaryFile(dir=d,prefix='Facebook-preview-',suffix='.'+ext,delete=False) as out:
                shutil.copyfileobj(f,out)

def download(url,mode,d):
    s=site(url)
    d.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,'-m']
    if mode=='Photos':
        if s=='facebook.com':
            facebook(url,d)
            return 'Saved Facebook preview. Check the image in your folder.'
        if s!='instagram.com' or not urlsplit(url).path.startswith('/p/'):
            raise ValueError('Use an Instagram /p/ post or a Facebook photo link.')
        cmd+=['gallery_dl','--config-ignore','-D',str(d),'--filter',"extension in ('jpg','jpeg','png','webp','avif')",url]
    else:
        import imageio_ffmpeg
        limit='' if mode=='Best video' else '[height<=720]'
        fmt=f'bv{limit}[ext=mp4]+ba[ext=m4a]/b{limit}[ext=mp4]/bv{limit}+ba/b{limit}'
        cmd+=['yt_dlp','--ignore-config','--no-playlist','--windows-filenames','--no-overwrites',
              '--ffmpeg-location',imageio_ffmpeg.get_ffmpeg_exe(),'-f',fmt,'--newline','-P',str(d),
              '-o','%(title).80s [%(id)s].%(ext)s',url]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace') as proc:
        last=''
        for line in proc.stdout:
            if line.strip():
                last=line.strip()
                events.put((False,last[-220:]))
        if proc.wait(): raise ValueError(last[-220:] or 'Download failed. Try another public link.')
    return 'Request finished. Check your folder for matching files.'

events=queue.Queue()
def work(url,mode,d):
    try:
        before=set(d.iterdir()) if d.exists() else set()
        msg=download(url,mode,d)
        if mode=='Photos' and not set(d.iterdir())-before:
            msg='No new photos. The post may be restricted, video-only or already saved.'
    except Exception as e: msg='Could not download. '+str(e)
    events.put((True,msg))

def main():
    root=tk.Tk()
    root.title('Media Pocket')
    root.geometry('640x460')
    root.minsize(550,450)
    pane=ttk.Frame(root,padding=28)
    pane.pack(fill='both',expand=True)
    pane.columnconfigure(0,weight=1)
    path=tk.StringVar(value=str(Path.home()/'Downloads'/'Media Pocket'))
    link=tk.StringVar()
    status=tk.StringVar(value='Ready for a public link.')
    def label(t,r,font=('Segoe UI',10)):
        ttk.Label(pane,text=t,font=font).grid(row=r,columnspan=2,sticky='w',pady=5)
    label('Media Pocket',0,('Segoe UI',23,'bold'))
    label('YouTube   /   Facebook   /   Instagram',1)
    ttk.Entry(pane,textvariable=link,font=('Segoe UI',11)).grid(row=2,column=0,sticky='ew',pady=10)
    def paste():
        try: link.set(root.clipboard_get().strip())
        except tk.TclError: status.set('Copy a link first.')
    ttk.Button(pane,text='Paste',command=paste).grid(row=2,column=1,padx=6)
    mode=ttk.Combobox(pane,state='readonly',values=['Best video','Video up to 720p','Photos'])
    mode.current(0)
    mode.grid(row=3,column=0,sticky='ew')
    label('Save to',4)
    ttk.Entry(pane,textvariable=path,state='readonly').grid(row=5,column=0,sticky='ew')
    ttk.Button(pane,text='Browse',command=lambda:path.set(filedialog.askdirectory() or path.get())).grid(row=5,column=1)
    bar=ttk.Progressbar(pane,mode='indeterminate')
    bar.grid(row=7,columnspan=2,sticky='ew')
    def start():
        button.configure(state='disabled')
        status.set('Connecting…')
        bar.start()
        threading.Thread(target=work,args=(link.get().strip(),mode.get(),Path(path.get())),daemon=True).start()
    button=ttk.Button(pane,text='Download',command=start,padding=9)
    button.grid(row=6,column=0,sticky='ew',pady=14)
    def show():
        d=Path(path.get())
        d.mkdir(parents=True,exist_ok=True)
        os.startfile(str(d))
    ttk.Button(pane,text='Open folder',command=show).grid(row=6,column=1,padx=6)
    ttk.Label(pane,textvariable=status,wraplength=480).grid(row=8,columnspan=2,sticky='w',pady=10)
    def poll():
        while not events.empty():
            done,msg=events.get()
            status.set(msg)
            if done:
                bar.stop()
                button.configure(state='normal')
        root.after(120,poll)
    poll()
    root.mainloop()
if __name__=='__main__': main()
