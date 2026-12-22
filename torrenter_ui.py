"""Torrenter | Python 3.13, libtorrent 2.1.3, PyQt5 5.15.11."""
import sys
import shutil
import sqlite3
from pathlib import Path
from collections import deque
from urllib.parse import parse_qs, urlsplit

import libtorrent as lt
from PyQt5.QtCore import Qt, QTimer, QUrl, QStandardPaths, QLockFile, QSize, QByteArray
from PyQt5.QtGui import (QColor, QIcon, QPixmap, QPainter, QPainterPath,
                         QLinearGradient, QDesktopServices, QKeySequence, QPalette)
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import (QApplication, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QLineEdit, QDialog, QFileDialog, QMessageBox,
    QProgressBar, QScrollArea, QShortcut, QSizePolicy)

MINT, BLUE, MUTED, WHITE = '#56e4c1', '#a69aff', '#9daac0', '#f3f6ff'
AMBER, RED = '#ffc37b', '#ff8995'
FILTERS = ['Todas', 'En curso', 'Pausadas', 'Completadas', 'Con errores']
PATHS = {
 'logo':'M2 4h20l-3 5H5z M6 11h12l-6 10z',
 'all':'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 'down':'M12 3v16m-7-7 7 7 7-7', 'up':'M12 21V5m-7 7 7-7 7 7',
 'pause':'M8 5v14M16 5v14', 'play':'M6 4l13 8-13 8z',
 'check':'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M8 12l3 3 5-6',
 'error':'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v6m0 3v.2',
 'folder':'M2 6q0-2 2-2h5l3 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-2z M2 10h20',
 'plus':'M12 5v14M5 12h14','close':'M6 6l12 12M6 18 18 6',
 'file':'M5 2h9l5 5v15H5z M13 2v6h6M9 13h6m-6 4h4',
 'disk':'M2 14l4-10h12l4 10v6H2zM2 14h20m-4 3h.1m-4 0h.1',
 'peers':'M10 5a2 2 0 1 0 4 0 2 2 0 1 0-4 0M3 18a2 2 0 1 0 4 0 2 2 0 1 0-4 0M17 18a2 2 0 1 0 4 0 2 2 0 1 0-4 0M11 7l-5 9m1 2h10m1-2-5-9',
 'inbox':'M3 14l3-10h12l3 10v6H3zM3 14h5l2 3h4l2-3h5M12 7v6m-3-3 3 3 3-3',
 'search':'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6'
}
STYLE = """
QWidget { color:#ecf1ff; font-family:"Segoe UI","OpenAI Sans",sans-serif; font-size:14px; }
QWidget#root,QWidget#list,QDialog,QMessageBox {background:#0b101a}
QFrame#side {background:#101724;border-right:1px solid #222d3f}
QFrame#panel {background:#141d2c;border:1px solid #243044;border-radius:15px}
QFrame#empty {background:#101825;border:1px dashed #34455f;border-radius:16px}
QLabel {background:transparent}
QPushButton {background:#202c40;border:1px solid #303d53;border-radius:9px;padding:9px 13px;font-weight:600}
QPushButton:hover {background:#30405a}
QPushButton:focus,QLineEdit:focus {border:1px solid #56e4c1}
QPushButton#primary {color:#05251f;background:#56e4c1;border:none;padding:11px 17px}
QPushButton#primary:hover {background:#82f3d7}
QPushButton#nav {text-align:left;background:transparent;color:#a4afc4;border:none;padding:12px}
QPushButton#nav:hover,QPushButton#small:hover {background:#26354b}
QPushButton#nav:checked {background:#193738;color:#68f0cd}
QPushButton#small {background:transparent;border:none;padding:4px}
QLineEdit {background:#111a28;border:1px solid #2b384e;border-radius:9px;padding:9px;color:#edf3ff;selection-background-color:#256c68}
QScrollArea {border:none;background:transparent}
QScrollBar:vertical {background:#0b101a;width:8px}
QScrollBar::handle:vertical {background:#314158;border-radius:4px;min-height:22px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
QToolTip {background:#26354b;color:white;padding:6px;border:0}
"""

