#!/usr/bin/env python3
import sys
import json
import os
import re
import shutil
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QTextEdit, QLabel, 
                             QProgressBar, QComboBox, QFileDialog, QMessageBox,
                             QSystemTrayIcon, QMenu, QAction)
from PyQt5.QtCore import QProcess, Qt, QTimer, QEvent
from PyQt5.QtGui import QFont, QIcon, QPixmap, QPainter, QPen, QBrush, QColor

# --- Пути для хранения конфигураций ---
CONFIG_DIR = os.path.expanduser("~/.config/openvpn3-manager")
OVPN_STORAGE_DIR = os.path.join(CONFIG_DIR, "ovpn_files")
CONFIG_FILE = os.path.join(CONFIG_DIR, "configs.json")

# --- Темная тема (QSS) ---
DARK_STYLE = """
QMainWindow { background-color: #1e1e1e; }
QLabel { color: #d4d4d4; font-size: 14px; }
QPushButton {
    background-color: #0e639c;
    color: white;
    border: none;
    padding: 8px 15px;
    font-weight: bold;
    border-radius: 4px;
}
QPushButton:hover { background-color: #1177bb; }
QPushButton:disabled { background-color: #333333; color: #888888; }
QPushButton#btn_add { background-color: #2d7a2d; padding: 8px 12px; }
QPushButton#btn_add:hover { background-color: #3a9a3a; }
QPushButton#btn_remove { background-color: #7a2d2d; padding: 8px 12px; }
QPushButton#btn_remove:hover { background-color: #9a3a3a; }
QComboBox {
    background-color: #252526;
    color: #d4d4d4;
    border: 1px solid #3c3c3c;
    border-radius: 4px;
    padding: 5px;
    min-width: 200px;
}
QComboBox::drop-down { border: none; }
QTextEdit {
    background-color: #252526;
    color: #00ff00;
    font-family: "Consolas", "Courier New", monospace;
    border: 1px solid #3c3c3c;
    font-size: 13px;
}
QProgressBar {
    border: 1px solid #3c3c3c;
    border-radius: 4px;
    background-color: #252526;
    max-height: 20px;
    min-width: 150px;
}
QProgressBar::chunk { background-color: #0e639c; width: 20px; }
QMenu {
    background-color: #252526;
    color: #d4d4d4;
    border: 1px solid #3c3c3c;
}
QMenu::item:selected { background-color: #0e639c; }
"""

class VPNManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OpenVPN3 Manager (Qt5)")
        self.resize(1000, 700)
        
        self.process_log = None
        self.process_connect = None
        self.tray_icon = None
        
        # Инициализация хранилища
        os.makedirs(OVPN_STORAGE_DIR, exist_ok=True)
        self.configs = self.load_configs()
        
        self.init_ui()
        self.refresh_combo()
        
        # Инициализируем трей, если система его поддерживает
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.init_tray()

    # ================= ЛОГИКА КОНФИГУРАЦИЙ =================

    def load_configs(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def save_configs(self):
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.configs, f, indent=4, ensure_ascii=False)

    def add_ovpn_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите .ovpn файл", "", "OpenVPN Configs (*.ovpn)")
        if file_path:
            self.import_ovpn_file(file_path)

    def import_ovpn_file(self, source_path):
        filename = os.path.basename(source_path)
        dest_path = os.path.join(OVPN_STORAGE_DIR, filename)
        
        base, ext = os.path.splitext(filename)
        counter = 1
        while os.path.exists(dest_path):
            filename = f"{base}_{counter}{ext}"
            dest_path = os.path.join(OVPN_STORAGE_DIR, filename)
            counter += 1

        try:
            shutil.copy2(source_path, dest_path)
            if not any(c['path'] == dest_path for c in self.configs):
                self.configs.append({"name": filename, "path": dest_path})
                self.save_configs()
                self.append_log(f"➕ Добавлена конфигурация: {filename}", "#55ff55")
                self.refresh_combo()
        except Exception as e:
            self.append_log(f"❌ Ошибка при копировании: {e}", "#ff5555")

    def remove_ovpn(self):
        idx = self.combo_configs.currentIndex()
        if idx < 0: return
        name = self.combo_configs.currentText()
        reply = QMessageBox.question(self, 'Удаление', f"Удалить конфигурацию '{name}'?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            config = self.configs.pop(idx)
            if os.path.exists(config['path']):
                os.remove(config['path'])
            self.save_configs()
            self.refresh_combo()
            self.append_log(f"➖ Удалена конфигурация: {name}", "#f4d03f")

    def refresh_combo(self):
        self.combo_configs.clear()
        for cfg in self.configs:
            self.combo_configs.addItem(cfg['name'])
        has_configs = len(self.configs) > 0
        self.btn_connect.setEnabled(has_configs)
        self.btn_remove.setEnabled(has_configs)

    # ================= ИНТЕРФЕЙС И ТРЕЙ =================

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        top_layout = QHBoxLayout()
        
        self.combo_configs = QComboBox()
        top_layout.addWidget(QLabel("Профиль:"))
        top_layout.addWidget(self.combo_configs)
        
        self.btn_add = QPushButton("+")
        self.btn_add.setObjectName("btn_add")
        self.btn_add.clicked.connect(self.add_ovpn_dialog)
        top_layout.addWidget(self.btn_add)

        self.btn_remove = QPushButton("-")
        self.btn_remove.setObjectName("btn_remove")
        self.btn_remove.clicked.connect(self.remove_ovpn)
        top_layout.addWidget(self.btn_remove)

        top_layout.addStretch()

        self.status_label = QLabel("Статус: Отключено")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #aaaaaa;")
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(False)
        
        self.btn_connect = QPushButton("Подключить VPN")
        self.btn_connect.clicked.connect(self.toggle_vpn)
        
        top_layout.addWidget(self.status_label)
        top_layout.addWidget(self.progress_bar)
        top_layout.addWidget(self.btn_connect)
        layout.addLayout(top_layout)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        layout.addWidget(self.log_view)

    def init_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.create_tray_icon(False))
        self.tray_icon.setToolTip("OpenVPN3 Manager — Отключено")
        
        tray_menu = QMenu()
        
        show_action = QAction("Показать окно", self)
        show_action.triggered.connect(self.show_window)
        tray_menu.addAction(show_action)
        
        self.tray_toggle_action = QAction("Подключить VPN", self)
        self.tray_toggle_action.triggered.connect(self.toggle_vpn)
        tray_menu.addAction(self.tray_toggle_action)
        
        tray_menu.addSeparator()
        
        exit_action = QAction("Выход (отключить VPN)", self)
        exit_action.triggered.connect(self.close)
        tray_menu.addAction(exit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.tray_activated)
        self.tray_icon.show()

    def create_tray_icon(self, connected):
        """Генерирует иконку для трея (зеленая - вкл, серая - выкл)."""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        color = QColor("#4CAF50") if connected else QColor("#757575")
        painter.setBrush(QBrush(color))
        painter.setPen(QPen(QColor("#1e1e1e"), 3))
        painter.drawEllipse(4, 4, 56, 56)
        
        painter.setPen(QPen(QColor("white")))
        painter.setFont(QFont("Arial", 28, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "V")
        painter.end()
        return QIcon(pixmap)

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger or reason == QSystemTrayIcon.DoubleClick:
            self.show_window()

    def show_window(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def changeEvent(self, event):
        """Перехватываем сворачивание окна и прячем его в трей."""
        if event.type() == QEvent.WindowStateChange:
            if self.isMinimized() and self.tray_icon and self.tray_icon.isVisible():
                QTimer.singleShot(0, self.hide_to_tray)
        super().changeEvent(event)

    def hide_to_tray(self):
        self.hide()
        self.tray_icon.showMessage(
            "OpenVPN3 Manager",
            "Свёрнуто в трей. VPN продолжает работать.",
            QSystemTrayIcon.Information, 2000
        )

    def closeEvent(self, event):
        """При закрытии окна (крестик) синхронно отключаем VPN."""
        print("Закрытие приложения. Отключение VPN...")
        self.disconnect_all_sessions()
        if self.tray_icon:
            self.tray_icon.hide()
        event.accept()

    def disconnect_all_sessions(self):
        """Синхронно отключает все активные сессии (для вызова при выходе)."""
        # Убиваем зависшие процессы
        for proc in (self.process_connect, self.process_log):
            if proc and proc.state() != QProcess.NotRunning:
                proc.kill()
                proc.waitForFinished(1000)
        
        # Запрашиваем список сессий
        process = QProcess()
        process.start("openvpn3", ["sessions-list"])
        process.waitForFinished(3000)
        output = process.readAllStandardOutput().data().decode('utf-8')
        
        paths = re.findall(r'Path:\s*(\S+)', output)
        for path in paths:
            p = QProcess()
            p.start("openvpn3", ["session-manage", "--path", path, "--disconnect"])
            p.waitForFinished(3000)

    def append_log(self, text, color="#00ff00"):
        if color:
            self.log_view.append(f'<span style="color:{color};">{text}</span>')
        else:
            self.log_view.append(text)
        self.log_view.ensureCursorVisible()

    # ================= ЛОГИКА ПОДКЛЮЧЕНИЯ =================

    def toggle_vpn(self):
        if not self.btn_connect.isEnabled():
            return
        if self.btn_connect.text() == "Отключить VPN":
            self.disconnect_vpn()
        else:
            self.connect_vpn()

    def connect_vpn(self):
        idx = self.combo_configs.currentIndex()
        if idx < 0:
            self.append_log("❌ Не выбран профиль подключения!", "#ff5555")
            return
            
        ovpn_file = self.configs[idx]['path']
        if not os.path.exists(ovpn_file):
            self.append_log(f"❌ Файл конфигурации не найден: {ovpn_file}", "#ff5555")
            return

        self.btn_connect.setEnabled(False)
        self.combo_configs.setEnabled(False)
        self.btn_add.setEnabled(False)
        self.btn_remove.setEnabled(False)
        self.btn_connect.setText("Подключение...")
        self.status_label.setText("Статус: Подключение...")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #f4d03f;")
        
        self.progress_bar.setVisible(True)
        self.log_view.clear()
        self.append_log(f"Запуск подключения к {os.path.basename(ovpn_file)}...", "#00bfff")

        self.process_log = QProcess(self)
        self.process_log.setProcessChannelMode(QProcess.MergedChannels)
        self.process_log.readyReadStandardOutput.connect(self.read_log_output)
        self.process_log.start("openvpn3", ["log", "--config", ovpn_file, "--log-level", "6"])

        self.process_connect = QProcess(self)
        self.process_connect.setProcessChannelMode(QProcess.MergedChannels)
        self.process_connect.readyReadStandardOutput.connect(self.read_connect_output)
        self.process_connect.finished.connect(self.on_connect_finished)
        self.process_connect.start("openvpn3", ["session-start", "--config", ovpn_file])

    def read_log_output(self):
        data = self.process_log.readAllStandardOutput().data().decode('utf-8')
        for line in data.splitlines():
            if line.strip():
                if "[STATUS]" in line:
                    self.append_log(line, "#00bfff")
                elif "ERROR" in line or "FATAL" in line:
                    self.append_log(line, "#ff5555")
                elif "INFO" in line:
                    self.append_log(line, "#aaaaaa")
                else:
                    self.append_log(line, "#555555")

    def read_connect_output(self):
        data = self.process_connect.readAllStandardOutput().data().decode('utf-8')
        for line in data.splitlines():
            self.append_log(line, "#ffffff")

    def on_connect_finished(self, exit_code, exit_status):
        if self.process_log:
            self.process_log.terminate()
            self.process_log.waitForFinished(1000)

        self.progress_bar.setVisible(False)
        self.btn_connect.setEnabled(True)
        self.combo_configs.setEnabled(True)
        self.btn_add.setEnabled(True)
        
        if len(self.configs) > 0:
            self.btn_remove.setEnabled(True)
        
        if exit_code == 0:
            self.status_label.setText("Статус: Подключено ✅")
            self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #55ff55;")
            self.btn_connect.setText("Отключить VPN")
            self.append_log("✅ Подключение успешно!", "#55ff55")
            
            if self.tray_icon:
                self.tray_icon.setIcon(self.create_tray_icon(True))
                self.tray_icon.setToolTip("OpenVPN3 Manager — Подключено")
                self.tray_toggle_action.setText("Отключить VPN")
            
            QTimer.singleShot(1000, self.log_stats)
        else:
            self.status_label.setText("Статус: Ошибка ❌")
            self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #ff5555;")
            self.btn_connect.setText("Подключить VPN")
            self.append_log("❌ Ошибка подключения. Проверьте лог.", "#ff5555")

    def log_stats(self):
        process = QProcess(self)
        process.start("openvpn3", ["sessions-list"])
        process.waitForFinished()
        output = process.readAllStandardOutput().data().decode('utf-8')
        
        match = re.search(r'Path:\s*(\S+)', output)
        if not match: 
            return
            
        path = match.group(1)
        
        proc_stats = QProcess(self)
        proc_stats.start("openvpn3", ["session-stats", "--path", path])
        proc_stats.waitForFinished()
        stats_output = proc_stats.readAllStandardOutput().data().decode('utf-8')
        
        if not stats_output.strip():
            return

        descriptions = {
            "BYTES_IN": "входящий трафик (сеть)", "BYTES_OUT": "исходящий трафик (сеть)",
            "PACKETS_IN": "входящие пакеты (сеть)", "PACKETS_OUT": "исходящие пакеты (сеть)",
            "TUN_BYTES_IN": "входящий трафик (туннель)", "TUN_BYTES_OUT": "исходящий трафик (туннель)",
            "TUN_PACKETS_IN": "входящие пакеты (туннель)", "TUN_PACKETS_OUT": "исходящие пакеты (туннель)",
            "TCP_CONNECT_ERROR": "ошибки TCP-подключения", "N_RECONNECT": "кол-во переподключений"
        }

        self.append_log("\n" + "─" * 70, "#3c3c3c")
        self.append_log("📊 СТАТИСТИКА СЕССИИ", "#00bfff")
        self.append_log("  Сеть — реальный трафик; Туннель — расшифрованные данные.\n", "#777777")

        for line in stats_output.splitlines():
            m = re.match(r'\s+([A-Z_]+)\.+(\d+)', line)
            if m:
                key = m.group(1)
                value = m.group(2)
                desc = descriptions.get(key, "")
                
                key_str = f"{key:<25}"
                val_str = f"{value:<12}"
                html_line = (
                    f'<span style="color:#aaaaaa;">{key_str}</span> '
                    f'<span style="color:#00bfff; font-weight:bold;">{val_str}</span> '
                    f'<span style="color:#777777; font-style:italic;">{desc}</span>'
                )
                self.append_log(html_line, "")

    def disconnect_vpn(self):
        self.append_log("Отключение всех сессий...", "#f4d03f")
        self.btn_connect.setEnabled(False)
        
        process = QProcess(self)
        process.start("openvpn3", ["sessions-list"])
        process.waitForFinished()
        output = process.readAllStandardOutput().data().decode('utf-8')
        
        paths = re.findall(r'Path:\s*(\S+)', output)
        
        if not paths:
            self.append_log("Активных сессий не найдено.", "#aaaaaa")
        else:
            self.append_log(f"Найдено сессий: {len(paths)}", "#00bfff")
            for path in paths:
                self.append_log(f"  Отключение: {path}", "#f4d03f")
                proc_disconnect = QProcess(self)
                proc_disconnect.start("openvpn3", ["session-manage", "--path", path, "--disconnect"])
                proc_disconnect.waitForFinished()
            self.append_log("Все сессии отключены.", "#aaaaaa")
            
        self.status_label.setText("Статус: Отключено")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #aaaaaa;")
        self.btn_connect.setText("Подключить VPN")
        self.btn_connect.setEnabled(True)
        
        if self.tray_icon:
            self.tray_icon.setIcon(self.create_tray_icon(False))
            self.tray_icon.setToolTip("OpenVPN3 Manager — Отключено")
            self.tray_toggle_action.setText("Подключить VPN")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_STYLE)
    window = VPNManager()
    window.show()
    sys.exit(app.exec_())