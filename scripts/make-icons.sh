#!/bin/bash
# Makes every icon file and the title of the README, from Syncplay's own logo in icon/syncplay-logo.png. Only the colours are ours.
# Needs PySide6, and the font Noto Sans for the title.
set -euo pipefail
cd "$(dirname "$0")/.."
QT_QPA_PLATFORM=offscreen python - <<'P'
import glob
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen
app = QGuiApplication([])
R = "syncplay/resources"
PURPLE, PINK, LIGHT_PURPLE = QColor("#7A4DFF"), QColor("#FF6FA8"), QColor("#A58BFF")


def paint(width, height):
    image = QImage(width, height, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    return image, painter


def gradient(start, end, first, last):
    colours = QLinearGradient(start, end)
    colours.setColorAt(0, first)
    colours.setColorAt(1, last)
    return QBrush(colours)


logo = QImage("icon/syncplay-logo.png")
assert (logo.width(), logo.height()) == (256, 256)
shape, painter = paint(256, 256)  # The colours, only where the logo is
painter.fillRect(shape.rect(), gradient(QPointF(0, 256), QPointF(256, 0), PURPLE, PINK))
painter.setCompositionMode(QPainter.CompositionMode_DestinationIn)
painter.drawImage(0, 0, logo)
painter.end()
icon, painter = paint(256, 256)  # The ring and the triangle are holes in the logo. White behind them, so they show on every colour
painter.setPen(Qt.NoPen)
painter.setBrush(Qt.white)
painter.drawEllipse(QPointF(124, 154), 70, 70)
painter.drawImage(0, 0, shape)
painter.end()


def save(size, path):
    image = icon if size == 256 else icon.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    assert image.save(path), path


for path in glob.glob(R + "/hicolor/*/apps/syncplay.png"):
    save(int(path.split("/")[-3].split("x")[0]), path)
save(256, R + "/syncplay.png")
save(64, R + "/syncplayAbout.png")
save(128, R + "/syncplayAbout@2x.png")
save(256, R + "/icon.ico")
save(256, R + "/icon.icns")
background = QImage(1280, 800, QImage.Format_RGB32)
background.fill(Qt.black)
painter = QPainter(background)
painter.drawImage(512, 272, icon)
painter.end()
assert background.save(R + "/iina-bkg.png")
arrow, painter = paint(24, 24)
painter.setPen(QPen(QColor("#8A8A8E"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
painter.drawPolyline([QPoint(4, 8), QPoint(12, 16), QPoint(20, 8)])
painter.end()
assert arrow.save(R + "/look-arrow.png")

# The title of the README, for GitHub's dark and light pages: it can't show coloured text
font = QFont("Noto Sans")
font.setPixelSize(112)
font.setBold(True)
assert QFontMetricsF(font).horizontalAdvance("SyncBloom") > 0
first = QFontMetricsF(font).horizontalAdvance("Sync")
width = first + QFontMetricsF(font).horizontalAdvance("Bloom")
for name, text, start in (("dark", QColor("#F4F1EA"), LIGHT_PURPLE), ("light", QColor("#1B1E28"), PURPLE)):
    title, painter = paint(int(200 + width + 8), 176)
    painter.drawImage(QRectF(4, 8, 160, 160), icon)
    for word, x, brush in (("Sync", 196, QBrush(text)), ("Bloom", 196 + first, gradient(QPointF(196 + first, 0), QPointF(196 + width, 0), start, PINK))):
        path = QPainterPath()
        path.addText(QPointF(x, 126), font, word)
        painter.fillPath(path, brush)
    painter.end()
    assert title.save("icon/title-{}.png".format(name))
P