def icon(key, color=MUTED, size=18):
    fill = color if key == 'logo' else 'none'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[key]}" fill="{fill}" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    pix = QPixmap(size*2, size*2)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)

def label(text, size=13, color=MUTED, bold=False):
    w = QLabel()
    w.setTextFormat(Qt.PlainText)
    w.setText(text)
    w.setStyleSheet(f'color:{color};font-size:{size}px;font-weight:{600 if bold else 400}')
    return w

def symbol(key, color, size):
    w = QLabel()
    w.setPixmap(icon(key,color,size).pixmap(size,size))
    return w

def button(text, fn, key=None, kind='', tip=''):
    b = QPushButton(text)
    b.setObjectName(kind)
    b.setCursor(Qt.PointingHandCursor)
    if key:
        b.setIcon(icon(key,'#062721' if kind=='primary' else MUTED))
        b.setIconSize(QSize(18,18))
    if kind=='small':
        b.setFixedSize(33,33)
    if tip:
        b.setToolTip(tip)
        b.setAccessibleName(tip)
    b.clicked.connect(lambda checked=False: fn())
    return b

def box(parent=None, horizontal=False, margin=0, gap=10):
    b = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    b.setContentsMargins(margin,margin,margin,margin)
    b.setSpacing(gap)
    return b

def panel(name='panel'):
    w = QFrame()
    w.setObjectName(name)
    return w

def amount(n):
    for u in ('B','KiB','MiB','GiB','TiB'):
        if n < 1024 or u=='TiB':
            return f'{n:.{0 if u=="B" else 1}f} {u}'
        n /= 1024

def eta(seconds):
    s = max(1, int(seconds))
    if s<60: return f'{s} s'
    if s<3600: return f'{s//60} min'
    if s>=86400: return f'{s//86400} d {s%86400//3600} h'
    return f'{s//3600} h {s%3600//60} min'

def bar(height=6):
    w = QProgressBar()
    w.setRange(0,1000)
    w.setTextVisible(False)
    w.setFixedHeight(height)
    return w

def tint(w, color):
    w.setStyleSheet('QProgressBar{border:none;border-radius:3px;background:#2a374b}'
                    'QProgressBar::chunk{border-radius:3px;background:'+color+'}')

def open_dir(path):
    if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        QMessageBox.warning(None,'Carpeta no disponible',str(path))

class Graph(QWidget):
    def __init__(self, color):
        super().__init__()
        self.color = color
        self.data = deque([0]*60, maxlen=60)
        self.setMinimumWidth(55)
        self.setFixedHeight(50)
        self.setToolTip('Velocidad de los últimos 60 segundos')

    def push(self, n):
        self.data.append(n)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()-3
        path = QPainterPath()
        scale = (h-5)/max(1,max(self.data))
        for i,n in enumerate(self.data):
            (path.lineTo if i else path.moveTo)(i*w/59, h-n*scale)
        pen = p.pen()
        pen.setColor(QColor(self.color))
        pen.setWidthF(1.8)
        p.setPen(pen)
        p.drawPath(path)
        path.lineTo(w,h+2)
        path.lineTo(0,h+2)
        grad = QLinearGradient(0,0,0,h)
        grad.setColorAt(0,QColor('#70'+self.color[1:]))
        grad.setColorAt(1,QColor('#00'+self.color[1:]))
        p.fillPath(path,grad)
        p.end()

