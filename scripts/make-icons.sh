#!/bin/bash
# Makes every icon file from icon/mirutomo.svg. Needs rsvg-convert and PySide6.
set -euo pipefail
cd "$(dirname "$0")/.."
R=syncplay/resources
for d in "$R"/hicolor/*/; do s=$(basename "$d"); rsvg-convert -w "${s%x*}" icon/mirutomo.svg -o "$d/apps/syncplay.png"; done
rsvg-convert -w 256 icon/mirutomo.svg -o $R/syncplay.png
rsvg-convert -w 64 icon/mirutomo.svg -o $R/syncplayAbout.png
rsvg-convert -w 128 icon/mirutomo.svg -o "$R/syncplayAbout@2x.png"
QT_QPA_PLATFORM=offscreen python - "$R" <<'P'
import sys
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen
app = QGuiApplication([])
r = sys.argv[1]
icon = QImage(r + "/syncplay.png")
assert icon.save(r + "/icon.ico") and icon.save(r + "/icon.icns")
background = QImage(1280, 800, QImage.Format_RGB32)
background.fill(Qt.black)
painter = QPainter(background)
painter.drawImage(512, 272, icon)
painter.end()
assert background.save(r + "/iina-bkg.png")
arrow = QImage(24, 24, QImage.Format_ARGB32)
arrow.fill(Qt.transparent)
painter = QPainter(arrow)
painter.setRenderHint(QPainter.Antialiasing)
painter.setPen(QPen(QColor("#8A8A8E"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
painter.drawPolyline([QPoint(4, 8), QPoint(12, 16), QPoint(20, 8)])
painter.end()
assert arrow.save(r + "/look-arrow.png")
P
