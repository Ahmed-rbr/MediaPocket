from releases import ReleaseJob
from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import QTimer
import sys, os, subprocess
from pathlib import Path
from PySide6.QtCore import QThread, Signal, QSettings, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QLineEdit,QComboBox,
    QPushButton,QVBoxLayout,QHBoxLayout,QProgressBar,QFileDialog)
from engine import download, HEIGHTS

class Task(QThread):
    progress=Signal(str,int)
    result=Signal(str,bool)
    def run(self):
        try:
            files=download(*self.args,self.progress.emit)
            msg=files[0].name if len(files)==1 else f'{len(files)} files'
            self.result.emit('Saved  •  '+msg,True)
        except Exception as e:
            self.result.emit(str(e)[:400],False)

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Media Pocket  2')
        self.resize(720,610)
        self.settings=QSettings('MediaPocket','Desktop')
        self.setStyleSheet("""
        QWidget {background:#101827;color:#ecf2ff;font: 15px 'Segoe UI';}
        QLabel#title {font-size:32px;font-weight:700;}
        QLabel#small {font-size:13px;color:#adbed9;}
        QLabel#brand {color:#62e2c0;font-weight:700;}
        QLineEdit,QComboBox,QPushButton {padding:11px;border-radius:8px;
        background:#202e46;border:1px solid #34435d;}
        QLineEdit:focus,QComboBox:focus {border-color:#62e2c0;}
        QPushButton:hover {background:#304465;}
        QPushButton#go {background:#61e4bd;color:#06291f;font-weight:700;padding:14px;}
        QPushButton#go:hover {background:#9ef4d9;}
        QPushButton#go:disabled {background:#668a8c;}
        QProgressBar {background:#273751;border:none;border-radius:4px;}
        QProgressBar::chunk {background:#61e4bd;border-radius:4px;}
        """)
        box=QVBoxLayout(self)
        box.setContentsMargins(34,28,34,28)
        box.setSpacing(12)
        def label(text,name=''):
            w=QLabel(text)
            w.setObjectName(name)
            w.setWordWrap(True)
            box.addWidget(w)
            return w
        def row(*items):
            layout=QHBoxLayout()
            for item in items: layout.addWidget(item)
            box.addLayout(layout)
        def button(title,slot):
            w=QPushButton(title)
            w.clicked.connect(slot)
            return w
        brand=QLabel('MEDIA POCKET     /     2.3')
        brand.setObjectName('brand')
        self.update_button=button('Check for updates',lambda:self.updates())
        logo=QLabel()
        logo.setPixmap(QApplication.windowIcon().pixmap(44,44))
        logo.setFixedWidth(48)
        row(logo,brand,self.update_button)
        label('Save a video or photo','title')
        label('YouTube, Instagram, Facebook, TikTok, Vimeo, Dailymotion, Reddit, Twitch, X, Bilibili and Pinterest','small')
        box.addSpacing(6)
        self.link=QLineEdit()
        self.link.setPlaceholderText('Paste a public video or post link')
        self.paste=button('Paste',lambda:self.link.setText(QApplication.clipboard().text().strip()))
        row(self.link,self.paste)
        self.mode=QComboBox()
        self.mode.addItems(['Video with audio  ·  MP4','Photos'])
        self.quality=QComboBox()
        self.quality.addItem('Best available',None)
        for h in reversed(HEIGHTS): self.quality.addItem(f'Up to {h}p',h)
        self.quality.setCurrentIndex(max(0,self.quality.findData(int(self.settings.value('height',0)))))
        row(self.mode,self.quality)
        self.hint=label('','small')
        self.mode.currentIndexChanged.connect(self.update_mode)
        self.update_mode()
        label('Save location')
        self.folder=QLineEdit(self.settings.value('folder',str(Path.home()/'Downloads'/'Media Pocket')))
        self.folder.setReadOnly(True)
        self.browse=button('Browse',self.choose)
        row(self.folder,self.browse)
        self.go=button('Download',self.start)
        self.go.setObjectName('go')
        row(self.go,button('Open folder',self.open_folder))
        self.bar=QProgressBar()
        self.bar.setFixedHeight(8)
        self.bar.setTextVisible(False)
        box.addWidget(self.bar)
        self.status=label('Ready for a link.')
        self.status.setTextFormat(Qt.PlainText)
        box.addStretch()
        label('Only save content you own or have permission to download.','small')
        self.offer=self.updater=None
        QTimer.singleShot(300,lambda:self.updates(True))
        self.job=Task(self)
        self.job.progress.connect(self.progress)
        self.job.result.connect(self.result)
        self.job.finished.connect(lambda:self.busy(False))
        self.link.returnPressed.connect(self.go.click)

    def update_mode(self):
        photo=self.mode.currentIndex()==1
        self.quality.setEnabled(not photo)
        self.hint.setText('Instagram photo posts or Facebook preview images only.' if photo else
                          'Select a maximum video height. Sound is required.')
    def choose(self):
        path=QFileDialog.getExistingDirectory(self,'Save location',self.folder.text())
        if path:
            self.folder.setText(path)
            self.settings.setValue('folder',path)
    def open_folder(self):
        try:
            path=Path(self.folder.text())
            path.mkdir(exist_ok=True,parents=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        except OSError as e: self.status.setText(str(e))
    def busy(self,state):
        for w in (self.mode,self.link,self.quality,self.browse,self.go,self.paste,self.update_button):
            w.setEnabled(not state)
        if self.updater: self.update_button.setEnabled(False)
        if not state: self.update_mode()
        self.go.setText('Working…' if state else 'Download')
    def progress(self,msg,value):
        self.bar.setRange(0,0 if value<0 else 100)
        self.bar.setValue(max(value,0))
        self.status.setText(msg+(f'  {value}%' if value>=0 else ''))
    def result(self,msg,ok):
        self.bar.setRange(0,100)
        self.bar.setValue(100 if ok else 0)
        self.status.setStyleSheet('color:'+('#62e2c0' if ok else '#ffaf99'))
        self.status.setText(msg)
    def start(self):
        if self.job.isRunning(): return
        height=self.quality.currentData()
        self.settings.setValue('height',height or 0)
        self.job.args=(self.link.text().strip(),height,bool(self.mode.currentIndex()),Path(self.folder.text()))
        self.busy(True)
        self.status.setStyleSheet('')
        self.progress('Starting…',-1)
        self.job.start()
    def updates(self,automatic=False):
        if self.updater or self.job.isRunning(): return
        if self.offer:
            tag,_,size,_=self.offer
            reply=QMessageBox.question(self,'Media Pocket update',
                f'Download {tag} ({size/1048576:.0f} MB) from GitHub?\n\nAfter verification, Media Pocket will close and open the Windows setup wizard. Your downloads will stay in place.',
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
            if reply!=QMessageBox.Yes: return
            self.busy(True)
            self.status.setStyleSheet('')
            self.progress('Downloading update',0)
        self.automatic=automatic
        self.updater=ReleaseJob(self,self.offer)
        self.update_button.setEnabled(False)
        self.update_button.setText('Updating…' if self.offer else 'Checking…')
        self.updater.progress.connect(lambda n:self.progress('Downloading update',n))
        self.updater.finished.connect(self.update_done)
        self.updater.start()

    def update_done(self):
        task=self.updater
        self.updater=None
        task.deleteLater()
        if task.info: self.busy(False)
        self.update_button.setEnabled(not self.job.isRunning())
        self.update_button.setText('Check for updates')
        if task.error:
            self.offer=None
            if self.automatic: self.update_button.setToolTip(task.error)
            else: self.result(task.error,False)
        elif task.info:
            try:
                os.startfile(str(task.result))
                self.close()
            except OSError:
                self.result('Could not launch setup. Open '+str(task.result),False)
        elif task.result:
            self.offer=task.result
            self.update_button.setText('Install '+self.offer[0])
            self.update_button.setToolTip('A new Windows release is available on GitHub.')
            if not self.automatic: self.updates()
        elif not self.automatic:
            QMessageBox.information(self,'Media Pocket','You have the latest available version.')
    def closeEvent(self,event):
        if self.updater:
            self.hint.setText("Please wait for the update request to finish.")
            event.ignore()
            return
        if self.job.isRunning():
            self.hint.setText('Wait for the current download to finish before closing.')
            event.ignore()
        else: event.accept()

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    if os.name=='nt':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('MediaPocket.Desktop')
        os.environ['PATH']=str(root)+os.pathsep+os.environ.get('PATH','')
        os.environ['QT_PLUGIN_PATH']=str(root/'packages'/'PySide6'/'plugins')
    app=QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(root/'MediaPocket.ico')))
    app.setStyle('Fusion')
    win=Window()
    win.show()
    sys.exit(app.exec())
