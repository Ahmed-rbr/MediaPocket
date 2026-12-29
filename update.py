"""Run from the managed desktop installation in a visible console."""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REMOTE = 'https://github.com/Ahmed-rbr/MediaPocket.git'
BRANCH = 'desktop-v2'

def sync(root):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True).strip()
    if git('remote','get-url','origin') != REMOTE:
        raise RuntimeError('Unexpected GitHub remote. Update stopped.')
    if git('branch','--show-current') != BRANCH:
        raise RuntimeError('Unexpected checkout. Update stopped.')
    if git('status','--porcelain','--untracked-files=no'):
        raise RuntimeError('Local edits found. Save them before updating.')
    before = git('rev-parse','HEAD')
    git('fetch','--no-tags','origin','refs/heads/'+BRANCH)
    after = git('rev-parse','FETCH_HEAD')
    if before == after:
        return False
    git('merge-base','--is-ancestor',before,after)
    git('merge','--ff-only',after)
    return True

if __name__ == '__main__':
    time.sleep(1)
    try:
        print('Checking GitHub for Media Pocket updates...', flush=True)
        if sync(ROOT):
            (ROOT/'.desktop'/'ready').unlink(missing_ok=True)
            print('Updated. Refreshing dependencies and shortcut.')
        else:
            print('Already up to date.')
        time.sleep(2)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print('Update incomplete.',exc)
        input('Press Enter to reopen Media Pocket.')
    subprocess.Popen(['cmd.exe','/d','/c','Start.bat'], cwd=ROOT,
                     creationflags=subprocess.CREATE_NEW_CONSOLE)
