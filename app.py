"""LIB Video Edit - 간단 영상 편집기"""
import atexit, copy, json, os, re, shutil, subprocess, sys, tempfile
from PySide6.QtCore import Qt, QUrl, QRect, QRectF, QPointF, QSize, QDir, QStandardPaths, QTimer, Signal, QThread
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QIcon, QImage, QKeySequence, QPainter,
                           QPainterPath, QPen, QPixmap, QPolygonF, QShortcut)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PySide6.QtWidgets import *
import engine

VERSION = "1.2.0"
REPO = "Lbeskind-BDO/LIBVideoEdit"
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
PRESETS = os.path.join(APP_DIR, "presets.json")
CFG_PATH = os.path.join(APP_DIR, "settings.json")


def cfg_load():
    try:
        with open(CFG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


CFG = cfg_load()


def cfg_save():
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(CFG, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
VIDEO_FILTER = "영상 (*.mp4 *.mkv *.mov *.avi *.webm *.flv *.ts *.wmv);;모든 파일 (*)"
HEIGHTS = [("원본", 0), ("1,440p", 1440), ("1,080p", 1080), ("720p", 720), ("480p", 480)]

STYLE_T = """
* { font-family: 'Malgun Gothic'; font-size: 13px; color: #e8e8ec; }
#root { background: #16171b; border: 1px solid #2c2e36; border-radius: 12px; }
#title { font-size: 14px; font-weight: bold; }
#hint { color: #8a8d99; font-size: 12px; }
#sec { color: #9a9eac; font-size: 12px; font-weight: bold; margin-top: 6px; }
#time { font-family: Consolas, 'Malgun Gothic'; font-size: 13px; color: #cfd2dc; }
QToolTip { background: #202127; color: #e8e8ec; border: 1px solid #363945; padding: 4px 7px; }
QPushButton { background: #2a2c34; border: 0; border-radius: 8px; padding: 7px 12px; }
QPushButton:hover { background: #363945; }
QPushButton:pressed { background: #2f3340; }
QPushButton:disabled { color: #666; }
QPushButton#primary { background: #4c7dff; font-weight: bold; padding: 9px; }
QPushButton#primary:hover { background: #6490ff; }
QPushButton#cta { background: #4c7dff; font-weight: bold; padding: 6px 16px; border-radius: 9px; }
QPushButton#cta:hover { background: #6490ff; }
QToolButton#tool, QToolButton#win, QToolButton#winclose, QToolButton#filebtn { background: transparent; border: 0; border-radius: 8px; padding: 6px; }
QToolButton#tool[text]:!checked { padding: 6px 10px; }
QToolButton#tool:hover, QToolButton#win:hover, QToolButton#filebtn:hover { background: #2a2c34; }
QToolButton#tool:pressed, QToolButton#win:pressed { background: #363945; }
QToolButton#winclose:hover { background: #e5484d; }
QToolButton#filebtn { padding: 6px 22px 6px 12px; }
QToolButton#filebtn::menu-indicator { image: url(@DOWN@); subcontrol-position: right center; right: 8px; width: 10px; height: 7px; }
#grp { background: #202127; border-radius: 9px; }
#grp QToolButton#tool { padding: 5px 8px; border-radius: 7px; }
#seg { background: #202127; border-radius: 10px; }
QPushButton#segbtn { background: transparent; border-radius: 8px; padding: 6px 14px; color: #9a9eac; }
QPushButton#segbtn:hover { color: #e8e8ec; background: #262933; }
QPushButton#segbtn:checked { background: #34394a; color: #ffffff; font-weight: bold; }
#vsep { background: #2c2e36; }
QLineEdit, QSpinBox, QComboBox { background: #202127; border: 1px solid #2c2e36; border-radius: 8px; padding: 5px 8px; min-height: 18px; }
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #4c7dff; }
QComboBox::drop-down { border: 0; width: 24px; }
QComboBox::down-arrow { image: url(@DOWN@); width: 10px; height: 7px; }
QComboBox QAbstractItemView { background: #202127; border: 1px solid #363945; border-radius: 8px; padding: 4px; outline: 0; selection-background-color: #34394a; }
QSpinBox { padding-right: 22px; }
QSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 20px; border: 0; background: transparent; }
QSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 20px; border: 0; background: transparent; }
QSpinBox::up-arrow { image: url(@UP@); width: 9px; height: 6px; }
QSpinBox::down-arrow { image: url(@DOWN@); width: 9px; height: 6px; }
QSpinBox::up-button:hover, QSpinBox::down-button:hover { background: #2f3340; border-radius: 5px; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 17px; height: 17px; border-radius: 5px; border: 1px solid #454957; background: #202127; }
QCheckBox::indicator:hover { border-color: #4c7dff; }
QCheckBox::indicator:checked { background: #4c7dff; border-color: #4c7dff; image: url(@CHECK@); }
QListWidget, QTreeView { background: #1b1c21; border: 1px solid #2c2e36; border-radius: 10px; padding: 4px; outline: 0; }
QListWidget::item, QTreeView::item { padding: 5px 6px; border-radius: 6px; }
QListWidget::item:hover, QTreeView::item:hover { background: #262933; }
QListWidget::item:selected, QTreeView::item:selected { background: #34394a; color: #ffffff; }
QListWidget#side { background: transparent; border: 0; }
QHeaderView { background: #1b1c21; border: 0; }
QHeaderView::section { background: transparent; color: #8a8d99; border: 0; padding: 4px 6px; }
QMenu { background: #202127; border: 1px solid #363945; border-radius: 10px; padding: 6px; }
QMenu::item { padding: 7px 28px 7px 14px; border-radius: 6px; }
QMenu::item:selected { background: #34394a; }
QMenu::separator { height: 1px; background: #2c2e36; margin: 5px 8px; }
QProgressBar { background: #202127; border: 0; border-radius: 6px; text-align: center; height: 16px; }
QProgressBar::chunk { background: #4c7dff; border-radius: 6px; }
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: 0; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 0; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 0; }
QScrollBar::handle { background: #43465280; border-radius: 4px; min-height: 28px; min-width: 28px; }
QScrollBar::handle:hover { background: #5a5e6e; }
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page { width: 0; height: 0; background: none; }
"""


def make_assets():
    """QSS용 작은 화살표/체크 그림을 임시 폴더에 생성"""
    d = tempfile.mkdtemp(prefix="libve_ui_")
    atexit.register(shutil.rmtree, d, True)

    def save(name, w, h, pts, color, width):
        img = QImage(w * 2, h * 2, QImage.Format_ARGB32); img.fill(Qt.transparent)
        p = QPainter(img); p.setRenderHint(QPainter.Antialiasing); p.scale(2, 2)
        p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in pts])); p.end()
        img.save(os.path.join(d, name))

    save("down.png", 10, 7, [(1.5, 1.5), (5, 5), (8.5, 1.5)], "#aeb2c0", 1.6)
    save("up.png", 10, 7, [(1.5, 5.5), (5, 2), (8.5, 5.5)], "#aeb2c0", 1.6)
    save("check.png", 15, 15, [(3.5, 7.8), (6.4, 10.7), (11.5, 4.5)], "#ffffff", 2.0)
    return d


def build_style():
    d = make_assets()
    u = lambda n: os.path.join(d, n).replace("\\", "/")
    return STYLE_T.replace("@DOWN@", u("down.png")).replace("@UP@", u("up.png")).replace("@CHECK@", u("check.png"))


STYLE = build_style()


_ICONS = {}


