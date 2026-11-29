# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'form_fixed.ui'
##
## Created by: Qt User Interface Compiler version 6.9.3
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QButtonGroup, QComboBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QMainWindow,
    QProgressBar, QRadioButton, QScrollArea, QSizePolicy,
    QSpacerItem, QStackedWidget, QTabWidget, QToolButton,
    QVBoxLayout, QWidget)
import designer_rc

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1577, 951)
        MainWindow.setMinimumSize(QSize(1207, 720))
        MainWindow.setStyleSheet(u"")
        self.central_widget = QWidget(MainWindow)
        self.central_widget.setObjectName(u"central_widget")
        self.gridLayout_3 = QGridLayout(self.central_widget)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.gridLayout_3.setContentsMargins(12, 12, 12, 12)
        self.stacked_widget = QStackedWidget(self.central_widget)
        self.stacked_widget.setObjectName(u"stacked_widget")
        self.stacked_widget.setAutoFillBackground(True)
        self.dash_page = QWidget()
        self.dash_page.setObjectName(u"dash_page")
        self.home_layout = QVBoxLayout(self.dash_page)
        self.home_layout.setObjectName(u"home_layout")
        self.greeting_label = QLabel(self.dash_page)
        self.greeting_label.setObjectName(u"greeting_label")
        self.greeting_label.setMinimumSize(QSize(500, 50))
        self.greeting_label.setMaximumSize(QSize(800, 120))
        font = QFont()
        font.setPointSize(20)
        font.setBold(True)
        self.greeting_label.setFont(font)
        self.greeting_label.setAutoFillBackground(True)
        self.greeting_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.greeting_label.setWordWrap(False)

        self.home_layout.addWidget(self.greeting_label, 0, Qt.AlignmentFlag.AlignHCenter)

        self.welcome_message = QLabel(self.dash_page)
        self.welcome_message.setObjectName(u"welcome_message")
        self.welcome_message.setMinimumSize(QSize(0, 80))
        font1 = QFont()
        font1.setPointSize(13)
        self.welcome_message.setFont(font1)
        self.welcome_message.setAutoFillBackground(True)
        self.welcome_message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.welcome_message.setWordWrap(True)

        self.home_layout.addWidget(self.welcome_message, 0, Qt.AlignmentFlag.AlignHCenter)

        self.dash_bottom_spacer = QSpacerItem(17, 748, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.home_layout.addItem(self.dash_bottom_spacer)

        self.stacked_widget.addWidget(self.dash_page)
        self.monitoring_page = QWidget()
        self.monitoring_page.setObjectName(u"monitoring_page")
        self.monitoring_page.setEnabled(True)
        self.monitoring_page.setAutoFillBackground(False)
        self.stats_layout = QVBoxLayout(self.monitoring_page)
        self.stats_layout.setSpacing(0)
        self.stats_layout.setObjectName(u"stats_layout")
        self.stats_layout.setContentsMargins(12, 12, 12, 12)
        self.stats_scroll = QScrollArea(self.monitoring_page)
        self.stats_scroll.setObjectName(u"stats_scroll")
        self.stats_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.stats_scroll.setWidgetResizable(True)
        self.stats_content = QWidget()
        self.stats_content.setObjectName(u"stats_content")
        self.stats_content.setGeometry(QRect(0, 0, 745, 773))
        self.verticalLayout_11 = QVBoxLayout(self.stats_content)
        self.verticalLayout_11.setSpacing(18)
        self.verticalLayout_11.setObjectName(u"verticalLayout_11")
        self.verticalLayout_11.setContentsMargins(9, 9, 9, 9)
        self.horizontalLayout_11 = QHBoxLayout()
        self.horizontalLayout_11.setSpacing(25)
        self.horizontalLayout_11.setObjectName(u"horizontalLayout_11")
        self.cpu_frame = QFrame(self.stats_content)
        self.cpu_frame.setObjectName(u"cpu_frame")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.cpu_frame.sizePolicy().hasHeightForWidth())
        self.cpu_frame.setSizePolicy(sizePolicy)
        self.cpu_frame.setMinimumSize(QSize(350, 250))
        font2 = QFont()
        font2.setBold(False)
        self.cpu_frame.setFont(font2)
        self.cpu_frame.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.cpu_frame.setMouseTracking(True)
        self.cpu_frame.setAutoFillBackground(True)
        self.cpu_frame.setFrameShape(QFrame.Shape.Box)
        self.cpu_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.gridLayout = QGridLayout(self.cpu_frame)
        self.gridLayout.setObjectName(u"gridLayout")
        self.gridLayout.setHorizontalSpacing(7)
        self.gridLayout.setContentsMargins(7, 7, 5, 15)
        self.cpu_label = QLabel(self.cpu_frame)
        self.cpu_label.setObjectName(u"cpu_label")
        self.cpu_label.setMinimumSize(QSize(15, 0))
        self.cpu_label.setMaximumSize(QSize(255, 35))
        self.cpu_label.setBaseSize(QSize(155, 15))
        font3 = QFont()
        font3.setPointSize(17)
        font3.setBold(True)
        self.cpu_label.setFont(font3)
        self.cpu_label.setLineWidth(0)
        self.cpu_label.setTextFormat(Qt.TextFormat.AutoText)
        self.cpu_label.setScaledContents(True)
        self.cpu_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_label.setWordWrap(True)

        self.gridLayout.addWidget(self.cpu_label, 0, 0, 1, 2)

        self.horizontalLayout_5 = QHBoxLayout()
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.horizontalLayout_4 = QHBoxLayout()
        self.horizontalLayout_4.setSpacing(25)
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.horizontalLayout_4.setContentsMargins(-1, -1, 25, -1)
        self.cpu_load_label = QLabel(self.cpu_frame)
        self.cpu_load_label.setObjectName(u"cpu_load_label")
        self.cpu_load_label.setMinimumSize(QSize(150, 0))
        self.cpu_load_label.setMaximumSize(QSize(500, 55))
        self.cpu_load_label.setBaseSize(QSize(55, 100))
        font4 = QFont()
        font4.setPointSize(15)
        font4.setBold(True)
        self.cpu_load_label.setFont(font4)
        self.cpu_load_label.setTextFormat(Qt.TextFormat.AutoText)
        self.cpu_load_label.setScaledContents(True)
        self.cpu_load_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_4.addWidget(self.cpu_load_label, 0, Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)

        self.cpu_load_bar = QProgressBar(self.cpu_frame)
        self.cpu_load_bar.setObjectName(u"cpu_load_bar")
        self.cpu_load_bar.setMinimumSize(QSize(35, 150))
        self.cpu_load_bar.setMaximumSize(QSize(100, 350))
        self.cpu_load_bar.setBaseSize(QSize(0, 0))
        font5 = QFont()
        font5.setPointSize(15)
        font5.setBold(True)
        font5.setItalic(True)
        self.cpu_load_bar.setFont(font5)
        self.cpu_load_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cpu_load_bar.setTextVisible(False)
        self.cpu_load_bar.setOrientation(Qt.Orientation.Vertical)

        self.horizontalLayout_4.addWidget(self.cpu_load_bar, 0, Qt.AlignmentFlag.AlignHCenter|Qt.AlignmentFlag.AlignVCenter)


        self.horizontalLayout_5.addLayout(self.horizontalLayout_4)

        self.horizontalSpacer = QSpacerItem(45, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_5.addItem(self.horizontalSpacer)

        self.frame = QFrame(self.cpu_frame)
        self.frame.setObjectName(u"frame")
        self.frame.setMinimumSize(QSize(0, 0))
        self.frame.setFrameShape(QFrame.Shape.NoFrame)
        self.frame.setFrameShadow(QFrame.Shadow.Plain)
        self.frame.setLineWidth(0)
        self.verticalLayout_6 = QVBoxLayout(self.frame)
        self.verticalLayout_6.setSpacing(15)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.verticalLayout_6.setContentsMargins(3, 3, 3, 3)
        self.verticalLayout_3 = QVBoxLayout()
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.cpu_temp_bar = QProgressBar(self.frame)
        self.cpu_temp_bar.setObjectName(u"cpu_temp_bar")
        self.cpu_temp_bar.setMinimumSize(QSize(0, 0))
        self.cpu_temp_bar.setMaximumSize(QSize(500, 35))
        font6 = QFont()
        font6.setPointSize(8)
        font6.setBold(False)
        font6.setItalic(False)
        self.cpu_temp_bar.setFont(font6)
        self.cpu_temp_bar.setMaximum(100)
        self.cpu_temp_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.cpu_temp_bar.setTextVisible(False)
        self.cpu_temp_bar.setInvertedAppearance(False)

        self.verticalLayout_3.addWidget(self.cpu_temp_bar)

        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.cpu_temp_label = QLabel(self.frame)
        self.cpu_temp_label.setObjectName(u"cpu_temp_label")
        self.cpu_temp_label.setMaximumSize(QSize(16777215, 35))
        font7 = QFont()
        font7.setPointSize(13)
        font7.setBold(False)
        self.cpu_temp_label.setFont(font7)
        self.cpu_temp_label.setScaledContents(True)
        self.cpu_temp_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_temp_label.setWordWrap(False)
        self.cpu_temp_label.setMargin(1)

        self.horizontalLayout.addWidget(self.cpu_temp_label, 0, Qt.AlignmentFlag.AlignTop)

        self.cpu_temp_value = QLabel(self.frame)
        self.cpu_temp_value.setObjectName(u"cpu_temp_value")
        self.cpu_temp_value.setMaximumSize(QSize(16777215, 35))
        self.cpu_temp_value.setFont(font7)
        self.cpu_temp_value.setScaledContents(True)
        self.cpu_temp_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_temp_value.setWordWrap(False)
        self.cpu_temp_value.setMargin(1)

        self.horizontalLayout.addWidget(self.cpu_temp_value)


        self.verticalLayout_3.addLayout(self.horizontalLayout)


        self.verticalLayout_6.addLayout(self.verticalLayout_3)

        self.verticalLayout_4 = QVBoxLayout()
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.cpu_fan_bar = QProgressBar(self.frame)
        self.cpu_fan_bar.setObjectName(u"cpu_fan_bar")
        self.cpu_fan_bar.setMaximumSize(QSize(500, 35))
        self.cpu_fan_bar.setFont(font6)
        self.cpu_fan_bar.setAutoFillBackground(False)
        self.cpu_fan_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.cpu_fan_bar.setTextVisible(False)

        self.verticalLayout_4.addWidget(self.cpu_fan_bar)

        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.cpu_fan_label = QLabel(self.frame)
        self.cpu_fan_label.setObjectName(u"cpu_fan_label")
        self.cpu_fan_label.setMaximumSize(QSize(16777215, 555))
        self.cpu_fan_label.setFont(font7)
        self.cpu_fan_label.setScaledContents(True)
        self.cpu_fan_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_fan_label.setWordWrap(False)
        self.cpu_fan_label.setMargin(1)

        self.horizontalLayout_2.addWidget(self.cpu_fan_label)

        self.cpu_fan_value = QLabel(self.frame)
        self.cpu_fan_value.setObjectName(u"cpu_fan_value")
        self.cpu_fan_value.setMaximumSize(QSize(16777215, 35))
        self.cpu_fan_value.setFont(font7)
        self.cpu_fan_value.setScaledContents(True)
        self.cpu_fan_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_fan_value.setWordWrap(False)
        self.cpu_fan_value.setMargin(1)

        self.horizontalLayout_2.addWidget(self.cpu_fan_value, 0, Qt.AlignmentFlag.AlignTop)


        self.verticalLayout_4.addLayout(self.horizontalLayout_2)


        self.verticalLayout_6.addLayout(self.verticalLayout_4)

        self.verticalLayout_5 = QVBoxLayout()
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.cpu_clock_bar = QProgressBar(self.frame)
        self.cpu_clock_bar.setObjectName(u"cpu_clock_bar")
        self.cpu_clock_bar.setMaximumSize(QSize(500, 35))
        self.cpu_clock_bar.setFont(font6)
        self.cpu_clock_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.cpu_clock_bar.setTextVisible(False)

        self.verticalLayout_5.addWidget(self.cpu_clock_bar)

        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.cpu_clock_label = QLabel(self.frame)
        self.cpu_clock_label.setObjectName(u"cpu_clock_label")
        self.cpu_clock_label.setMaximumSize(QSize(16777215, 35))
        self.cpu_clock_label.setFont(font7)
        self.cpu_clock_label.setLineWidth(0)
        self.cpu_clock_label.setScaledContents(True)
        self.cpu_clock_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_clock_label.setWordWrap(False)
        self.cpu_clock_label.setMargin(1)

        self.horizontalLayout_3.addWidget(self.cpu_clock_label)

        self.cpu_clock_value = QLabel(self.frame)
        self.cpu_clock_value.setObjectName(u"cpu_clock_value")
        self.cpu_clock_value.setMaximumSize(QSize(16777215, 35))
        self.cpu_clock_value.setFont(font7)
        self.cpu_clock_value.setLineWidth(0)
        self.cpu_clock_value.setScaledContents(True)
        self.cpu_clock_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_clock_value.setWordWrap(False)
        self.cpu_clock_value.setMargin(1)

        self.horizontalLayout_3.addWidget(self.cpu_clock_value)


        self.verticalLayout_5.addLayout(self.horizontalLayout_3)


        self.verticalLayout_6.addLayout(self.verticalLayout_5)


        self.horizontalLayout_5.addWidget(self.frame)


        self.gridLayout.addLayout(self.horizontalLayout_5, 2, 0, 1, 2)

        self.line_3 = QFrame(self.cpu_frame)
        self.line_3.setObjectName(u"line_3")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(1)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.line_3.sizePolicy().hasHeightForWidth())
        self.line_3.setSizePolicy(sizePolicy1)
        font8 = QFont()
        font8.setPointSize(5)
        font8.setBold(False)
        self.line_3.setFont(font8)
        self.line_3.setFrameShadow(QFrame.Shadow.Plain)
        self.line_3.setLineWidth(1)
        self.line_3.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout.addWidget(self.line_3, 1, 0, 1, 1)


        self.horizontalLayout_11.addWidget(self.cpu_frame)

        self.gpu_frame = QFrame(self.stats_content)
        self.gpu_frame.setObjectName(u"gpu_frame")
        sizePolicy.setHeightForWidth(self.gpu_frame.sizePolicy().hasHeightForWidth())
        self.gpu_frame.setSizePolicy(sizePolicy)
        self.gpu_frame.setMinimumSize(QSize(350, 250))
        self.gpu_frame.setFont(font2)
        self.gpu_frame.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.gpu_frame.setMouseTracking(True)
        self.gpu_frame.setAutoFillBackground(True)
        self.gpu_frame.setFrameShape(QFrame.Shape.Box)
        self.gpu_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.gridLayout_2 = QGridLayout(self.gpu_frame)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setHorizontalSpacing(7)
        self.gridLayout_2.setContentsMargins(7, 7, 5, 15)
        self.gpu_label = QLabel(self.gpu_frame)
        self.gpu_label.setObjectName(u"gpu_label")
        self.gpu_label.setMinimumSize(QSize(15, 0))
        self.gpu_label.setMaximumSize(QSize(255, 35))
        self.gpu_label.setBaseSize(QSize(155, 15))
        self.gpu_label.setFont(font3)
        self.gpu_label.setLineWidth(0)
        self.gpu_label.setTextFormat(Qt.TextFormat.AutoText)
        self.gpu_label.setScaledContents(True)
        self.gpu_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_label.setWordWrap(True)

        self.gridLayout_2.addWidget(self.gpu_label, 0, 0, 1, 2)

        self.horizontalLayout_6 = QHBoxLayout()
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.horizontalLayout_7 = QHBoxLayout()
        self.horizontalLayout_7.setSpacing(25)
        self.horizontalLayout_7.setObjectName(u"horizontalLayout_7")
        self.horizontalLayout_7.setContentsMargins(-1, -1, 25, -1)
        self.gpu_load_label = QLabel(self.gpu_frame)
        self.gpu_load_label.setObjectName(u"gpu_load_label")
        self.gpu_load_label.setMinimumSize(QSize(150, 0))
        self.gpu_load_label.setMaximumSize(QSize(500, 55))
        self.gpu_load_label.setBaseSize(QSize(55, 100))
        self.gpu_load_label.setFont(font4)
        self.gpu_load_label.setTextFormat(Qt.TextFormat.AutoText)
        self.gpu_load_label.setScaledContents(True)
        self.gpu_load_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_7.addWidget(self.gpu_load_label, 0, Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)

        self.gpu_load_bar = QProgressBar(self.gpu_frame)
        self.gpu_load_bar.setObjectName(u"gpu_load_bar")
        self.gpu_load_bar.setMinimumSize(QSize(35, 150))
        self.gpu_load_bar.setMaximumSize(QSize(100, 350))
        self.gpu_load_bar.setBaseSize(QSize(0, 0))
        self.gpu_load_bar.setFont(font5)
        self.gpu_load_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.gpu_load_bar.setTextVisible(False)
        self.gpu_load_bar.setOrientation(Qt.Orientation.Vertical)

        self.horizontalLayout_7.addWidget(self.gpu_load_bar, 0, Qt.AlignmentFlag.AlignHCenter|Qt.AlignmentFlag.AlignVCenter)


        self.horizontalLayout_6.addLayout(self.horizontalLayout_7)

        self.horizontalSpacer_2 = QSpacerItem(45, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_6.addItem(self.horizontalSpacer_2)

        self.frame_2 = QFrame(self.gpu_frame)
        self.frame_2.setObjectName(u"frame_2")
        self.frame_2.setMinimumSize(QSize(0, 0))
        self.frame_2.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_2.setFrameShadow(QFrame.Shadow.Plain)
        self.frame_2.setLineWidth(0)
        self.verticalLayout_7 = QVBoxLayout(self.frame_2)
        self.verticalLayout_7.setSpacing(15)
        self.verticalLayout_7.setObjectName(u"verticalLayout_7")
        self.verticalLayout_7.setContentsMargins(3, 3, 3, 3)
        self.verticalLayout_8 = QVBoxLayout()
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.gpu_temp_bar = QProgressBar(self.frame_2)
        self.gpu_temp_bar.setObjectName(u"gpu_temp_bar")
        self.gpu_temp_bar.setMinimumSize(QSize(0, 0))
        self.gpu_temp_bar.setMaximumSize(QSize(500, 35))
        self.gpu_temp_bar.setFont(font6)
        self.gpu_temp_bar.setMaximum(100)
        self.gpu_temp_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.gpu_temp_bar.setTextVisible(False)
        self.gpu_temp_bar.setInvertedAppearance(False)

        self.verticalLayout_8.addWidget(self.gpu_temp_bar)

        self.horizontalLayout_8 = QHBoxLayout()
        self.horizontalLayout_8.setObjectName(u"horizontalLayout_8")
        self.gpu_temp_label = QLabel(self.frame_2)
        self.gpu_temp_label.setObjectName(u"gpu_temp_label")
        self.gpu_temp_label.setMaximumSize(QSize(16777215, 35))
        self.gpu_temp_label.setFont(font7)
        self.gpu_temp_label.setScaledContents(True)
        self.gpu_temp_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_temp_label.setWordWrap(False)
        self.gpu_temp_label.setMargin(1)

        self.horizontalLayout_8.addWidget(self.gpu_temp_label, 0, Qt.AlignmentFlag.AlignTop)

        self.gpu_temp_value = QLabel(self.frame_2)
        self.gpu_temp_value.setObjectName(u"gpu_temp_value")
        self.gpu_temp_value.setMaximumSize(QSize(16777215, 35))
        self.gpu_temp_value.setFont(font7)
        self.gpu_temp_value.setScaledContents(True)
        self.gpu_temp_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_temp_value.setWordWrap(False)
        self.gpu_temp_value.setMargin(1)

        self.horizontalLayout_8.addWidget(self.gpu_temp_value)


        self.verticalLayout_8.addLayout(self.horizontalLayout_8)


        self.verticalLayout_7.addLayout(self.verticalLayout_8)

        self.verticalLayout_9 = QVBoxLayout()
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.gpu_fan_bar = QProgressBar(self.frame_2)
        self.gpu_fan_bar.setObjectName(u"gpu_fan_bar")
        self.gpu_fan_bar.setMaximumSize(QSize(500, 35))
        self.gpu_fan_bar.setFont(font6)
        self.gpu_fan_bar.setAutoFillBackground(False)
        self.gpu_fan_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.gpu_fan_bar.setTextVisible(False)

        self.verticalLayout_9.addWidget(self.gpu_fan_bar)

        self.horizontalLayout_9 = QHBoxLayout()
        self.horizontalLayout_9.setObjectName(u"horizontalLayout_9")
        self.gpu_fan_label = QLabel(self.frame_2)
        self.gpu_fan_label.setObjectName(u"gpu_fan_label")
        self.gpu_fan_label.setMaximumSize(QSize(16777215, 555))
        self.gpu_fan_label.setFont(font7)
        self.gpu_fan_label.setScaledContents(True)
        self.gpu_fan_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_fan_label.setWordWrap(False)
        self.gpu_fan_label.setMargin(1)

        self.horizontalLayout_9.addWidget(self.gpu_fan_label)

        self.gpu_fan_value = QLabel(self.frame_2)
        self.gpu_fan_value.setObjectName(u"gpu_fan_value")
        self.gpu_fan_value.setMaximumSize(QSize(16777215, 35))
        self.gpu_fan_value.setFont(font7)
        self.gpu_fan_value.setScaledContents(True)
        self.gpu_fan_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_fan_value.setWordWrap(False)
        self.gpu_fan_value.setMargin(1)

        self.horizontalLayout_9.addWidget(self.gpu_fan_value, 0, Qt.AlignmentFlag.AlignTop)


        self.verticalLayout_9.addLayout(self.horizontalLayout_9)


        self.verticalLayout_7.addLayout(self.verticalLayout_9)

        self.verticalLayout_10 = QVBoxLayout()
        self.verticalLayout_10.setObjectName(u"verticalLayout_10")
        self.gpu_clock_bar = QProgressBar(self.frame_2)
        self.gpu_clock_bar.setObjectName(u"gpu_clock_bar")
        self.gpu_clock_bar.setMaximumSize(QSize(500, 35))
        self.gpu_clock_bar.setFont(font6)
        self.gpu_clock_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.gpu_clock_bar.setTextVisible(False)

        self.verticalLayout_10.addWidget(self.gpu_clock_bar)

        self.horizontalLayout_10 = QHBoxLayout()
        self.horizontalLayout_10.setObjectName(u"horizontalLayout_10")
        self.gpu_clock_label = QLabel(self.frame_2)
        self.gpu_clock_label.setObjectName(u"gpu_clock_label")
        self.gpu_clock_label.setMaximumSize(QSize(16777215, 35))
        self.gpu_clock_label.setFont(font7)
        self.gpu_clock_label.setLineWidth(0)
        self.gpu_clock_label.setScaledContents(True)
        self.gpu_clock_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_clock_label.setWordWrap(False)
        self.gpu_clock_label.setMargin(1)

        self.horizontalLayout_10.addWidget(self.gpu_clock_label)

        self.gpu_clock_value = QLabel(self.frame_2)
        self.gpu_clock_value.setObjectName(u"gpu_clock_value")
        self.gpu_clock_value.setMaximumSize(QSize(16777215, 35))
        self.gpu_clock_value.setFont(font7)
        self.gpu_clock_value.setLineWidth(0)
        self.gpu_clock_value.setScaledContents(True)
        self.gpu_clock_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_clock_value.setWordWrap(False)
        self.gpu_clock_value.setMargin(1)

        self.horizontalLayout_10.addWidget(self.gpu_clock_value)


        self.verticalLayout_10.addLayout(self.horizontalLayout_10)


        self.verticalLayout_7.addLayout(self.verticalLayout_10)


        self.horizontalLayout_6.addWidget(self.frame_2)


        self.gridLayout_2.addLayout(self.horizontalLayout_6, 2, 0, 1, 2)

        self.line_4 = QFrame(self.gpu_frame)
        self.line_4.setObjectName(u"line_4")
        sizePolicy1.setHeightForWidth(self.line_4.sizePolicy().hasHeightForWidth())
        self.line_4.setSizePolicy(sizePolicy1)
        self.line_4.setFont(font8)
        self.line_4.setFrameShadow(QFrame.Shadow.Plain)
        self.line_4.setLineWidth(1)
        self.line_4.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_2.addWidget(self.line_4, 1, 0, 1, 1)


        self.horizontalLayout_11.addWidget(self.gpu_frame)


        self.verticalLayout_11.addLayout(self.horizontalLayout_11)

        self.stats_row_2 = QHBoxLayout()
        self.stats_row_2.setSpacing(25)
        self.stats_row_2.setObjectName(u"stats_row_2")
        self.ram_frame = QFrame(self.stats_content)
        self.ram_frame.setObjectName(u"ram_frame")
        sizePolicy.setHeightForWidth(self.ram_frame.sizePolicy().hasHeightForWidth())
        self.ram_frame.setSizePolicy(sizePolicy)
        self.ram_frame.setMinimumSize(QSize(350, 100))
        self.ram_frame.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.ram_frame.setAutoFillBackground(True)
        self.ram_frame.setFrameShape(QFrame.Shape.Box)
        self.ram_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.verticalLayout_2 = QVBoxLayout(self.ram_frame)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.ram_label = QLabel(self.ram_frame)
        self.ram_label.setObjectName(u"ram_label")
        self.ram_label.setMaximumSize(QSize(255, 55))
        self.ram_label.setBaseSize(QSize(55, 100))
        font9 = QFont()
        font9.setPointSize(19)
        font9.setBold(True)
        self.ram_label.setFont(font9)
        self.ram_label.setTextFormat(Qt.TextFormat.AutoText)
        self.ram_label.setScaledContents(True)
        self.ram_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)

        self.verticalLayout_2.addWidget(self.ram_label)

        self.ram_bar = QProgressBar(self.ram_frame)
        self.ram_bar.setObjectName(u"ram_bar")
        self.ram_bar.setMaximumSize(QSize(500, 35))
        self.ram_bar.setFont(font5)

        self.verticalLayout_2.addWidget(self.ram_bar)


        self.stats_row_2.addWidget(self.ram_frame)

        self.disk_frame = QFrame(self.stats_content)
        self.disk_frame.setObjectName(u"disk_frame")
        sizePolicy.setHeightForWidth(self.disk_frame.sizePolicy().hasHeightForWidth())
        self.disk_frame.setSizePolicy(sizePolicy)
        self.disk_frame.setMinimumSize(QSize(350, 100))
        self.disk_frame.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.disk_frame.setAutoFillBackground(True)
        self.disk_frame.setFrameShape(QFrame.Shape.Box)
        self.disk_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.disk_layout = QVBoxLayout(self.disk_frame)
        self.disk_layout.setSpacing(10)
        self.disk_layout.setObjectName(u"disk_layout")
        self.disk_label = QLabel(self.disk_frame)
        self.disk_label.setObjectName(u"disk_label")
        self.disk_label.setMaximumSize(QSize(255, 55))
        self.disk_label.setBaseSize(QSize(55, 100))
        self.disk_label.setFont(font9)
        self.disk_label.setTextFormat(Qt.TextFormat.AutoText)
        self.disk_label.setScaledContents(True)
        self.disk_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)

        self.disk_layout.addWidget(self.disk_label)

        self.disk_bar = QProgressBar(self.disk_frame)
        self.disk_bar.setObjectName(u"disk_bar")
        self.disk_bar.setMaximumSize(QSize(500, 35))
        self.disk_bar.setFont(font5)

        self.disk_layout.addWidget(self.disk_bar)


        self.stats_row_2.addWidget(self.disk_frame)


        self.verticalLayout_11.addLayout(self.stats_row_2)

        self.vertical_spacer = QSpacerItem(13, 259, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.verticalLayout_11.addItem(self.vertical_spacer)

        self.stats_scroll.setWidget(self.stats_content)

        self.stats_layout.addWidget(self.stats_scroll)

        self.stacked_widget.addWidget(self.monitoring_page)
        self.cleanup_page = QWidget()
        self.cleanup_page.setObjectName(u"cleanup_page")
        self.cleanup_layout = QVBoxLayout(self.cleanup_page)
        self.cleanup_layout.setSpacing(0)
        self.cleanup_layout.setObjectName(u"cleanup_layout")
        self.cleanup_layout.setContentsMargins(12, 12, 12, 12)
        self.cleanup_scroll = QScrollArea(self.cleanup_page)
        self.cleanup_scroll.setObjectName(u"cleanup_scroll")
        self.cleanup_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.cleanup_scroll.setWidgetResizable(True)
        self.cleanup_content = QWidget()
        self.cleanup_content.setObjectName(u"cleanup_content")
        self.cleanup_content.setGeometry(QRect(0, 0, 1377, 903))
        self.cleanup_content_layout = QVBoxLayout(self.cleanup_content)
        self.cleanup_content_layout.setSpacing(12)
        self.cleanup_content_layout.setObjectName(u"cleanup_content_layout")
        self.cleanup_content_layout.setContentsMargins(0, 0, 0, 0)
        self.cleanup_title = QLabel(self.cleanup_content)
        self.cleanup_title.setObjectName(u"cleanup_title")
        self.cleanup_title.setFont(font)
        self.cleanup_title.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.cleanup_content_layout.addWidget(self.cleanup_title)

        self.cleanup_vspacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.cleanup_content_layout.addItem(self.cleanup_vspacer)

        self.cleanup_scroll.setWidget(self.cleanup_content)

        self.cleanup_layout.addWidget(self.cleanup_scroll)

        self.stacked_widget.addWidget(self.cleanup_page)
        self.cpu_detail_page = QWidget()
        self.cpu_detail_page.setObjectName(u"cpu_detail_page")
        self.cpu_detail_layout = QVBoxLayout(self.cpu_detail_page)
        self.cpu_detail_layout.setSpacing(10)
        self.cpu_detail_layout.setObjectName(u"cpu_detail_layout")
        self.cpu_detail_layout.setContentsMargins(20, 20, 20, 20)
        self.cpu_back_button = QToolButton(self.cpu_detail_page)
        self.cpu_back_button.setObjectName(u"cpu_back_button")
        self.cpu_back_button.setMaximumSize(QSize(120, 16777215))
        self.cpu_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.cpu_detail_layout.addWidget(self.cpu_back_button)

        self.cpu_detail_title = QLabel(self.cpu_detail_page)
        self.cpu_detail_title.setObjectName(u"cpu_detail_title")
        self.cpu_detail_title.setMinimumSize(QSize(250, 60))
        self.cpu_detail_title.setMaximumSize(QSize(500, 600))
        self.cpu_detail_title.setBaseSize(QSize(0, 0))
        self.cpu_detail_title.setFont(font)
        self.cpu_detail_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.cpu_detail_layout.addWidget(self.cpu_detail_title)

        self.cpu_info_label = QLabel(self.cpu_detail_page)
        self.cpu_info_label.setObjectName(u"cpu_info_label")
        font10 = QFont()
        font10.setPointSize(15)
        self.cpu_info_label.setFont(font10)
        self.cpu_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.cpu_info_label.setWordWrap(True)

        self.cpu_detail_layout.addWidget(self.cpu_info_label)

        self.tabWidget = QTabWidget(self.cpu_detail_page)
        self.tabWidget.setObjectName(u"tabWidget")
        self.tabWidget.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.tabWidget.setTabPosition(QTabWidget.TabPosition.North)
        self.tabWidget.setTabShape(QTabWidget.TabShape.Rounded)
        self.tabWidget.setElideMode(Qt.TextElideMode.ElideNone)
        self.tabWidget.setDocumentMode(False)
        self.tabWidget.setTabsClosable(False)
        self.tabWidget.setMovable(False)
        self.tabWidget.setTabBarAutoHide(False)
        self.load = QWidget()
        self.load.setObjectName(u"load")
        self.load.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.tabWidget.addTab(self.load, "")
        self.temperature = QWidget()
        self.temperature.setObjectName(u"temperature")
        self.temperature.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.tabWidget.addTab(self.temperature, "")
        self.fan_speed = QWidget()
        self.fan_speed.setObjectName(u"fan_speed")
        self.fan_speed.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.tabWidget.addTab(self.fan_speed, "")

        self.cpu_detail_layout.addWidget(self.tabWidget)

        self.cpu_detail_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.cpu_detail_layout.addItem(self.cpu_detail_spacer)

        self.stacked_widget.addWidget(self.cpu_detail_page)
        self.gpu_detail_page = QWidget()
        self.gpu_detail_page.setObjectName(u"gpu_detail_page")
        self.gpu_detail_layout = QVBoxLayout(self.gpu_detail_page)
        self.gpu_detail_layout.setSpacing(10)
        self.gpu_detail_layout.setObjectName(u"gpu_detail_layout")
        self.gpu_detail_layout.setContentsMargins(20, 20, 20, 20)
        self.gpu_back_button = QToolButton(self.gpu_detail_page)
        self.gpu_back_button.setObjectName(u"gpu_back_button")
        self.gpu_back_button.setMaximumSize(QSize(120, 16777215))
        self.gpu_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.gpu_detail_layout.addWidget(self.gpu_back_button)

        self.gpu_detail_title = QLabel(self.gpu_detail_page)
        self.gpu_detail_title.setObjectName(u"gpu_detail_title")
        self.gpu_detail_title.setMinimumSize(QSize(250, 60))
        self.gpu_detail_title.setMaximumSize(QSize(250, 600))
        self.gpu_detail_title.setFont(font)
        self.gpu_detail_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gpu_detail_layout.addWidget(self.gpu_detail_title, 0, Qt.AlignmentFlag.AlignHCenter)

        self.gpu_info_label = QLabel(self.gpu_detail_page)
        self.gpu_info_label.setObjectName(u"gpu_info_label")
        self.gpu_info_label.setFont(font10)
        self.gpu_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.gpu_info_label.setWordWrap(True)

        self.gpu_detail_layout.addWidget(self.gpu_info_label)

        self.gpu_tabWidget = QTabWidget(self.gpu_detail_page)
        self.gpu_tabWidget.setObjectName(u"gpu_tabWidget")
        self.gpu_load_tab = QWidget()
        self.gpu_load_tab.setObjectName(u"gpu_load_tab")
        self.gpu_tabWidget.addTab(self.gpu_load_tab, "")
        self.gpu_temp_tab = QWidget()
        self.gpu_temp_tab.setObjectName(u"gpu_temp_tab")
        self.gpu_tabWidget.addTab(self.gpu_temp_tab, "")
        self.gpu_fan_tab = QWidget()
        self.gpu_fan_tab.setObjectName(u"gpu_fan_tab")
        self.gpu_tabWidget.addTab(self.gpu_fan_tab, "")

        self.gpu_detail_layout.addWidget(self.gpu_tabWidget)

        self.gpu_detail_spacer = QSpacerItem(17, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gpu_detail_layout.addItem(self.gpu_detail_spacer)

        self.stacked_widget.addWidget(self.gpu_detail_page)
        self.ram_detail_page = QWidget()
        self.ram_detail_page.setObjectName(u"ram_detail_page")
        self.ram_detail_layout = QVBoxLayout(self.ram_detail_page)
        self.ram_detail_layout.setSpacing(10)
        self.ram_detail_layout.setObjectName(u"ram_detail_layout")
        self.ram_detail_layout.setContentsMargins(20, 20, 20, 20)
        self.ram_back_button = QToolButton(self.ram_detail_page)
        self.ram_back_button.setObjectName(u"ram_back_button")
        self.ram_back_button.setMaximumSize(QSize(120, 16777215))
        self.ram_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.ram_detail_layout.addWidget(self.ram_back_button)

        self.ram_detail_title = QLabel(self.ram_detail_page)
        self.ram_detail_title.setObjectName(u"ram_detail_title")
        self.ram_detail_title.setMinimumSize(QSize(250, 60))
        self.ram_detail_title.setMaximumSize(QSize(250, 600))
        self.ram_detail_title.setFont(font)
        self.ram_detail_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.ram_detail_layout.addWidget(self.ram_detail_title, 0, Qt.AlignmentFlag.AlignHCenter)

        self.ram_info_label = QLabel(self.ram_detail_page)
        self.ram_info_label.setObjectName(u"ram_info_label")
        self.ram_info_label.setFont(font10)
        self.ram_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.ram_info_label.setWordWrap(True)

        self.ram_detail_layout.addWidget(self.ram_info_label)

        self.ram_detail_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.ram_detail_layout.addItem(self.ram_detail_spacer)

        self.stacked_widget.addWidget(self.ram_detail_page)
        self.disk_detail_page = QWidget()
        self.disk_detail_page.setObjectName(u"disk_detail_page")
        self.disk_detail_layout = QVBoxLayout(self.disk_detail_page)
        self.disk_detail_layout.setSpacing(10)
        self.disk_detail_layout.setObjectName(u"disk_detail_layout")
        self.disk_detail_layout.setContentsMargins(20, 20, 20, 20)
        self.disk_back_button = QToolButton(self.disk_detail_page)
        self.disk_back_button.setObjectName(u"disk_back_button")
        self.disk_back_button.setMaximumSize(QSize(120, 16777215))
        self.disk_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.disk_detail_layout.addWidget(self.disk_back_button)

        self.disk_detail_title = QLabel(self.disk_detail_page)
        self.disk_detail_title.setObjectName(u"disk_detail_title")
        self.disk_detail_title.setMinimumSize(QSize(250, 60))
        self.disk_detail_title.setMaximumSize(QSize(250, 600))
        self.disk_detail_title.setFont(font)
        self.disk_detail_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.disk_detail_layout.addWidget(self.disk_detail_title, 0, Qt.AlignmentFlag.AlignHCenter)

        self.disk_info_label = QLabel(self.disk_detail_page)
        self.disk_info_label.setObjectName(u"disk_info_label")
        self.disk_info_label.setFont(font10)
        self.disk_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.disk_info_label.setWordWrap(True)

        self.disk_detail_layout.addWidget(self.disk_info_label)

        self.disk_detail_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.disk_detail_layout.addItem(self.disk_detail_spacer)

        self.stacked_widget.addWidget(self.disk_detail_page)
        self.settings_page = QWidget()
        self.settings_page.setObjectName(u"settings_page")
        self.settings_layout = QVBoxLayout(self.settings_page)
        self.settings_layout.setSpacing(0)
        self.settings_layout.setObjectName(u"settings_layout")
        self.settings_layout.setContentsMargins(12, 12, 12, 12)
        self.scrollArea = QScrollArea(self.settings_page)
        self.scrollArea.setObjectName(u"scrollArea")
        self.scrollArea.setEnabled(True)
        self.scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        self.scrollArea.setWidgetResizable(True)
        self.scrollAreaWidgetContents_2 = QWidget()
        self.scrollAreaWidgetContents_2.setObjectName(u"scrollAreaWidgetContents_2")
        self.scrollAreaWidgetContents_2.setGeometry(QRect(0, 0, 1377, 903))
        self.verticalLayout_15 = QVBoxLayout(self.scrollAreaWidgetContents_2)
        self.verticalLayout_15.setObjectName(u"verticalLayout_15")
        self.settings_title = QLabel(self.scrollAreaWidgetContents_2)
        self.settings_title.setObjectName(u"settings_title")
        self.settings_title.setMinimumSize(QSize(250, 60))
        self.settings_title.setMaximumSize(QSize(250, 600))
        self.settings_title.setFont(font)
        self.settings_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_15.addWidget(self.settings_title)

        self.general_title = QLabel(self.scrollAreaWidgetContents_2)
        self.general_title.setObjectName(u"general_title")
        self.general_title.setMinimumSize(QSize(250, 35))
        self.general_title.setMaximumSize(QSize(250, 25))
        self.general_title.setFont(font4)
        self.general_title.setScaledContents(True)
        self.general_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_15.addWidget(self.general_title)

        self.line_6 = QFrame(self.scrollAreaWidgetContents_2)
        self.line_6.setObjectName(u"line_6")
        self.line_6.setMaximumSize(QSize(350, 16777215))
        self.line_6.setFrameShape(QFrame.Shape.HLine)
        self.line_6.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_15.addWidget(self.line_6)

        self.temperature_frame = QFrame(self.scrollAreaWidgetContents_2)
        self.temperature_frame.setObjectName(u"temperature_frame")
        self.temperature_frame.setMinimumSize(QSize(5, 70))
        self.temperature_frame.setMaximumSize(QSize(450, 150))
        self.temperature_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.temperature_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_13 = QVBoxLayout(self.temperature_frame)
        self.verticalLayout_13.setObjectName(u"verticalLayout_13")
        self.display_text = QLabel(self.temperature_frame)
        self.display_text.setObjectName(u"display_text")
        self.display_text.setMaximumSize(QSize(160, 35))
        self.display_text.setScaledContents(True)
        self.display_text.setWordWrap(False)

        self.verticalLayout_13.addWidget(self.display_text)

        self.display_options = QComboBox(self.temperature_frame)
        self.display_options.addItem("")
        self.display_options.addItem("")
        self.display_options.setObjectName(u"display_options")
        self.display_options.setMaximumSize(QSize(150, 35))

        self.verticalLayout_13.addWidget(self.display_options)


        self.verticalLayout_15.addWidget(self.temperature_frame)

        self.themes_title = QLabel(self.scrollAreaWidgetContents_2)
        self.themes_title.setObjectName(u"themes_title")
        self.themes_title.setMinimumSize(QSize(250, 35))
        self.themes_title.setMaximumSize(QSize(250, 25))
        self.themes_title.setFont(font4)
        self.themes_title.setScaledContents(True)
        self.themes_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_15.addWidget(self.themes_title)

        self.line_5 = QFrame(self.scrollAreaWidgetContents_2)
        self.line_5.setObjectName(u"line_5")
        self.line_5.setMaximumSize(QSize(350, 16777215))
        self.line_5.setFrameShape(QFrame.Shape.HLine)
        self.line_5.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_15.addWidget(self.line_5)

        self.theme_frame_outer = QFrame(self.scrollAreaWidgetContents_2)
        self.theme_frame_outer.setObjectName(u"theme_frame_outer")
        self.theme_frame_outer.setMinimumSize(QSize(5, 70))
        self.theme_frame_outer.setMaximumSize(QSize(450, 150))
        self.theme_frame_outer.setFrameShape(QFrame.Shape.StyledPanel)
        self.theme_frame_outer.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_17 = QVBoxLayout(self.theme_frame_outer)
        self.verticalLayout_17.setObjectName(u"verticalLayout_17")
        self.theme_frame_inner = QFrame(self.theme_frame_outer)
        self.theme_frame_inner.setObjectName(u"theme_frame_inner")
        self.theme_frame_inner.setMaximumSize(QSize(350, 16777215))
        self.verticalLayout_14 = QVBoxLayout(self.theme_frame_inner)
        self.verticalLayout_14.setObjectName(u"verticalLayout_14")
        self.theme_text = QLabel(self.theme_frame_inner)
        self.theme_text.setObjectName(u"theme_text")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.theme_text.sizePolicy().hasHeightForWidth())
        self.theme_text.setSizePolicy(sizePolicy2)
        self.theme_text.setMinimumSize(QSize(250, 0))
        self.theme_text.setMaximumSize(QSize(180, 35))
        self.theme_text.setScaledContents(True)
        self.theme_text.setWordWrap(False)

        self.verticalLayout_14.addWidget(self.theme_text)

        self.theme_choices = QFrame(self.theme_frame_inner)
        self.theme_choices.setObjectName(u"theme_choices")
        self.horizontalLayout_12 = QHBoxLayout(self.theme_choices)
        self.horizontalLayout_12.setSpacing(0)
        self.horizontalLayout_12.setObjectName(u"horizontalLayout_12")
        self.auto_option = QRadioButton(self.theme_choices)
        self.theme_buttons = QButtonGroup(MainWindow)
        self.theme_buttons.setObjectName(u"theme_buttons")
        self.theme_buttons.addButton(self.auto_option)
        self.auto_option.setObjectName(u"auto_option")
        self.auto_option.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_12.addWidget(self.auto_option)

        self.dark_option = QRadioButton(self.theme_choices)
        self.theme_buttons.addButton(self.dark_option)
        self.dark_option.setObjectName(u"dark_option")
        self.dark_option.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_12.addWidget(self.dark_option)

        self.light_option = QRadioButton(self.theme_choices)
        self.theme_buttons.addButton(self.light_option)
        self.light_option.setObjectName(u"light_option")
        self.light_option.setMinimumSize(QSize(0, 0))
        self.light_option.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_12.addWidget(self.light_option)


        self.verticalLayout_14.addWidget(self.theme_choices)


        self.verticalLayout_17.addWidget(self.theme_frame_inner)


        self.verticalLayout_15.addWidget(self.theme_frame_outer)

        self.verticalSpacer_2 = QSpacerItem(17, 542, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_15.addItem(self.verticalSpacer_2)

        self.scrollArea.setWidget(self.scrollAreaWidgetContents_2)

        self.settings_layout.addWidget(self.scrollArea)

        self.stacked_widget.addWidget(self.settings_page)

        self.gridLayout_3.addWidget(self.stacked_widget, 0, 2, 1, 1)

        self.line_2 = QFrame(self.central_widget)
        self.line_2.setObjectName(u"line_2")
        self.line_2.setMaximumSize(QSize(3, 919))
        self.line_2.setFrameShadow(QFrame.Shadow.Plain)
        self.line_2.setFrameShape(QFrame.Shape.VLine)

        self.gridLayout_3.addWidget(self.line_2, 0, 1, 1, 1, Qt.AlignmentFlag.AlignLeft)

        self.sidebar = QFrame(self.central_widget)
        self.sidebar.setObjectName(u"sidebar")
        self.sidebar.setMinimumSize(QSize(120, 0))
        self.sidebar.setMaximumSize(QSize(166, 919))
        self.sidebar.setBaseSize(QSize(0, 0))
        self.sidebar.setAutoFillBackground(False)
        self.sidebar.setFrameShape(QFrame.Shape.NoFrame)
        self.verticalLayout = QVBoxLayout(self.sidebar)
        self.verticalLayout.setSpacing(5)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(10, 10, 10, 10)
        self.dash_button = QToolButton(self.sidebar)
        self.sidebar_buttons = QButtonGroup(MainWindow)
        self.sidebar_buttons.setObjectName(u"sidebar_buttons")
        self.sidebar_buttons.addButton(self.dash_button)
        self.dash_button.setObjectName(u"dash_button")
        sizePolicy3 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        sizePolicy3.setHorizontalStretch(0)
        sizePolicy3.setVerticalStretch(0)
        sizePolicy3.setHeightForWidth(self.dash_button.sizePolicy().hasHeightForWidth())
        self.dash_button.setSizePolicy(sizePolicy3)
        self.dash_button.setMaximumSize(QSize(250, 45))
        font11 = QFont()
        font11.setWeight(QFont.Black)
        self.dash_button.setFont(font11)
        self.dash_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.dash_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon = QIcon()
        icon.addFile(u":/icons/icons/dash-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.dash_button.setIcon(icon)
        self.dash_button.setIconSize(QSize(25, 25))
        self.dash_button.setCheckable(True)
        self.dash_button.setChecked(True)
        self.dash_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.dash_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.dash_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.dash_button)

        self.stats_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.stats_button)
        self.stats_button.setObjectName(u"stats_button")
        sizePolicy3.setHeightForWidth(self.stats_button.sizePolicy().hasHeightForWidth())
        self.stats_button.setSizePolicy(sizePolicy3)
        self.stats_button.setMaximumSize(QSize(250, 45))
        self.stats_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.stats_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon1 = QIcon()
        icon1.addFile(u":/icons/icons/stats-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.stats_button.setIcon(icon1)
        self.stats_button.setIconSize(QSize(25, 25))
        self.stats_button.setCheckable(True)
        self.stats_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.stats_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.stats_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.stats_button)

        self.cleanup_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.cleanup_button)
        self.cleanup_button.setObjectName(u"cleanup_button")
        sizePolicy3.setHeightForWidth(self.cleanup_button.sizePolicy().hasHeightForWidth())
        self.cleanup_button.setSizePolicy(sizePolicy3)
        self.cleanup_button.setMaximumSize(QSize(250, 45))
        self.cleanup_button.setFont(font2)
        self.cleanup_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.cleanup_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.cleanup_button.setCheckable(True)
        self.cleanup_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        self.verticalLayout.addWidget(self.cleanup_button)

        self.bottlenecks_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.bottlenecks_button)
        self.bottlenecks_button.setObjectName(u"bottlenecks_button")
        sizePolicy3.setHeightForWidth(self.bottlenecks_button.sizePolicy().hasHeightForWidth())
        self.bottlenecks_button.setSizePolicy(sizePolicy3)
        self.bottlenecks_button.setMaximumSize(QSize(250, 45))
        self.bottlenecks_button.setFont(font2)
        self.bottlenecks_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.bottlenecks_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.bottlenecks_button.setCheckable(True)
        self.bottlenecks_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        self.verticalLayout.addWidget(self.bottlenecks_button)

        self.history_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.history_button)
        self.history_button.setObjectName(u"history_button")
        sizePolicy3.setHeightForWidth(self.history_button.sizePolicy().hasHeightForWidth())
        self.history_button.setSizePolicy(sizePolicy3)
        self.history_button.setMaximumSize(QSize(250, 45))
        self.history_button.setFont(font2)
        self.history_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.history_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.history_button.setCheckable(True)
        self.history_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        self.verticalLayout.addWidget(self.history_button)

        self.verticalSpacer = QSpacerItem(5, 600, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Maximum)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.line = QFrame(self.sidebar)
        self.line.setObjectName(u"line")
        self.line.setMaximumSize(QSize(16777215, 3))
        self.line.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.line.setFrameShadow(QFrame.Shadow.Plain)
        self.line.setFrameShape(QFrame.Shape.HLine)

        self.verticalLayout.addWidget(self.line)

        self.settings_button = QToolButton(self.sidebar)
        self.settings_button.setObjectName(u"settings_button")
        icon.addFile(u":/icons/icons/settings-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        sizePolicy3.setHeightForWidth(self.settings_button.sizePolicy().hasHeightForWidth())
        self.settings_button.setSizePolicy(sizePolicy3)
        self.settings_button.setMaximumSize(QSize(250, 45))
        self.settings_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.settings_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.settings_button.setCheckable(True)

        self.verticalLayout.addWidget(self.settings_button)


        self.gridLayout_3.addWidget(self.sidebar, 0, 0, 1, 1)

        MainWindow.setCentralWidget(self.central_widget)

        self.retranslateUi(MainWindow)

        self.tabWidget.setCurrentIndex(0)
        self.gpu_tabWidget.setCurrentIndex(2)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"SeeSyst", None))
        self.greeting_label.setText(QCoreApplication.translate("MainWindow", u"Good Evening, Aaron", None))
        self.welcome_message.setText(QCoreApplication.translate("MainWindow", u"Welcome back to SeeSyst, your system monitoring dashboard.", None))
        self.cpu_label.setText(QCoreApplication.translate("MainWindow", u"CPU", None))
        self.cpu_load_label.setText(QCoreApplication.translate("MainWindow", u"Load", None))
        self.cpu_temp_label.setText(QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.cpu_temp_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.cpu_fan_label.setText(QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.cpu_fan_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.cpu_clock_label.setText(QCoreApplication.translate("MainWindow", u"Clock Speed", None))
        self.cpu_clock_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.gpu_label.setText(QCoreApplication.translate("MainWindow", u"GPU", None))
        self.gpu_load_label.setText(QCoreApplication.translate("MainWindow", u"Load", None))
        self.gpu_temp_label.setText(QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.gpu_temp_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.gpu_fan_label.setText(QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.gpu_fan_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.gpu_clock_label.setText(QCoreApplication.translate("MainWindow", u"Clock Speed", None))
        self.gpu_clock_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.ram_label.setText(QCoreApplication.translate("MainWindow", u"Memory (RAM)", None))
        self.ram_label.setToolTip(QCoreApplication.translate("MainWindow", u"Shows physical memory usage. Open details to view RAM and pagefile (virtual memory) metrics.", None))
        self.disk_label.setText(QCoreApplication.translate("MainWindow", u"Storage (Disk)", None))
        self.disk_label.setToolTip(QCoreApplication.translate("MainWindow", u"Shows disk capacity usage. Open details for read/write speed, active time, and health hints.", None))
        self.cleanup_title.setText(QCoreApplication.translate("MainWindow", u"Cleanup", None))
        self.cpu_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.cpu_detail_title.setText(QCoreApplication.translate("MainWindow", u"CPU Details", None))
        self.cpu_info_label.setText(QCoreApplication.translate("MainWindow", u"Details will appear here.", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.load), QCoreApplication.translate("MainWindow", u"Load", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.temperature), QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.fan_speed), QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.gpu_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.gpu_detail_title.setText(QCoreApplication.translate("MainWindow", u"GPU Details", None))
        self.gpu_info_label.setText(QCoreApplication.translate("MainWindow", u"Details will appear here.", None))
        self.gpu_tabWidget.setTabText(self.gpu_tabWidget.indexOf(self.gpu_load_tab), QCoreApplication.translate("MainWindow", u"Load", None))
        self.gpu_tabWidget.setTabText(self.gpu_tabWidget.indexOf(self.gpu_temp_tab), QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.gpu_tabWidget.setTabText(self.gpu_tabWidget.indexOf(self.gpu_fan_tab), QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.ram_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.ram_detail_title.setText(QCoreApplication.translate("MainWindow", u"Memory Details", None))
        self.ram_info_label.setText(QCoreApplication.translate("MainWindow", u"Memory details will appear here.", None))
        self.ram_info_label.setToolTip(QCoreApplication.translate("MainWindow", u"Includes physical RAM usage and pagefile (virtual memory) usage percentage.", None))
        self.disk_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.disk_detail_title.setText(QCoreApplication.translate("MainWindow", u"Disk Details", None))
        self.disk_info_label.setText(QCoreApplication.translate("MainWindow", u"Storage details will appear here.", None))
        self.disk_info_label.setToolTip(QCoreApplication.translate("MainWindow", u"Includes used/free space, activity percentage, throughput, and cleanup guidance.", None))
        self.settings_title.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.general_title.setText(QCoreApplication.translate("MainWindow", u"General", None))
        self.display_text.setText(QCoreApplication.translate("MainWindow", u"Temperature Display", None))
        self.display_options.setItemText(0, QCoreApplication.translate("MainWindow", u"Celsius", None))
        self.display_options.setItemText(1, QCoreApplication.translate("MainWindow", u"Fahrenheit", None))

        self.themes_title.setText(QCoreApplication.translate("MainWindow", u"Themes", None))
        self.theme_text.setText(QCoreApplication.translate("MainWindow", u"Choose your desired theme", None))
        self.auto_option.setText(QCoreApplication.translate("MainWindow", u"Auto", None))
        self.dark_option.setText(QCoreApplication.translate("MainWindow", u"Dark", None))
        self.light_option.setText(QCoreApplication.translate("MainWindow", u"Light", None))
        self.dash_button.setText(QCoreApplication.translate("MainWindow", u"  Overview", None))
        self.stats_button.setText(QCoreApplication.translate("MainWindow", u"  Monitoring", None))
        self.cleanup_button.setText(QCoreApplication.translate("MainWindow", u"Cleanup", None))
        self.bottlenecks_button.setText(QCoreApplication.translate("MainWindow", u"Bottlenecks", None))
        self.history_button.setText(QCoreApplication.translate("MainWindow", u"History", None))
        self.settings_button.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
    # retranslateUi