class AddDialog(QDialog):
    def __init__(self, parent, source=''):
        super().__init__(parent)
        self.setWindowTitle('Nueva descarga')
        self.setMinimumWidth(530)
        layout = box(self,margin=24,gap=14)
        layout.addWidget(label('Nueva descarga',23,WHITE,True))
        layout.addWidget(label('Enlace Magnet o ruta del archivo .torrent'))
        for i, val in enumerate([source, str(parent.dest)]):
            row = box(horizontal=True)
            field = QLineEdit(val)
            if i:
                self.dest = field
                layout.addWidget(label('Guardar en'))
            else:
                self.source = field
                field.setPlaceholderText('Pegá un enlace magnet:?…')
            row.addWidget(field)
            b = button('Examinar',self.pick_dir if i else self.pick_file,'folder')
            b.setAutoDefault(False)
            row.addWidget(b)
            layout.addLayout(row)
        layout.addWidget(label('BitTorrent comparte datos y tu IP con otros participantes.\nAl completarse la descarga, Torrenter detiene la subida.',12))
        row = box(horizontal=True)
        row.addStretch()
        row.addWidget(button('Cancelar',self.reject))
        start = button('Iniciar descarga',self.accept,'down','primary')
        start.setDefault(True)
        row.addWidget(start)
        layout.addLayout(row)

    def pick_dir(self):
        p = QFileDialog.getExistingDirectory(self,'Destino',self.dest.text())
        if p: self.dest.setText(p)

    def pick_file(self):
        p = QFileDialog.getOpenFileName(self,'Abrir torrent','','Torrent (*.torrent)')[0]
        if p: self.source.setText(p)

    def accept(self):
        try:
            src = self.source.text().strip().strip('"')
            path = Path(self.dest.text().strip().strip('"')).expanduser()
            if not path.is_absolute():
                raise ValueError('Elegí una carpeta con ruta completa.')
            if src.lower().startswith('magnet:?'):
                source = 'magnet:'+src[7:]
            else:
                f = Path(src)
                if f.suffix.lower()!='.torrent' or not f.is_file():
                    raise ValueError('Pegá un Magnet o seleccioná un archivo .torrent válido.')
                if f.stat().st_size > 64*1024**2:
                    raise ValueError('El archivo de metadatos supera 64 MiB.')
                source = f.read_bytes()
            self.parent().add(source,path)
        except Exception as exc:
            QMessageBox.warning(self,'No se pudo agregar la descarga',str(exc))
            return
        super().accept()

