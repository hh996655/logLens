import sys
import os
import re
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QPushButton, QFileDialog, QLineEdit,
    QLabel, QTextEdit, QHeaderView, QSplitter, QComboBox, QCheckBox
)
from PyQt6.QtCore import Qt, QFileSystemWatcher, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QFont


class LogFileMonitor(QObject):
    """日志文件监控类"""
    log_updated = pyqtSignal(str, str)  # 文件名, 新日志行

    def __init__(self, parent=None):
        super().__init__(parent)
        self.watcher = QFileSystemWatcher()
        self.file_positions = {}  # 记录每个文件的读取位置
        self.log_patterns = {
            'python_logging': re.compile(
                r'(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) '
                r'(?P<level>[A-Z]+) (?P<module>[\w\.]+):(?P<line>\d+) - '
                r'(?P<message>.*)'
            ),
            'bracketed_format': re.compile(
                r'(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \[(?P<level>[A-Z]+)\] \[(?P<module>[\w\.py]+):(?P<line>\d+)\] - (?P<message>.*)'
            ),
            'error_with_time': re.compile(
                r'(?P<level>ERROR|Error|error)[:\s]*(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})[:\s]*-[:\s]*(?P<message>.*)'
            ),
            'with_line': re.compile(
                r'(?P<line>\d+): (?P<level>ERROR|Error|error)[:\s]*(?P<message>.*)'
            ),
            'simple_error': re.compile(
                r'(?P<level>ERROR|Error|error)[:\s]*(?P<message>.*)'
            )
        }

        # 连接文件变化信号
        self.watcher.fileChanged.connect(self._on_file_changed)

    def add_directory(self, dir_path):
        """添加监控目录"""
        if os.path.exists(dir_path) and os.path.isdir(dir_path):
            # 递归查找所有日志文件
            for root, _, files in os.walk(dir_path):
                for file in files:
                    if file.endswith(('.log', '.txt')) and ('error' in file.lower() or 'log' in file.lower()):
                        file_path = os.path.join(root, file)
                        self.add_file(file_path)

    def add_file(self, file_path):
        """添加监控文件"""
        if file_path not in self.watcher.files() and os.path.exists(file_path):
            self.watcher.addPath(file_path)
            # 获取文件大小，设置初始位置
            self.file_positions[file_path] = os.path.getsize(file_path)

    def _on_file_changed(self, file_path):
        """文件变化处理"""
        if not os.path.exists(file_path):
            # 文件被删除或重命名
            if file_path in self.watcher.files():
                self.watcher.removePath(file_path)
            if file_path in self.file_positions:
                del self.file_positions[file_path]
            return

        # 读取新增内容
        current_size = os.path.getsize(file_path)
        if current_size > self.file_positions.get(file_path, 0):
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(self.file_positions.get(file_path, 0))
                new_content = f.read()
                self.file_positions[file_path] = current_size

                # 按行处理日志
                for line in new_content.splitlines():
                    if line.strip():  # 忽略空行
                        self.log_updated.emit(file_path, line)

    def parse_log_line(self, line):
        """解析日志行"""
        for pattern_name, pattern in self.log_patterns.items():
            match = pattern.match(line)
            if match:
                return match.groupdict()
        # 如果没有匹配的模式，返回简单解析
        return {
            'message': line,
            'level': 'ERROR',
            'time': '',
            'module': '',
            'line': ''
        }


