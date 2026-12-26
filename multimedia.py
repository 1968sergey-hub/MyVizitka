import io, time, shutil, uuid
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt,QTimer,QUrl,QThread,Signal
from PySide6.QtGui import QPixmap,QImage
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from core import ROOT,render
from motion import frame,export_mp4

class ExportWorker(QThread):
    result=Signal(str)
    def __init__(self,args,parent=None): super().__init__(parent); self.args=args
    def run(self):
        try: export_mp4(*self.args); self.result.emit('')
        except Exception as e: self.result.emit(str(e))

class Multimedia(QDialog):
    def __init__(self,parent,c,w,h,en=False):
        super().__init__(parent); self.c=c; self.en=en; self.tr=lambda a,b:b if en else a; self.setWindowTitle(self.tr('Видео и анимация','Video and animation')); self.resize(900,650); self.front=render(c,w,h); self.back=render(c,w,h,True); self.worker=None
        l=QVBoxLayout(self); self.tabs=QTabWidget(); l.addWidget(self.tabs,1)
        anim=QWidget(); a=QVBoxLayout(anim); self.preview=QLabel(); self.preview.setAlignment(Qt.AlignCenter); self.preview.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored); a.addWidget(self.preview,1); row=QHBoxLayout(); a.addLayout(row); self.mode=QComboBox(); self.mode.addItems([self.tr('Переворот','Flip'),self.tr('Золотой блик','Gold shimmer')]); row.addWidget(self.mode); self.duration=QSpinBox(); self.duration.setRange(3,15); self.duration.setValue(6); self.duration.setSuffix(' s'); row.addWidget(self.duration); self.export=QPushButton('MP4 720p'); row.addWidget(self.export); self.export.clicked.connect(self.save_video); self.status=QLabel(); a.addWidget(self.status); self.tabs.addTab(anim,self.tr('Анимация','Animation'))
        vid=QWidget(); v=QVBoxLayout(vid); self.video=QVideoWidget(); v.addWidget(self.video,1); self.player=QMediaPlayer(self); self.audio=QAudioOutput(self); self.player.setAudioOutput(self.audio); self.player.setVideoOutput(self.video); self.player.errorOccurred.connect(lambda *_: self.video_status.setText(self.player.errorString())); self.video_status=QLabel(); v.addWidget(self.video_status); r=QHBoxLayout(); v.addLayout(r)
        for ru,eng,fn in [('Загрузить MP4','Load MP4',self.pick),('Воспроизвести','Play',self.play),('Пауза','Pause',self.player.pause),('Удалить','Remove',self.remove)]:
            b=QPushButton(self.tr(ru,eng)); b.clicked.connect(fn); r.addWidget(b)
        self.tabs.addTab(vid,self.tr('Видеовизитка','Video card')); close=QPushButton(self.tr('Закрыть','Close')); close.clicked.connect(self.close); l.addWidget(close); self.clock=time.monotonic(); self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(80); self.tabs.currentChanged.connect(lambda _:self.player.pause()); self.update_source()
    def update_source(self):
        self.player.stop(); p=self.c.get('video'); self.player.setSource(QUrl.fromLocalFile(str(Path(p).resolve())) if p else QUrl()); self.video_status.setText(Path(p).name if p else self.tr('Видео не выбрано','No video selected'))
    def tick(self):
        if self.tabs.currentIndex()!=0:return
        im=frame(self.front,self.back,((time.monotonic()-self.clock)/self.duration.value())%1,'flip' if self.mode.currentIndex()==0 else 'shine',(640,360)); b=io.BytesIO(); im.save(b,format='PNG'); p=QPixmap(); p.loadFromData(b.getvalue()); self.preview.setPixmap(p.scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def pick(self):
        p,_=QFileDialog.getOpenFileName(self,'MP4','','MP4 (*.mp4)')
        if not p:return
        try:
            if Path(p).stat().st_size>200*1024**2:raise ValueError('MP4 > 200 MB')
            folder=ROOT/'media'; folder.mkdir(exist_ok=True); dst=folder/(uuid.uuid4().hex+'.mp4'); shutil.copyfile(p,dst); self.c['video']=str(dst); self.update_source()
        except Exception as e: QMessageBox.warning(self,'MP4',str(e))
    def play(self):
        if self.c.get('video'):self.player.play()
    def remove(self): self.c.pop('video',None); self.update_source()
    def save_video(self):
        p,_=QFileDialog.getSaveFileName(self,'MP4','vizitka.mp4','MP4 (*.mp4)')
        if not p:return
        if not p.lower().endswith('.mp4'):p+='.mp4'
        self.export.setEnabled(False); self.status.setText(self.tr('Экспорт…','Exporting…')); self.worker=ExportWorker((p,self.front,self.back,'flip' if self.mode.currentIndex()==0 else 'shine',self.duration.value()),self); self.worker.result.connect(self.exported); self.worker.start()
    def exported(self,error): self.export.setEnabled(True); self.status.setText(error or self.tr('Видео сохранено','Video saved'))
    def closeEvent(self,e):
        if self.worker and self.worker.isRunning():e.ignore(); return
        self.timer.stop(); self.player.stop(); e.accept()
    def reject(self):
        if self.worker and self.worker.isRunning():return
        self.timer.stop(); self.player.stop(); super().reject()

class Scanner(QDialog):
    def __init__(self,parent,en=False):
        super().__init__(parent); self.en=en; self.tr=lambda a,b:b if en else a; self.setWindowTitle('QR'); self.resize(680,550); self.cap=None; self.text=''; l=QVBoxLayout(self); self.preview=QLabel(); self.preview.setAlignment(Qt.AlignCenter); self.preview.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored); l.addWidget(self.preview,1); self.out=QPlainTextEdit(); self.out.setReadOnly(True); self.out.setMaximumHeight(110); l.addWidget(self.out); r=QHBoxLayout(); l.addLayout(r); self.index=QSpinBox(); self.index.setRange(0,8); r.addWidget(self.index)
        for ru,eng,fn in [('Камера','Camera',self.camera),('Стоп','Stop',self.stop),('Из файла','From file',self.file),('Копировать','Copy',self.copy),('Закрыть','Close',self.close)]:
            b=QPushButton(self.tr(ru,eng)); b.clicked.connect(fn); r.addWidget(b)
        self.timer=QTimer(self); self.timer.timeout.connect(self.read)
    def camera(self):
        import cv2
        self.stop(); self.text=''; self.out.clear(); self.cap=cv2.VideoCapture(self.index.value());
        if not self.cap.isOpened(): self.stop(); self.out.setPlainText(self.tr('Камера недоступна','Camera unavailable')); return
        self.timer.start(120)
    def stop(self):
        self.timer.stop()
        if self.cap is not None:self.cap.release(); self.cap=None
    def read(self):
        if self.cap is None:return
        ok,im=self.cap.read()
        if ok:self.decode(im)
    def decode(self,im):
        import cv2
        rgb=cv2.cvtColor(im,cv2.COLOR_BGR2RGB); h,w=rgb.shape[:2]; q=QImage(rgb.data,w,h,rgb.strides[0],QImage.Format_RGB888).copy(); self.preview.setPixmap(QPixmap.fromImage(q).scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation)); text,_,_=cv2.QRCodeDetector().detectAndDecode(im)
        if text:self.text=text; self.out.setPlainText(text); self.stop()
    def file(self):
        import cv2,numpy as np
        self.stop(); p,_=QFileDialog.getOpenFileName(self,'QR','','Images (*.png *.jpg *.jpeg *.bmp *.webp)')
        if p:
            try:
                self.text=''; self.out.clear(); im=cv2.imdecode(np.fromfile(p,dtype=np.uint8),cv2.IMREAD_COLOR)
                if im is None:raise ValueError('Invalid image')
                self.decode(im)
                if not self.text:self.out.setPlainText(self.tr('QR не найден','QR not found'))
            except Exception as e:self.out.setPlainText(str(e))
    def copy(self):QApplication.clipboard().setText(self.text)
    def closeEvent(self,e):self.stop(); e.accept()
    def reject(self):self.stop(); super().reject()
