import os, sys, subprocess, tempfile, shutil, re
from pathlib import Path
from urllib.parse import urlsplit
from html.parser import HTMLParser
import imageio_ffmpeg

SITES = ('youtube.com','youtu.be','facebook.com','fb.watch','instagram.com',
         'tiktok.com','vimeo.com','dailymotion.com','dai.ly','reddit.com','redd.it',
         'twitch.tv','x.com','twitter.com','bilibili.com','pinterest.com','pin.it')
HEIGHTS = [144,240,360,480,720,1080,1440,2160,4320]
FLAGS = getattr(subprocess,'CREATE_NO_WINDOW',0)
PYTHON = str(Path(sys.executable).with_name("python.exe")) if os.name=="nt" else sys.executable

def site(url):
    u=urlsplit(url)
    h=u.hostname or ''
    if u.scheme=='https' and u.username is None and not any(c.isspace() for c in url):
        for domain in SITES:
            if h==domain or h.endswith('.'+domain):
                return domain
    raise ValueError('Paste a supported HTTPS video or post link.')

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

def selector(height):
    cap=f'[height<={height}]' if height else ''
    # Strict bv and ba select separate streams. b requires both streams.
    return f'bv{cap}+ba/b{cap}'

def run(cmd, report):
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            creationflags=FLAGS,encoding='utf-8',errors='replace') as proc:
        last=''
        for line in proc.stdout:
            line=line.strip()
            if line:
                last=line
                match=re.search(r'\[download\]\s+([0-9.]+)%',line)
                if match: report('Downloading stream',int(float(match[1])))
                if '[Merger]' in line: report('Combining streams',-1)
        if proc.wait():
            raise RuntimeError(last[:350] or 'Download failed. Try a public post.')

def finish(ff,source,target,report):
    report('Preparing MP4 with AAC audio',-1)
    opts=[str(ff),'-nostdin','-v','error','-y','-i',str(source),
          '-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-b:a','192k',
          '-movflags','+faststart',str(target)]
    try:
        run(opts,report)
        report('Checking picture and sound',-1)
        run([str(ff),'-nostdin','-v','error','-xerror','-i',str(target),
             '-map','0:v:0','-map','0:a:0','-t','1','-abort_on','empty_output_stream',
             '-f','null','-'],report)
    except RuntimeError as e:
        raise RuntimeError('Could not create a playable MP4 with sound. '+str(e)) from e

def publish(src,d):
    for n in range(10000):
        out=d/(src.name if not n else f'{src.stem} ({n}){src.suffix}')
        try:
            with out.open('xb') as dst:
                try:
                    with src.open('rb') as inp: shutil.copyfileobj(inp,dst)
                except Exception:
                    dst.close()
                    out.unlink(missing_ok=True)
                    raise
            return out
        except FileExistsError: continue
    raise RuntimeError('Choose another folder.')

def video(url,height,d,tmp,report):
    ff=tmp/('ffmpeg.exe' if os.name=='nt' else 'ffmpeg')
    shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(),ff)
    manifest=tmp/'paths.txt'
    report('Finding video and audio',-1)
    run([PYTHON,'-m','yt_dlp','--ignore-config','--no-playlist','--no-simulate',
         '--windows-filenames','--encoding','utf-8','--newline','--no-colors',
         '--ffmpeg-location',str(ff),'-S','res,vcodec:h264,acodec:aac',
         '-f',selector(height),'--merge-output-format','mkv','-P',str(tmp),
         '-o','%(title).65s [%(id)s].%(ext)s','--print-to-file','after_move:filepath',
         str(manifest),url],report)
    if not manifest.exists(): raise RuntimeError('No video with audio was available.')
    paths=manifest.read_text(encoding='utf-8').splitlines()
    ready=tmp/'ready'
    ready.mkdir()
    for path in paths:
        src=Path(path)
        finish(ff,src,ready/(src.stem+'.mp4'),report)
    files=list(ready.glob('*.mp4'))
    if not files: raise RuntimeError('No video was downloaded.')
    return [publish(f,d) for f in files]

def download(url,height,photos,d,report):
    s=site(url)
    d.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=d,prefix='.mp-') as folder:
        tmp=Path(folder)
        if not photos: return video(url,height,d,tmp,report)
        report('Looking for photos',-1)
        if s=='facebook.com': facebook(url,tmp)
        elif s=='instagram.com' and urlsplit(url).path.startswith('/p/'):
            run([PYTHON,'-m','gallery_dl','--config-ignore','-D',str(tmp),
                 '--filter',"extension in ('jpg','jpeg','png','webp','avif')",url],report)
        else: raise ValueError('Use an Instagram /p/ post or a Facebook photo link.')
        files=[p for p in tmp.iterdir() if p.suffix.lower() in {'.jpg','.jpeg','.png','.webp','.avif'}]
        if not files: raise RuntimeError('No public photos found.')
        return [publish(p,d) for p in files]