class Transfer(QFrame):
    def __init__(self, window, uid, handle, dest, name, mode, total):
        super().__init__()
        self.setObjectName('panel')
        self.win, self.uid, self.handle, self.dest = window, uid, handle, dest
        self.name, self.mode, self.total = name, mode, total
        self.error = ''
        self.last = None
        layout = box(self,margin=16,gap=10)
        row = box(horizontal=True,gap=6)
        self.pic = symbol('file',BLUE,21)
        row.addWidget(self.pic)
        self.title = label('',15,WHITE,True)
        self.title.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        row.addWidget(self.title,1)
        self.status = label('')
        row.addWidget(self.status)
        self.toggle = button('',self.switch,'pause','small','Pausar')
        row.addWidget(self.toggle)
        row.addWidget(button('',lambda:open_dir(dest),'folder','small',str(dest)))
        row.addWidget(button('',lambda:window.remove(self),'close','small','Quitar de la lista'))
        layout.addLayout(row)
        self.progress = bar()
        layout.addWidget(self.progress)
        info = box(horizontal=True)
        self.info = label('',12)
        self.info.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        info.addWidget(self.info,1)
        self.speed = label('',12)
        info.addWidget(self.speed)
        self.percent = label('',13,WHITE,True)
        info.addWidget(self.percent)
        layout.addLayout(info)
        self.setFixedHeight(123)

    def elide(self):
        self.title.setText(self.title.fontMetrics().elidedText(self.name,Qt.ElideMiddle,self.title.width()))
        self.title.setToolTip(self.name)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.elide()

    def save(self):
        with self.win.db as db:
            db.execute('UPDATE queue SET mode=?, name=?, total=? WHERE id=?',
                       (self.mode,self.name,self.total,self.uid))

    def switch(self):
        try:
            if self.mode==1:
                self.handle.pause()
                self.mode=2
            elif self.mode in (2,4):
                if self.handle is None:
                    src=self.win.db.execute('SELECT src FROM queue WHERE id=?',(self.uid,)).fetchone()[0]
                    self.handle,_=self.win.start(src,self.dest,True)
                if self.mode==4 and hasattr(self.handle,'clear_error'):
                    self.handle.clear_error()
                self.handle.resume()
                self.mode=1
                self.error=''
            self.save()
            self.win.refresh(False)
        except Exception as exc:
            QMessageBox.warning(self,'No se pudo cambiar el estado',str(exc))

    def update_status(self):
        down=up=peers=done=0
        state='Completada'
        fraction=1.0 if self.mode==3 else 0
        if self.handle is not None and self.mode!=3:
            try:
                s=self.handle.status()
                error=getattr(s,'errc',None)
                if error is not None and error.value():
                    raise RuntimeError(error.message())
                if error is None and getattr(s,'error',''):
                    raise RuntimeError(str(s.error))
                if s.name and self.name!=s.name:
                    self.name=s.name
                    self.save()
                if s.total_wanted: self.total=s.total_wanted
                done=s.total_wanted_done
                fraction=done/self.total if self.total else 0
                if s.is_seeding and self.mode==1:
                    self.handle.pause()
                    self.mode=3
                    fraction=1.0
                    self.save()
                elif self.mode==1:
                    down,up,peers=s.download_rate,s.upload_rate,s.num_peers
                    if 'checking' in str(s.state):
                        state='Verificando'
                    elif not s.has_metadata:
                        state='Buscando metadatos'
                    else:
                        state='Descargando' if down else 'Conectando'
            except Exception as exc:
                self.error=str(exc)
                self.mode=4
                try: self.handle.pause()
                except RuntimeError: pass
        if self.mode==2: state='Pausada'
        if self.mode==4: state='Error'
        color=[MUTED,MINT,AMBER,BLUE,RED][self.mode]
        if self.last!=self.mode:
            tint(self.progress,color)
            self.status.setStyleSheet(f'color:{color};font-size:12px;font-weight:600')
            self.toggle.setVisible(self.mode!=3)
            self.toggle.setIcon(icon('pause' if self.mode==1 else 'play',color))
            tip=['','Pausar','Reanudar','','Reintentar'][self.mode]
            self.toggle.setToolTip(tip)
            self.toggle.setAccessibleName(tip)
            self.last=self.mode
        self.elide()
        self.status.setText(state)
        self.progress.setValue(min(1000,int(fraction*1000)))
        self.percent.setText('100 %' if self.mode==3 else f'{min(99.9,100*fraction):.1f} %')
        detail=f'{amount(done)} de {amount(self.total)}' if self.total else 'Tamaño pendiente'
        if self.mode==3: detail=f'{amount(self.total)}   ·   {self.dest}'
        if self.mode==4: detail=self.error
        rate=''
        if self.mode==1:
            rate=f'↓  {amount(down)}/s     ·     {peers} pares     '
            if down and self.total>done:
                detail+='    ·    Restante  '+eta((self.total-done)/down)
        self.speed.setText(rate)
        self.info.setText(detail)
        self.info.setToolTip(detail)
        return down,up,peers

