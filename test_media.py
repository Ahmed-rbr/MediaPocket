import engine as e
import json, threading, subprocess, tempfile, functools, http.server, unittest
from pathlib import Path
from unittest.mock import patch

class Media(unittest.TestCase):
    def test_split(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            server=http.server.ThreadingHTTPServer(('127.0.0.1',0),
                functools.partial(http.server.SimpleHTTPRequestHandler,directory=folder))
            threading.Thread(target=server.serve_forever,daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            ff=e.imageio_ffmpeg.get_ffmpeg_exe()
            formats=[]
            for name,gen,h in [('small.mp4','color=s=320x240',240),('big.mp4','color=s=640x360',360),('a.m4a','sine=frequency=400',0)]:
                subprocess.check_call([ff,'-loglevel','error','-f','lavfi','-i',gen,'-t','2',str(d/name)])
                formats.append(dict(url=f'http://127.0.0.1:{server.server_port}/'+name,
                    format_id=name,height=h,vcodec='avc1' if h else 'none',acodec='none' if h else 'aac'))
            info=d/'test.json'
            info.write_text(json.dumps(dict(id='1',title='Test',extractor='generic',extractor_key='Generic',formats=formats)))
            original=e.run
            def local(cmd,report):
                if 'yt_dlp' in cmd: cmd=cmd[:-1]+['--load-info-json',str(info)]
                original(cmd,report)
            with patch.object(e,'run',local):
                for cap,res in [(240,'320x240'),(None,'640x360')]:
                    out=e.download('https://youtu.be/test',cap,False,d,print)[0]
                    data=subprocess.run([ff,'-i',str(out)],capture_output=True).stderr.decode()
                    self.assertIn(res,data)
                    self.assertIn('Audio: aac',data)
            with self.assertRaises(RuntimeError):
                e.finish(ff,d/'small.mp4',d/'fail.mp4',print)

if __name__=='__main__': unittest.main()
