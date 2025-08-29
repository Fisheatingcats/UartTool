import sys
import serial
import serial.tools.list_ports
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal, QSize
from PyQt5.QtGui import QFont, QColor, QTextCharFormat, QTextCursor, QIcon, QPixmap
from datetime import datetime

class SerialReader(QThread):
    """串口读取线程"""
    data_received = pyqtSignal(str)
    
    def __init__(self, serial_port):
        super().__init__()
        self.serial_port = serial_port
        self.running = True
        
    def run(self):
        while self.running and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    self.data_received.emit(data.decode('utf-8', errors='ignore'))
                self.msleep(10)
            except Exception as e:
                print(f"读取数据时出错: {e}")
                break
                
    def stop(self):
        self.running = False
        self.wait()

class SerialAssistant(QWidget):
    def __init__(self):
        super().__init__()
        self.serial_port = None
        self.serial_reader = None
        self.send_count = 0
        self.receive_count = 0
        self.init_ui()
        
    def init_ui(self):
        # 设置窗口标题和尺寸
        self.setWindowTitle('现代串口助手')
        
        # 主布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建顶部设置区域
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(10, 10, 10, 0)
        
        # 串口设置区域
        port_group = QGroupBox("串口设置")
        port_layout = QFormLayout(port_group)
        
        self.port_combo = QComboBox()
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "19200", "38400", "57600", "115200"])
        self.baud_combo.setCurrentText("115200")
        
        self.data_bits = QComboBox()
        self.data_bits.addItems(["5", "6", "7", "8"])
        self.data_bits.setCurrentText("8")
        
        self.parity = QComboBox()
        self.parity.addItems(["无", "奇校验", "偶校验"])
        
        self.stop_bits = QComboBox()
        self.stop_bits.addItems(["1", "1.5", "2"])
        self.stop_bits.setCurrentText("1")
        
        self.refresh_btn = QPushButton("刷新")
        self.open_btn = QPushButton("打开串口")
        
        port_layout.addRow("串口:", self.port_combo)
        port_layout.addRow("波特率:", self.baud_combo)
        port_layout.addRow("数据位:", self.data_bits)
        port_layout.addRow("校验位:", self.parity)
        port_layout.addRow("停止位:", self.stop_bits)
        port_layout.addRow(self.refresh_btn, self.open_btn)
        
        # 接收设置区域
        receive_group = QGroupBox("接收设置")
        receive_layout = QVBoxLayout(receive_group)
        
        self.ascii_radio = QRadioButton("ASCII")
        self.hex_radio = QRadioButton("HEX")
        self.ascii_radio.setChecked(True)
        
        receive_layout.addWidget(self.ascii_radio)
        receive_layout.addWidget(self.hex_radio)
        
        self.timestamp_check = QCheckBox("显示时间戳")
        self.auto_scroll = QCheckBox("自动滚动")
        self.auto_scroll.setChecked(True)
        
        receive_layout.addWidget(self.timestamp_check)
        receive_layout.addWidget(self.auto_scroll)
        
        # 发送设置区域
        send_group = QGroupBox("发送设置")
        send_layout = QVBoxLayout(send_group)
        
        self.send_ascii_radio = QRadioButton("ASCII")
        self.send_hex_radio = QRadioButton("HEX")
        self.send_ascii_radio.setChecked(True)
        
        send_layout.addWidget(self.send_ascii_radio)
        send_layout.addWidget(self.send_hex_radio)
        
        self.send_timer_check = QCheckBox("定时发送")
        self.send_interval = QSpinBox()
        self.send_interval.setRange(10, 10000)
        self.send_interval.setValue(1000)
        self.send_interval.setSuffix(" ms")
        
        timer_layout = QHBoxLayout()
        timer_layout.addWidget(self.send_timer_check)
        timer_layout.addWidget(self.send_interval)
        send_layout.addLayout(timer_layout)
        
        # 添加到顶部布局
        top_layout.addWidget(port_group)
        top_layout.addWidget(receive_group)
        top_layout.addWidget(send_group)
        top_layout.addStretch()
        
        # 创建数据交换区域
        tab_widget = QTabWidget()
        
        # 接收区域
        self.receive_area = QTextEdit()
        self.receive_area.setReadOnly(True)
        self.receive_area.setFont(QFont("Consolas", 10))
        
        # 发送区域
        send_widget = QWidget()
        send_layout = QVBoxLayout(send_widget)
        send_layout.setContentsMargins(10, 10, 10, 10)
        
        self.send_area = QTextEdit()
        self.send_area.setFont(QFont("Consolas", 10))
        self.send_area.setMaximumHeight(150)
        
        send_btn_layout = QHBoxLayout()
        self.send_btn = QPushButton("发送")
        self.send_btn.setObjectName("sendButton")
        self.clear_send_btn = QPushButton("清空发送")
        self.clear_send_btn.setObjectName("clearButton")
        self.clear_receive_btn = QPushButton("清空接收")
        self.clear_receive_btn.setObjectName("clearButton")
        
        send_btn_layout.addWidget(self.send_btn)
        send_btn_layout.addWidget(self.clear_send_btn)
        send_btn_layout.addWidget(self.clear_receive_btn)
        send_btn_layout.addStretch()
        
        send_layout.addWidget(self.send_area)
        send_layout.addLayout(send_btn_layout)
        
        # 添加到标签页
        tab_widget.addTab(self.receive_area, "数据接收")
        tab_widget.addTab(send_widget, "数据发送")
        
        # 状态栏
        status_widget = QWidget()
        status_layout = QHBoxLayout(status_widget)
        self.status_label = QLabel("状态: 串口未打开")
        self.send_count_label = QLabel("发送: 0")
        self.receive_count_label = QLabel("接收: 0")
        status_layout.addWidget(self.status_label)
        status_layout.addWidget(self.send_count_label)
        status_layout.addWidget(self.receive_count_label)
        status_layout.addStretch()
        status_layout.setContentsMargins(10, 0, 10, 10)
        
        # 添加到主布局
        layout.addWidget(top_widget)
        layout.addWidget(tab_widget)
        layout.addWidget(status_widget)
        
        # 定时器
        self.send_timer = QTimer()
        self.send_timer.timeout.connect(self.auto_send)
        
        # 连接信号与槽
        self.open_btn.clicked.connect(self.toggle_serial)
        self.refresh_btn.clicked.connect(self.refresh_ports)
        self.send_btn.clicked.connect(self.send_data)
        self.clear_send_btn.clicked.connect(lambda: self.send_area.clear())
        self.clear_receive_btn.clicked.connect(lambda: self.receive_area.clear())
        self.send_timer_check.toggled.connect(self.toggle_send_timer)
        self.ascii_radio.toggled.connect(self.change_receive_mode)
        
        # 初始化
        self.refresh_ports()
        
    def refresh_ports(self):
        """刷新串口列表"""
        self.port_combo.clear()
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combo.addItems(ports)
        if not ports:
            self.port_combo.addItem("未找到串口")
        
    def toggle_serial(self):
        """打开/关闭串口"""
        if self.open_btn.text() == "打开串口":
            # 尝试打开串口
            try:
                port = self.port_combo.currentText()
                baudrate = int(self.baud_combo.currentText())
                
                # 数据位
                bytesize_map = {"5": serial.FIVEBITS, "6": serial.SIXBITS, 
                               "7": serial.SEVENBITS, "8": serial.EIGHTBITS}
                bytesize = bytesize_map[self.data_bits.currentText()]
                
                # 校验位
                parity_map = {"无": serial.PARITY_NONE, "奇校验": serial.PARITY_ODD, 
                             "偶校验": serial.PARITY_EVEN}
                parity = parity_map[self.parity.currentText()]
                
                # 停止位
                stopbits_map = {"1": serial.STOPBITS_ONE, "1.5": serial.STOPBITS_ONE_POINT_FIVE,
                               "2": serial.STOPBITS_TWO}
                stopbits = stopbits_map[self.stop_bits.currentText()]
                
                self.serial_port = serial.Serial(
                    port=port,
                    baudrate=baudrate,
                    bytesize=bytesize,
                    parity=parity,
                    stopbits=stopbits,
                    timeout=1
                )
                
                # 启动读取线程
                self.serial_reader = SerialReader(self.serial_port)
                self.serial_reader.data_received.connect(self.handle_received_data)
                self.serial_reader.start()
                
                self.status_label.setText(f"状态: 串口 {port} 已打开")
                self.open_btn.setText("关闭串口")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"打开串口失败: {str(e)}")
        else:
            # 关闭串口
            try:
                if self.serial_reader:
                    self.serial_reader.stop()
                    self.serial_reader = None
                    
                if self.serial_port and self.serial_port.is_open:
                    self.serial_port.close()
                    self.serial_port = None
                    
                self.status_label.setText("状态: 串口已关闭")
                self.open_btn.setText("打开串口")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"关闭串口失败: {str(e)}")
            
    def send_data(self):
        """发送数据"""
        if not self.serial_port or not self.serial_port.is_open:
            QMessageBox.warning(self, "警告", "串口未打开！")
            return
            
        data = self.send_area.toPlainText()
        if data:
            try:
                if self.send_ascii_radio.isChecked():
                    # ASCII模式发送
                    self.serial_port.write(data.encode('utf-8'))
                    self.send_count += len(data.encode('utf-8'))
                else:
                    # HEX模式发送
                    # 移除空格并转换为字节
                    hex_data = data.replace(' ', '').replace('\n', '').replace('\r', '')
                    byte_data = bytes.fromhex(hex_data)
                    self.serial_port.write(byte_data)
                    self.send_count += len(byte_data)
                    
                self.send_count_label.setText(f"发送: {self.send_count}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"发送数据失败: {str(e)}")
                
    def handle_received_data(self, data):
        """处理接收到的数据"""
        # 更新接收计数
        self.receive_count += len(data.encode('utf-8'))
        self.receive_count_label.setText(f"接收: {self.receive_count}")
        
        # 格式化显示数据
        if self.timestamp_check.isChecked():
            timestamp = datetime.now().strftime("[%H:%M:%S] ")
            formatted_data = timestamp + data
        else:
            formatted_data = data
            
        # 显示数据
        self.receive_area.moveCursor(QTextCursor.End)
        self.receive_area.insertPlainText(formatted_data)
        
        # 自动滚动
        if self.auto_scroll.isChecked():
            self.receive_area.moveCursor(QTextCursor.End)
            
    def auto_send(self):
        """自动发送数据"""
        self.send_data()
        
    def toggle_send_timer(self, checked):
        """切换定时发送"""
        if checked:
            self.send_timer.start(self.send_interval.value())
        else:
            self.send_timer.stop()
            
    def change_receive_mode(self, checked):
        """切换接收模式"""
        # 实际应用中在这里切换接收模式
        pass

class OtaTool(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("OTA工具")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #ddd; margin: 20px 0;")
        title.setAlignment(Qt.AlignCenter)
        
        info = QLabel("此处将实现OTA固件升级功能")
        info.setStyleSheet("font-size: 16px; color: #aaa; margin: 20px 0;")
        info.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title)
        layout.addWidget(info)
        layout.addStretch()

class Oscilloscope(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("示波器")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #ddd; margin: 20px 0;")
        title.setAlignment(Qt.AlignCenter)
        
        info = QLabel("此处将实现示波器功能")
        info.setStyleSheet("font-size: 16px; color: #aaa; margin: 20px 0;")
        info.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title)
        layout.addWidget(info)
        layout.addStretch()

class AboutPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("关于")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #ddd; margin: 20px 0;")
        title.setAlignment(Qt.AlignCenter)
        
        info = QLabel("现代串口工具箱\n\n版本: 1.0.0\n作者: PyQt5开发者")
        info.setStyleSheet("font-size: 16px; color: #aaa; margin: 20px 0;")
        info.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title)
        layout.addWidget(info)
        layout.addStretch()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle('现代串口工具箱')
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置整体样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
                border-radius: 10px;
            }
            QTabWidget::pane {
                border: 1px solid #444;
            }
            QTabBar::tab {
                background: #3c3c3c;
                color: #aaa;
                padding: 8px 16px;
                margin: 2px;
                border-radius: 4px;
            }
            QTabBar::tab:selected {
                background: #555;
                color: white;
            }
            QGroupBox {
                font-weight: bold;
                color: #ddd;
                border: 1px solid #555;
                border-radius: 6px;
                margin-top: 1ex;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLabel {
                color: #ddd;
            }
            QComboBox, QSpinBox, QLineEdit, QPushButton, QTextEdit {
                background-color: #3c3c3c;
                color: #eee;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 5px;
            }
            QPushButton {
                background-color: #4d6080;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5d7090;
            }
            QPushButton:pressed {
                background-color: #3d5070;
            }
            QPushButton#sendButton {
                background-color: #357a38;
            }
            QPushButton#sendButton:hover {
                background-color: #458a48;
            }
            QPushButton#clearButton {
                background-color: #d32f2f;
            }
            QPushButton#clearButton:hover {
                background-color: #e33f3f;
            }
            QPushButton#sidebarButton {
                text-align: left;
                padding: 15px 20px;
                border: none;
                border-radius: 0px;
                background-color: #333;
                color: #ddd;
                font-size: 16px;
                font-weight: bold;
                margin: 2px 10px;
            }
            QPushButton#sidebarButton:hover {
                background-color: #444;
            }
            QPushButton#sidebarButton:checked {
                background-color: #555;
                color: white;
                border-radius: 8px;
            }
            QCheckBox {
                color: #ddd;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 2px solid #555;
                border-radius: 3px;
                background-color: #333;
            }
            QCheckBox::indicator:checked {
                background-color: #4d6080;
                border: 2px solid #4d6080;
            }
        """)
        
        # 创建中央部件
        central_widget = QWidget()
        central_widget.setObjectName("centralWidget")
        central_widget.setStyleSheet("#centralWidget { background-color: #2b2b2b; border-radius: 10px; }")
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 创建侧边栏
        self.create_sidebar()
        
        # 创建堆叠部件用于页面切换
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setStyleSheet("border-radius: 10px;")
        
        # 创建各个页面
        self.serial_page = SerialAssistant()
        self.ota_page = OtaTool()
        self.oscilloscope_page = Oscilloscope()
        self.about_page = AboutPage()
        
        # 添加页面到堆叠部件
        self.stacked_widget.addWidget(self.serial_page)
        self.stacked_widget.addWidget(self.ota_page)
        self.stacked_widget.addWidget(self.oscilloscope_page)
        self.stacked_widget.addWidget(self.about_page)
        
        # 添加到主布局
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.stacked_widget)
        
    def create_sidebar(self):
        # 侧边栏
        self.sidebar = QWidget()
        self.sidebar.setStyleSheet("background-color: #333; width: 200px; border-radius: 10px;")
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        sidebar_layout.setSpacing(5)
        
        # 标题
        title = QLabel("工具箱")
        title.setStyleSheet("color: white; font-size: 20px; font-weight: bold; padding: 10px; margin: 0 10px; border-radius: 8px;")
        title.setAlignment(Qt.AlignCenter)
        
        # 导航按钮 - 协议与连接
        self.protocol_btn = QPushButton("协议与连接")
        self.protocol_btn.setObjectName("sidebarButton")
        self.protocol_btn.setCheckable(True)
        self.protocol_btn.setChecked(True)
        self.protocol_btn.setIcon(QIcon(":/icons/protocol.png"))  # 需要添加图标资源
        
        # 导航按钮 - 控件
        self.control_btn = QPushButton("控件")
        self.control_btn.setObjectName("sidebarButton")
        self.control_btn.setCheckable(True)
        self.control_btn.setIcon(QIcon(":/icons/control.png"))  # 需要添加图标资源
        
        # 导航按钮 - 串口助手
        self.serial_btn = QPushButton("串口助手")
        self.serial_btn.setObjectName("sidebarButton")
        self.serial_btn.setCheckable(True)
        
        # 导航按钮 - OTA工具
        self.ota_btn = QPushButton("OTA工具")
        self.ota_btn.setObjectName("sidebarButton")
        self.ota_btn.setCheckable(True)
        
        # 导航按钮 - 示波器
        self.oscilloscope_btn = QPushButton("示波器")
        self.oscilloscope_btn.setObjectName("sidebarButton")
        self.oscilloscope_btn.setCheckable(True)
        
        # 导航按钮 - 关于
        self.about_btn = QPushButton("关于")
        self.about_btn.setObjectName("sidebarButton")
        self.about_btn.setCheckable(True)
        
        # 添加到侧边栏布局
        sidebar_layout.addWidget(title)
        sidebar_layout.addWidget(self.protocol_btn)
        sidebar_layout.addWidget(self.control_btn)
        sidebar_layout.addWidget(self.serial_btn)
        sidebar_layout.addWidget(self.ota_btn)
        sidebar_layout.addWidget(self.oscilloscope_btn)
        sidebar_layout.addWidget(self.about_btn)
        sidebar_layout.addStretch()
        
        # 连接信号与槽
        self.protocol_btn.clicked.connect(lambda: self.switch_page(0))
        self.control_btn.clicked.connect(lambda: self.switch_page(1))
        self.serial_btn.clicked.connect(lambda: self.switch_page(2))
        self.ota_btn.clicked.connect(lambda: self.switch_page(3))
        self.oscilloscope_btn.clicked.connect(lambda: self.switch_page(4))
        self.about_btn.clicked.connect(lambda: self.switch_page(5))
        
        # 创建按钮组以实现互斥选择
        self.button_group = QButtonGroup()
        self.button_group.addButton(self.protocol_btn, 0)
        self.button_group.addButton(self.control_btn, 1)
        self.button_group.addButton(self.serial_btn, 2)
        self.button_group.addButton(self.ota_btn, 3)
        self.button_group.addButton(self.oscilloscope_btn, 4)
        self.button_group.addButton(self.about_btn, 5)
        self.button_group.setExclusive(True)
        
    def switch_page(self, index):
        self.stacked_widget.setCurrentIndex(index)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())