class Window(QWidget):
    def __init__(self,db,session):
        super().__init__()
        self.db,self.session=db,session
        db.execute('CREATE TABLE IF NOT EXISTS queue(id INTEGER PRIMARY KEY, src BLOB UNIQUE, dest TEXT, name TEXT, mode INTEGER, total INTEGER)')
        db.execute('CREATE TABLE IF NOT EXISTS prefs(dest TEXT)')
        last=db.execute('SELECT dest FROM prefs LIMIT 1').fetchone()
        self.dest=Path(last[0]) if last else Path.home()/'Downloads'/'Torrents'
        self.setWindowTitle('Torrenter')
        self.setWindowIcon(icon('logo',MINT,48))
        self.setObjectName('root')
        self.setAcceptDrops(True)
        self.resize(1100,735)
        self.setMinimumSize(890,540)
        self.rows=[]
        self.active=0
        root=box(self,True,gap=0)
        side=panel('side')
        side.setFixedWidth(218)
        root.addWidget(side)
        nav=box(side,margin=18,gap=6)
        brand=box(horizontal=True,gap=9)
        brand.addWidget(symbol('logo',MINT,32))
        brand.addWidget(label('Torrenter',22,WHITE,True))
        brand.addStretch()
        nav.addSpacing(10)
        nav.addLayout(brand)
        nav.addSpacing(36)
        nav.addWidget(label('  BIBLIOTECA',11,MUTED,True))
        nav.addSpacing(5)
        self.buttons=[]
        for i,title in enumerate(FILTERS):
            b=button('  '+title,lambda i=i:self.select(i),kind='nav')
            b.setCheckable(True)
            badge=label('0',12)
            badge.setAlignment(Qt.AlignCenter)
            badge.setAttribute(Qt.WA_TransparentForMouseEvents)
            layout=box(b,True,margin=8)
            layout.addStretch()
            layout.addWidget(badge)
            nav.addWidget(b)
            self.buttons.append((b,badge))
        nav.addStretch()
        nav.addWidget(label('  ALMACENAMIENTO',11,MUTED,True))
        nav.addSpacing(6)
        self.folder=button('  Abrir carpeta',self.open_default,'folder')
        nav.addWidget(self.folder)
        nav.addSpacing(6)
        self.capacity=bar()
        nav.addWidget(self.capacity)
        self.free=label('',12)
        nav.addWidget(self.free)
        nav.addSpacing(8)
        main=box(margin=26,gap=19)
        root.addLayout(main,1)
        header=box(horizontal=True)
        header.addWidget(label('Descargas',28,WHITE,True))
        header.addStretch()
        add=button(' Nueva descarga',self.new,'plus','primary','Nueva descarga (Ctrl+N)')
        header.addWidget(add)
        main.addLayout(header)
        metrics=box(horizontal=True,gap=12)
        self.numbers=[]
        self.graphs=[]
        for title,key,color in [('Descarga','down',MINT),('Subida','up',BLUE),('Pares conectados','peers','#7abfff')]:
            card=panel()
            inner=box(card,True,16)
            col=box(gap=7)
            line=box(horizontal=True,gap=6)
            line.addWidget(symbol(key,color,17))
            line.addWidget(label(title,13,MUTED,True))
            line.addStretch()
            col.addLayout(line)
            num=label('0',20,WHITE,True)
            col.addWidget(num)
            self.numbers.append(num)
            inner.addLayout(col)
            if key!='peers':
                graph=Graph(color)
                self.graphs.append(graph)
                inner.addWidget(graph,1)
            else:
                inner.addStretch()
            metrics.addWidget(card,4 if key!='peers' else 3)
        main.addLayout(metrics)
        tools=box(horizontal=True)
        self.heading=label('Transferencias',18,WHITE,True)
        tools.addWidget(self.heading)
        tools.addStretch()
        self.search=QLineEdit()
        self.search.setPlaceholderText('Buscar descargas')
        self.search.setFixedWidth(211)
        self.search.addAction(icon('search'),QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        tools.addWidget(self.search)
        main.addLayout(tools)
        self.scroll=QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content=QWidget()
        content.setObjectName('list')
        self.listing=box(content,gap=12)
        self.listing.setAlignment(Qt.AlignTop)
        self.scroll.setWidget(content)
        main.addWidget(self.scroll,1)
        self.empty=panel('empty')
        blank=box(self.empty,margin=18,gap=10)
        blank.addStretch()
        blank.addWidget(symbol('inbox',MINT,52),0,Qt.AlignCenter)
        self.emptyTitle=label('',20,WHITE,True)
        blank.addWidget(self.emptyTitle,0,Qt.AlignCenter)
        self.hint=label('',14)
        blank.addWidget(self.hint,0,Qt.AlignCenter)
        blank.addSpacing(8)
        blank.addWidget(button(' Agregar torrent',self.new,'plus'),0,Qt.AlignCenter)
        blank.addStretch()
        main.addWidget(self.empty,1)
        foot=box(horizontal=True)
        self.footer=label('',12)
        foot.addWidget(self.footer)
        foot.addStretch()
        foot.addWidget(label('libtorrent  '+str(lt.version),12))
        main.addLayout(foot)
        for uid,src,path,name,mode,total in db.execute('SELECT * FROM queue ORDER BY id DESC'):
            h=None
            err=''
            if mode!=3:
                try: h,_=self.start(src,Path(path),mode==2)
                except Exception as exc: err=str(exc);mode=4
            r=Transfer(self,uid,h,Path(path),name,mode,total)
            r.error=err
            self.rows.append(r)
            self.listing.addWidget(r)
        self.select(0)
        self.storage()
        self.refresh(False)
        QShortcut(QKeySequence('Ctrl+N'),self,activated=self.new)
        QShortcut(QKeySequence('Ctrl+F'),self,activated=self.search.setFocus)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.diskTimer=QTimer(self)
        self.diskTimer.timeout.connect(self.storage)
        self.diskTimer.start(15000)

    def open_default(self):
        try:
            self.dest.mkdir(parents=True,exist_ok=True)
            open_dir(self.dest)
        except OSError as exc:
            QMessageBox.warning(self,'Error de carpeta',str(exc))

    def storage(self):
        self.folder.setToolTip(str(self.dest))
        try:
            path=next(p for p in [self.dest,*self.dest.parents] if p.exists())
            total,used,free=shutil.disk_usage(path)
            tint(self.capacity,MINT if free>total*.1 else AMBER)
            self.capacity.setValue(int(1000*used/max(1,total)))
            self.free.setText(amount(free)+' libres')
        except (OSError,StopIteration):
            self.capacity.setValue(0)
            self.free.setText('Unidad no disponible')

    def start(self,src,dest,paused):
        if isinstance(src,str):
            params=lt.parse_magnet_uri(src)
            name=parse_qs(urlsplit(src).query).get('dn',['Magnet'])[0]
        else:
            params=lt.add_torrent_params()
            try:
                params.ti=lt.torrent_info(src)
            except TypeError:
                params.ti=lt.torrent_info(lt.bdecode(src))
            name=params.ti.name()
        dest.mkdir(parents=True,exist_ok=True)
        params.save_path=str(dest)
        flags=lt.torrent_flags
        params.flags=(params.flags & ~flags.auto_managed) | flags.duplicate_is_error | flags.paused
        handle=self.session.add_torrent(params)
        if not paused: handle.resume()
        return handle,name

    def add(self,source,dest):
        if self.db.execute('SELECT 1 FROM queue WHERE src=?',(source,)).fetchone():
            raise ValueError('Esta descarga ya está en la lista.')
        h,name=self.start(source,dest,True)
        try:
            with self.db as db:
                uid=db.execute('INSERT INTO queue(src,dest,name,mode,total) VALUES(?,?,?,1,0)',
                               (source,str(dest),name)).lastrowid
                db.execute('DELETE FROM prefs')
                db.execute('INSERT INTO prefs VALUES(?)',(str(dest),))
        except Exception:
            self.session.remove_torrent(h)
            raise
        self.dest=dest
        r=Transfer(self,uid,h,dest,name,1,0)
        self.rows.insert(0,r)
        self.listing.insertWidget(0,r)
        h.resume()
        self.search.clear()
        self.select(0)
        self.storage()
        self.refresh(False)
        self.scroll.verticalScrollBar().setValue(0)

    def new(self,source=''):
        AddDialog(self,source).exec_()

    def remove(self,r):
        if QMessageBox.question(self,'Quitar descarga',
           '¿Quitar esta transferencia de la lista? Los archivos se conservarán.',
           QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes: return
        with self.db as db:
            db.execute('DELETE FROM queue WHERE id=?',(r.uid,))
        if r.handle is not None: self.session.remove_torrent(r.handle)
        self.rows.remove(r)
        self.listing.removeWidget(r)
        r.hide()
        r.deleteLater()
        self.refresh(False)

    def select(self,index):
        self.active=index
        for i,(b,badge) in enumerate(self.buttons):
            b.setChecked(i==index)
            color=MINT if i==index else MUTED
            b.setIcon(icon(['all','down','pause','check','error'][i],color))
            badge.setStyleSheet(f'font-size:12px;color:{color};padding-right:4px')
        self.heading.setText(FILTERS[index] if index else 'Transferencias')
        self.filter()
        self.scroll.verticalScrollBar().setValue(0)

    def filter(self,*args):
        query=self.search.text().strip().casefold()
        count=0
        counts=[len(self.rows),0,0,0,0]
        for r in self.rows:
            counts[r.mode]+=1
            show=(not self.active or self.active==r.mode) and query in r.name.casefold()
            r.setVisible(show)
            count+=int(show)
        for (_,badge),n in zip(self.buttons,counts):
            badge.setText(str(n))
        self.scroll.setVisible(bool(count))
        self.empty.setVisible(not count)
        filtered=query or self.active
        self.emptyTitle.setText('Sin resultados' if filtered else 'Tu primera descarga')
        self.hint.setText('Probá con otro nombre o filtro.' if filtered else 'Arrastrá un archivo .torrent aquí o agregá un enlace Magnet.')
        self.footer.setText(f'{counts[1]} en curso    ·    {counts[2]} en pausa    ·    {counts[3]} completadas')

    def refresh(self,sample=True):
        self.session.pop_alerts()
        totals=[0,0,0]
        for r in self.rows:
            for i,n in enumerate(r.update_status()): totals[i]+=n
        for i,num in enumerate(self.numbers):
            num.setText(amount(totals[i])+'/s' if i<2 else str(totals[i]))
            if sample and i<2: self.graphs[i].push(totals[i])
        self.filter()

    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls() or e.mimeData().text().startswith('magnet:?'):
            e.acceptProposedAction()

    def dropEvent(self,e):
        mime=e.mimeData()
        items=[u.toLocalFile() if u.isLocalFile() else u.toString() for u in mime.urls()] or [mime.text()]
        valid=[p for p in items if p.lower().endswith('.torrent') or p.startswith('magnet:?')]
        if valid:
            e.acceptProposedAction()
            QTimer.singleShot(0,lambda:self.add_dropped(valid))
        else:
            QMessageBox.information(self,'Formato','Usá un archivo .torrent o un enlace Magnet.')

    def add_dropped(self,items):
        for item in items:
            if not AddDialog(self,item).exec_():
                break

    def closeEvent(self,e):
        self.timer.stop()
        self.diskTimer.stop()
        self.session.pause()
        e.accept()

def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app=QApplication(sys.argv)
    app.setApplicationName('Torrenter')
    app.setStyle('Fusion')
    palette=app.palette()
    for role,color in [(QPalette.Window,'#101724'),(QPalette.WindowText,WHITE),
                       (QPalette.Base,'#111a28'),(QPalette.Text,WHITE),
                       (QPalette.Button,'#202c40'),(QPalette.ButtonText,WHITE),
                       (QPalette.PlaceholderText,MUTED)]:
        palette.setColor(role,QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
    data=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    data.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(data/'app.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QMessageBox.information(None,'Torrenter','Hay otra instancia abierta o la carpeta de datos está bloqueada.')
        return
    db=sqlite3.connect(str(data/'queue.sqlite3'))
    try:
        w=Window(db,lt.session())
        w.show()
        app.exec_()
    finally:
        db.close()

if __name__=='__main__':
    main()