def icon(name, color="#d5d8e2", size=20):
    """24x24 격자에 그린 선 아이콘"""
    key = (name, color, size)
    if key in _ICONS:
        return _ICONS[key]
    pm = QPixmap(size * 2, size * 2); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing); p.scale(size * 2 / 24, size * 2 / 24)
    c = QColor(color)
    p.setPen(QPen(c, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(Qt.NoBrush)
    poly = lambda *pts: QPolygonF([QPointF(x, y) for x, y in pts])
    line = lambda a, b, c_, d_: p.drawLine(QPointF(a, b), QPointF(c_, d_))

    def fill(draw):
        p.setPen(Qt.NoPen); p.setBrush(c); draw(); p.setBrush(Qt.NoBrush)
        p.setPen(QPen(c, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))

    if name == "play":
        fill(lambda: p.drawPolygon(poly((8, 5), (8, 19), (19, 12))))
    elif name == "pause":
        fill(lambda: (p.drawRoundedRect(QRectF(6, 5, 4, 14), 1, 1), p.drawRoundedRect(QRectF(14, 5, 4, 14), 1, 1)))
    elif name == "step_back":
        fill(lambda: (p.drawRoundedRect(QRectF(5, 5, 2.6, 14), 1, 1), p.drawPolygon(poly((19, 5), (19, 19), (9, 12)))))
    elif name == "step_fwd":
        fill(lambda: (p.drawRoundedRect(QRectF(16.4, 5, 2.6, 14), 1, 1), p.drawPolygon(poly((5, 5), (5, 19), (15, 12)))))
    elif name in ("zoom_in", "zoom_out"):
        p.drawEllipse(QPointF(10.5, 10.5), 6.5, 6.5); line(15.5, 15.5, 20, 20); line(7.5, 10.5, 13.5, 10.5)
        if name == "zoom_in":
            line(10.5, 7.5, 10.5, 13.5)
    elif name == "fit":
        for pts in (((4, 9), (4, 4), (9, 4)), ((15, 4), (20, 4), (20, 9)), ((20, 15), (20, 20), (15, 20)), ((9, 20), (4, 20), (4, 15))):
            p.drawPolyline(poly(*pts))
    elif name == "camera":
        p.drawRoundedRect(QRectF(3, 7, 18, 13), 3, 3); p.drawEllipse(QPointF(12, 13.5), 3.5, 3.5)
        p.drawPolyline(poly((9, 7), (10.5, 4.5), (13.5, 4.5), (15, 7)))
    elif name == "mark_in":
        p.drawPolyline(poly((15, 4), (8, 4), (8, 20), (15, 20)))
    elif name == "mark_out":
        p.drawPolyline(poly((9, 4), (16, 4), (16, 20), (9, 20)))
    elif name == "trash":
        line(4, 7, 20, 7); p.drawPolyline(poly((9, 7), (9, 4), (15, 4), (15, 7)))
        p.drawPolyline(poly((6, 7), (7, 20), (17, 20), (18, 7))); line(10, 11, 10, 16); line(14, 11, 14, 16)
    elif name == "keep":
        p.drawRoundedRect(QRectF(4, 5, 16, 14), 3, 3); p.drawPolyline(poly((8, 12), (11, 15), (16, 9)))
    elif name == "reset":
        r = QRectF(4.5, 4.5, 15, 15); path = QPainterPath(); path.arcMoveTo(r, 90); path.arcTo(r, 90, 270); p.drawPath(path)
        p.drawPolyline(poly((17, 14.5), (19.5, 12), (22, 14.5)))
    elif name in ("undo", "redo"):
        sgn = 1 if name == "undo" else -1
        X = lambda x: x if sgn == 1 else 24 - x
        p.drawPolyline(poly((X(9), 6), (X(4.5), 10.5), (X(9), 15)))
        path = QPainterPath(); path.moveTo(X(4.5), 10.5); path.lineTo(X(14), 10.5); path.cubicTo(X(18.5), 10.5, X(20), 13.5, X(20), 16.5); p.drawPath(path)
    elif name == "folder":
        p.drawPolygon(poly((3, 6), (9, 6), (11.5, 9), (21, 9), (21, 19), (3, 19)))
    elif name == "chevron_left":
        p.drawPolyline(poly((14, 6), (8, 12), (14, 18)))
    elif name == "chevron_right":
        p.drawPolyline(poly((10, 6), (16, 12), (10, 18)))
    elif name == "chevron_up":
        p.drawPolyline(poly((6, 14), (12, 8), (18, 14)))
    elif name == "minimize":
        line(6, 17, 18, 17)
    elif name == "maximize":
        p.drawRoundedRect(QRectF(6, 6, 12, 12), 2, 2)
    elif name == "close":
        line(6, 6, 18, 18); line(18, 6, 6, 18)
    p.end()
    ic = QIcon(pm)
    _ICONS[key] = ic
    return ic


def tool(name, tip, fn, text=None):
    b = QToolButton(); b.setObjectName("tool"); b.setFocusPolicy(Qt.NoFocus); b.setToolTip(tip)
    if name:
        b.setIcon(icon(name)); b.setIconSize(QSize(20, 20))
    if text:
        b.setText(text); b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if name else Qt.ToolButtonTextOnly)
    b.clicked.connect(lambda _=False: fn())
    return b


def hint(text):
    l = QLabel(text); l.setObjectName("hint"); l.setWordWrap(True)
    return l


def sec(text):
    l = QLabel(text); l.setObjectName("sec")
    return l


def vsep():
    f = QFrame(); f.setObjectName("vsep"); f.setFixedWidth(1)
    return f


class Tabs(QStackedWidget):
    """둥근 알약형 탭: bar(막대)를 원하는 곳에 따로 배치"""
    changed = Signal(int)

    def __init__(self):
        super().__init__()
        self.bar = QFrame(); self.bar.setObjectName("seg")
        self.bl = QHBoxLayout(self.bar); self.bl.setContentsMargins(3, 3, 3, 3); self.bl.setSpacing(2)
        self.group = QButtonGroup(self); self.group.setExclusive(True)

    def addTab(self, w, name):
        i = self.addWidget(w)
        b = QPushButton(name); b.setObjectName("segbtn"); b.setCheckable(True); b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(lambda _=False, i=i: self.setCurrentIndex(i))
        self.group.addButton(b, i); self.bl.addWidget(b)
        if i == 0:
            b.setChecked(True)

    def setCurrentIndex(self, i):
        super().setCurrentIndex(i)
        b = self.group.button(i)
        if b:
            b.setChecked(True)
        self.changed.emit(i)


class DragBar(QWidget):
    def mousePressEvent(self, e):
        w = self.window().windowHandle()
        if e.button() == Qt.LeftButton and w:
            w.startSystemMove()


def snap_val(t, fps):
    return round(t * fps) / fps


def fmt(t):
    return f"{int(t // 60):02d}:{t % 60:06.3f}"


def span(it):
    return (it["s"], it["e"]) if isinstance(it, dict) else (it[0], it[1])


def set_span(it, s, e):
    if isinstance(it, dict):
        it["s"], it["e"] = s, e
    else:
        it[0], it[1] = s, e


def button(text, fn, name=None):
    b = QPushButton(text)
    if name:
        b.setObjectName(name)
    b.setFocusPolicy(Qt.NoFocus)
    b.clicked.connect(lambda _=False: fn())
    return b


def row(*widgets):
    h = QHBoxLayout()
    for w in widgets:
        h.addWidget(w)
    return h


def spin(lo, hi, val, suffix=""):
    s = QSpinBox()
    s.setRange(lo, hi); s.setValue(val); s.setSuffix(suffix); s.setGroupSeparatorShown(True)
    return s


def combo(items):
    c = QComboBox()
    for text, data in items:
        c.addItem(text, data)
    return c


class Dialog(QDialog):
    """프레임 없는 둥근 알림/입력 창"""
    def __init__(self, parent, text, ask=False, confirm=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        box = QFrame(objectName="root")
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); outer.addWidget(box)
        v = QVBoxLayout(box); v.setContentsMargins(20, 18, 20, 14)
        label = QLabel(text); label.setWordWrap(True); label.setMinimumWidth(320); v.addWidget(label)
        self.edit = QLineEdit()
        if ask:
            v.addWidget(self.edit)
        h = QHBoxLayout(); h.addStretch()
        if ask or confirm:
            h.addWidget(button("취소", self.reject))
        ok = button(confirm or "확인", self.accept, "primary"); h.addWidget(ok); v.addLayout(h)
        self.edit.returnPressed.connect(self.accept)


def sub_image(sub, vw, vh):
    """자막 -> (QImage, x, y). 미리보기와 출력이 같은 그림을 사용"""
    font = QFont(sub.get("font") or "Malgun Gothic"); font.setBold(True); font.setPixelSize(max(8, sub["size"]))
    fm = QFontMetricsF(font)
    lines = sub["text"].split("\n")
    box = sub.get("box", False)
    pad = sub["size"] * (0.35 if box else 0.2)
    w = int(max(fm.horizontalAdvance(s) for s in lines) + pad * 2) + 2
    h = int(fm.height() * len(lines) + pad * 2) + 2
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied); img.fill(Qt.transparent)
    path = QPainterPath()
    for i, s in enumerate(lines):
        path.addText((w - fm.horizontalAdvance(s)) / 2, pad + fm.ascent() + i * fm.height(), font, s)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    if box:
        p.setPen(Qt.NoPen); p.setBrush(QColor(0, 0, 0, 175))
        p.drawRoundedRect(QRectF(0, 0, w, h), sub["size"] * 0.25, sub["size"] * 0.25)
    else:
        p.strokePath(path, QPen(QColor("black"), sub["size"] * 0.14, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.fillPath(path, QColor(sub["color"])); p.end()
    return img, int(sub["cx"] * vw - w / 2), int(sub["cy"] * vh - h / 2)


def blur_rect(b, vw, vh):
    x, y = int(b["x"] * vw) // 2 * 2, int(b["y"] * vh) // 2 * 2
    w = max(8, min(int(b["w"] * vw) // 2 * 2, vw // 2 * 2 - x))
    h = max(8, min(int(b["h"] * vh) // 2 * 2, vh // 2 * 2 - y))
    return x, y, w, h


def compose(frame, t, blurs, subs):
    out = frame.convertToFormat(QImage.Format_RGB32)
    vw, vh = out.width(), out.height()
    p = QPainter(out)
    for b in blurs:
        if b["s"] <= t <= b["e"]:
            x, y, w, h = blur_rect(b, vw, vh)
            mosaic = b.get("mode", "blur") == "mosaic"
            k = max(6, int(vh // 45 * (0.6, 1, 1.8)[b.get("lv", 2) - 1]))
            small = frame.copy(x, y, w, h).scaled(max(1, w // k), max(1, h // k), Qt.IgnoreAspectRatio,
                                                  Qt.FastTransformation if mosaic else Qt.SmoothTransformation)
            p.setRenderHint(QPainter.SmoothPixmapTransform, not mosaic)
            p.drawImage(QRect(x, y, w, h), small)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    for s in subs:
        if s["s"] <= t <= s["e"]:
            img, x, y = sub_image(s, vw, vh)
            p.drawImage(x, y, img)
    p.end()
    return out


class FileDialog(QDialog):
    """Windows 기본 파일 창 대신 쓰는 프레임 없는 둥근 파일 창"""
    def __init__(self, parent, title, start, filt, mode):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.mode, self.paths, self.filter_text, self.cur = mode, [], "", ""
        self.filters = []
        for part in (filt or "모든 파일 (*)").split(";;"):
            m = re.search(r"\(([^)]*)\)", part)
            self.filters.append((part, m[1].split() if m else ["*"]))
        box = QFrame(objectName="root")
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); outer.addWidget(box)
        v = QVBoxLayout(box); v.setContentsMargins(14, 10, 14, 12); v.setSpacing(8)
        head = DragBar(); hh = QHBoxLayout(head); hh.setContentsMargins(0, 0, 0, 0)
        hh.addWidget(QLabel(title, objectName="title")); hh.addStretch()
        close = tool("close", "닫기", self.reject); close.setObjectName("winclose"); hh.addWidget(close)
        v.addWidget(head)
        self.path_edit = QLineEdit(); self.path_edit.returnPressed.connect(lambda: self.navigate(self.path_edit.text()))
        v.addLayout(row(tool("chevron_up", "상위 폴더", self.go_up), self.path_edit))
        body = QHBoxLayout()
        self.side = QListWidget(); self.side.setObjectName("side"); self.side.setFixedWidth(150)
        self.side.itemClicked.connect(lambda it: self.navigate(it.data(Qt.UserRole)))
        for label, loc in (("바탕화면", QStandardPaths.DesktopLocation), ("문서", QStandardPaths.DocumentsLocation),
                           ("동영상", QStandardPaths.MoviesLocation), ("다운로드", QStandardPaths.DownloadLocation),
                           ("사진", QStandardPaths.PicturesLocation), ("내 폴더", QStandardPaths.HomeLocation)):
            path = QStandardPaths.writableLocation(loc)
            if path and os.path.isdir(path):
                it = QListWidgetItem(label); it.setData(Qt.UserRole, path); self.side.addItem(it)
        for d in QDir.drives():
            it = QListWidgetItem("드라이브 " + d.absoluteFilePath().rstrip("/\\")); it.setData(Qt.UserRole, d.absoluteFilePath()); self.side.addItem(it)
        body.addWidget(self.side)
        self.model = QFileSystemModel(self); self.model.setRootPath(""); self.model.setReadOnly(True)
        self.model.setFilter(QDir.AllDirs | QDir.Files | QDir.NoDotAndDotDot); self.model.setNameFilterDisables(False)
        self.view = QTreeView(); self.view.setModel(self.model); self.view.setRootIsDecorated(False)
        self.view.setSelectionMode(QAbstractItemView.ExtendedSelection if mode == "multi" else QAbstractItemView.SingleSelection)
        self.view.setSortingEnabled(True); self.view.sortByColumn(0, Qt.AscendingOrder); self.view.setUniformRowHeights(True)
        self.view.hideColumn(2); self.view.setColumnWidth(0, 340); self.view.setColumnWidth(1, 80)
        self.view.doubleClicked.connect(self.on_double)
        self.view.selectionModel().selectionChanged.connect(self.on_sel)
        body.addWidget(self.view, 1); v.addLayout(body, 1)
        self.name_edit = QLineEdit()
        self.fcombo = QComboBox(); self.fcombo.addItems([f[0] for f in self.filters])
        self.fcombo.currentIndexChanged.connect(self.set_filter)
        self.name_edit.returnPressed.connect(self.pick)
        v.addLayout(row(QLabel("파일 이름"), self.name_edit, self.fcombo))
        h = QHBoxLayout(); h.addStretch()
        h.addWidget(button("취소", self.reject)); h.addWidget(button("저장" if mode == "save" else "열기", self.pick, "primary"))
        v.addLayout(h)
        self.fcombo.setMinimumWidth(190); self.set_filter(0)
        start = start or CFG.get("dir", "") or os.path.expanduser("~")
        d, name = (start, "") if os.path.isdir(start) else (os.path.dirname(start), os.path.basename(start))
        self.navigate(d if os.path.isdir(d) else os.path.expanduser("~"))
        self.name_edit.setText(name)
        self.resize(780, 500)

    def set_filter(self, i):
        self.model.setNameFilters(self.filters[max(0, i)][1])

    def navigate(self, path):
        path = os.path.abspath(os.path.expanduser(path.strip().strip('"')))
        if os.path.isfile(path):
            self.name_edit.setText(os.path.basename(path)); path = os.path.dirname(path)
        if not os.path.isdir(path):
            return
        self.cur = path
        self.view.setRootIndex(self.model.index(path))
        self.path_edit.setText(QDir.toNativeSeparators(path))

    def go_up(self):
        up = os.path.dirname(self.cur)
        if up and up != self.cur:
            self.navigate(up)

    def on_sel(self, *_):
        if self.mode == "multi":
            return
        for ix in self.view.selectionModel().selectedRows(0):
            p = self.model.filePath(ix)
            if os.path.isfile(p):
                self.name_edit.setText(os.path.basename(p))

    def on_double(self, ix):
        p = self.model.filePath(ix)
        if os.path.isdir(p):
            self.navigate(p)
        else:
            self.name_edit.setText(os.path.basename(p)); self.pick()

    def pick(self):
        i = self.fcombo.currentIndex()
        self.filter_text = self.filters[i][0]
        sel = [self.model.filePath(ix) for ix in self.view.selectionModel().selectedRows(0)]
        files, dirs = [x for x in sel if os.path.isfile(x)], [x for x in sel if os.path.isdir(x)]
        name = self.name_edit.text().strip()
        if self.mode == "save":
            if not name:
                return
            if not os.path.splitext(name)[1]:
                ext = self.filters[i][1][0].lstrip("*")
                name += ext if ext.startswith(".") else ""
            p = os.path.join(self.cur, name)
            if os.path.exists(p) and not Dialog(self, os.path.basename(p) + " 파일이 이미 있습니다. 덮어쓸까요?", confirm="덮어쓰기").exec():
                return
            self.paths = [p]
        else:
            if not files and dirs and not name:
                return self.navigate(dirs[0])
            if not files and name and os.path.isfile(os.path.join(self.cur, name)):
                files = [os.path.join(self.cur, name)]
            if not files:
                return
            self.paths = files if self.mode == "multi" else files[:1]
        self.accept()

    @staticmethod
    def run(parent, title, start, filt, mode):
        d = FileDialog(parent, title, start, filt, mode)
        if parent is not None:
            g = parent.window().geometry(); d.move(g.center() - d.rect().center())
        ok = d.exec()
        return (d.paths if ok else []), d.filter_text

    @staticmethod
    def getOpenFileName(parent, title, start, filt):
        paths, ft = FileDialog.run(parent, title, start, filt, "open")
        return (paths[0] if paths else ""), ft

    @staticmethod
    def getOpenFileNames(parent, title, start, filt):
        return FileDialog.run(parent, title, start, filt, "multi")

    @staticmethod
    def getSaveFileName(parent, title, start, filt):
        paths, ft = FileDialog.run(parent, title, start, filt, "save")
        return (paths[0] if paths else ""), ft


class Preview(QWidget):
    H = 8  # 블러 상자 가장자리를 잡는 범위(px)

    def __init__(self, ed):
        super().__init__()
        self.ed, self.frame, self.drag, self.moving, self.bdrag = ed, QImage(), None, None, None
        self.setMinimumSize(640, 360)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)

    def target(self):
        if self.frame.isNull():
            return QRectF()
        s = min(self.width() / self.frame.width(), self.height() / self.frame.height())
        w, h = self.frame.width() * s, self.frame.height() * s
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def norm(self, pos):
        r = self.target()
        return (min(1, max(0, (pos.x() - r.x()) / r.width())), min(1, max(0, (pos.y() - r.y()) / r.height())))

    def blur_rect_px(self, b):
        r = self.target()
        return QRectF(r.x() + b["x"] * r.width(), r.y() + b["y"] * r.height(), b["w"] * r.width(), b["h"] * r.height())

    def paintEvent(self, _):
        p = QPainter(self); p.fillRect(self.rect(), QColor("#0c0d10"))
        if self.frame.isNull():
            p.setPen(QColor("#777")); p.drawText(self.rect(), Qt.AlignCenter, "영상을 열거나 여기로 끌어다 놓으세요")
            return
        r, t = self.target(), self.ed.now()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(r, compose(self.frame, t, self.ed.blurs, self.ed.subs))
        sel = self.ed.blur_list.currentRow()
        for i, b in enumerate(self.ed.blurs):
            if b["s"] <= t <= b["e"]:
                br = self.blur_rect_px(b)
                p.setBrush(Qt.NoBrush); p.setPen(QPen(QColor("#4c7dff" if i == sel else "#ffffff60"), 1, Qt.DashLine))
                p.drawRect(br)
                if i == sel:
                    p.setPen(Qt.NoPen); p.setBrush(QColor("#4c7dff"))
                    for cx, cy in ((br.left(), br.top()), (br.right(), br.top()), (br.left(), br.bottom()), (br.right(), br.bottom())):
                        p.drawRect(QRectF(cx - 4, cy - 4, 8, 8))
        if self.ed.crop:
            cx, cy, cw, ch = self.ed.crop
            cr = QRectF(r.x() + cx * r.width(), r.y() + cy * r.height(), cw * r.width(), ch * r.height())
            path = QPainterPath(); path.addRect(r); path.addRect(cr)
            p.setPen(Qt.NoPen); p.setBrush(QColor(0, 0, 0, 170)); p.drawPath(path)
            p.setBrush(Qt.NoBrush); p.setPen(QPen(QColor("#3ddc84"), 2)); p.drawRect(cr)
        if self.drag:
            p.setBrush(Qt.NoBrush); p.setPen(QPen(QColor("#3ddc84" if self.ed.crop_mode else "#4c7dff"), 2)); p.drawRect(QRectF(*self.drag).normalized())

    def sub_at(self, pos):
        if self.frame.isNull():
            return -1
        nx, ny = self.norm(pos)
        t, vw, vh = self.ed.now(), self.frame.width(), self.frame.height()
        for i in range(len(self.ed.subs) - 1, -1, -1):
            s = self.ed.subs[i]
            if s["s"] <= t <= s["e"]:
                img, x, y = sub_image(s, vw, vh)
                if QRectF(x, y, img.width(), img.height()).contains(nx * vw, ny * vh):
                    return i
        return -1

    def blur_hit(self, pos):
        """(블러 번호, (왼,오른,위,아래 가장자리 여부)). 모두 False면 상자 안쪽(이동)"""
        if self.frame.isNull():
            return -1, None
        t, sel, n = self.ed.now(), self.ed.blur_list.currentRow(), len(self.ed.blurs)
        for i in [sel] + [i for i in range(n - 1, -1, -1) if i != sel]:
            if not 0 <= i < n:
                continue
            b = self.ed.blurs[i]
            if not b["s"] <= t <= b["e"]:
                continue
            r, m = self.blur_rect_px(b), self.H
            if not r.adjusted(-m, -m, m, m).contains(pos):
                continue
            l, rt = abs(pos.x() - r.left()) <= m, abs(pos.x() - r.right()) <= m
            tp, bt = abs(pos.y() - r.top()) <= m, abs(pos.y() - r.bottom()) <= m
            if l and rt:
                l = pos.x() - r.left() < r.right() - pos.x(); rt = not l
            if tp and bt:
                tp = pos.y() - r.top() < r.bottom() - pos.y(); bt = not tp
            return i, (l, rt, tp, bt)
        return -1, None

    @staticmethod
    def blur_cursor(f):
        l, r, t, b = f
        if (l and t) or (r and b):
            return Qt.SizeFDiagCursor
        if (r and t) or (l and b):
            return Qt.SizeBDiagCursor
        if l or r:
            return Qt.SizeHorCursor
        if t or b:
            return Qt.SizeVerCursor
        return Qt.SizeAllCursor

    def refresh_cursor(self, pos):
        if self.sub_at(pos) >= 0:
            return self.setCursor(Qt.OpenHandCursor)
        i, f = self.blur_hit(pos)
        self.setCursor(self.blur_cursor(f) if i >= 0 else Qt.CrossCursor)

    def mousePressEvent(self, e):
        if self.frame.isNull() or e.button() != Qt.LeftButton:
            return
        pos = e.position()
        if self.ed.crop_mode:
            self.drag = (pos, pos)
            return
        i = self.sub_at(pos)
        if i >= 0:
            self.ed.push()
            s = self.ed.subs[i]
            nx, ny = self.norm(pos)
            self.moving = (s, s["cx"] - nx, s["cy"] - ny)
            self.ed.sub_list.setCurrentRow(i)
            self.setCursor(Qt.ClosedHandCursor)
            return
        if not (e.modifiers() & Qt.ShiftModifier):  # Shift: 겹친 자리에 새 블러
            i, f = self.blur_hit(pos)
            if i >= 0:
                self.ed.push()
                self.ed.blur_list.setCurrentRow(i)
                self.bdrag = (self.ed.blurs[i], f, self.norm(pos), dict(self.ed.blurs[i]))
                return
        self.drag = (pos, pos)

    def mouseMoveEvent(self, e):
        if self.moving:
            s, dx, dy = self.moving
            nx, ny = self.norm(e.position())
            s["cx"], s["cy"] = nx + dx, ny + dy
            self.ed.last_pos = (s["cx"], s["cy"])
        elif self.bdrag:
            b, f, (sx, sy), o = self.bdrag
            nx, ny = self.norm(e.position())
            l, r, t, bt = f
            if not any(f):
                b["x"] = min(max(0.0, o["x"] + nx - sx), 1 - o["w"]); b["y"] = min(max(0.0, o["y"] + ny - sy), 1 - o["h"])
            else:
                x1, y1, x2, y2 = o["x"], o["y"], o["x"] + o["w"], o["y"] + o["h"]
                if l:
                    x1 = min(nx, x2 - 0.01)
                if r:
                    x2 = max(nx, x1 + 0.01)
                if t:
                    y1 = min(ny, y2 - 0.01)
                if bt:
                    y2 = max(ny, y1 + 0.01)
                b.update(x=x1, y=y1, w=x2 - x1, h=y2 - y1)
        elif self.drag:
            self.drag = (self.drag[0], e.position())
        else:
            self.refresh_cursor(e.position())
        self.update()

    def mouseReleaseEvent(self, e):
        if self.drag:
            (x1, y1), (x2, y2) = self.norm(self.drag[0]), self.norm(self.drag[1])
            self.drag = None
            if self.ed.crop_mode:
                self.ed.crop_set(x1, y1, x2, y2)
            elif abs(x2 - x1) > 0.01 and abs(y2 - y1) > 0.01:
                self.ed.add_blur(dict(x=min(x1, x2), y=min(y1, y2), w=abs(x2 - x1), h=abs(y2 - y1), s=0, e=self.ed.dur))
        self.moving = self.bdrag = None
        self.refresh_cursor(e.position())
        self.update()


class Timeline(QWidget):
    STEPS = [0.5, 1, 2, 5, 10, 30, 60, 120, 300, 600, 1800]
    LANES = {"blur": (56, 68), "sub": (70, 82), "speed": (84, 96)}
    NAMES = {"blur": "블러", "sub": "자막", "speed": "배속"}
    COLORS = {"blur": "#4c7dff", "sub": "#ffd84d", "speed": "#e0a43a"}

    def __init__(self, ed):
        super().__init__()
        self.ed, self.z0, self.z1, self.pan, self.bar = ed, 0.0, 0.0, None, None
        self.setFixedHeight(100)
        self.setMouseTracking(True)
        self.setToolTip("휠: 확대/축소   Shift+휠 / 가운데 버튼 드래그: 좌우 이동\n막대: 끌면 이동, 양 끝을 끌면 시작/끝 조절 (프레임 단위)")

    def reset(self):
        self.z0, self.z1 = 0.0, self.ed.dur
        self.update()

    def view(self):
        d = self.ed.dur or 1.0
        return (self.z0, self.z1) if self.z1 > self.z0 else (0.0, d)

    def X(self, t):
        a, b = self.view()
        return (t - a) / (b - a) * self.width()

    def T(self, x):
        a, b = self.view()
        return a + x / max(1, self.width()) * (b - a)

    def clamp(self):
        span_ = self.z1 - self.z0
        self.z0 = max(0.0, min(self.z0, self.ed.dur - span_))
        self.z1 = self.z0 + span_

    def zoom_by(self, k, anchor=None):
        d = self.ed.dur
        if not d:
            return
        a, b = self.view()
        anchor = (a + b) / 2 if anchor is None else anchor
        r = (anchor - a) / (b - a)
        width = max(min(d, 6 / self.ed.fps()), min(d, (b - a) * k))
        self.z0 = anchor - r * width
        self.z1 = self.z0 + width
        self.clamp(); self.update()

    def follow(self, t):
        a, b = self.view()
        if b - a < self.ed.dur - 1e-6 and not a <= t <= b:
            self.z0 = t - (b - a) * 0.1
            self.z1 = self.z0 + (b - a)
            self.clamp()

    def lane_at(self, y):
        for k, (a, b) in self.LANES.items():
            if a <= y <= b:
                return k
        return None

    def bar_at(self, x, y):
        k = self.lane_at(y)
        if not k:
            return None
        its = self.ed.items(k)
        for i in range(len(its) - 1, -1, -1):
            s, e = span(its[i]); xs, xe = self.X(s), self.X(e)
            if xs - 5 <= x <= xe + 5:
                mode = "l" if abs(x - xs) <= 5 and abs(x - xs) <= abs(x - xe) else "r" if abs(x - xe) <= 5 else "m"
                return k, i, mode
        return None

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen)
        W, d = self.width(), self.ed.dur
        p.setBrush(QColor("#3a2226")); p.drawRoundedRect(QRectF(0, 20, W, 30), 5, 5)
        p.setBrush(QColor("#1d1e24"))
        for y0, y1 in self.LANES.values():
            p.drawRoundedRect(QRectF(0, y0, W, y1 - y0), 3, 3)
        if not d:
            return
        a, b = self.view(); X = self.X; fps = self.ed.fps()
        p.setBrush(QColor("#34466f"))
        for s, e in self.ed.keep:
            p.drawRect(QRectF(X(s), 20, X(e) - X(s), 30))
        if self.ed.mark_in is not None or self.ed.mark_out is not None:
            s, e = self.ed.selection()
            p.setBrush(QColor("#ffffff45")); p.drawRect(QRectF(X(s), 20, X(e) - X(s), 30))
        f = p.font(); f.setPixelSize(10); p.setFont(f)
        p.setPen(QColor("#8a8d99"))
        if W / ((b - a) * fps) >= 5:  # 프레임 눈금
            for n in range(int(a * fps), int(b * fps) + 2):
                x = int(X(n / fps)); p.drawLine(x, 16, x, 20)
        step = next((v for v in [1 / fps, 2 / fps, 5 / fps, 10 / fps, *self.STEPS] if v / (b - a) * W >= 90), self.STEPS[-1])
        t = int(a / step) * step
        while t <= b + step:
            x = int(X(t)); p.drawLine(x, 8, x, 20); p.drawText(x + 3, 12, fmt(t))
            t += step
        for k, (y0, y1) in self.LANES.items():
            p.setPen(QColor("#555a66")); p.drawText(4, y1 - 2, self.NAMES[k])
            sel = self.ed.lst(k).currentRow()
            for i, it in enumerate(self.ed.items(k)):
                s, e = span(it); xs, xe = X(s), X(e)
                c = QColor(self.COLORS[k]); c.setAlpha(235 if i == sel else 130)
                p.setPen(QPen(QColor("white"), 1) if i == sel else Qt.NoPen); p.setBrush(c)
                p.drawRoundedRect(QRectF(xs, y0 + 1, max(2.0, xe - xs), y1 - y0 - 2), 3, 3)
                if xe - xs > 40:
                    label = it["text"].replace("\n", " ") if k == "sub" else f"{it[2]}x" if k == "speed" else f"블러 {i + 1}"
                    p.setPen(QColor("#101114")); p.drawText(QRectF(xs + 4, y0, xe - xs - 8, y1 - y0), Qt.AlignVCenter, label)
        for m, c in ((self.ed.mark_in, "#4cd964"), (self.ed.mark_out, "#ff5a5a")):
            if m is not None:
                p.setPen(QPen(QColor(c), 2)); p.drawLine(int(X(m)), 14, int(X(m)), 52)
        p.setPen(Qt.NoPen); p.setBrush(QColor("white"))
        p.drawRect(QRectF(X(self.ed.now()) - 1, 6, 2, 90))

    def mousePressEvent(self, e):
        if not self.ed.dur:
            return
        x, y = e.position().x(), e.position().y()
        if e.button() in (Qt.MiddleButton, Qt.RightButton):
            a, b = self.view()
            self.pan = (x, self.z0, b - a)
            return
        hit = self.bar_at(x, y)
        if hit:
            k, i, mode = hit
            self.ed.push()
            self.ed.lst(k).setCurrentRow(i)
            it = self.ed.items(k)[i]
            s, e0 = span(it)
            self.bar = (it, mode, self.T(x), s, e0)
            return
        self.ed.seek(self.T(x))

    def mouseMoveEvent(self, e):
        if not self.ed.dur:
            return
        x, y = e.position().x(), e.position().y()
        if self.pan:
            x0, z0, width = self.pan
            self.z0 = z0 - (x - x0) / self.width() * width
            self.z1 = self.z0 + width
            self.clamp(); self.update()
        elif self.bar:
            it, mode, t0, s0, e0 = self.bar
            ed, f, d, t = self.ed, 1 / self.ed.fps(), self.ed.dur, self.T(x)
            if mode == "m":
                n = e0 - s0
                s = min(max(0.0, s0 + ed.snap(t - t0)), d - n); e_ = s + n
            elif mode == "l":
                s, e_ = max(0.0, min(ed.snap(t), e0 - f)), e0
            else:
                s, e_ = s0, min(d, max(ed.snap(t), s0 + f))
            set_span(it, s, e_)
            ed.lists()
        elif e.buttons() & Qt.LeftButton:
            self.ed.seek(self.T(x))
        else:
            hit = self.bar_at(x, y)
            self.setCursor(Qt.ArrowCursor if not hit else Qt.SizeHorCursor if hit[2] != "m" else Qt.OpenHandCursor)

    def mouseReleaseEvent(self, _):
        self.pan = self.bar = None

    def wheelEvent(self, e):
        if not self.ed.dur:
            return
        dy = e.angleDelta().y() or e.angleDelta().x()
        if e.modifiers() & Qt.ShiftModifier:
            a, b = self.view()
            self.z0 += (b - a) * 0.15 * (-1 if dy > 0 else 1); self.z1 = self.z0 + (b - a)
            self.clamp(); self.update()
        else:
            self.zoom_by(0.7 if dy > 0 else 1 / 0.7, self.T(e.position().x()))


class Editor(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win, self.path, self.info, self.dur = win, None, None, 0
        self.keep, self.speeds, self.blurs, self.subs = [], [], [], []
        self.mark_in = self.mark_out = None
        self.proj_path, self.last_pos, self._tgt = None, (0.5, 0.85), None
        self.hist, self.redo_stack, self._last_key, self.proxy_path, self.pws = [], [], None, None, []

        self.player, self.audio, self.sink = QMediaPlayer(self), QAudioOutput(self), QVideoSink(self)
        self.player.setAudioOutput(self.audio); self.player.setVideoSink(self.sink)
        self.sink.videoFrameChanged.connect(self.on_frame)
        self.player.positionChanged.connect(lambda _: self.refresh())
        self.pws = []
        self.player.errorOccurred.connect(lambda _e, s: win.status.setText("미리보기 오류: " + s))

        self.preview, self.timeline = Preview(self), Timeline(self)
        self.time_label = QLabel("00:00.000 / 00:00.000"); self.time_label.setObjectName("time")
        self.play_btn = tool("play", "재생 / 일시정지 (Space)", self.toggle)
        self.player.playbackStateChanged.connect(
            lambda st: self.play_btn.setIcon(icon("pause" if st == QMediaPlayer.PlayingState else "play")))
        left = QVBoxLayout(); left.setSpacing(8)
        left.addWidget(self.preview, 1); left.addWidget(self.timeline)
        left.addLayout(row(tool("step_back", "1프레임 뒤로 (←)", lambda: self.step(-1)), self.play_btn,
                           tool("step_fwd", "1프레임 앞으로 (→)", lambda: self.step(1)), self.time_label))
        left.itemAt(left.count() - 1).layout().addStretch()
        for t in (tool("zoom_out", "타임라인 축소 (휠)", lambda: self.timeline.zoom_by(2)),
                  tool("zoom_in", "타임라인 확대 (휠)", lambda: self.timeline.zoom_by(0.5)),
                  tool("fit", "타임라인 전체 보기", self.timeline.reset),
                  tool("camera", "현재 장면을 이미지로 저장", self.snapshot)):
            left.itemAt(left.count() - 1).layout().addWidget(t)

        def group(*ws):
            g = QFrame(); g.setObjectName("grp"); l = QHBoxLayout(g); l.setContentsMargins(2, 2, 2, 2); l.setSpacing(0)
            for w in ws:
                l.addWidget(w)
            return g
        tb = QHBoxLayout(); tb.setSpacing(8)
        tb.addWidget(group(tool("chevron_left", "시작점 1프레임 앞으로 (Shift: 10프레임)", lambda: self.nudge_mark("in", -1)),
                           tool("mark_in", "현재 위치를 시작점으로 (I)", self.set_in, "시작점"),
                           tool("chevron_right", "시작점 1프레임 뒤로 (Shift: 10프레임)", lambda: self.nudge_mark("in", 1))))
        tb.addWidget(group(tool("chevron_left", "끝점 1프레임 앞으로 (Shift: 10프레임)", lambda: self.nudge_mark("out", -1)),
                           tool("mark_out", "현재 위치를 끝점으로 (O)", self.set_out, "끝점"),
                           tool("chevron_right", "끝점 1프레임 뒤로 (Shift: 10프레임)", lambda: self.nudge_mark("out", 1))))
        tb.addWidget(vsep())
        tb.addWidget(tool("trash", "시작점~끝점 구간을 삭제", self.cut_remove, "구간 삭제"))
        tb.addWidget(tool("keep", "시작점~끝점 구간만 남기기", self.cut_keep, "구간만 남기기"))
        tb.addWidget(tool("reset", "컷을 모두 되돌려 전체 길이로", self.cut_reset, "컷 초기화"))
        tb.addStretch()
        tb.addWidget(tool("undo", "되돌리기 (Ctrl+Z)", self.undo)); tb.addWidget(tool("redo", "다시 실행 (Ctrl+Y)", self.redo))
        left.addLayout(tb)

        def page():
            w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(0, 8, 0, 0); l.setSpacing(8)
            return w, l

        def lst(widget, hgt):
            widget.setFixedHeight(hgt); return widget

        self.crop, self.crop_mode = None, False
        self.ptabs = Tabs()

        # --- 블러
        w, v = page()
        v.addWidget(hint("영상 위에서 드래그하면 블러가 추가됩니다. 상자를 끌면 이동, 모서리·변을 끌면 크기 조절 (Shift+드래그: 겹쳐서 추가)"))
        self.blur_list = lst(QListWidget(), 118); v.addWidget(self.blur_list)
        self.blur_list.currentRowChanged.connect(self.blur_select)
        self.blur_list.itemClicked.connect(lambda _i: self.goto("blur"))
        self.blur_mode = combo([("블러", "blur"), ("모자이크", "mosaic")])
        self.blur_lv = combo([("약", 1), ("중", 2), ("강", 3)]); self.blur_lv.setCurrentIndex(1)
        self.blur_mode.currentIndexChanged.connect(self.blur_edit); self.blur_lv.currentIndexChanged.connect(self.blur_edit)
        v.addLayout(row(QLabel("모양"), self.blur_mode, QLabel("강도"), self.blur_lv))
        v.addWidget(sec("적용 구간"))
        v.addLayout(self.time_row("blur"))
        v.addLayout(row(tool("trash", "선택한 블러 삭제", lambda: self.delete("blur"), "삭제")))
        v.addWidget(sec("프리셋"))
        self.preset = QComboBox(); v.addWidget(self.preset)
        v.addLayout(row(button("적용", self.preset_load), button("현재 블러로 저장", self.preset_save), button("삭제", self.preset_delete)))
        v.addStretch(); self.ptabs.addTab(w, "블러")

        # --- 자막
        w, v = page()
        self.sub_text = QLineEdit(); self.sub_text.setPlaceholderText("자막을 입력하고 Enter (줄바꿈: \\n)")
        self.sub_text.textEdited.connect(self.sub_edit)
        self.sub_text.returnPressed.connect(self.sub_add)
        self.sub_size = spin(10, 400, 64, " px"); self.sub_size.valueChanged.connect(self.sub_edit)
        self.sub_color = combo([("흰색", "#ffffff"), ("노랑", "#ffe14d"), ("하늘", "#6fd6ff"), ("빨강", "#ff5a5a")])
        self.sub_color.currentIndexChanged.connect(self.sub_edit)
        self.keep_pos = QCheckBox("다음 자막도 같은 위치에 쓰기"); self.keep_pos.setChecked(True)
        self.sub_font = QFontComboBox(); self.sub_font.setCurrentFont(QFont("Malgun Gothic"))
        self.sub_font.currentFontChanged.connect(self.sub_edit)
        self.sub_box = QCheckBox("배경 상자"); self.sub_box.toggled.connect(self.sub_edit)
        v.addWidget(self.sub_text)
        v.addLayout(row(self.sub_size, self.sub_color, button("새 자막", self.sub_add, "primary")))
        v.addWidget(self.sub_font)
        v.addLayout(row(self.sub_box, self.keep_pos))
        self.sub_list = lst(QListWidget(), 118); v.addWidget(self.sub_list)
        self.sub_list.itemClicked.connect(self.sub_select)
        v.addWidget(sec("표시 구간"))
        v.addLayout(self.time_row("sub"))
        v.addLayout(row(tool("trash", "선택한 자막 삭제", lambda: self.delete("sub"), "삭제")))
        v.addLayout(row(button("자막 SRT로 저장", self.srt_export)))
        v.addWidget(hint("자막을 영상 위에서 끌면 위치가 바뀌고, 기본값 상태에서는 다음 자막도 그 위치에 놓입니다."))
        v.addStretch(); self.ptabs.addTab(w, "자막")

        # --- 배속
        w, v = page()
        self.speed = combo([(f"{x}x", x) for x in (0.5, 1.25, 1.5, 2, 3, 4, 8)]); self.speed.setCurrentIndex(3)
        v.addWidget(hint("시작점~끝점으로 지정한 구간에 적용됩니다. 지정이 없으면 전체 영상입니다."))
        v.addLayout(row(self.speed, button("적용", self.speed_apply, "primary"), button("전체 초기화", self.speed_reset)))
        self.speed_list = lst(QListWidget(), 118); v.addWidget(self.speed_list)
        self.speed_list.itemClicked.connect(lambda _i: self.goto("speed"))
        v.addWidget(sec("적용 구간"))
        v.addLayout(self.time_row("speed"))
        v.addLayout(row(tool("trash", "선택한 배속 구간 삭제", lambda: self.delete("speed"), "삭제")))
        v.addStretch(); self.ptabs.addTab(w, "배속")

        # --- 효과
        w, v = page()
        v.addWidget(hint("효과는 미리보기에는 보이지 않고, 내보낼 때 적용됩니다."))
        self.fx_rot = combo([("회전 없음", 0), ("오른쪽 90°", 90), ("180°", 180), ("왼쪽 90°", 270)])
        self.fx_aspect = combo([("원본 비율", None), ("세로 9:16", "9:16"), ("정방형 1:1", "1:1"), ("가로 16:9", "16:9"), ("4:3", "4:3")])
        self.fx_h, self.fx_v = QCheckBox("좌우 뒤집기"), QCheckBox("상하 뒤집기")
        self.fx_bright, self.fx_contrast, self.fx_sat = spin(-100, 100, 0), spin(-100, 100, 0), spin(0, 200, 100, " %")
        self.fx_fade = spin(0, 10, 0, " 초"); self.fx_mute = QCheckBox("소리 제거 (음소거)")
        self.fx_wm, self.fx_wm_pos = "", combo([("왼쪽 위", 0), ("오른쪽 위", 1), ("왼쪽 아래", 2), ("오른쪽 아래", 3)])
        self.fx_wm_pos.setCurrentIndex(3); self.fx_wm_label = QLabel("워터마크 없음"); self.fx_wm_label.setObjectName("hint")
        f = QFormLayout(); f.setSpacing(8)
        f.addRow("회전", self.fx_rot); f.addRow("화면 비율", self.fx_aspect); f.addRow("밝기", self.fx_bright)
        f.addRow("대비", self.fx_contrast); f.addRow("채도", self.fx_sat); f.addRow("페이드 인/아웃", self.fx_fade)
        v.addLayout(f); v.addLayout(row(self.fx_h, self.fx_v)); v.addWidget(self.fx_mute)
        v.addWidget(sec("영역 크롭 (보여줄 부분만 남기기)"))
        self.crop_label = QLabel("지정 안 함"); self.crop_label.setObjectName("hint")
        v.addLayout(row(button("영역 지정", self.crop_start), button("해제", self.crop_clear)))
        v.addWidget(self.crop_label)
        v.addWidget(sec("워터마크 (로고 이미지)"))
        v.addLayout(row(button("이미지 선택", self.wm_pick), self.fx_wm_pos, button("제거", self.wm_clear)))
        v.addWidget(self.fx_wm_label)
        v.addWidget(sec("자동 편집"))
        v.addWidget(button("무음 구간 자동 삭제", self.cut_silence))
        v.addStretch(); self.ptabs.addTab(w, "효과")

        # --- 내보내기
        w, v = page()
        self.target = spin(0, 100000, 25, " MB"); self.target.setSpecialValueText("제한 없음")
        self.height_box = combo(HEIGHTS); self.height_box.setCurrentIndex(2)
        self.volume = spin(0, 1000, 100, " %")
        self.auto_vol = QCheckBox("음량 자동 맞춤")
        self.gpu = QCheckBox("GPU 인코딩 (빠름)")
        self.proxy_on = QCheckBox("미리보기 자동 변환 (AV1·고해상도)"); self.proxy_on.setChecked(True)
        f = QFormLayout(); f.setSpacing(8)
        f.addRow("목표 용량", self.target); f.addRow("해상도", self.height_box); f.addRow("음량", self.volume)
        v.addLayout(f)
        for c in (self.auto_vol, self.gpu, self.proxy_on):
            v.addWidget(c)
        v.addWidget(button("영상 내보내기", self.export, "primary"))
        v.addWidget(sec("GIF 만들기"))
        self.gif_fps = combo([("10 프레임", 10), ("15 프레임", 15), ("20 프레임", 20)]); self.gif_fps.setCurrentIndex(1)
        self.gif_w = combo([("가로 320px", 320), ("가로 480px", 480), ("가로 640px", 640), ("원본 크기", 0)]); self.gif_w.setCurrentIndex(1)
        v.addLayout(row(self.gif_fps, self.gif_w))
        v.addWidget(button("GIF로 저장", lambda: self.export("gif")))
        v.addWidget(hint("시작점~끝점으로 구간을 잡은 뒤 '구간만 남기기'를 하면 그 부분만 GIF가 됩니다. 길수록 용량이 커집니다(10초 이내 권장)."))
        v.addWidget(hint("목표 용량을 정하면 그 크기를 넘지 않게 화질을 자동으로 맞춥니다."))
        v.addStretch(); self.ptabs.addTab(w, "내보내기")

        rp = QWidget(); rp.setFixedWidth(360); rl = QVBoxLayout(rp); rl.setContentsMargins(0, 0, 0, 0); rl.setSpacing(0)
        rl.addWidget(self.ptabs.bar); rl.addWidget(self.ptabs, 1)
        h = QHBoxLayout(self); h.setSpacing(14); h.addLayout(left, 1); h.addWidget(rp)
        self.preset_refresh()
        self.apply_cfg()
        for key, fn in (("Space", self.toggle), ("I", self.set_in), ("O", self.set_out),
                        ("Left", lambda: self.step(-1)), ("Right", lambda: self.step(1)),
                        (",", lambda: self.step(-1)), (".", lambda: self.step(1)),
                        ("Shift+Left", lambda: self.step(-round(self.fps()))), ("Shift+Right", lambda: self.step(round(self.fps()))),
                        ("Ctrl+S", self.project_save), ("Ctrl+O", self.open_dialog), ("Ctrl+E", self.export), ("Ctrl+Z", self.undo), ("Ctrl+Y", self.redo), ("Ctrl+Shift+Z", self.redo)):
            QShortcut(QKeySequence(key), self, activated=fn, context=Qt.WidgetWithChildrenShortcut)
        self.setFocusPolicy(Qt.StrongFocus)

    # --- 재생 ---
    def open_dialog(self):
        p, _ = FileDialog.getOpenFileName(self, "영상 열기", CFG.get("dir", ""), VIDEO_FILTER)
        if p:
            self.load(p)

    def load(self, path):
        try:
            info = engine.probe(path)
        except Exception as e:
            return self.win.alert(str(e))
        self.path, self.info, self.dur = path, info, info["dur"]
        self.keep, self.speeds, self.blurs, self.subs = [(0.0, self.dur)], [], [], []
        self.crop = None; self.crop_mode = False
        self.mark_in = self.mark_out = None
        self.proj_path, self._tgt = None, None
        self.hist.clear(); self.redo_stack.clear(); self._last_key = None
        CFG["dir"] = os.path.dirname(path)
        self.drop_proxy()
        self.timeline.reset()
        self.preview.frame = QImage()
        self.sub_size.setValue(max(10, info["h"] // 22))
        self.player.setSource(QUrl.fromLocalFile(path)); self.player.play(); self.player.pause()
        self.start_proxy()
        self.lists(); self.refresh()
        self.win.status.setText(f"{os.path.basename(path)}  ·  {info['w']:,}×{info['h']:,}  ·  {os.path.getsize(path) / 1e6:,.1f} MB")
        self.setFocus()

    def on_frame(self, frame):
        img = frame.toImage()
        if not img.isNull():
            if self.info and (img.width(), img.height()) != (self.info["w"], self.info["h"]):
                img = img.scaled(self.info["w"], self.info["h"], Qt.IgnoreAspectRatio,
                                 Qt.FastTransformation if self.proxy_path else Qt.SmoothTransformation)
            self.preview.frame = img
            self.preview.update()

    def now(self):
        if self._tgt is not None and self.player.playbackState() != QMediaPlayer.PlayingState:
            return self._tgt
        return self.player.position() / 1000

    def fps(self):
        return self.info["fps"] if self.info else 30.0

    def snap(self, t):
        f = self.fps()
        return round(t * f) / f

    def seek(self, t):
        t = max(0.0, min(self.dur, self.snap(t)))
        self._tgt = t
        self.player.setPosition(int(round(t * 1000)))
        self.timeline.follow(t); self.update_label()

    def step(self, n):
        if not self.dur:
            return
        base = self.now()
        self.player.pause()
        self.seek(self.snap(base) + n / self.fps())

    def toggle(self):
        playing = self.player.playbackState() == QMediaPlayer.PlayingState
        if playing:
            self.player.pause()
        else:
            self._tgt = None
            self.player.setPosition(int(round(self.now() * 1000)))
            self.player.play()

    def refresh(self):
        t = self.now()
        if self.player.playbackState() == QMediaPlayer.PlayingState and self.keep:
            # 삭제 구간은 건너뛰고, 배속 구간은 빠르게 재생
            if not any(a <= t < b for a, b in self.keep):
                nxt = [a for a, _ in self.keep if a > t]
                self.seek(nxt[0]) if nxt else self.player.pause()
            rate = 1.0
            for a, b, s in self.speeds:
                if a <= t < b:
                    rate = s
            if abs(self.player.playbackRate() - rate) > 0.01:
                self.player.setPlaybackRate(rate)
        self.update_label()

    def update_label(self):
        t = self.now()
        out = sum((b - a) / s for a, b, s in engine.pieces(self.keep, self.speeds))
        self.time_label.setText(f"{fmt(t)} · {round(t * self.fps()):,}프레임 / {fmt(self.dur)}  (결과 {fmt(out)})")
        self.timeline.update(); self.preview.update()

    # --- 되돌리기 ---
    def state(self):
        return copy.deepcopy((self.keep, self.speeds, self.blurs, self.subs))

    def push(self, key=None):
        """변경 직전에 호출. key가 같은 연속 변경(자막 글자 입력 등)은 한 번으로 묶음"""
        if key is not None and key == self._last_key:
            return
        self._last_key = key
        self.hist.append(self.state()); del self.hist[:-100]; self.redo_stack.clear()

    def restore(self, st):
        self.keep, self.speeds, self.blurs, self.subs = copy.deepcopy(st)
        self.lists(); self.update_label()

    def undo(self):
        if not self.hist:
            return self.win.status.setText("되돌릴 작업이 없습니다.")
        self.redo_stack.append(self.state()); self.restore(self.hist.pop()); self._last_key = None
        self.win.status.setText("되돌렸습니다.")

    def redo(self):
        if not self.redo_stack:
            return self.win.status.setText("다시 실행할 작업이 없습니다.")
        self.hist.append(self.state()); self.restore(self.redo_stack.pop()); self._last_key = None

    def items(self, kind):
        return {"blur": self.blurs, "sub": self.subs, "speed": self.speeds}[kind]

    def lst(self, kind):
        return {"blur": self.blur_list, "sub": self.sub_list, "speed": self.speed_list}[kind]

    # --- 컷 / 배속 ---
    def set_in(self):
        self.mark_in = self.snap(self.now()); self.refresh()

    def set_out(self):
        self.mark_out = self.snap(self.now()); self.refresh()

    def nudge_mark(self, which, n):
        if not self.dur:
            return
        n *= 10 if QApplication.keyboardModifiers() & Qt.ShiftModifier else 1
        cur = self.mark_in if which == "in" else self.mark_out
        v = min(self.dur, max(0.0, self.snap(self.now() if cur is None else cur) + n / self.fps()))
        if which == "in":
            self.mark_in = v
        else:
            self.mark_out = v
        self.seek(v)

    def selection(self):
        a = self.mark_in if self.mark_in is not None else 0
        b = self.mark_out if self.mark_out is not None else self.dur
        return min(a, b), max(a, b)

    def clear_marks(self):
        self.mark_in = self.mark_out = None; self.refresh()

    def cut_remove(self):
        if self.mark_in is None and self.mark_out is None:
            return self.win.alert("시작점 또는 끝점을 먼저 지정하세요.")
        a, b = self.selection()
        keep = []
        for x, y in self.keep:
            if x < a:
                keep.append((x, min(y, a)))
            if y > b:
                keep.append((max(x, b), y))
        keep = [(x, y) for x, y in keep if y - x > 0.5 / self.fps()]
        if not keep:
            return self.win.alert("영상 전체는 삭제할 수 없습니다.")
        self.push(); self.keep = keep; self.clear_marks()

    def cut_keep(self):
        a, b = self.selection()
        keep = [(max(x, a), min(y, b)) for x, y in self.keep if min(y, b) - max(x, a) > 0.5 / self.fps()]
        if keep:
            self.push(); self.keep = keep; self.clear_marks()

    def cut_reset(self):
        if self.dur:
            self.push(); self.keep = [(0.0, self.dur)]; self.clear_marks()

    def speed_apply(self):
        if self.dur:
            a, b = self.selection()
            self.push(); self.speeds.append([a, b, self.speed.currentData()]); self.clear_marks(); self.lists()

    def speed_reset(self):
        if self.speeds:
            self.push()
        self.speeds = []; self.player.setPlaybackRate(1.0); self.lists(); self.refresh()

    # --- 블러 / 자막 / 배속 목록 ---
    def lists(self):
        f = self.fps()
        for kind, label in (("blur", lambda i, b: f"블러 {i + 1}"), ("sub", lambda i, s: s["text"].replace("\n", " ")),
                            ("speed", lambda i, v: f"배속 {v[2]}x")):
            lst, items = self.lst(kind), self.items(kind)
            cur = lst.currentRow()
            lst.blockSignals(True)
            lst.clear()
            for i, it in enumerate(items):
                s, e = span(it)
                lst.addItem(f"{label(i, it)}   {round(s * f):,}f ~ {round(e * f):,}f")
                lst.item(i).setToolTip(f"{fmt(s)} ~ {fmt(e)}  ({round((e - s) * f):,}프레임)")
            lst.setCurrentRow(min(cur, len(items) - 1))
            lst.blockSignals(False)
        self.preview.update(); self.timeline.update()

    def time_row(self, kind):
        """시작/끝: 1프레임 이동 ‹ ›  +  현재 위치로 지정"""
        h = QHBoxLayout(); h.setSpacing(6)
        for key, label in (("s", "시작"), ("e", "끝")):
            g = QFrame(); g.setObjectName("grp"); l = QHBoxLayout(g); l.setContentsMargins(2, 2, 2, 2); l.setSpacing(0)
            l.addWidget(tool("chevron_left", "1프레임 앞으로 (Shift: 10프레임)", lambda k=key: self.nudge(kind, k, -1)))
            l.addWidget(tool(None, f"{label}을 현재 위치로", lambda k=key: self.set_time(kind, k), f"{label} = 현재"))
            l.addWidget(tool("chevron_right", "1프레임 뒤로 (Shift: 10프레임)", lambda k=key: self.nudge(kind, k, 1)))
            h.addWidget(g)
        h.addStretch()
        return h

    def set_edge(self, it, key, t):
        s, e = span(it); f = 1 / self.fps(); d = self.dur
        if key == "s":
            s = min(max(0.0, t), d - f)
            if e <= s:
                e = min(d, s + f)
        else:
            e = min(max(t, f), d)
            if s >= e:
                s = max(0.0, e - f)
        set_span(it, s, e)
        return s if key == "s" else e

    def selected(self, kind):
        i, its = self.lst(kind).currentRow(), self.items(kind)
        return its[i] if 0 <= i < len(its) else None

    def set_time(self, kind, key):
        it = self.selected(kind)
        if it is not None:
            self.push(); self.set_edge(it, key, self.snap(self.now())); self.lists()

    def nudge(self, kind, key, n):
        it = self.selected(kind)
        if it is None:
            return
        n *= 10 if QApplication.keyboardModifiers() & Qt.ShiftModifier else 1
        self.push()
        s, e = span(it)
        t = self.set_edge(it, key, snap_val(s if key == "s" else e, self.fps()) + n / self.fps())
        self.lists(); self.seek(t if key == "s" else max(0.0, t - 1 / self.fps()))

    def goto(self, kind):
        it = self.selected(kind)
        if it is not None:
            s, e = span(it)
            if not s <= self.now() <= e:
                self.seek(s)

    def delete(self, kind):
        i, its = self.lst(kind).currentRow(), self.items(kind)
        if 0 <= i < len(its):
            self.push(); its.pop(i); self.lists()

    def blur_select(self, row):
        if 0 <= row < len(self.blurs):
            b = self.blurs[row]
            for w, v in ((self.blur_mode, b.get("mode", "blur")), (self.blur_lv, b.get("lv", 2))):
                w.blockSignals(True); w.setCurrentIndex(max(0, w.findData(v))); w.blockSignals(False)
        self.preview.update(); self.timeline.update()

    def blur_edit(self, *_):
        i = self.blur_list.currentRow()
        if 0 <= i < len(self.blurs):
            self.push(("blur", i))
            self.blurs[i].update(mode=self.blur_mode.currentData(), lv=self.blur_lv.currentData())
            self.preview.update()

    def add_blur(self, b):
        self.push()
        b.setdefault("mode", self.blur_mode.currentData()); b.setdefault("lv", self.blur_lv.currentData())
        self.blurs.append(b); self.lists(); self.blur_list.setCurrentRow(len(self.blurs) - 1)

    def sub_add(self):
        text = self.sub_text.text().strip()
        if not text or not self.dur:
            return
        self.push()
        t = self.snap(self.now())
        cx, cy = self.last_pos if self.keep_pos.isChecked() else (0.5, 0.85)
        self.last_pos = (cx, cy)
        self.subs.append(dict(text=text.replace("\\n", "\n"), size=self.sub_size.value(), color=self.sub_color.currentData(),
                              font=self.sub_font.currentFont().family(), box=self.sub_box.isChecked(),
                              cx=cx, cy=cy, s=t, e=min(self.dur, t + 3)))
        self.lists(); self.sub_list.setCurrentRow(len(self.subs) - 1)

    def sub_select(self):
        i = self.sub_list.currentRow()
        if 0 <= i < len(self.subs):
            s = self.subs[i]
            ws = (self.sub_size, self.sub_color, self.sub_font, self.sub_box)
            for w in ws:
                w.blockSignals(True)
            self.sub_text.setText(s["text"].replace("\n", "\\n")); self.sub_size.setValue(s["size"])
            self.sub_color.setCurrentIndex(self.sub_color.findData(s["color"]))
            self.sub_font.setCurrentFont(QFont(s.get("font") or "Malgun Gothic")); self.sub_box.setChecked(s.get("box", False))
            for w in ws:
                w.blockSignals(False)
            if not s["s"] <= self.now() <= s["e"]:
                self.seek(s["s"])

    def sub_edit(self, *_):
        i = self.sub_list.currentRow()
        text = self.sub_text.text()
        if 0 <= i < len(self.subs) and text.strip():
            self.push(("sub", i))
            self.subs[i].update(text=text.replace("\\n", "\n"), size=self.sub_size.value(), color=self.sub_color.currentData(),
                                font=self.sub_font.currentFont().family(), box=self.sub_box.isChecked())
            self.lists()

    # --- 설정 기억 ---
    def cfg_dump(self):
        return dict(target=self.target.value(), height=self.height_box.currentIndex(), volume=self.volume.value(),
                    auto=self.auto_vol.isChecked(), gpu=self.gpu.isChecked(), keep_pos=self.keep_pos.isChecked(),
                    blur_mode=self.blur_mode.currentIndex(), blur_lv=self.blur_lv.currentIndex(), proxy=self.proxy_on.isChecked(),
                    font=self.sub_font.currentFont().family(), box=self.sub_box.isChecked(), color=self.sub_color.currentIndex())

    def apply_cfg(self):
        x = CFG.get("editor", {})
        self.target.setValue(x.get("target", 25)); self.height_box.setCurrentIndex(x.get("height", 2))
        self.volume.setValue(x.get("volume", 100)); self.auto_vol.setChecked(x.get("auto", False))
        self.gpu.setChecked(x.get("gpu", False)); self.keep_pos.setChecked(x.get("keep_pos", True))
        self.blur_mode.setCurrentIndex(x.get("blur_mode", 0)); self.blur_lv.setCurrentIndex(x.get("blur_lv", 1))
        self.proxy_on.setChecked(x.get("proxy", True)); self.sub_box.setChecked(x.get("box", False))
        self.sub_color.setCurrentIndex(x.get("color", 0))
        self.sub_font.setCurrentFont(QFont(x.get("font", "Malgun Gothic")))

    # --- 미리보기 변환 ---
    def drop_proxy(self):
        if self.proxy_path:
            self.player.setSource(QUrl())
            try:
                os.remove(self.proxy_path)
            except OSError:
                pass
            self.proxy_path = None

    def start_proxy(self):
        i = self.info
        if not (self.proxy_on.isChecked() and (i["codec"] in ("av1", "hevc", "vp9") or i["h"] > 1080)):
            return
        out = os.path.join(tempfile.gettempdir(), f"libve_proxy_{os.getpid()}_{len(self.pws)}.mp4")
        self.win.status.setText("미리보기 변환 중... (편집은 바로 할 수 있습니다)")
        w = ProxyWorker(self.path, out, i["fps"])
        w.done.connect(self.proxy_done); self.pws.append(w); w.start()

    def proxy_done(self, src, out):
        if src != self.path or not out:
            if out and os.path.exists(out):
                try:
                    os.remove(out)
                except OSError:
                    pass
            if src == self.path:
                self.win.status.setText("미리보기 변환에 실패해 원본으로 재생합니다.")
            return
        pos, playing = self.now(), self.player.playbackState() == QMediaPlayer.PlayingState
        self.proxy_path = out
        self.player.setSource(QUrl.fromLocalFile(out))

        def back():
            self.player.setPosition(int(round(pos * 1000))); self.player.play()
            if not playing:
                self.player.pause()
        QTimer.singleShot(400, back)
        self.win.status.setText("미리보기 준비 완료 (저화질 미리보기 · 내보내기는 원본 화질)")

    def full_frame(self, t):
        """장면 저장용 원본 화질 프레임"""
        if self.proxy_path:
            with tempfile.TemporaryDirectory() as td:
                png = os.path.join(td, "f.png")
                subprocess.run([engine.find_ffmpeg(), "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", self.path, "-frames:v", "1", png],
                               capture_output=True, stdin=subprocess.DEVNULL, creationflags=engine.NOWIN)
                img = QImage(png)
                if not img.isNull():
                    return img
        return self.preview.frame

    # --- 프로젝트 ---
    def project_save(self, as_new=False):
        if not self.path:
            return self.win.alert("먼저 영상을 열어주세요.")
        out = self.proj_path
        if as_new is True or not out:
            out, _ = FileDialog.getSaveFileName(self, "프로젝트 저장", os.path.splitext(self.path)[0] + ".libve", "LIB 프로젝트 (*.libve)")
            if not out:
                return
        data = dict(version=1, video=self.path, keep=self.keep, speeds=self.speeds, blurs=self.blurs, subs=self.subs,
                    mark_in=self.mark_in, mark_out=self.mark_out, pos=self.now(), last_pos=self.last_pos,
                    keep_pos=self.keep_pos.isChecked(), fx=self.fx_dict(),
                    export=dict(target=self.target.value(), height=self.height_box.currentIndex(), volume=self.volume.value(),
                                auto=self.auto_vol.isChecked(), gpu=self.gpu.isChecked()))
        try:
            with open(out, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
        except OSError as e:
            return self.win.alert("저장하지 못했습니다: " + str(e))
        self.proj_path = out
        self.win.status.setText("프로젝트 저장 완료: " + out)

    def project_open(self, path=None):
        if not path:
            path, _ = FileDialog.getOpenFileName(self, "프로젝트 열기", "", "LIB 프로젝트 (*.libve)")
            if not path:
                return
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            video = d["video"]
        except Exception:
            return self.win.alert("프로젝트 파일을 읽을 수 없습니다.")
        if not os.path.isfile(video):
            self.win.alert("원본 영상을 찾을 수 없습니다. 영상 위치를 직접 선택해주세요.\n" + video)
            video, _ = FileDialog.getOpenFileName(self, "원본 영상 선택", "", VIDEO_FILTER)
            if not video:
                return
        self.load(video)
        if not self.info:
            return
        self.keep = [tuple(x) for x in d.get("keep", [(0.0, self.dur)])]
        self.speeds = [list(x) for x in d.get("speeds", [])]
        self.blurs, self.subs = d.get("blurs", []), d.get("subs", [])
        self.mark_in, self.mark_out = d.get("mark_in"), d.get("mark_out")
        self.last_pos = tuple(d.get("last_pos", (0.5, 0.85)))
        self.keep_pos.setChecked(d.get("keep_pos", True)); self.fx_load(d.get("fx", {}))
        x = d.get("export", {})
        self.target.setValue(x.get("target", 25)); self.height_box.setCurrentIndex(x.get("height", 2))
        self.volume.setValue(x.get("volume", 100)); self.auto_vol.setChecked(x.get("auto", False)); self.gpu.setChecked(x.get("gpu", False))
        self.proj_path = path
        self.hist.clear(); self.redo_stack.clear()
        self.lists(); self.seek(d.get("pos", 0))
        self.win.status.setText("프로젝트 열기 완료: " + path)

    # --- 프리셋 ---
    def presets(self):
        try:
            with open(PRESETS, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def preset_write(self, data):
        with open(PRESETS, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        self.preset_refresh()

    def preset_refresh(self):
        self.preset.clear(); self.preset.addItems(list(self.presets()))

    def preset_save(self):
        if not self.blurs:
            return self.win.alert("저장할 블러 박스가 없습니다.")
        d = Dialog(self.win, "프리셋 이름을 입력하세요.", ask=True)
        if d.exec() and d.edit.text().strip():
            data = self.presets()
            data[d.edit.text().strip()] = [{k: v for k, v in b.items() if k not in ("s", "e")} for b in self.blurs]
            self.preset_write(data); self.preset.setCurrentText(d.edit.text().strip())

    def preset_load(self):
        boxes = self.presets().get(self.preset.currentText())
        if boxes and self.dur:
            self.push(); self.blurs = [dict(b, s=0, e=self.dur) for b in boxes]; self.lists()

    def preset_delete(self):
        data = self.presets()
        if data.pop(self.preset.currentText(), None) is not None:
            self.preset_write(data)

    # --- 출력 ---
    def snapshot(self):
        if self.preview.frame.isNull():
            return
        self.player.pause()
        t = self.now()
        base = os.path.splitext(self.path)[0] + f"_{int(t * 1000):07d}.png"
        out, _ = FileDialog.getSaveFileName(self, "장면 저장", base, "PNG (*.png);;JPG (*.jpg)")
        if out:
            ok = compose(self.full_frame(t), t, self.blurs, self.subs).save(out, None, 95)
            self.win.status.setText("저장 완료: " + out if ok else "이미지 저장 실패")

    def fx_dict(self):
        return dict(crop=self.crop, rot=self.fx_rot.currentData(), aspect=self.fx_aspect.currentData(), hflip=self.fx_h.isChecked(),
                    vflip=self.fx_v.isChecked(), bright=self.fx_bright.value(), contrast=self.fx_contrast.value(),
                    sat=self.fx_sat.value(), fade=self.fx_fade.value(), mute=self.fx_mute.isChecked(),
                    wm=self.fx_wm, wm_pos=self.fx_wm_pos.currentData())

    def crop_start(self):
        if not self.path:
            return self.win.alert("먼저 영상을 열어주세요.")
        self.crop_mode = True
        self.win.status.setText("영상 위에서 남길 영역을 드래그하세요.")
        self.preview.setCursor(Qt.CrossCursor)

    def crop_set(self, x1, y1, x2, y2):
        self.crop_mode = False
        if abs(x2 - x1) > 0.02 and abs(y2 - y1) > 0.02:
            self.crop = (min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))
        self.crop_text()

    def crop_clear(self):
        self.crop, self.crop_mode = None, False
        self.crop_text(); self.preview.update()

    def crop_text(self):
        if self.crop and self.info:
            self.crop_label.setText(f"{int(self.crop[2] * self.info['w']):,} × {int(self.crop[3] * self.info['h']):,} px 영역만 남김")
        else:
            self.crop_label.setText("지정 안 함")
        self.win.status.setText(self.crop_label.text())
        self.preview.update()

    def fx_load(self, d):
        self.crop = tuple(d["crop"]) if d.get("crop") else None
        if hasattr(self, "crop_label"):
            self.crop_text()
        self.fx_rot.setCurrentIndex(max(0, self.fx_rot.findData(d.get("rot", 0))))
        self.fx_aspect.setCurrentIndex(max(0, self.fx_aspect.findData(d.get("aspect"))))
        self.fx_h.setChecked(d.get("hflip", False)); self.fx_v.setChecked(d.get("vflip", False))
        self.fx_bright.setValue(d.get("bright", 0)); self.fx_contrast.setValue(d.get("contrast", 0)); self.fx_sat.setValue(d.get("sat", 100))
        self.fx_fade.setValue(d.get("fade", 0)); self.fx_mute.setChecked(d.get("mute", False))
        self.fx_wm = d.get("wm", ""); self.fx_wm_pos.setCurrentIndex(max(0, self.fx_wm_pos.findData(d.get("wm_pos", 3))))
        self.fx_wm_label.setText(os.path.basename(self.fx_wm) if self.fx_wm else "워터마크 없음")

    def wm_pick(self):
        p, _ = FileDialog.getOpenFileName(self, "워터마크 이미지", CFG.get("dir", ""), "이미지 (*.png *.jpg *.jpeg *.bmp *.webp);;모든 파일 (*)")
        if p:
            self.fx_wm = p; self.fx_wm_label.setText(os.path.basename(p))

    def wm_clear(self):
        self.fx_wm = ""; self.fx_wm_label.setText("워터마크 없음")

    def cut_silence(self):
        if not self.path:
            return self.win.alert("먼저 영상을 열어주세요.")
        if not self.info["audio"]:
            return self.win.alert("소리가 없는 영상입니다.")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            sil = engine.find_silences(self.path)
        finally:
            QApplication.restoreOverrideCursor()
        if not sil:
            return self.win.status.setText("삭제할 무음 구간이 없습니다.")
        eps, keep = 0.5 / self.fps(), []
        for a, b in self.keep:
            cur = a
            for x, y in sil:
                if y <= cur or x >= b:
                    continue
                if x - cur > eps:
                    keep.append((cur, x))
                cur = max(cur, y)
            if b - cur > eps:
                keep.append((cur, b))
        if not keep:
            return self.win.alert("전부 무음으로 판단되어 적용하지 않았습니다.")
        self.push(); self.keep = keep; self.clear_marks()
        self.win.status.setText(f"무음 구간 {len(sil):,}곳을 삭제했습니다. (되돌리기: Ctrl+Z)")

    def srt_export(self):
        if not self.subs:
            return self.win.alert("저장할 자막이 없습니다.")
        out, _ = FileDialog.getSaveFileName(self, "SRT 저장", os.path.splitext(self.path or "subtitle")[0] + ".srt", "SRT 자막 (*.srt)")
        if not out:
            return
        ps, cum = [], 0.0
        for a, b, sp in engine.pieces(self.keep, self.speeds):
            ps.append((a, b, sp, cum)); cum += (b - a) / sp

        def mp(t, end):
            for a, b, sp, c in ps:
                if t < b:
                    return c + (max(t, a) - a) / sp
            return cum

        def ts(t):
            ms = round(t * 1000)
            return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
        lines, n = [], 0
        for sb in sorted(self.subs, key=lambda x: x["s"]):
            a, b = mp(sb["s"], False), mp(sb["e"], True)
            if b - a < 0.01:
                continue
            n += 1
            lines.append(f"{n}\n{ts(a)} --> {ts(b)}\n{sb['text'].replace(chr(92) + 'n', chr(10))}\n")
        with open(out, "w", encoding="utf-8-sig") as f:
            f.write("\n".join(lines))
        self.win.status.setText("SRT 저장 완료: " + out)

    def export(self, kind=None):
        if not self.path:
            return self.win.alert("먼저 영상을 열어주세요.")
        if kind == "gif":
            out, _ = FileDialog.getSaveFileName(self, "GIF 저장", os.path.splitext(self.path)[0] + "_edit.gif", "GIF 움짤 (*.gif)")
        else:
            out, _ = FileDialog.getSaveFileName(self, "내보내기", os.path.splitext(self.path)[0] + "_edit.mp4", "MP4 영상 (*.mp4);;GIF 움짤 (*.gif);;MP3 소리만 (*.mp3)")
        if not out:
            return
        if os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(self.path)):
            return self.win.alert("원본과 다른 이름으로 저장해주세요.")
        self.player.pause()
        self.win.save_cfg()
        info, tmp = self.info, tempfile.TemporaryDirectory()
        blurs = [(*blur_rect(b, info["w"], info["h"]), b["s"], b["e"], b.get("mode", "blur"), b.get("lv", 2)) for b in self.blurs]
        subs = []
        for i, s in enumerate(self.subs):
            img, x, y = sub_image(s, info["w"], info["h"])
            png = os.path.join(tmp.name, f"sub{i}.png"); img.save(png)
            subs.append((png, x, y, s["s"], s["e"]))
        args = (self.path, info, list(self.keep), list(self.speeds), blurs, subs, self.height_box.currentData(),
                self.volume.value(), self.auto_vol.isChecked(), dict(self.fx_dict(), gif_fps=self.gif_fps.currentData(), gif_w=self.gif_w.currentData()))
        target, gpu = self.target.value(), self.gpu.isChecked()

        def work(progress, job):
            with tmp:
                engine.encode(engine.edit_graph(*args), out, target, gpu, progress, job, args[-1])
            return f"완료: {out}  ({os.path.getsize(out) / 1e6:,.1f} MB)"

        self.win.start(work, out)


class FileTab(QWidget):
    """이어 붙이기 / 일괄 용량 줄이기"""
    def __init__(self, win, join):
        super().__init__()
        self.win, self.join = win, join
        v = QVBoxLayout(self)
        v.addWidget(QLabel("위에서부터 순서대로 붙입니다. (첫 영상의 화면 크기 기준)" if join else
                           "선택한 영상을 각각 목표 용량 이하로 줄입니다. 결과는 원본 옆에 _small.mp4 로 저장됩니다."))
        self.list = QListWidget(); self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        v.addWidget(self.list, 1)
        tools = [button("파일 추가", self.add_dialog), button("선택 삭제", self.remove), button("모두 비우기", self.list.clear)]
        if join:
            tools += [button("▲ 위로", lambda: self.move(-1)), button("▼ 아래로", lambda: self.move(1))]
        v.addLayout(row(*tools))
        self.target = spin(0, 100000, 0 if join else 25, " MB")
        self.target.setSpecialValueText("제한 없음 (원본 용량 기준 고화질)")
        self.height_box = combo(HEIGHTS); self.height_box.setCurrentIndex(0 if join else 2)
        self.gpu = QCheckBox("GPU 인코딩 (빠름)")
        v.addLayout(row(QLabel("목표 용량"), self.target, QLabel("해상도"), self.height_box, self.gpu))
        v.addWidget(button("이어 붙이기" if join else "일괄 줄이기", self.run, "primary"))

    def cfg_dump(self):
        return dict(target=self.target.value(), height=self.height_box.currentIndex(), gpu=self.gpu.isChecked())

    def apply_cfg(self, x):
        self.target.setValue(x.get("target", self.target.value())); self.height_box.setCurrentIndex(x.get("height", self.height_box.currentIndex()))
        self.gpu.setChecked(x.get("gpu", False))

    def add(self, paths):
        for p in paths:
            if os.path.isfile(p):
                it = QListWidgetItem(f"{os.path.basename(p)}   ({os.path.getsize(p) / 1e6:,.1f} MB)")
                it.setData(Qt.UserRole, p); it.setToolTip(p); self.list.addItem(it)

    def add_dialog(self):
        self.add(FileDialog.getOpenFileNames(self, "영상 선택", CFG.get("dir", ""), VIDEO_FILTER)[0])

    def remove(self):
        for it in self.list.selectedItems():
            self.list.takeItem(self.list.row(it))

    def move(self, step):
        i = self.list.currentRow()
        j = i + step
        if i >= 0 and 0 <= j < self.list.count():
            self.list.insertItem(j, self.list.takeItem(i)); self.list.setCurrentRow(j)

    def run(self):
        files = [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]
        height, target, gpu = self.height_box.currentData(), self.target.value(), self.gpu.isChecked()
        if len(files) < (2 if self.join else 1):
            return self.win.alert("영상을 2개 이상 추가하세요." if self.join else "영상을 추가하세요.")
        if self.join:
            out, _ = FileDialog.getSaveFileName(self, "저장", os.path.splitext(files[0])[0] + "_joined.mp4", "MP4 (*.mp4)")
            if not out:
                return
            if os.path.normcase(os.path.abspath(out)) in [os.path.normcase(os.path.abspath(f)) for f in files]:
                return self.win.alert("원본과 다른 이름으로 저장해주세요.")

            def work(progress, job):
                engine.encode(engine.join_graph(files, height), out, target, gpu, progress, job)
                return f"완료: {out}  ({os.path.getsize(out) / 1e6:,.1f} MB)"

            return self.win.start(work, out)

        def work(progress, job):
            done, failed = 0, []
            for n, src in enumerate(files):
                stem, i = os.path.splitext(src)[0] + "_small", 1
                out = stem + ".mp4"
                while os.path.exists(out):
                    i += 1; out = f"{stem}{i}.mp4"
                job["out"] = out
                try:
                    info = engine.probe(src)
                    g = engine.edit_graph(src, info, [(0, info["dur"])], [], [], [], height, 100, False)
                    engine.encode(g, out, target, gpu, lambda x: progress((n + x) / len(files)), job)
                    done += 1
                except engine.Cancelled:
                    raise
                except Exception as e:
                    failed.append(f"{os.path.basename(src)}: {str(e)[-200:]}")
                    if os.path.exists(out):
                        os.remove(out)
            if failed:
                raise RuntimeError(f"{done:,}개 완료, {len(failed):,}개 실패\n" + "\n".join(failed))
            return f"{done:,}개 영상 줄이기 완료"

        self.win.start(work, None)


class ProxyWorker(QThread):
    done = Signal(str, str)

    def __init__(self, src, out, fps):
        super().__init__()
        self.src, self.out, self.fps, self.p = src, out, fps, None

    def run(self):
        ok = False
        try:
            self.p = subprocess.Popen([engine.find_ffmpeg(), "-hide_banner", "-v", "error", "-y", "-i", self.src, "-map", "0:v:0",
                                       "-map", "0:a:0?", "-vf", f"scale=-2:720,fps={self.fps:.3f},format=yuv420p", "-c:v", "libx264",
                                       "-preset", "ultrafast", "-crf", "28", "-g", "30", "-c:a", "aac", "-b:a", "96k", self.out],
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      creationflags=engine.NOWIN)
            ok = self.p.wait() == 0
        except Exception:
            pass
        self.done.emit(self.src, self.out if ok else "")

    def kill(self):
        if self.p and self.p.poll() is None:
            self.p.kill()


class UpdateWorker(QThread):
    """GitHub 릴리스 확인 / 설치 파일 내려받기"""
    found = Signal(str, str, str)
    none = Signal(str)
    prog = Signal(int)
    ready = Signal(str)

    def __init__(self, url=""):
        super().__init__()
        self.url = url

    @staticmethod
    def ver(t):
        return tuple(int(x) for x in re.findall(r"\d+", t)[:3])

    def run(self):
        import urllib.request
        hdr = {"User-Agent": "LIBVideoEdit-updater"}
        try:
            if self.url:
                dst = os.path.join(tempfile.gettempdir(), "LIBVideoEdit_Setup_update.exe")
                with urllib.request.urlopen(urllib.request.Request(self.url, headers=hdr), timeout=30) as r, open(dst, "wb") as f:
                    total, got = int(r.headers.get("Content-Length", 0)), 0
                    while True:
                        b = r.read(1 << 18)
                        if not b:
                            break
                        f.write(b); got += len(b)
                        if total:
                            self.prog.emit(int(got * 100 / total))
                return self.ready.emit(dst)
            with urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest", headers=hdr), timeout=10) as r:
                d = json.load(r)
            tag = d.get("tag_name", "")
            asset = next((a["browser_download_url"] for a in d.get("assets", []) if a["name"].lower().endswith("_setup.exe")), "")
            if tag and asset and self.ver(tag) > self.ver(VERSION):
                self.found.emit(tag, asset, d.get("body") or "")
            else:
                self.none.emit("최신 버전입니다. (v" + VERSION + ")")
        except Exception as e:
            self.none.emit("업데이트를 확인하지 못했습니다: " + str(e)[:80])


class Worker(QThread):
    progress = Signal(int)
    done = Signal(bool, str)

    def __init__(self, fn, out):
        super().__init__()
        self.fn, self.job = fn, {"out": out}

    def run(self):
        try:
            self.done.emit(True, self.fn(lambda x: self.progress.emit(int(x * 100)), self.job))
        except Exception as e:
            out = self.job.get("out")
            if out and os.path.exists(out):
                try:
                    os.remove(out)
                except OSError:
                    pass
            self.done.emit(False, "취소했습니다." if isinstance(e, engine.Cancelled) else str(e))

    def cancel(self):
        self.job["cancel"] = True
        p = self.job.get("proc")
        if p and p.poll() is None:
            p.kill()


class TitleBar(DragBar):
    def __init__(self, win, seg):
        super().__init__()
        self.win = win
        self.setFixedHeight(42)
        h = QHBoxLayout(self); h.setContentsMargins(4, 0, 0, 0); h.setSpacing(6)
        ico = os.path.join(getattr(sys, "_MEIPASS", APP_DIR), "icon.ico")
        if os.path.isfile(ico):
            logo = QLabel(); logo.setPixmap(QIcon(ico).pixmap(22, 22)); h.addWidget(logo)
        h.addWidget(QLabel("LIB Video Edit", objectName="title")); h.addSpacing(10)
        ed = win.editor
        self.file_btn = QToolButton(); self.file_btn.setObjectName("filebtn"); self.file_btn.setText("파일")
        self.file_btn.setFocusPolicy(Qt.NoFocus); self.file_btn.setPopupMode(QToolButton.InstantPopup)
        m = QMenu(self.file_btn)
        m.setWindowFlags(m.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        m.setAttribute(Qt.WA_TranslucentBackground)
        for item in (("영상 열기", ed.open_dialog, "Ctrl+O"), ("프로젝트 열기", ed.project_open, ""), None,
                     ("프로젝트 저장", ed.project_save, "Ctrl+S"), ("다른 이름으로 저장", lambda: ed.project_save(True), ""), None,
                     ("영상 내보내기", ed.export, "Ctrl+E"), None, ("업데이트 확인  (v" + VERSION + ")", lambda: win.check_update(True), "")):
            if item is None:
                m.addSeparator()
                continue
            text, fn, key = item
            a = m.addAction(text + (f"\t{key}" if key else ""))
            a.triggered.connect(lambda _=False, f=fn, t=text: (f() if t.startswith('업데이트') else (win.tabs.setCurrentIndex(0), f())))
        self.file_btn.setMenu(m)
        h.addWidget(self.file_btn); h.addStretch(); h.addWidget(seg); h.addStretch()
        self.export_btn = button("영상 내보내기", ed.export, "cta"); h.addWidget(self.export_btn); h.addSpacing(6)
        for name, fn, oid, tip in (("minimize", win.showMinimized, "win", "최소화"),
                                   ("maximize", lambda: win.showNormal() if win.isMaximized() else win.showMaximized(), "win", "최대화"),
                                   ("close", win.close, "winclose", "닫기")):
            b = tool(name, tip, fn); b.setObjectName(oid); h.addWidget(b)

    def mouseDoubleClickEvent(self, _):
        self.win.showNormal() if self.win.isMaximized() else self.win.showMaximized()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LIB Video Edit")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAcceptDrops(True)
        self.setMinimumSize(1100, 700)
        self.worker = None
        root = QFrame(objectName="root")
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); outer.addWidget(root)
        v = QVBoxLayout(root); v.setContentsMargins(12, 6, 12, 8); v.setSpacing(6)
        self.status = QLabel("준비")
        self.editor, self.joiner, self.batch = Editor(self), FileTab(self, True), FileTab(self, False)
        self.joiner.apply_cfg(CFG.get("join", {})); self.batch.apply_cfg(CFG.get("batch", {}))
        self.tabs = Tabs()
        for w, name in ((self.editor, "편집"), (self.joiner, "이어 붙이기"), (self.batch, "일괄 용량 줄이기")):
            self.tabs.addTab(w, name)
        self.titlebar = TitleBar(self, self.tabs.bar)
        self.tabs.changed.connect(lambda i: self.titlebar.export_btn.setVisible(i == 0))
        v.addWidget(self.titlebar); v.addWidget(self.tabs, 1)
        self.bar = QProgressBar(); self.bar.hide()
        self.cancel_btn = button("취소", lambda: self.worker and self.worker.cancel()); self.cancel_btn.hide()
        bottom = QHBoxLayout()
        self.status.setObjectName("hint"); self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        bottom.addWidget(self.status, 2); bottom.addWidget(self.bar, 1); bottom.addWidget(self.cancel_btn)
        bottom.addWidget(QSizeGrip(self), 0, Qt.AlignBottom)
        v.addLayout(bottom)
        self.resize(1320, 820)

    def save_cfg(self):
        CFG.update(editor=self.editor.cfg_dump(), join=self.joiner.cfg_dump(), batch=self.batch.cfg_dump())
        cfg_save()

    def alert(self, text):
        Dialog(self, text).exec()

    def check_update(self, manual=False):
        if getattr(self, "uw", None) and self.uw.isRunning():
            return
        self.uw = UpdateWorker()
        self.uw.found.connect(self.update_found)
        if manual:
            self.uw.none.connect(self.status.setText)
        self.uw.start()

    def update_found(self, tag, url, notes):
        msg = f"새 버전 {tag} 이(가) 있습니다. (현재 v{VERSION})\n"
        if notes.strip():
            msg += "\n" + notes.strip()[:300] + "\n"
        msg += "\n지금 내려받아 설치할까요? 설치 후 자동으로 다시 실행됩니다."
        if not Dialog(self, msg, confirm="지금 업데이트").exec():
            return
        self.uw = UpdateWorker(url)
        self.bar.setValue(0); self.bar.show(); self.status.setText("업데이트 내려받는 중...")
        self.uw.prog.connect(self.bar.setValue)
        self.uw.none.connect(lambda m: (self.bar.hide(), self.alert(m)))
        self.uw.ready.connect(self.update_install)
        self.uw.start()

    def update_install(self, path):
        self.save_cfg()
        subprocess.Popen([path, "/SILENT", "/CLOSEAPPLICATIONS", "/RELAUNCH=1"], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        QApplication.quit()

    def start(self, fn, out):
        if self.worker:
            return self.alert("이미 작업 중입니다.")
        self.worker = Worker(fn, out)
        self.worker.progress.connect(self.bar.setValue)
        self.worker.done.connect(self.finished)
        self.bar.setValue(0); self.bar.show(); self.cancel_btn.show(); self.status.setText("처리 중...")
        self.worker.start()

    def finished(self, ok, message):
        self.worker.wait(); self.worker = None
        self.bar.hide(); self.cancel_btn.hide()
        self.status.setText(message.split("\n")[0])
        self.alert(message)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if not paths:
            return
        w = self.tabs.currentWidget()
        if paths[0].lower().endswith(".libve"):
            self.tabs.setCurrentIndex(0)
            self.editor.project_open(paths[0])
        else:
            self.editor.load(paths[0]) if w is self.editor else w.add(paths)

    def closeEvent(self, e):
        if self.worker:
            self.worker.cancel(); self.worker.wait()
        self.save_cfg()
        for w in self.editor.pws:
            w.kill(); w.wait(3000)
        self.editor.player.stop()
        self.editor.drop_proxy()
        e.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    from PySide6.QtGui import QIcon
    ico = os.path.join(getattr(sys, "_MEIPASS", APP_DIR), "icon.ico")
    if os.path.isfile(ico):
        app.setWindowIcon(QIcon(ico))
    win = Window()
    screens = app.screens()
    n = int(os.environ.get("LIB_SCREEN", "0"))
    if 0 < n < len(screens):
        g = screens[n].availableGeometry()
        win.move(g.x() + 40, g.y() + 40)
    win.show()
    if getattr(sys, "frozen", False):
        QTimer.singleShot(3000, win.check_update)
    if not engine.find_ffmpeg():
        win.alert("FFmpeg를 찾을 수 없습니다. install.bat 을 먼저 실행해주세요.")
    elif len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        win.editor.project_open(sys.argv[1]) if sys.argv[1].lower().endswith(".libve") else win.editor.load(sys.argv[1])
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