class ErrorLogAggregator(QMainWindow):
    """主应用窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("个人错误日志聚合器")
        self.setGeometry(100, 100, 1400, 800)

        # 初始化日志监控
        self.log_monitor = LogFileMonitor()
        self.log_monitor.log_updated.connect(self._add_log_entry)

        # 存储日志条目
        self.log_entries = []
        self.filtered_entries = []

        # 设置深色主题
        self._setup_dark_theme()

        # 创建UI
        self._create_ui()

    def _setup_dark_theme(self):
        """设置深色主题"""
        dark_palette = QApplication.palette()
        dark_palette.setColor(dark_palette.ColorRole.Window, QColor(30, 30, 30))
        dark_palette.setColor(dark_palette.ColorRole.WindowText, QColor(240, 240, 240))
        dark_palette.setColor(dark_palette.ColorRole.Base, QColor(45, 45, 45))
        dark_palette.setColor(dark_palette.ColorRole.AlternateBase, QColor(60, 60, 60))
        dark_palette.setColor(dark_palette.ColorRole.Text, QColor(240, 240, 240))
        dark_palette.setColor(dark_palette.ColorRole.Button, QColor(60, 60, 60))
        dark_palette.setColor(dark_palette.ColorRole.ButtonText, QColor(240, 240, 240))
        dark_palette.setColor(dark_palette.ColorRole.Highlight, QColor(42, 130, 218))
        dark_palette.setColor(dark_palette.ColorRole.HighlightedText, QColor(0, 0, 0))

        QApplication.setPalette(dark_palette)

    def _create_ui(self):
        """创建UI界面"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # 顶部控制面板
        control_layout = QHBoxLayout()

        # 添加目录按钮
        self.add_dir_btn = QPushButton("添加监控目录")
        self.add_dir_btn.clicked.connect(self._add_monitor_directory)
        control_layout.addWidget(self.add_dir_btn)

        # 添加文件按钮
        self.add_file_btn = QPushButton("添加监控文件")
        self.add_file_btn.clicked.connect(self._add_monitor_file)
        control_layout.addWidget(self.add_file_btn)

        # 过滤选项
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["所有日志", "ERROR", "WARNING"])
        self.filter_combo.currentTextChanged.connect(self._filter_logs)
        control_layout.addWidget(self.filter_combo)

        # 搜索框
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索日志内容...")
        self.search_edit.textChanged.connect(self._filter_logs)
        control_layout.addWidget(self.search_edit)

        # 自动滚动 checkbox
        self.auto_scroll_check = QCheckBox("自动滚动")
        self.auto_scroll_check.setChecked(True)
        control_layout.addWidget(self.auto_scroll_check)

        # 清空日志按钮
        self.clear_btn = QPushButton("清空日志")
        self.clear_btn.clicked.connect(self._clear_logs)
        control_layout.addWidget(self.clear_btn)

        main_layout.addLayout(control_layout)

        # 主显示区域（分割窗口）
        self.splitter = QSplitter(Qt.Orientation.Horizontal)

        # 日志列表表格
        self.log_table = QTableWidget()
        self.log_table.setColumnCount(5)
        self.log_table.setHorizontalHeaderLabels(["时间", "级别", "模块", "行号", "文件名"])
        self.log_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.log_table.verticalHeader().setVisible(False)
        self.log_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.log_table.cellClicked.connect(self._show_log_details)
        self.splitter.addWidget(self.log_table)

        # 日志详情显示
        detail_layout = QVBoxLayout()
        detail_widget = QWidget()
        detail_widget.setLayout(detail_layout)

        detail_layout.addWidget(QLabel("日志详情："))
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setFont(QFont("Consolas", 10))
        detail_layout.addWidget(self.detail_text)

        self.splitter.addWidget(detail_widget)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)

        main_layout.addWidget(self.splitter)

        # 状态信息
        self.status_label = QLabel("就绪")
        main_layout.addWidget(self.status_label)

    def _add_monitor_directory(self):
        """添加监控目录"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择监控目录")
        if dir_path:
            self.log_monitor.add_directory(dir_path)
            self.status_label.setText(f"已添加监控目录: {dir_path}")

    def _add_monitor_file(self):
        """添加监控文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择监控文件", "", "日志文件 (*.log *.txt);;所有文件 (*.*)")
        if file_path:
            self.log_monitor.add_file(file_path)
            self.status_label.setText(f"已添加监控文件: {file_path}")

    def _add_log_entry(self, file_path, line):
        """添加日志条目"""
        parsed_data = self.log_monitor.parse_log_line(line)
        log_entry = {
            'file_path': file_path,
            'file_name': os.path.basename(file_path),
            'line': line,
            'parsed': parsed_data
        }

        self.log_entries.append(log_entry)

        # 如果当前显示的是所有日志，直接添加到表格
        if self.filter_combo.currentText() == "所有日志" and not self.search_edit.text():
            self._add_entry_to_table(log_entry)

            # 自动滚动
            if self.auto_scroll_check.isChecked():
                self.log_table.scrollToBottom()

    def _add_entry_to_table(self, log_entry):
        """将日志条目添加到表格"""
        parsed = log_entry['parsed']
        row = self.log_table.rowCount()
        self.log_table.insertRow(row)

        # 设置表格内容
        self.log_table.setItem(row, 0, QTableWidgetItem(parsed.get('time', '')))
        self.log_table.setItem(row, 1, QTableWidgetItem(parsed.get('level', 'ERROR')))
        self.log_table.setItem(row, 2, QTableWidgetItem(parsed.get('module', '')))
        self.log_table.setItem(row, 3, QTableWidgetItem(parsed.get('line', '')))
        self.log_table.setItem(row, 4, QTableWidgetItem(log_entry['file_name']))

        # 设置错误级别颜色
        level = parsed.get('level', '').upper()
        if level == 'ERROR':
            self.log_table.item(row, 1).setBackground(QColor(220, 80, 80))
        elif level == 'WARNING':
            self.log_table.item(row, 1).setBackground(QColor(255, 165, 0))

        # 存储原始日志数据（使用setData和Qt.UserRole）
        for column in range(self.log_table.columnCount()):
            item = self.log_table.item(row, column)
            if item:
                item.setData(Qt.ItemDataRole.UserRole, log_entry)

    def _show_log_details(self, row, column):
        """显示日志详情"""
        log_entry = None
        item = self.log_table.item(row, 0)
        if item:
            log_entry = item.data(Qt.ItemDataRole.UserRole)
        if log_entry:
            parsed = log_entry['parsed']
            detail = f"文件: {log_entry['file_path']}\n"
            detail += f"时间: {parsed.get('time', 'N/A')}\n"
            detail += f"级别: {parsed.get('level', 'N/A')}\n"
            detail += f"模块: {parsed.get('module', 'N/A')}\n"
            detail += f"行号: {parsed.get('line', 'N/A')}\n"
            detail += f"日志内容:\n{log_entry['line']}"
            self.detail_text.setPlainText(detail)

    def _filter_logs(self):
        """过滤日志"""
        filter_level = self.filter_combo.currentText()
        search_text = self.search_edit.text().lower()

        # 清空表格
        self.log_table.setRowCount(0)

        # 过滤日志
        filtered = []
        for entry in self.log_entries:
            # 级别过滤
            if filter_level != "所有日志" and entry['parsed'].get('level', '').upper() != filter_level:
                continue

            # 搜索文本过滤
            if search_text and search_text not in entry['line'].lower():
                continue

            filtered.append(entry)

        # 添加到表格
        for entry in filtered:
            self._add_entry_to_table(entry)

    def _clear_logs(self):
        """清空日志"""
        self.log_entries.clear()
        self.log_table.setRowCount(0)
        self.detail_text.clear()
        self.status_label.setText("日志已清空")


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setApplicationName("ErrorLogAggregator")

    # 设置应用程序图标（可选）
    # app.setWindowIcon(QIcon('icon.png'))

    window = ErrorLogAggregator()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
