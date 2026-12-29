Media Pocket 2 | Windows 10 and 11 desktop

Install Python 3.12 64-bit from python.org with the launcher.
Extract all files to a writable permanent folder. Double-click Start.bat.
The first launch installs dependencies from PyPI into .desktop and
creates a Media Pocket desktop shortcut. Keep the extracted folder.
If the shortcut fails, launch Start.bat for diagnostic output.
To refresh dependencies and recreate the shortcut, delete .desktop/ready
and run Start.bat again. For YouTube, install Deno from deno.com and
restart Windows so yt-dlp can use it.

Paste one public video link, choose the maximum height and press Download.
Best available has no height limit. A lower resolution may be used when
the requested height is unavailable. Portrait clips use vertical height.
Progress restarts for each stream. Allow space for temporary files.
The app requires both video and audio. It copies the video codec and
encodes sound to AAC, then checks the first second of both streams.
It cannot restore sound missing or muted in the original. Some video
codecs may require a different player. Existing files are preserved.

Video links accepted from YouTube, Instagram, Facebook, TikTok, Vimeo,
Dailymotion, Reddit, Twitch, X, Bilibili and Pinterest. Availability varies
by post and site. Use individual recorded videos, not live streams or feeds.
Photos mode accepts Instagram /p/ posts and Facebook photo page previews.
A preview may be smaller or different from the original. No login support.
Only save material you have permission to download under site rules.

Developers can run python test_media.py in the installed environment.
The test generates local media and uses a loopback server.

VERSION 2.1 | Installation with GitHub updates (recommended)
Install Python 3.12 and Git for Windows with Git Credential Manager.
Run Install.bat instead of Start.bat for the first installation.
Sign in using a GitHub account with access to Ahmed-rbr/MediaPocket.
The installer clones desktop-v2 into %LOCALAPPDATA%\MediaPocket.
Use the new desktop shortcut thereafter. You can remove the installer ZIP.
Click Check for updates to close, check GitHub and reopen the app.
Only fast-forward changes from desktop-v2 are applied. Changes pushed
only to main will not be installed. If dependency refresh fails, rerun
Start.bat inside the installed folder. Downloads live separately.
