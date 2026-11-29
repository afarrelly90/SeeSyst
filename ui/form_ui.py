# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'form.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QCheckBox,
    QComboBox, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QListWidget,
    QListWidgetItem, QMainWindow, QProgressBar, QPushButton,
    QRadioButton, QScrollArea, QSizePolicy, QSpacerItem,
    QSplitter, QStackedWidget, QTabWidget, QTableView,
    QTableWidget, QTableWidgetItem, QTextEdit, QToolButton,
    QVBoxLayout, QWidget)
import designer_rc

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1589, 867)
        MainWindow.setMinimumSize(QSize(1014, 811))
        font = QFont()
        font.setBold(False)
        MainWindow.setFont(font)
        MainWindow.setWindowOpacity(1.000000000000000)
        MainWindow.setStyleSheet(u"")
        self.central_widget = QWidget(MainWindow)
        self.central_widget.setObjectName(u"central_widget")
        self.gridLayout_3 = QGridLayout(self.central_widget)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.main_bar = QFrame(self.central_widget)
        self.main_bar.setObjectName(u"main_bar")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.main_bar.sizePolicy().hasHeightForWidth())
        self.main_bar.setSizePolicy(sizePolicy)
        self.main_bar.setMaximumSize(QSize(680, 55))
        self.main_bar.setWindowOpacity(1.000000000000000)
        self.horizontalLayout_13 = QHBoxLayout(self.main_bar)
        self.horizontalLayout_13.setSpacing(5)
        self.horizontalLayout_13.setObjectName(u"horizontalLayout_13")
        self.horizontalLayout_13.setContentsMargins(0, 0, 0, 0)
        self.bar_content = QFrame(self.main_bar)
        self.bar_content.setObjectName(u"bar_content")
        self.bar_content.setMaximumSize(QSize(350, 55))
        self.bar_content.setFrameShape(QFrame.Shape.NoFrame)
        self.bar_content.setFrameShadow(QFrame.Shadow.Plain)
        self.horizontalLayout_23 = QHBoxLayout(self.bar_content)
        self.horizontalLayout_23.setSpacing(5)
        self.horizontalLayout_23.setObjectName(u"horizontalLayout_23")
        self.horizontalLayout_23.setContentsMargins(0, 0, 0, 0)
        self.bar_logo_desc = QFrame(self.bar_content)
        self.bar_logo_desc.setObjectName(u"bar_logo_desc")
        sizePolicy.setHeightForWidth(self.bar_logo_desc.sizePolicy().hasHeightForWidth())
        self.bar_logo_desc.setSizePolicy(sizePolicy)
        self.bar_logo_desc.setMaximumSize(QSize(450, 55))
        self.bar_logo_desc.setWindowOpacity(1.000000000000000)
        self.horizontalLayout_22 = QHBoxLayout(self.bar_logo_desc)
        self.horizontalLayout_22.setSpacing(5)
        self.horizontalLayout_22.setObjectName(u"horizontalLayout_22")
        self.horizontalLayout_22.setContentsMargins(0, 0, 0, 0)
        self.icon_main_2 = QLabel(self.bar_logo_desc)
        self.icon_main_2.setObjectName(u"icon_main_2")
        self.icon_main_2.setMinimumSize(QSize(35, 35))
        self.icon_main_2.setMaximumSize(QSize(35, 35))
        font1 = QFont()
        font1.setPointSize(15)
        font1.setBold(True)
        font1.setItalic(True)
        self.icon_main_2.setFont(font1)
        self.icon_main_2.setWindowOpacity(1.000000000000000)
        self.icon_main_2.setPixmap(QPixmap(u":/icons/icons/SeeSyst.png"))
        self.icon_main_2.setScaledContents(True)
        self.icon_main_2.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_main_2.setWordWrap(True)

        self.horizontalLayout_22.addWidget(self.icon_main_2)

        self.title_main_2 = QLabel(self.bar_logo_desc)
        self.title_main_2.setObjectName(u"title_main_2")
        self.title_main_2.setMaximumSize(QSize(80, 35))
        self.title_main_2.setFont(font1)
        self.title_main_2.setWindowOpacity(1.000000000000000)
        self.title_main_2.setScaledContents(True)
        self.title_main_2.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_main_2.setWordWrap(True)

        self.horizontalLayout_22.addWidget(self.title_main_2)

        self.line_15 = QFrame(self.bar_logo_desc)
        self.line_15.setObjectName(u"line_15")
        self.line_15.setMaximumSize(QSize(3, 15))
        self.line_15.setFrameShape(QFrame.Shape.VLine)
        self.line_15.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_22.addWidget(self.line_15)

        self.label_3 = QLabel(self.bar_logo_desc)
        self.label_3.setObjectName(u"label_3")
        self.label_3.setMaximumSize(QSize(16777215, 580))
        self.label_3.setSizeIncrement(QSize(0, 0))
        self.label_3.setBaseSize(QSize(0, 0))
        font2 = QFont()
        font2.setPointSize(10)
        font2.setBold(False)
        font2.setItalic(True)
        font2.setUnderline(False)
        font2.setKerning(True)
        self.label_3.setFont(font2)
        self.label_3.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)
        self.label_3.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.label_3.setInputMethodHints(Qt.InputMethodHint.ImhNone)
        self.label_3.setLineWidth(0)
        self.label_3.setTextFormat(Qt.TextFormat.AutoText)
        self.label_3.setScaledContents(True)
        self.label_3.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        self.label_3.setWordWrap(False)
        self.label_3.setMargin(0)

        self.horizontalLayout_22.addWidget(self.label_3)


        self.horizontalLayout_23.addWidget(self.bar_logo_desc)


        self.horizontalLayout_13.addWidget(self.bar_content, 0, Qt.AlignmentFlag.AlignLeft)

        self.paused_hint_global = QLabel(self.main_bar)
        self.paused_hint_global.setObjectName(u"paused_hint_global")
        self.paused_hint_global.setMaximumSize(QSize(350, 580))
        self.paused_hint_global.setSizeIncrement(QSize(0, 0))
        self.paused_hint_global.setBaseSize(QSize(0, 0))
        font3 = QFont()
        font3.setPointSize(12)
        font3.setBold(True)
        font3.setItalic(True)
        font3.setUnderline(False)
        font3.setKerning(True)
        self.paused_hint_global.setFont(font3)
        self.paused_hint_global.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)
        self.paused_hint_global.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.paused_hint_global.setInputMethodHints(Qt.InputMethodHint.ImhNone)
        self.paused_hint_global.setLineWidth(0)
        self.paused_hint_global.setTextFormat(Qt.TextFormat.AutoText)
        self.paused_hint_global.setScaledContents(True)
        self.paused_hint_global.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.paused_hint_global.setWordWrap(False)
        self.paused_hint_global.setMargin(0)

        self.horizontalLayout_13.addWidget(self.paused_hint_global)


        self.gridLayout_3.addWidget(self.main_bar, 0, 0, 1, 1)

        self.line_7 = QFrame(self.central_widget)
        self.line_7.setObjectName(u"line_7")
        self.line_7.setMaximumSize(QSize(155, 16777215))
        self.line_7.setWindowOpacity(1.000000000000000)
        self.line_7.setFrameShape(QFrame.Shape.HLine)
        self.line_7.setFrameShadow(QFrame.Shadow.Sunken)

        self.gridLayout_3.addWidget(self.line_7, 0, 1, 2, 1)

        self.horizontalWidget = QWidget(self.central_widget)
        self.horizontalWidget.setObjectName(u"horizontalWidget")
        self.horizontalWidget.setMinimumSize(QSize(555, 55))
        self.horizontalLayout_14 = QHBoxLayout(self.horizontalWidget)
        self.horizontalLayout_14.setSpacing(0)
        self.horizontalLayout_14.setObjectName(u"horizontalLayout_14")
        self.horizontalLayout_14.setContentsMargins(0, 0, 0, 0)
        self.sidebar = QFrame(self.horizontalWidget)
        self.sidebar.setObjectName(u"sidebar")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.sidebar.sizePolicy().hasHeightForWidth())
        self.sidebar.setSizePolicy(sizePolicy1)
        self.sidebar.setMinimumSize(QSize(42, 0))
        self.sidebar.setMaximumSize(QSize(166, 950))
        self.sidebar.setBaseSize(QSize(0, 0))
        self.sidebar.setWindowOpacity(1.000000000000000)
        self.sidebar.setAutoFillBackground(False)
        self.sidebar.setFrameShape(QFrame.Shape.NoFrame)
        self.verticalLayout = QVBoxLayout(self.sidebar)
        self.verticalLayout.setSpacing(10)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(0, 0, 10, 10)
        self.sidebar_button = QToolButton(self.sidebar)
        self.sidebar_button.setObjectName(u"sidebar_button")
        self.sidebar_button.setMinimumSize(QSize(35, 0))
        self.sidebar_button.setWindowOpacity(1.000000000000000)
        icon = QIcon(QIcon.fromTheme(QIcon.ThemeIcon.FormatJustifyCenter))
        self.sidebar_button.setIcon(icon)
        self.sidebar_button.setIconSize(QSize(25, 25))

        self.verticalLayout.addWidget(self.sidebar_button)

        self.dash_button = QToolButton(self.sidebar)
        self.sidebar_buttons = QButtonGroup(MainWindow)
        self.sidebar_buttons.setObjectName(u"sidebar_buttons")
        self.sidebar_buttons.addButton(self.dash_button)
        self.dash_button.setObjectName(u"dash_button")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.dash_button.sizePolicy().hasHeightForWidth())
        self.dash_button.setSizePolicy(sizePolicy2)
        self.dash_button.setMaximumSize(QSize(250, 45))
        font4 = QFont()
        font4.setWeight(QFont.Black)
        self.dash_button.setFont(font4)
        self.dash_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.dash_button.setWindowOpacity(1.000000000000000)
        self.dash_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon1 = QIcon()
        icon1.addFile(u":/icons/icons/dash-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.dash_button.setIcon(icon1)
        self.dash_button.setIconSize(QSize(25, 25))
        self.dash_button.setCheckable(True)
        self.dash_button.setChecked(True)
        self.dash_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.dash_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.dash_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.dash_button)

        self.monitoring_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.monitoring_button)
        self.monitoring_button.setObjectName(u"monitoring_button")
        sizePolicy2.setHeightForWidth(self.monitoring_button.sizePolicy().hasHeightForWidth())
        self.monitoring_button.setSizePolicy(sizePolicy2)
        self.monitoring_button.setMaximumSize(QSize(250, 45))
        self.monitoring_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.monitoring_button.setWindowOpacity(1.000000000000000)
        self.monitoring_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon2 = QIcon()
        icon2.addFile(u":/icons/icons/stats-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.monitoring_button.setIcon(icon2)
        self.monitoring_button.setIconSize(QSize(25, 25))
        self.monitoring_button.setCheckable(True)
        self.monitoring_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.monitoring_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.monitoring_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.monitoring_button)

        self.cleanup_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.cleanup_button)
        self.cleanup_button.setObjectName(u"cleanup_button")
        sizePolicy2.setHeightForWidth(self.cleanup_button.sizePolicy().hasHeightForWidth())
        self.cleanup_button.setSizePolicy(sizePolicy2)
        self.cleanup_button.setMaximumSize(QSize(250, 45))
        self.cleanup_button.setFont(font)
        self.cleanup_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.cleanup_button.setWindowOpacity(1.000000000000000)
        self.cleanup_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon3 = QIcon()
        icon3.addFile(u":/icons/icons/cleanup-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.cleanup_button.setIcon(icon3)
        self.cleanup_button.setIconSize(QSize(25, 25))
        self.cleanup_button.setCheckable(True)
        self.cleanup_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.cleanup_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.cleanup_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.cleanup_button)

        self.analysis_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.analysis_button)
        self.analysis_button.setObjectName(u"analysis_button")
        sizePolicy2.setHeightForWidth(self.analysis_button.sizePolicy().hasHeightForWidth())
        self.analysis_button.setSizePolicy(sizePolicy2)
        self.analysis_button.setMaximumSize(QSize(250, 45))
        self.analysis_button.setFont(font)
        self.analysis_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.analysis_button.setWindowOpacity(1.000000000000000)
        self.analysis_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon4 = QIcon()
        icon4.addFile(u":/icons/icons/analysis-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.analysis_button.setIcon(icon4)
        self.analysis_button.setIconSize(QSize(25, 25))
        self.analysis_button.setCheckable(True)
        self.analysis_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.analysis_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.analysis_button)

        self.history_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.history_button)
        self.history_button.setObjectName(u"history_button")
        sizePolicy2.setHeightForWidth(self.history_button.sizePolicy().hasHeightForWidth())
        self.history_button.setSizePolicy(sizePolicy2)
        self.history_button.setMaximumSize(QSize(250, 45))
        self.history_button.setFont(font)
        self.history_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.history_button.setWindowOpacity(1.000000000000000)
        self.history_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon5 = QIcon()
        icon5.addFile(u":/icons/icons/history-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.history_button.setIcon(icon5)
        self.history_button.setIconSize(QSize(25, 25))
        self.history_button.setCheckable(True)
        self.history_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.history_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.history_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.history_button)

        self.verticalSpacer = QSpacerItem(0, 600, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Maximum)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.line = QFrame(self.sidebar)
        self.line.setObjectName(u"line")
        self.line.setMaximumSize(QSize(16777215, 3))
        self.line.setWindowOpacity(1.000000000000000)
        self.line.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.line.setFrameShadow(QFrame.Shadow.Plain)
        self.line.setFrameShape(QFrame.Shape.HLine)

        self.verticalLayout.addWidget(self.line)

        self.settings_button = QToolButton(self.sidebar)
        self.sidebar_buttons.addButton(self.settings_button)
        self.settings_button.setObjectName(u"settings_button")
        sizePolicy2.setHeightForWidth(self.settings_button.sizePolicy().hasHeightForWidth())
        self.settings_button.setSizePolicy(sizePolicy2)
        self.settings_button.setMaximumSize(QSize(250, 45))
        self.settings_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.settings_button.setWindowOpacity(1.000000000000000)
        self.settings_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        icon6 = QIcon()
        icon6.addFile(u":/icons/icons/settings-icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.settings_button.setIcon(icon6)
        self.settings_button.setIconSize(QSize(25, 25))
        self.settings_button.setCheckable(True)
        self.settings_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.settings_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.settings_button.setAutoRaise(True)

        self.verticalLayout.addWidget(self.settings_button, 0, Qt.AlignmentFlag.AlignBottom)


        self.horizontalLayout_14.addWidget(self.sidebar)

        self.stacked_widget = QStackedWidget(self.horizontalWidget)
        self.stacked_widget.setObjectName(u"stacked_widget")
        self.stacked_widget.setAutoFillBackground(True)
        self.dash_page = QWidget()
        self.dash_page.setObjectName(u"dash_page")
        self.home_layout = QVBoxLayout(self.dash_page)
        self.home_layout.setSpacing(8)
        self.home_layout.setObjectName(u"home_layout")
        self.home_layout.setContentsMargins(12, 12, 12, 12)
        self.dashboard_scroll = QScrollArea(self.dash_page)
        self.dashboard_scroll.setObjectName(u"dashboard_scroll")
        self.dashboard_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.dashboard_scroll.setWidgetResizable(True)
        self.dashboard_content = QWidget()
        self.dashboard_content.setObjectName(u"dashboard_content")
        self.dashboard_content.setGeometry(QRect(0, 0, 1403, 797))
        self.dashboard_content_layout = QVBoxLayout(self.dashboard_content)
        self.dashboard_content_layout.setSpacing(2)
        self.dashboard_content_layout.setObjectName(u"dashboard_content_layout")
        self.dashboard_content_layout.setContentsMargins(6, 6, 6, 6)
        self.title_bar = QHBoxLayout()
        self.title_bar.setSpacing(8)
        self.title_bar.setObjectName(u"title_bar")
        self.dashboard_title = QLabel(self.dashboard_content)
        self.dashboard_title.setObjectName(u"dashboard_title")
        self.dashboard_title.setMaximumSize(QSize(137, 16777215))
        font5 = QFont()
        font5.setPointSize(20)
        font5.setBold(True)
        self.dashboard_title.setFont(font5)
        self.dashboard_title.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.dashboard_title.setAutoFillBackground(False)

        self.title_bar.addWidget(self.dashboard_title, 0, Qt.AlignmentFlag.AlignVCenter)

        self.greeting_label = QLabel(self.dashboard_content)
        self.greeting_label.setObjectName(u"greeting_label")
        self.greeting_label.setMinimumSize(QSize(600, 25))
        self.greeting_label.setMaximumSize(QSize(16777215, 16))
        font6 = QFont()
        font6.setPointSize(13)
        font6.setBold(False)
        font6.setItalic(True)
        self.greeting_label.setFont(font6)
        self.greeting_label.setScaledContents(True)
        self.greeting_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.greeting_label.setWordWrap(True)

        self.title_bar.addWidget(self.greeting_label, 0, Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignBottom)


        self.dashboard_content_layout.addLayout(self.title_bar)

        self.dashboard_subtitle = QLabel(self.dashboard_content)
        self.dashboard_subtitle.setObjectName(u"dashboard_subtitle")
        font7 = QFont()
        font7.setPointSize(11)
        font7.setBold(False)
        self.dashboard_subtitle.setFont(font7)
        self.dashboard_subtitle.setWordWrap(True)

        self.dashboard_content_layout.addWidget(self.dashboard_subtitle)

        self.widget = QWidget(self.dashboard_content)
        self.widget.setObjectName(u"widget")
        self.widget.setMaximumSize(QSize(16777215, 16777215))
        self.gridLayout_6 = QGridLayout(self.widget)
        self.gridLayout_6.setObjectName(u"gridLayout_6")
        self.gridLayout_6.setContentsMargins(9, 7, 9, 7)
        self.priority_metrics_frame = QFrame(self.widget)
        self.priority_metrics_frame.setObjectName(u"priority_metrics_frame")
        self.priority_metrics_frame.setMaximumSize(QSize(568, 172))
        self.priority_metrics_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.priority_metrics_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.priority_metrics_layout = QVBoxLayout(self.priority_metrics_frame)
        self.priority_metrics_layout.setSpacing(5)
        self.priority_metrics_layout.setObjectName(u"priority_metrics_layout")
        self.priority_metrics_layout.setContentsMargins(5, 5, 5, 5)
        self.priority_metrics_title = QLabel(self.priority_metrics_frame)
        self.priority_metrics_title.setObjectName(u"priority_metrics_title")
        self.priority_metrics_title.setMaximumSize(QSize(16777215, 20))
        font8 = QFont()
        font8.setPointSize(12)
        font8.setBold(True)
        self.priority_metrics_title.setFont(font8)

        self.priority_metrics_layout.addWidget(self.priority_metrics_title)

        self.frame = QFrame(self.priority_metrics_frame)
        self.frame.setObjectName(u"frame")
        self.frame.setMaximumSize(QSize(16777215, 323223))
        self.frame.setFrameShadow(QFrame.Shadow.Sunken)
        self.horizontalLayout_15 = QHBoxLayout(self.frame)
        self.horizontalLayout_15.setSpacing(6)
        self.horizontalLayout_15.setObjectName(u"horizontalLayout_15")
        self.dashboard_cpu_card = QFrame(self.frame)
        self.dashboard_cpu_card.setObjectName(u"dashboard_cpu_card")
        self.dashboard_cpu_card.setMaximumSize(QSize(16777215, 53533))
        self.dashboard_cpu_card.setBaseSize(QSize(500, 0))
        self.dashboard_cpu_card.setFrameShape(QFrame.Shape.Box)
        self.dashboard_cpu_card.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_cpu_card_layout = QVBoxLayout(self.dashboard_cpu_card)
        self.dashboard_cpu_card_layout.setSpacing(6)
        self.dashboard_cpu_card_layout.setObjectName(u"dashboard_cpu_card_layout")
        self.dashboard_cpu_card_layout.setContentsMargins(10, 10, 10, 10)
        self.dashboard_cpu_card_title = QLabel(self.dashboard_cpu_card)
        self.dashboard_cpu_card_title.setObjectName(u"dashboard_cpu_card_title")
        font9 = QFont()
        font9.setPointSize(13)
        font9.setBold(True)
        self.dashboard_cpu_card_title.setFont(font9)

        self.dashboard_cpu_card_layout.addWidget(self.dashboard_cpu_card_title)

        self.dashboard_cpu_card_primary = QLabel(self.dashboard_cpu_card)
        self.dashboard_cpu_card_primary.setObjectName(u"dashboard_cpu_card_primary")
        font10 = QFont()
        font10.setPointSize(14)
        font10.setBold(True)
        self.dashboard_cpu_card_primary.setFont(font10)

        self.dashboard_cpu_card_layout.addWidget(self.dashboard_cpu_card_primary)

        self.dashboard_cpu_card_secondary = QLabel(self.dashboard_cpu_card)
        self.dashboard_cpu_card_secondary.setObjectName(u"dashboard_cpu_card_secondary")
        font11 = QFont()
        font11.setPointSize(10)
        font11.setBold(False)
        self.dashboard_cpu_card_secondary.setFont(font11)
        self.dashboard_cpu_card_secondary.setWordWrap(True)

        self.dashboard_cpu_card_layout.addWidget(self.dashboard_cpu_card_secondary)


        self.horizontalLayout_15.addWidget(self.dashboard_cpu_card)

        self.dashboard_gpu_card = QFrame(self.frame)
        self.dashboard_gpu_card.setObjectName(u"dashboard_gpu_card")
        self.dashboard_gpu_card.setMaximumSize(QSize(16777215, 53533))
        self.dashboard_gpu_card.setFrameShape(QFrame.Shape.Box)
        self.dashboard_gpu_card.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_gpu_card_layout = QVBoxLayout(self.dashboard_gpu_card)
        self.dashboard_gpu_card_layout.setSpacing(6)
        self.dashboard_gpu_card_layout.setObjectName(u"dashboard_gpu_card_layout")
        self.dashboard_gpu_card_layout.setContentsMargins(10, 10, 10, 10)
        self.dashboard_gpu_card_title = QLabel(self.dashboard_gpu_card)
        self.dashboard_gpu_card_title.setObjectName(u"dashboard_gpu_card_title")
        self.dashboard_gpu_card_title.setFont(font9)

        self.dashboard_gpu_card_layout.addWidget(self.dashboard_gpu_card_title)

        self.dashboard_gpu_card_primary = QLabel(self.dashboard_gpu_card)
        self.dashboard_gpu_card_primary.setObjectName(u"dashboard_gpu_card_primary")
        self.dashboard_gpu_card_primary.setFont(font10)

        self.dashboard_gpu_card_layout.addWidget(self.dashboard_gpu_card_primary)

        self.dashboard_gpu_card_secondary = QLabel(self.dashboard_gpu_card)
        self.dashboard_gpu_card_secondary.setObjectName(u"dashboard_gpu_card_secondary")
        self.dashboard_gpu_card_secondary.setFont(font11)
        self.dashboard_gpu_card_secondary.setScaledContents(True)
        self.dashboard_gpu_card_secondary.setWordWrap(True)

        self.dashboard_gpu_card_layout.addWidget(self.dashboard_gpu_card_secondary)


        self.horizontalLayout_15.addWidget(self.dashboard_gpu_card)

        self.dashboard_ram_card = QFrame(self.frame)
        self.dashboard_ram_card.setObjectName(u"dashboard_ram_card")
        self.dashboard_ram_card.setMaximumSize(QSize(16777215, 53533))
        self.dashboard_ram_card.setFrameShape(QFrame.Shape.Box)
        self.dashboard_ram_card.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_ram_card_layout = QVBoxLayout(self.dashboard_ram_card)
        self.dashboard_ram_card_layout.setSpacing(6)
        self.dashboard_ram_card_layout.setObjectName(u"dashboard_ram_card_layout")
        self.dashboard_ram_card_layout.setContentsMargins(10, 10, 10, 10)
        self.dashboard_ram_card_title = QLabel(self.dashboard_ram_card)
        self.dashboard_ram_card_title.setObjectName(u"dashboard_ram_card_title")
        self.dashboard_ram_card_title.setFont(font9)

        self.dashboard_ram_card_layout.addWidget(self.dashboard_ram_card_title)

        self.dashboard_ram_card_primary = QLabel(self.dashboard_ram_card)
        self.dashboard_ram_card_primary.setObjectName(u"dashboard_ram_card_primary")
        self.dashboard_ram_card_primary.setFont(font10)

        self.dashboard_ram_card_layout.addWidget(self.dashboard_ram_card_primary)

        self.dashboard_ram_card_secondary = QLabel(self.dashboard_ram_card)
        self.dashboard_ram_card_secondary.setObjectName(u"dashboard_ram_card_secondary")
        self.dashboard_ram_card_secondary.setFont(font11)
        self.dashboard_ram_card_secondary.setWordWrap(True)

        self.dashboard_ram_card_layout.addWidget(self.dashboard_ram_card_secondary)


        self.horizontalLayout_15.addWidget(self.dashboard_ram_card)

        self.dashboard_disk_card = QFrame(self.frame)
        self.dashboard_disk_card.setObjectName(u"dashboard_disk_card")
        self.dashboard_disk_card.setMaximumSize(QSize(16777215, 53533))
        self.dashboard_disk_card.setFrameShape(QFrame.Shape.Box)
        self.dashboard_disk_card.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_disk_card_layout = QVBoxLayout(self.dashboard_disk_card)
        self.dashboard_disk_card_layout.setSpacing(6)
        self.dashboard_disk_card_layout.setObjectName(u"dashboard_disk_card_layout")
        self.dashboard_disk_card_layout.setContentsMargins(10, 10, 10, 10)
        self.dashboard_disk_card_title = QLabel(self.dashboard_disk_card)
        self.dashboard_disk_card_title.setObjectName(u"dashboard_disk_card_title")
        self.dashboard_disk_card_title.setFont(font9)

        self.dashboard_disk_card_layout.addWidget(self.dashboard_disk_card_title)

        self.dashboard_disk_card_primary = QLabel(self.dashboard_disk_card)
        self.dashboard_disk_card_primary.setObjectName(u"dashboard_disk_card_primary")
        self.dashboard_disk_card_primary.setFont(font10)

        self.dashboard_disk_card_layout.addWidget(self.dashboard_disk_card_primary)

        self.dashboard_disk_card_secondary = QLabel(self.dashboard_disk_card)
        self.dashboard_disk_card_secondary.setObjectName(u"dashboard_disk_card_secondary")
        self.dashboard_disk_card_secondary.setFont(font11)
        self.dashboard_disk_card_secondary.setWordWrap(True)

        self.dashboard_disk_card_layout.addWidget(self.dashboard_disk_card_secondary)


        self.horizontalLayout_15.addWidget(self.dashboard_disk_card)


        self.priority_metrics_layout.addWidget(self.frame, 0, Qt.AlignmentFlag.AlignHCenter|Qt.AlignmentFlag.AlignTop)


        self.gridLayout_6.addWidget(self.priority_metrics_frame, 0, 3, 1, 1)

        self.frame_6 = QFrame(self.widget)
        self.frame_6.setObjectName(u"frame_6")
        self.frame_6.setMaximumSize(QSize(250, 233))
        self.frame_6.setFrameShape(QFrame.Shape.NoFrame)
        self.frame_6.setFrameShadow(QFrame.Shadow.Plain)
        self.verticalLayout_25 = QVBoxLayout(self.frame_6)
        self.verticalLayout_25.setSpacing(5)
        self.verticalLayout_25.setObjectName(u"verticalLayout_25")
        self.verticalLayout_25.setContentsMargins(0, 0, 0, 0)
        self.health_summary_card = QFrame(self.frame_6)
        self.health_summary_card.setObjectName(u"health_summary_card")
        self.health_summary_card.setMaximumSize(QSize(600, 700))
        self.health_summary_card.setFrameShape(QFrame.Shape.Box)
        self.health_summary_card.setFrameShadow(QFrame.Shadow.Plain)
        self.health_summary_card_layout = QVBoxLayout(self.health_summary_card)
        self.health_summary_card_layout.setSpacing(8)
        self.health_summary_card_layout.setObjectName(u"health_summary_card_layout")
        self.health_summary_card_layout.setContentsMargins(12, 12, 12, 12)
        self.health_summary_card_title = QLabel(self.health_summary_card)
        self.health_summary_card_title.setObjectName(u"health_summary_card_title")
        self.health_summary_card_title.setMaximumSize(QSize(16777215, 20))
        self.health_summary_card_title.setFont(font8)
        self.health_summary_card_title.setWordWrap(True)

        self.health_summary_card_layout.addWidget(self.health_summary_card_title)

        self.frame1 = QFrame(self.health_summary_card)
        self.frame1.setObjectName(u"frame1")
        self.frame1.setMaximumSize(QSize(16777215, 200))
        self.health_summary_card_grid = QGridLayout(self.frame1)
        self.health_summary_card_grid.setObjectName(u"health_summary_card_grid")
        self.overall_health_label = QLabel(self.frame1)
        self.overall_health_label.setObjectName(u"overall_health_label")
        self.overall_health_label.setMinimumSize(QSize(82, 18))
        font12 = QFont()
        font12.setPointSize(10)
        font12.setBold(True)
        self.overall_health_label.setFont(font12)
        self.overall_health_label.setWordWrap(True)

        self.health_summary_card_grid.addWidget(self.overall_health_label, 0, 0, 1, 1)

        self.overall_health_value = QLabel(self.frame1)
        self.overall_health_value.setObjectName(u"overall_health_value")
        self.overall_health_value.setFont(font11)
        self.overall_health_value.setWordWrap(True)

        self.health_summary_card_grid.addWidget(self.overall_health_value, 0, 1, 1, 1)

        self.health_score_label = QLabel(self.frame1)
        self.health_score_label.setObjectName(u"health_score_label")
        self.health_score_label.setMinimumSize(QSize(82, 18))
        self.health_score_label.setFont(font12)
        self.health_score_label.setWordWrap(True)

        self.health_summary_card_grid.addWidget(self.health_score_label, 1, 0, 1, 1)

        self.health_score_value = QLabel(self.frame1)
        self.health_score_value.setObjectName(u"health_score_value")
        self.health_score_value.setFont(font11)
        self.health_score_value.setWordWrap(True)

        self.health_summary_card_grid.addWidget(self.health_score_value, 1, 1, 1, 1)


        self.health_summary_card_layout.addWidget(self.frame1)


        self.verticalLayout_25.addWidget(self.health_summary_card)

        self.storage_summary_card = QFrame(self.frame_6)
        self.storage_summary_card.setObjectName(u"storage_summary_card")
        self.storage_summary_card.setMaximumSize(QSize(800, 800))
        self.storage_summary_card.setFrameShape(QFrame.Shape.Box)
        self.storage_summary_card.setFrameShadow(QFrame.Shadow.Plain)
        self.storage_summary_card_layout = QVBoxLayout(self.storage_summary_card)
        self.storage_summary_card_layout.setSpacing(8)
        self.storage_summary_card_layout.setObjectName(u"storage_summary_card_layout")
        self.storage_summary_card_layout.setContentsMargins(12, 12, 12, 12)
        self.storage_summary_card_title = QLabel(self.storage_summary_card)
        self.storage_summary_card_title.setObjectName(u"storage_summary_card_title")
        self.storage_summary_card_title.setMaximumSize(QSize(16777215, 20))
        self.storage_summary_card_title.setFont(font8)
        self.storage_summary_card_title.setWordWrap(True)

        self.storage_summary_card_layout.addWidget(self.storage_summary_card_title)

        self.frame2 = QFrame(self.storage_summary_card)
        self.frame2.setObjectName(u"frame2")
        self.frame2.setMaximumSize(QSize(16777215, 900))
        self.frame2.setFrameShadow(QFrame.Shadow.Plain)
        self.storage_summary_card_grid = QGridLayout(self.frame2)
        self.storage_summary_card_grid.setObjectName(u"storage_summary_card_grid")
        self.disk_space_label = QLabel(self.frame2)
        self.disk_space_label.setObjectName(u"disk_space_label")
        self.disk_space_label.setMinimumSize(QSize(82, 18))
        self.disk_space_label.setFont(font12)
        self.disk_space_label.setWordWrap(True)

        self.storage_summary_card_grid.addWidget(self.disk_space_label, 0, 0, 1, 1)

        self.disk_space_value = QLabel(self.frame2)
        self.disk_space_value.setObjectName(u"disk_space_value")
        self.disk_space_value.setFont(font11)
        self.disk_space_value.setWordWrap(False)

        self.storage_summary_card_grid.addWidget(self.disk_space_value, 0, 1, 1, 1)

        self.active_alerts_label = QLabel(self.frame2)
        self.active_alerts_label.setObjectName(u"active_alerts_label")
        self.active_alerts_label.setMinimumSize(QSize(82, 18))
        self.active_alerts_label.setFont(font12)
        self.active_alerts_label.setWordWrap(True)

        self.storage_summary_card_grid.addWidget(self.active_alerts_label, 1, 0, 1, 1)

        self.active_alerts_value = QLabel(self.frame2)
        self.active_alerts_value.setObjectName(u"active_alerts_value")
        self.active_alerts_value.setFont(font11)
        self.active_alerts_value.setWordWrap(True)

        self.storage_summary_card_grid.addWidget(self.active_alerts_value, 1, 1, 1, 1)


        self.storage_summary_card_layout.addWidget(self.frame2)


        self.verticalLayout_25.addWidget(self.storage_summary_card)


        self.gridLayout_6.addWidget(self.frame_6, 0, 0, 1, 1)

        self.dashboard_system_profile = QFrame(self.widget)
        self.dashboard_system_profile.setObjectName(u"dashboard_system_profile")
        self.dashboard_system_profile.setMaximumSize(QSize(800, 16777215))
        self.dashboard_system_profile.setFrameShape(QFrame.Shape.Box)
        self.dashboard_system_profile.setFrameShadow(QFrame.Shadow.Plain)
        self.verticalLayout_21 = QVBoxLayout(self.dashboard_system_profile)
        self.verticalLayout_21.setSpacing(0)
        self.verticalLayout_21.setObjectName(u"verticalLayout_21")
        self.verticalLayout_21.setContentsMargins(12, 12, 12, 12)
        self.hardware_profile_title = QLabel(self.dashboard_system_profile)
        self.hardware_profile_title.setObjectName(u"hardware_profile_title")
        self.hardware_profile_title.setMaximumSize(QSize(16777215, 20))
        self.hardware_profile_title.setFont(font8)

        self.verticalLayout_21.addWidget(self.hardware_profile_title)

        self.hardware_profile_frame = QFrame(self.dashboard_system_profile)
        self.hardware_profile_frame.setObjectName(u"hardware_profile_frame")
        self.hardware_profile_frame_layout = QVBoxLayout(self.hardware_profile_frame)
        self.hardware_profile_frame_layout.setSpacing(8)
        self.hardware_profile_frame_layout.setObjectName(u"hardware_profile_frame_layout")
        self.hardware_profile_frame_layout.setContentsMargins(12, 12, 12, 12)
        self.frame3 = QFrame(self.hardware_profile_frame)
        self.frame3.setObjectName(u"frame3")
        self.hardware_profile_form = QFormLayout(self.frame3)
        self.hardware_profile_form.setObjectName(u"hardware_profile_form")
        self.hardware_profile_form.setHorizontalSpacing(15)
        self.cpu_profile_value_label = QLabel(self.frame3)
        self.cpu_profile_value_label.setObjectName(u"cpu_profile_value_label")
        self.cpu_profile_value_label.setFont(font8)

        self.hardware_profile_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.cpu_profile_value_label)

        self.cpu_profile_value = QLabel(self.frame3)
        self.cpu_profile_value.setObjectName(u"cpu_profile_value")
        font13 = QFont()
        font13.setPointSize(12)
        font13.setBold(False)
        self.cpu_profile_value.setFont(font13)

        self.hardware_profile_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.cpu_profile_value)

        self.gpu_profile_value_label = QLabel(self.frame3)
        self.gpu_profile_value_label.setObjectName(u"gpu_profile_value_label")
        self.gpu_profile_value_label.setFont(font8)

        self.hardware_profile_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.gpu_profile_value_label)

        self.gpu_profile_value = QLabel(self.frame3)
        self.gpu_profile_value.setObjectName(u"gpu_profile_value")
        self.gpu_profile_value.setFont(font13)

        self.hardware_profile_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.gpu_profile_value)

        self.ram_profile_value_label = QLabel(self.frame3)
        self.ram_profile_value_label.setObjectName(u"ram_profile_value_label")
        self.ram_profile_value_label.setFont(font8)

        self.hardware_profile_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.ram_profile_value_label)

        self.ram_profile_value = QLabel(self.frame3)
        self.ram_profile_value.setObjectName(u"ram_profile_value")
        self.ram_profile_value.setFont(font13)

        self.hardware_profile_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.ram_profile_value)

        self.disk_profile_value_label = QLabel(self.frame3)
        self.disk_profile_value_label.setObjectName(u"disk_profile_value_label")
        self.disk_profile_value_label.setFont(font8)

        self.hardware_profile_form.setWidget(3, QFormLayout.ItemRole.LabelRole, self.disk_profile_value_label)

        self.disk_profile_value = QLabel(self.frame3)
        self.disk_profile_value.setObjectName(u"disk_profile_value")
        self.disk_profile_value.setFont(font13)

        self.hardware_profile_form.setWidget(3, QFormLayout.ItemRole.FieldRole, self.disk_profile_value)

        self.motherboard_label = QLabel(self.frame3)
        self.motherboard_label.setObjectName(u"motherboard_label")
        self.motherboard_label.setFont(font8)

        self.hardware_profile_form.setWidget(4, QFormLayout.ItemRole.LabelRole, self.motherboard_label)

        self.motherboard_value = QLabel(self.frame3)
        self.motherboard_value.setObjectName(u"motherboard_value")
        self.motherboard_value.setFont(font13)

        self.hardware_profile_form.setWidget(4, QFormLayout.ItemRole.FieldRole, self.motherboard_value)


        self.hardware_profile_frame_layout.addWidget(self.frame3)


        self.verticalLayout_21.addWidget(self.hardware_profile_frame)


        self.gridLayout_6.addWidget(self.dashboard_system_profile, 0, 1, 1, 1)


        self.dashboard_content_layout.addWidget(self.widget)

        self.dashboard_main_layout = QHBoxLayout()
        self.dashboard_main_layout.setSpacing(12)
        self.dashboard_main_layout.setObjectName(u"dashboard_main_layout")
        self.widget1 = QWidget(self.dashboard_content)
        self.widget1.setObjectName(u"widget1")
        self.widget1.setMaximumSize(QSize(500, 16777215))
        self.dashboard_left_col = QVBoxLayout(self.widget1)
        self.dashboard_left_col.setSpacing(12)
        self.dashboard_left_col.setObjectName(u"dashboard_left_col")
        self.dashboard_alerts_frame = QFrame(self.widget1)
        self.dashboard_alerts_frame.setObjectName(u"dashboard_alerts_frame")
        self.dashboard_alerts_frame.setMaximumSize(QSize(500, 220))
        self.dashboard_alerts_frame.setFrameShape(QFrame.Shape.Box)
        self.dashboard_alerts_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_recommendations_layout = QVBoxLayout(self.dashboard_alerts_frame)
        self.dashboard_recommendations_layout.setSpacing(8)
        self.dashboard_recommendations_layout.setObjectName(u"dashboard_recommendations_layout")
        self.dashboard_recommendations_layout.setContentsMargins(12, 12, 12, 12)
        self.dashboard_alerts_title = QLabel(self.dashboard_alerts_frame)
        self.dashboard_alerts_title.setObjectName(u"dashboard_alerts_title")
        self.dashboard_alerts_title.setFont(font8)
        self.dashboard_alerts_title.setWordWrap(True)

        self.dashboard_recommendations_layout.addWidget(self.dashboard_alerts_title)

        self.dashboard_alerts_list = QListWidget(self.dashboard_alerts_frame)
        QListWidgetItem(self.dashboard_alerts_list)
        QListWidgetItem(self.dashboard_alerts_list)
        QListWidgetItem(self.dashboard_alerts_list)
        QListWidgetItem(self.dashboard_alerts_list)
        self.dashboard_alerts_list.setObjectName(u"dashboard_alerts_list")
        self.dashboard_alerts_list.setFont(font13)
        self.dashboard_alerts_list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.dashboard_alerts_list.setAlternatingRowColors(True)
        self.dashboard_alerts_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.dashboard_alerts_list.setWordWrap(True)

        self.dashboard_recommendations_layout.addWidget(self.dashboard_alerts_list)


        self.dashboard_left_col.addWidget(self.dashboard_alerts_frame)

        self.system_health_breakdown_frame = QFrame(self.widget1)
        self.system_health_breakdown_frame.setObjectName(u"system_health_breakdown_frame")
        self.system_health_breakdown_frame.setMaximumSize(QSize(500, 220))
        self.system_health_breakdown_frame.setFrameShape(QFrame.Shape.Box)
        self.system_health_breakdown_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.system_health_breakdown_layout = QVBoxLayout(self.system_health_breakdown_frame)
        self.system_health_breakdown_layout.setSpacing(8)
        self.system_health_breakdown_layout.setObjectName(u"system_health_breakdown_layout")
        self.system_health_breakdown_layout.setContentsMargins(12, 12, 12, 12)
        self.system_health_breakdown_title = QLabel(self.system_health_breakdown_frame)
        self.system_health_breakdown_title.setObjectName(u"system_health_breakdown_title")
        self.system_health_breakdown_title.setFont(font8)
        self.system_health_breakdown_title.setWordWrap(True)

        self.system_health_breakdown_layout.addWidget(self.system_health_breakdown_title)

        self.system_health_breakdown_list = QListWidget(self.system_health_breakdown_frame)
        QListWidgetItem(self.system_health_breakdown_list)
        QListWidgetItem(self.system_health_breakdown_list)
        QListWidgetItem(self.system_health_breakdown_list)
        QListWidgetItem(self.system_health_breakdown_list)
        self.system_health_breakdown_list.setObjectName(u"system_health_breakdown_list")
        self.system_health_breakdown_list.setFont(font13)
        self.system_health_breakdown_list.setAlternatingRowColors(True)
        self.system_health_breakdown_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.system_health_breakdown_list.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)

        self.system_health_breakdown_layout.addWidget(self.system_health_breakdown_list)


        self.dashboard_left_col.addWidget(self.system_health_breakdown_frame)


        self.dashboard_main_layout.addWidget(self.widget1, 0, Qt.AlignmentFlag.AlignTop)

        self.dashboard_trend_summary_frame = QFrame(self.dashboard_content)
        self.dashboard_trend_summary_frame.setObjectName(u"dashboard_trend_summary_frame")
        self.dashboard_trend_summary_frame.setMaximumSize(QSize(16777215, 500))
        self.dashboard_trend_summary_frame.setFrameShape(QFrame.Shape.Box)
        self.dashboard_trend_summary_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_trend_summary_layout = QVBoxLayout(self.dashboard_trend_summary_frame)
        self.dashboard_trend_summary_layout.setSpacing(8)
        self.dashboard_trend_summary_layout.setObjectName(u"dashboard_trend_summary_layout")
        self.dashboard_trend_summary_layout.setContentsMargins(12, 12, 12, 12)
        self.dashboard_trend_summary_title = QLabel(self.dashboard_trend_summary_frame)
        self.dashboard_trend_summary_title.setObjectName(u"dashboard_trend_summary_title")
        self.dashboard_trend_summary_title.setFont(font8)
        self.dashboard_trend_summary_title.setWordWrap(True)

        self.dashboard_trend_summary_layout.addWidget(self.dashboard_trend_summary_title)

        self.dashboard_trend_summary_text = QLabel(self.dashboard_trend_summary_frame)
        self.dashboard_trend_summary_text.setObjectName(u"dashboard_trend_summary_text")
        self.dashboard_trend_summary_text.setFont(font11)
        self.dashboard_trend_summary_text.setWordWrap(True)

        self.dashboard_trend_summary_layout.addWidget(self.dashboard_trend_summary_text)

        self.show_boxes = QFrame(self.dashboard_trend_summary_frame)
        self.show_boxes.setObjectName(u"show_boxes")
        self.show_boxes.setMaximumSize(QSize(135, 60))
        self.show_boxes.setFrameShape(QFrame.Shape.StyledPanel)
        self.show_boxes.setFrameShadow(QFrame.Shadow.Plain)
        self.gridLayout_4 = QGridLayout(self.show_boxes)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.show_cpu = QCheckBox(self.show_boxes)
        self.show_cpu.setObjectName(u"show_cpu")
        self.show_cpu.setMaximumSize(QSize(58, 16777215))
        self.show_cpu.setFont(font)

        self.gridLayout_4.addWidget(self.show_cpu, 0, 0, 1, 2)

        self.show_gpu = QCheckBox(self.show_boxes)
        self.show_gpu.setObjectName(u"show_gpu")

        self.gridLayout_4.addWidget(self.show_gpu, 0, 2, 1, 1)

        self.show_disk = QCheckBox(self.show_boxes)
        self.show_disk.setObjectName(u"show_disk")

        self.gridLayout_4.addWidget(self.show_disk, 1, 2, 1, 1)

        self.show_ram = QCheckBox(self.show_boxes)
        self.show_ram.setObjectName(u"show_ram")

        self.gridLayout_4.addWidget(self.show_ram, 1, 0, 1, 1)


        self.dashboard_trend_summary_layout.addWidget(self.show_boxes)

        self.dashboard_trend_chart_container = QFrame(self.dashboard_trend_summary_frame)
        self.dashboard_trend_chart_container.setObjectName(u"dashboard_trend_chart_container")
        self.dashboard_trend_chart_container.setMinimumSize(QSize(0, 280))
        self.dashboard_trend_chart_container.setFrameShape(QFrame.Shape.StyledPanel)
        self.dashboard_trend_chart_container.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_trend_chart_container_layout = QVBoxLayout(self.dashboard_trend_chart_container)
        self.dashboard_trend_chart_container_layout.setObjectName(u"dashboard_trend_chart_container_layout")
        self.dashboard_trend_chart_container_layout.setContentsMargins(0, 0, 0, 0)
        self.dashboard_trend_chart_placeholder = QLabel(self.dashboard_trend_chart_container)
        self.dashboard_trend_chart_placeholder.setObjectName(u"dashboard_trend_chart_placeholder")
        font14 = QFont()
        font14.setPointSize(11)
        font14.setBold(False)
        font14.setItalic(True)
        self.dashboard_trend_chart_placeholder.setFont(font14)
        self.dashboard_trend_chart_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.dashboard_trend_chart_container_layout.addWidget(self.dashboard_trend_chart_placeholder)


        self.dashboard_trend_summary_layout.addWidget(self.dashboard_trend_chart_container)


        self.dashboard_main_layout.addWidget(self.dashboard_trend_summary_frame)


        self.dashboard_content_layout.addLayout(self.dashboard_main_layout)

        self.dashboard_bottom_spacer = QSpacerItem(17, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.dashboard_content_layout.addItem(self.dashboard_bottom_spacer)

        self.dashboard_scroll.setWidget(self.dashboard_content)

        self.home_layout.addWidget(self.dashboard_scroll)

        self.stacked_widget.addWidget(self.dash_page)
        self.monitoring_page = QWidget()
        self.monitoring_page.setObjectName(u"monitoring_page")
        self.monitoring_page.setEnabled(True)
        self.monitoring_page.setAutoFillBackground(False)
        self.stats_layout = QVBoxLayout(self.monitoring_page)
        self.stats_layout.setSpacing(5)
        self.stats_layout.setObjectName(u"stats_layout")
        self.stats_layout.setContentsMargins(12, 12, 12, 12)
        self.monitoring_scroll = QScrollArea(self.monitoring_page)
        self.monitoring_scroll.setObjectName(u"monitoring_scroll")
        self.monitoring_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.monitoring_scroll.setWidgetResizable(True)
        self.monitoring_content = QWidget()
        self.monitoring_content.setObjectName(u"monitoring_content")
        self.monitoring_content.setGeometry(QRect(0, 0, 755, 788))
        sizePolicy.setHeightForWidth(self.monitoring_content.sizePolicy().hasHeightForWidth())
        self.monitoring_content.setSizePolicy(sizePolicy)
        self.verticalLayout_11 = QVBoxLayout(self.monitoring_content)
        self.verticalLayout_11.setSpacing(0)
        self.verticalLayout_11.setObjectName(u"verticalLayout_11")
        self.verticalLayout_11.setContentsMargins(6, 6, 6, 6)
        self.monitoring_title = QLabel(self.monitoring_content)
        self.monitoring_title.setObjectName(u"monitoring_title")
        self.monitoring_title.setMaximumSize(QSize(16777215, 55))
        font15 = QFont()
        font15.setPointSize(24)
        font15.setBold(True)
        self.monitoring_title.setFont(font15)

        self.verticalLayout_11.addWidget(self.monitoring_title)

        self.monitoring_subtitle = QLabel(self.monitoring_content)
        self.monitoring_subtitle.setObjectName(u"monitoring_subtitle")
        self.monitoring_subtitle.setMaximumSize(QSize(1001, 18))
        self.monitoring_subtitle.setFont(font7)

        self.verticalLayout_11.addWidget(self.monitoring_subtitle)

        self.frame_3 = QFrame(self.monitoring_content)
        self.frame_3.setObjectName(u"frame_3")
        self.horizontalLayout_11 = QHBoxLayout(self.frame_3)
        self.horizontalLayout_11.setSpacing(25)
        self.horizontalLayout_11.setObjectName(u"horizontalLayout_11")
        self.cpu_frame = QFrame(self.frame_3)
        self.cpu_frame.setObjectName(u"cpu_frame")
        sizePolicy3 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy3.setHorizontalStretch(0)
        sizePolicy3.setVerticalStretch(0)
        sizePolicy3.setHeightForWidth(self.cpu_frame.sizePolicy().hasHeightForWidth())
        self.cpu_frame.setSizePolicy(sizePolicy3)
        self.cpu_frame.setMinimumSize(QSize(350, 250))
        self.cpu_frame.setFont(font)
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
        font16 = QFont()
        font16.setPointSize(17)
        font16.setBold(True)
        self.cpu_label.setFont(font16)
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
        self.horizontalSpacer = QSpacerItem(45, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_4.addItem(self.horizontalSpacer)

        self.cpu_load_bar = QProgressBar(self.cpu_frame)
        self.cpu_load_bar.setObjectName(u"cpu_load_bar")
        self.cpu_load_bar.setMinimumSize(QSize(180, 180))
        self.cpu_load_bar.setMaximumSize(QSize(100, 350))
        self.cpu_load_bar.setBaseSize(QSize(0, 0))
        self.cpu_load_bar.setFont(font1)
        self.cpu_load_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cpu_load_bar.setTextVisible(False)
        self.cpu_load_bar.setOrientation(Qt.Orientation.Vertical)

        self.horizontalLayout_4.addWidget(self.cpu_load_bar, 0, Qt.AlignmentFlag.AlignHCenter|Qt.AlignmentFlag.AlignVCenter)


        self.horizontalLayout_5.addLayout(self.horizontalLayout_4)

        self.horizontalSpacer_3 = QSpacerItem(25, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_5.addItem(self.horizontalSpacer_3)

        self.frame4 = QFrame(self.cpu_frame)
        self.frame4.setObjectName(u"frame4")
        self.frame4.setMinimumSize(QSize(0, 0))
        self.frame4.setFrameShape(QFrame.Shape.NoFrame)
        self.frame4.setFrameShadow(QFrame.Shadow.Plain)
        self.frame4.setLineWidth(0)
        self.verticalLayout_6 = QVBoxLayout(self.frame4)
        self.verticalLayout_6.setSpacing(15)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.verticalLayout_6.setContentsMargins(3, 3, 3, 3)
        self.verticalLayout_3 = QVBoxLayout()
        self.verticalLayout_3.setSpacing(2)
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.verticalLayout_3.setContentsMargins(-1, -1, -1, 0)
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.cpu_temp_label = QLabel(self.frame4)
        self.cpu_temp_label.setObjectName(u"cpu_temp_label")
        self.cpu_temp_label.setMaximumSize(QSize(16777215, 35))
        font17 = QFont()
        font17.setPointSize(13)
        font17.setBold(False)
        self.cpu_temp_label.setFont(font17)
        self.cpu_temp_label.setScaledContents(True)
        self.cpu_temp_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_temp_label.setWordWrap(False)
        self.cpu_temp_label.setMargin(1)

        self.horizontalLayout.addWidget(self.cpu_temp_label, 0, Qt.AlignmentFlag.AlignTop)

        self.cpu_temp_value = QLabel(self.frame4)
        self.cpu_temp_value.setObjectName(u"cpu_temp_value")
        self.cpu_temp_value.setMaximumSize(QSize(16777215, 35))
        self.cpu_temp_value.setFont(font17)
        self.cpu_temp_value.setScaledContents(True)
        self.cpu_temp_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_temp_value.setWordWrap(False)
        self.cpu_temp_value.setMargin(1)

        self.horizontalLayout.addWidget(self.cpu_temp_value)


        self.verticalLayout_3.addLayout(self.horizontalLayout)

        self.cpu_temp_bar = QProgressBar(self.frame4)
        self.cpu_temp_bar.setObjectName(u"cpu_temp_bar")
        self.cpu_temp_bar.setMinimumSize(QSize(0, 0))
        self.cpu_temp_bar.setMaximumSize(QSize(500, 35))
        font18 = QFont()
        font18.setPointSize(8)
        font18.setBold(False)
        font18.setItalic(False)
        self.cpu_temp_bar.setFont(font18)
        self.cpu_temp_bar.setMaximum(100)
        self.cpu_temp_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.cpu_temp_bar.setTextVisible(False)
        self.cpu_temp_bar.setInvertedAppearance(False)

        self.verticalLayout_3.addWidget(self.cpu_temp_bar)


        self.verticalLayout_6.addLayout(self.verticalLayout_3)

        self.verticalLayout_4 = QVBoxLayout()
        self.verticalLayout_4.setSpacing(2)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.verticalLayout_4.setContentsMargins(-1, -1, -1, 0)
        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.cpu_fan_label = QLabel(self.frame4)
        self.cpu_fan_label.setObjectName(u"cpu_fan_label")
        self.cpu_fan_label.setMaximumSize(QSize(16777215, 555))
        self.cpu_fan_label.setFont(font17)
        self.cpu_fan_label.setScaledContents(True)
        self.cpu_fan_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_fan_label.setWordWrap(False)
        self.cpu_fan_label.setMargin(1)

        self.horizontalLayout_2.addWidget(self.cpu_fan_label)

        self.cpu_fan_value = QLabel(self.frame4)
        self.cpu_fan_value.setObjectName(u"cpu_fan_value")
        self.cpu_fan_value.setMaximumSize(QSize(16777215, 35))
        self.cpu_fan_value.setFont(font17)
        self.cpu_fan_value.setScaledContents(True)
        self.cpu_fan_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_fan_value.setWordWrap(False)
        self.cpu_fan_value.setMargin(1)

        self.horizontalLayout_2.addWidget(self.cpu_fan_value)


        self.verticalLayout_4.addLayout(self.horizontalLayout_2)

        self.cpu_fan_bar = QProgressBar(self.frame4)
        self.cpu_fan_bar.setObjectName(u"cpu_fan_bar")
        self.cpu_fan_bar.setMaximumSize(QSize(500, 35))
        self.cpu_fan_bar.setFont(font18)
        self.cpu_fan_bar.setAutoFillBackground(False)
        self.cpu_fan_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.cpu_fan_bar.setTextVisible(False)

        self.verticalLayout_4.addWidget(self.cpu_fan_bar)


        self.verticalLayout_6.addLayout(self.verticalLayout_4)

        self.verticalLayout_5 = QVBoxLayout()
        self.verticalLayout_5.setSpacing(2)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.verticalLayout_5.setContentsMargins(-1, -1, -1, 0)
        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.cpu_clock_label = QLabel(self.frame4)
        self.cpu_clock_label.setObjectName(u"cpu_clock_label")
        self.cpu_clock_label.setMaximumSize(QSize(16777215, 35))
        self.cpu_clock_label.setFont(font17)
        self.cpu_clock_label.setLineWidth(0)
        self.cpu_clock_label.setScaledContents(True)
        self.cpu_clock_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_clock_label.setWordWrap(False)
        self.cpu_clock_label.setMargin(1)

        self.horizontalLayout_3.addWidget(self.cpu_clock_label)

        self.cpu_clock_value = QLabel(self.frame4)
        self.cpu_clock_value.setObjectName(u"cpu_clock_value")
        self.cpu_clock_value.setMaximumSize(QSize(16777215, 35))
        self.cpu_clock_value.setFont(font17)
        self.cpu_clock_value.setLineWidth(0)
        self.cpu_clock_value.setScaledContents(True)
        self.cpu_clock_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.cpu_clock_value.setWordWrap(False)
        self.cpu_clock_value.setMargin(1)

        self.horizontalLayout_3.addWidget(self.cpu_clock_value)


        self.verticalLayout_5.addLayout(self.horizontalLayout_3)

        self.cpu_clock_bar = QProgressBar(self.frame4)
        self.cpu_clock_bar.setObjectName(u"cpu_clock_bar")
        self.cpu_clock_bar.setMaximumSize(QSize(500, 35))
        self.cpu_clock_bar.setFont(font18)
        self.cpu_clock_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.cpu_clock_bar.setTextVisible(False)

        self.verticalLayout_5.addWidget(self.cpu_clock_bar)


        self.verticalLayout_6.addLayout(self.verticalLayout_5)


        self.horizontalLayout_5.addWidget(self.frame4)


        self.gridLayout.addLayout(self.horizontalLayout_5, 2, 0, 1, 2)

        self.line_3 = QFrame(self.cpu_frame)
        self.line_3.setObjectName(u"line_3")
        sizePolicy4 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        sizePolicy4.setHorizontalStretch(1)
        sizePolicy4.setVerticalStretch(0)
        sizePolicy4.setHeightForWidth(self.line_3.sizePolicy().hasHeightForWidth())
        self.line_3.setSizePolicy(sizePolicy4)
        font19 = QFont()
        font19.setPointSize(5)
        font19.setBold(False)
        self.line_3.setFont(font19)
        self.line_3.setFrameShadow(QFrame.Shadow.Plain)
        self.line_3.setLineWidth(1)
        self.line_3.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout.addWidget(self.line_3, 1, 0, 1, 1)


        self.horizontalLayout_11.addWidget(self.cpu_frame)

        self.gpu_frame = QFrame(self.frame_3)
        self.gpu_frame.setObjectName(u"gpu_frame")
        sizePolicy3.setHeightForWidth(self.gpu_frame.sizePolicy().hasHeightForWidth())
        self.gpu_frame.setSizePolicy(sizePolicy3)
        self.gpu_frame.setMinimumSize(QSize(350, 250))
        self.gpu_frame.setFont(font)
        self.gpu_frame.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.gpu_frame.setMouseTracking(True)
        self.gpu_frame.setAutoFillBackground(True)
        self.gpu_frame.setFrameShape(QFrame.Shape.Box)
        self.gpu_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.gridLayout_2 = QGridLayout(self.gpu_frame)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setHorizontalSpacing(7)
        self.gridLayout_2.setContentsMargins(7, 7, 5, 15)
        self.line_4 = QFrame(self.gpu_frame)
        self.line_4.setObjectName(u"line_4")
        sizePolicy4.setHeightForWidth(self.line_4.sizePolicy().hasHeightForWidth())
        self.line_4.setSizePolicy(sizePolicy4)
        self.line_4.setFont(font19)
        self.line_4.setFrameShadow(QFrame.Shadow.Plain)
        self.line_4.setLineWidth(1)
        self.line_4.setFrameShape(QFrame.Shape.HLine)

        self.gridLayout_2.addWidget(self.line_4, 1, 0, 1, 1)

        self.gpu_label = QLabel(self.gpu_frame)
        self.gpu_label.setObjectName(u"gpu_label")
        self.gpu_label.setMinimumSize(QSize(15, 0))
        self.gpu_label.setMaximumSize(QSize(255, 35))
        self.gpu_label.setBaseSize(QSize(155, 15))
        self.gpu_label.setFont(font16)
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
        self.horizontalSpacer_2 = QSpacerItem(45, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_7.addItem(self.horizontalSpacer_2)

        self.gpu_load_bar = QProgressBar(self.gpu_frame)
        self.gpu_load_bar.setObjectName(u"gpu_load_bar")
        self.gpu_load_bar.setMinimumSize(QSize(180, 180))
        self.gpu_load_bar.setMaximumSize(QSize(100, 350))
        self.gpu_load_bar.setBaseSize(QSize(0, 0))
        self.gpu_load_bar.setFont(font1)
        self.gpu_load_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.gpu_load_bar.setTextVisible(False)
        self.gpu_load_bar.setOrientation(Qt.Orientation.Vertical)

        self.horizontalLayout_7.addWidget(self.gpu_load_bar)


        self.horizontalLayout_6.addLayout(self.horizontalLayout_7)

        self.horizontalSpacer_4 = QSpacerItem(25, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_6.addItem(self.horizontalSpacer_4)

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
        self.verticalLayout_8.setSpacing(2)
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.verticalLayout_8.setContentsMargins(-1, -1, -1, 0)
        self.horizontalLayout_8 = QHBoxLayout()
        self.horizontalLayout_8.setObjectName(u"horizontalLayout_8")
        self.gpu_temp_label = QLabel(self.frame_2)
        self.gpu_temp_label.setObjectName(u"gpu_temp_label")
        self.gpu_temp_label.setMaximumSize(QSize(16777215, 35))
        self.gpu_temp_label.setFont(font17)
        self.gpu_temp_label.setScaledContents(True)
        self.gpu_temp_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_temp_label.setWordWrap(False)
        self.gpu_temp_label.setMargin(1)

        self.horizontalLayout_8.addWidget(self.gpu_temp_label, 0, Qt.AlignmentFlag.AlignTop)

        self.gpu_temp_value = QLabel(self.frame_2)
        self.gpu_temp_value.setObjectName(u"gpu_temp_value")
        self.gpu_temp_value.setMaximumSize(QSize(16777215, 35))
        self.gpu_temp_value.setFont(font17)
        self.gpu_temp_value.setScaledContents(True)
        self.gpu_temp_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_temp_value.setWordWrap(False)
        self.gpu_temp_value.setMargin(1)

        self.horizontalLayout_8.addWidget(self.gpu_temp_value)


        self.verticalLayout_8.addLayout(self.horizontalLayout_8)

        self.gpu_temp_bar = QProgressBar(self.frame_2)
        self.gpu_temp_bar.setObjectName(u"gpu_temp_bar")
        self.gpu_temp_bar.setMinimumSize(QSize(0, 0))
        self.gpu_temp_bar.setMaximumSize(QSize(500, 35))
        self.gpu_temp_bar.setFont(font18)
        self.gpu_temp_bar.setMaximum(100)
        self.gpu_temp_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.gpu_temp_bar.setTextVisible(False)
        self.gpu_temp_bar.setInvertedAppearance(False)

        self.verticalLayout_8.addWidget(self.gpu_temp_bar)


        self.verticalLayout_7.addLayout(self.verticalLayout_8)

        self.verticalLayout_9 = QVBoxLayout()
        self.verticalLayout_9.setSpacing(2)
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.verticalLayout_9.setContentsMargins(-1, -1, -1, 0)
        self.horizontalLayout_9 = QHBoxLayout()
        self.horizontalLayout_9.setObjectName(u"horizontalLayout_9")
        self.gpu_fan_label = QLabel(self.frame_2)
        self.gpu_fan_label.setObjectName(u"gpu_fan_label")
        self.gpu_fan_label.setMaximumSize(QSize(16777215, 555))
        self.gpu_fan_label.setFont(font17)
        self.gpu_fan_label.setScaledContents(True)
        self.gpu_fan_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_fan_label.setWordWrap(False)
        self.gpu_fan_label.setMargin(1)

        self.horizontalLayout_9.addWidget(self.gpu_fan_label)

        self.gpu_fan_value = QLabel(self.frame_2)
        self.gpu_fan_value.setObjectName(u"gpu_fan_value")
        self.gpu_fan_value.setMaximumSize(QSize(16777215, 35))
        self.gpu_fan_value.setFont(font17)
        self.gpu_fan_value.setScaledContents(True)
        self.gpu_fan_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_fan_value.setWordWrap(False)
        self.gpu_fan_value.setMargin(1)

        self.horizontalLayout_9.addWidget(self.gpu_fan_value, 0, Qt.AlignmentFlag.AlignTop)


        self.verticalLayout_9.addLayout(self.horizontalLayout_9)

        self.gpu_fan_bar = QProgressBar(self.frame_2)
        self.gpu_fan_bar.setObjectName(u"gpu_fan_bar")
        self.gpu_fan_bar.setMaximumSize(QSize(500, 35))
        self.gpu_fan_bar.setFont(font18)
        self.gpu_fan_bar.setAutoFillBackground(False)
        self.gpu_fan_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.gpu_fan_bar.setTextVisible(False)

        self.verticalLayout_9.addWidget(self.gpu_fan_bar)


        self.verticalLayout_7.addLayout(self.verticalLayout_9)

        self.verticalLayout_10 = QVBoxLayout()
        self.verticalLayout_10.setSpacing(2)
        self.verticalLayout_10.setObjectName(u"verticalLayout_10")
        self.verticalLayout_10.setContentsMargins(-1, -1, -1, 0)
        self.horizontalLayout_10 = QHBoxLayout()
        self.horizontalLayout_10.setObjectName(u"horizontalLayout_10")
        self.gpu_clock_label = QLabel(self.frame_2)
        self.gpu_clock_label.setObjectName(u"gpu_clock_label")
        self.gpu_clock_label.setMaximumSize(QSize(16777215, 35))
        self.gpu_clock_label.setFont(font17)
        self.gpu_clock_label.setLineWidth(0)
        self.gpu_clock_label.setScaledContents(True)
        self.gpu_clock_label.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_clock_label.setWordWrap(False)
        self.gpu_clock_label.setMargin(1)

        self.horizontalLayout_10.addWidget(self.gpu_clock_label)

        self.gpu_clock_value = QLabel(self.frame_2)
        self.gpu_clock_value.setObjectName(u"gpu_clock_value")
        self.gpu_clock_value.setMaximumSize(QSize(16777215, 35))
        self.gpu_clock_value.setFont(font17)
        self.gpu_clock_value.setLineWidth(0)
        self.gpu_clock_value.setScaledContents(True)
        self.gpu_clock_value.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)
        self.gpu_clock_value.setWordWrap(False)
        self.gpu_clock_value.setMargin(1)

        self.horizontalLayout_10.addWidget(self.gpu_clock_value)


        self.verticalLayout_10.addLayout(self.horizontalLayout_10)

        self.gpu_clock_bar = QProgressBar(self.frame_2)
        self.gpu_clock_bar.setObjectName(u"gpu_clock_bar")
        self.gpu_clock_bar.setMaximumSize(QSize(500, 35))
        self.gpu_clock_bar.setFont(font18)
        self.gpu_clock_bar.setAlignment(Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft)
        self.gpu_clock_bar.setTextVisible(False)

        self.verticalLayout_10.addWidget(self.gpu_clock_bar)


        self.verticalLayout_7.addLayout(self.verticalLayout_10)


        self.horizontalLayout_6.addWidget(self.frame_2)


        self.gridLayout_2.addLayout(self.horizontalLayout_6, 2, 0, 1, 2)


        self.horizontalLayout_11.addWidget(self.gpu_frame)


        self.verticalLayout_11.addWidget(self.frame_3, 0, Qt.AlignmentFlag.AlignTop)

        self.frame_4 = QFrame(self.monitoring_content)
        self.frame_4.setObjectName(u"frame_4")
        self.stats_row_2 = QHBoxLayout(self.frame_4)
        self.stats_row_2.setSpacing(25)
        self.stats_row_2.setObjectName(u"stats_row_2")
        self.ram_frame = QFrame(self.frame_4)
        self.ram_frame.setObjectName(u"ram_frame")
        sizePolicy3.setHeightForWidth(self.ram_frame.sizePolicy().hasHeightForWidth())
        self.ram_frame.setSizePolicy(sizePolicy3)
        self.ram_frame.setMinimumSize(QSize(350, 150))
        self.ram_frame.setMaximumSize(QSize(16777215, 170))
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
        font20 = QFont()
        font20.setPointSize(19)
        font20.setBold(True)
        self.ram_label.setFont(font20)
        self.ram_label.setTextFormat(Qt.TextFormat.AutoText)
        self.ram_label.setScaledContents(True)
        self.ram_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)

        self.verticalLayout_2.addWidget(self.ram_label, 0, Qt.AlignmentFlag.AlignTop)

        self.ram_bar = QProgressBar(self.ram_frame)
        self.ram_bar.setObjectName(u"ram_bar")
        self.ram_bar.setMaximumSize(QSize(500, 35))
        self.ram_bar.setFont(font1)

        self.verticalLayout_2.addWidget(self.ram_bar)

        self.verticalLayout_34 = QVBoxLayout()
        self.verticalLayout_34.setObjectName(u"verticalLayout_34")
        self.ram_gb_free = QLabel(self.ram_frame)
        self.ram_gb_free.setObjectName(u"ram_gb_free")
        self.ram_gb_free.setMaximumSize(QSize(16777215, 35))
        self.ram_gb_free.setFont(font17)
        self.ram_gb_free.setLineWidth(0)
        self.ram_gb_free.setScaledContents(True)
        self.ram_gb_free.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.ram_gb_free.setWordWrap(False)
        self.ram_gb_free.setMargin(1)

        self.verticalLayout_34.addWidget(self.ram_gb_free)


        self.verticalLayout_2.addLayout(self.verticalLayout_34)


        self.stats_row_2.addWidget(self.ram_frame)

        self.disk_frame = QFrame(self.frame_4)
        self.disk_frame.setObjectName(u"disk_frame")
        sizePolicy3.setHeightForWidth(self.disk_frame.sizePolicy().hasHeightForWidth())
        self.disk_frame.setSizePolicy(sizePolicy3)
        self.disk_frame.setMinimumSize(QSize(350, 150))
        self.disk_frame.setMaximumSize(QSize(16777215, 170))
        self.disk_frame.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.disk_frame.setAutoFillBackground(True)
        self.disk_frame.setFrameShape(QFrame.Shape.Box)
        self.disk_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.verticalLayout_33 = QVBoxLayout(self.disk_frame)
        self.verticalLayout_33.setObjectName(u"verticalLayout_33")
        self.disk_label = QLabel(self.disk_frame)
        self.disk_label.setObjectName(u"disk_label")
        self.disk_label.setMaximumSize(QSize(255, 55))
        self.disk_label.setBaseSize(QSize(55, 100))
        self.disk_label.setFont(font20)
        self.disk_label.setTextFormat(Qt.TextFormat.AutoText)
        self.disk_label.setScaledContents(True)
        self.disk_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)

        self.verticalLayout_33.addWidget(self.disk_label)

        self.disk_bar = QProgressBar(self.disk_frame)
        self.disk_bar.setObjectName(u"disk_bar")
        self.disk_bar.setMaximumSize(QSize(500, 35))
        self.disk_bar.setFont(font1)

        self.verticalLayout_33.addWidget(self.disk_bar)

        self.disk_quick_details = QFrame(self.disk_frame)
        self.disk_quick_details.setObjectName(u"disk_quick_details")
        self.disk_quick_details.setMaximumSize(QSize(350, 16777215))
        self.horizontalLayout_20 = QHBoxLayout(self.disk_quick_details)
        self.horizontalLayout_20.setSpacing(3)
        self.horizontalLayout_20.setObjectName(u"horizontalLayout_20")
        self.read_speed = QLabel(self.disk_quick_details)
        self.read_speed.setObjectName(u"read_speed")
        self.read_speed.setMaximumSize(QSize(16777215, 35))
        self.read_speed.setFont(font17)
        self.read_speed.setLineWidth(0)
        self.read_speed.setScaledContents(True)
        self.read_speed.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.read_speed.setWordWrap(False)
        self.read_speed.setMargin(1)

        self.horizontalLayout_20.addWidget(self.read_speed, 0, Qt.AlignmentFlag.AlignHCenter)

        self.line_13 = QFrame(self.disk_quick_details)
        self.line_13.setObjectName(u"line_13")
        self.line_13.setFrameShape(QFrame.Shape.VLine)
        self.line_13.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_20.addWidget(self.line_13)

        self.write_speed = QLabel(self.disk_quick_details)
        self.write_speed.setObjectName(u"write_speed")
        self.write_speed.setMaximumSize(QSize(16777215, 35))
        self.write_speed.setFont(font17)
        self.write_speed.setLineWidth(0)
        self.write_speed.setScaledContents(True)
        self.write_speed.setAlignment(Qt.AlignmentFlag.AlignJustify|Qt.AlignmentFlag.AlignVCenter)
        self.write_speed.setWordWrap(False)
        self.write_speed.setMargin(1)

        self.horizontalLayout_20.addWidget(self.write_speed, 0, Qt.AlignmentFlag.AlignHCenter)


        self.verticalLayout_33.addWidget(self.disk_quick_details, 0, Qt.AlignmentFlag.AlignLeft)


        self.stats_row_2.addWidget(self.disk_frame)


        self.verticalLayout_11.addWidget(self.frame_4)

        self.vertical_spacer = QSpacerItem(13, 259, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)

        self.verticalLayout_11.addItem(self.vertical_spacer)

        self.monitoring_scroll.setWidget(self.monitoring_content)

        self.stats_layout.addWidget(self.monitoring_scroll)

        self.stacked_widget.addWidget(self.monitoring_page)
        self.cleanup_page = QWidget()
        self.cleanup_page.setObjectName(u"cleanup_page")
        font21 = QFont()
        font21.setPointSize(9)
        font21.setBold(False)
        font21.setItalic(False)
        self.cleanup_page.setFont(font21)
        self.cleanup_layout = QVBoxLayout(self.cleanup_page)
        self.cleanup_layout.setSpacing(5)
        self.cleanup_layout.setObjectName(u"cleanup_layout")
        self.cleanup_layout.setContentsMargins(12, 12, 12, 12)
        self.cleanup_scroll = QScrollArea(self.cleanup_page)
        self.cleanup_scroll.setObjectName(u"cleanup_scroll")
        self.cleanup_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.cleanup_scroll.setWidgetResizable(True)
        self.cleanup_content = QWidget()
        self.cleanup_content.setObjectName(u"cleanup_content")
        self.cleanup_content.setGeometry(QRect(0, 0, 1343, 517))
        self.verticalLayout_12 = QVBoxLayout(self.cleanup_content)
        self.verticalLayout_12.setSpacing(6)
        self.verticalLayout_12.setObjectName(u"verticalLayout_12")
        self.verticalLayout_12.setContentsMargins(6, 6, 6, 6)
        self.cleanup_title = QLabel(self.cleanup_content)
        self.cleanup_title.setObjectName(u"cleanup_title")
        font22 = QFont()
        font22.setPointSize(24)
        font22.setBold(True)
        font22.setItalic(False)
        self.cleanup_title.setFont(font22)
        self.cleanup_title.setWindowOpacity(1.000000000000000)
        self.cleanup_title.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.verticalLayout_12.addWidget(self.cleanup_title)

        self.cleanup_subtitle = QLabel(self.cleanup_content)
        self.cleanup_subtitle.setObjectName(u"cleanup_subtitle")
        font23 = QFont()
        font23.setPointSize(11)
        font23.setBold(False)
        font23.setItalic(False)
        self.cleanup_subtitle.setFont(font23)
        self.cleanup_subtitle.setWordWrap(True)

        self.verticalLayout_12.addWidget(self.cleanup_subtitle)

        self.cleanup_body = QFrame(self.cleanup_content)
        self.cleanup_body.setObjectName(u"cleanup_body")
        self.cleanup_body.setMaximumSize(QSize(1350, 16777215))
        self.cleanup_body.setWindowOpacity(1.000000000000000)
        self.cleanup_body_layout = QHBoxLayout(self.cleanup_body)
        self.cleanup_body_layout.setSpacing(10)
        self.cleanup_body_layout.setObjectName(u"cleanup_body_layout")
        self.cleanup_body_layout.setContentsMargins(1, 1, 1, 1)
        self.cleanup_left_layout = QVBoxLayout()
        self.cleanup_left_layout.setSpacing(5)
        self.cleanup_left_layout.setObjectName(u"cleanup_left_layout")
        self.cleanup_left_layout.setContentsMargins(5, 0, 0, 10)
        self.general_title_2 = QLabel(self.cleanup_body)
        self.general_title_2.setObjectName(u"general_title_2")
        self.general_title_2.setMinimumSize(QSize(0, 25))
        self.general_title_2.setMaximumSize(QSize(16777215, 35))
        font24 = QFont()
        font24.setPointSize(15)
        font24.setBold(True)
        font24.setItalic(False)
        self.general_title_2.setFont(font24)
        self.general_title_2.setWindowOpacity(1.000000000000000)
        self.general_title_2.setScaledContents(False)
        self.general_title_2.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.cleanup_left_layout.addWidget(self.general_title_2)

        self.line_9 = QFrame(self.cleanup_body)
        self.line_9.setObjectName(u"line_9")
        self.line_9.setMinimumSize(QSize(0, 0))
        self.line_9.setMaximumSize(QSize(16777215, 16777215))
        self.line_9.setWindowOpacity(1.000000000000000)
        self.line_9.setFrameShape(QFrame.Shape.HLine)
        self.line_9.setFrameShadow(QFrame.Shadow.Sunken)

        self.cleanup_left_layout.addWidget(self.line_9)

        self.overview_frame = QFrame(self.cleanup_body)
        self.overview_frame.setObjectName(u"overview_frame")
        self.overview_frame.setMinimumSize(QSize(0, 130))
        self.overview_frame.setMaximumSize(QSize(16777215, 16777215))
        self.overview_frame.setWindowOpacity(1.000000000000000)
        self.overview_frame.setFrameShape(QFrame.Shape.Box)
        self.overview_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_19 = QVBoxLayout(self.overview_frame)
        self.verticalLayout_19.setObjectName(u"verticalLayout_19")
        self.verticalLayout_24 = QVBoxLayout()
        self.verticalLayout_24.setSpacing(8)
        self.verticalLayout_24.setObjectName(u"verticalLayout_24")
        self.display_text_2 = QLabel(self.overview_frame)
        self.display_text_2.setObjectName(u"display_text_2")
        self.display_text_2.setMaximumSize(QSize(16777215, 16777215))
        font25 = QFont()
        font25.setPointSize(10)
        font25.setBold(False)
        font25.setItalic(False)
        self.display_text_2.setFont(font25)
        self.display_text_2.setWindowOpacity(1.000000000000000)
        self.display_text_2.setScaledContents(False)
        self.display_text_2.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.display_text_2.setWordWrap(True)

        self.verticalLayout_24.addWidget(self.display_text_2, 0, Qt.AlignmentFlag.AlignHCenter)

        self.disk_space_bar = QProgressBar(self.overview_frame)
        self.disk_space_bar.setObjectName(u"disk_space_bar")
        font26 = QFont()
        font26.setPointSize(10)
        font26.setBold(True)
        font26.setItalic(False)
        self.disk_space_bar.setFont(font26)
        self.disk_space_bar.setWindowOpacity(1.000000000000000)
        self.disk_space_bar.setValue(24)

        self.verticalLayout_24.addWidget(self.disk_space_bar)


        self.verticalLayout_19.addLayout(self.verticalLayout_24)

        self.horizontalLayout_17 = QHBoxLayout()
        self.horizontalLayout_17.setObjectName(u"horizontalLayout_17")
        self.used_text = QLabel(self.overview_frame)
        self.used_text.setObjectName(u"used_text")
        self.used_text.setMaximumSize(QSize(16777215, 16777215))
        self.used_text.setFont(font25)
        self.used_text.setWindowOpacity(1.000000000000000)
        self.used_text.setScaledContents(False)
        self.used_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.used_text.setWordWrap(True)

        self.horizontalLayout_17.addWidget(self.used_text)

        self.free_text = QLabel(self.overview_frame)
        self.free_text.setObjectName(u"free_text")
        self.free_text.setMaximumSize(QSize(16777215, 16777215))
        self.free_text.setFont(font25)
        self.free_text.setWindowOpacity(1.000000000000000)
        self.free_text.setScaledContents(False)
        self.free_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.free_text.setWordWrap(True)

        self.horizontalLayout_17.addWidget(self.free_text)


        self.verticalLayout_19.addLayout(self.horizontalLayout_17)

        self.horizontalLayout_18 = QHBoxLayout()
        self.horizontalLayout_18.setObjectName(u"horizontalLayout_18")
        self.last_scan_text = QLabel(self.overview_frame)
        self.last_scan_text.setObjectName(u"last_scan_text")
        self.last_scan_text.setMaximumSize(QSize(16777215, 16777215))
        self.last_scan_text.setFont(font25)
        self.last_scan_text.setWindowOpacity(1.000000000000000)
        self.last_scan_text.setScaledContents(False)
        self.last_scan_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.last_scan_text.setWordWrap(True)

        self.horizontalLayout_18.addWidget(self.last_scan_text)

        self.status_text = QLabel(self.overview_frame)
        self.status_text.setObjectName(u"status_text")
        self.status_text.setMaximumSize(QSize(16777215, 16777215))
        self.status_text.setFont(font25)
        self.status_text.setWindowOpacity(1.000000000000000)
        self.status_text.setScaledContents(False)
        self.status_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_text.setWordWrap(True)

        self.horizontalLayout_18.addWidget(self.status_text)


        self.verticalLayout_19.addLayout(self.horizontalLayout_18)


        self.cleanup_left_layout.addWidget(self.overview_frame)

        self.targets_title = QLabel(self.cleanup_body)
        self.targets_title.setObjectName(u"targets_title")
        self.targets_title.setMinimumSize(QSize(0, 25))
        self.targets_title.setMaximumSize(QSize(16777215, 35))
        self.targets_title.setFont(font24)
        self.targets_title.setWindowOpacity(1.000000000000000)
        self.targets_title.setScaledContents(False)
        self.targets_title.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.cleanup_left_layout.addWidget(self.targets_title)

        self.line_8 = QFrame(self.cleanup_body)
        self.line_8.setObjectName(u"line_8")
        sizePolicy2.setHeightForWidth(self.line_8.sizePolicy().hasHeightForWidth())
        self.line_8.setSizePolicy(sizePolicy2)
        self.line_8.setMinimumSize(QSize(0, 0))
        self.line_8.setMaximumSize(QSize(16777215, 16777215))
        self.line_8.setWindowOpacity(1.000000000000000)
        self.line_8.setFrameShape(QFrame.Shape.HLine)
        self.line_8.setFrameShadow(QFrame.Shadow.Sunken)

        self.cleanup_left_layout.addWidget(self.line_8)

        self.targets_frame_outer = QFrame(self.cleanup_body)
        self.targets_frame_outer.setObjectName(u"targets_frame_outer")
        self.targets_frame_outer.setMinimumSize(QSize(5, 100))
        self.targets_frame_outer.setMaximumSize(QSize(16777215, 16777215))
        self.targets_frame_outer.setWindowOpacity(1.000000000000000)
        self.targets_frame_outer.setFrameShape(QFrame.Shape.Box)
        self.targets_frame_outer.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_18 = QVBoxLayout(self.targets_frame_outer)
        self.verticalLayout_18.setObjectName(u"verticalLayout_18")
        self.targets_frame_inner = QFrame(self.targets_frame_outer)
        self.targets_frame_inner.setObjectName(u"targets_frame_inner")
        self.targets_frame_inner.setMinimumSize(QSize(0, 70))
        self.targets_frame_inner.setMaximumSize(QSize(16777215, 16777215))
        self.targets_frame_inner.setWindowOpacity(1.000000000000000)
        self.verticalLayout_16 = QVBoxLayout(self.targets_frame_inner)
        self.verticalLayout_16.setSpacing(5)
        self.verticalLayout_16.setObjectName(u"verticalLayout_16")
        self.verticalLayout_16.setContentsMargins(5, 5, -1, 5)
        self.theme_text_2 = QLabel(self.targets_frame_inner)
        self.theme_text_2.setObjectName(u"theme_text_2")
        sizePolicy5 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        sizePolicy5.setHorizontalStretch(0)
        sizePolicy5.setVerticalStretch(0)
        sizePolicy5.setHeightForWidth(self.theme_text_2.sizePolicy().hasHeightForWidth())
        self.theme_text_2.setSizePolicy(sizePolicy5)
        self.theme_text_2.setMinimumSize(QSize(0, 0))
        self.theme_text_2.setMaximumSize(QSize(350, 555))
        self.theme_text_2.setFont(font21)
        self.theme_text_2.setWindowOpacity(1.000000000000000)
        self.theme_text_2.setScaledContents(True)
        self.theme_text_2.setWordWrap(False)

        self.verticalLayout_16.addWidget(self.theme_text_2, 0, Qt.AlignmentFlag.AlignLeft)

        self.target_choices = QFrame(self.targets_frame_inner)
        self.target_choices.setObjectName(u"target_choices")
        self.target_choices.setMinimumSize(QSize(0, 45))
        self.target_choices.setWindowOpacity(1.000000000000000)
        self.verticalLayout_20 = QVBoxLayout(self.target_choices)
        self.verticalLayout_20.setSpacing(5)
        self.verticalLayout_20.setObjectName(u"verticalLayout_20")
        self.verticalLayout_20.setContentsMargins(5, 5, 5, 5)
        self.temp_files_option = QCheckBox(self.target_choices)
        self.temp_files_option.setObjectName(u"temp_files_option")
        self.temp_files_option.setWindowOpacity(1.000000000000000)

        self.verticalLayout_20.addWidget(self.temp_files_option)

        self.recycle_bin_option = QCheckBox(self.target_choices)
        self.recycle_bin_option.setObjectName(u"recycle_bin_option")
        self.recycle_bin_option.setWindowOpacity(1.000000000000000)

        self.verticalLayout_20.addWidget(self.recycle_bin_option)

        self.app_caches_option = QCheckBox(self.target_choices)
        self.app_caches_option.setObjectName(u"app_caches_option")
        self.app_caches_option.setWindowOpacity(1.000000000000000)

        self.verticalLayout_20.addWidget(self.app_caches_option)

        self.log_files_option = QCheckBox(self.target_choices)
        self.log_files_option.setObjectName(u"log_files_option")
        self.log_files_option.setWindowOpacity(1.000000000000000)

        self.verticalLayout_20.addWidget(self.log_files_option)


        self.verticalLayout_16.addWidget(self.target_choices, 0, Qt.AlignmentFlag.AlignLeft)


        self.verticalLayout_18.addWidget(self.targets_frame_inner)


        self.cleanup_left_layout.addWidget(self.targets_frame_outer)


        self.cleanup_body_layout.addLayout(self.cleanup_left_layout)

        self.cleanup_right_layout = QVBoxLayout()
        self.cleanup_right_layout.setSpacing(5)
        self.cleanup_right_layout.setObjectName(u"cleanup_right_layout")
        self.cleanup_right_layout.setContentsMargins(5, 0, 12, 10)
        self.targets_title_2 = QLabel(self.cleanup_body)
        self.targets_title_2.setObjectName(u"targets_title_2")
        self.targets_title_2.setMinimumSize(QSize(0, 25))
        self.targets_title_2.setMaximumSize(QSize(16777215, 35))
        self.targets_title_2.setFont(font24)
        self.targets_title_2.setWindowOpacity(1.000000000000000)
        self.targets_title_2.setScaledContents(False)
        self.targets_title_2.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.cleanup_right_layout.addWidget(self.targets_title_2)

        self.line_10 = QFrame(self.cleanup_body)
        self.line_10.setObjectName(u"line_10")
        sizePolicy2.setHeightForWidth(self.line_10.sizePolicy().hasHeightForWidth())
        self.line_10.setSizePolicy(sizePolicy2)
        self.line_10.setMinimumSize(QSize(0, 0))
        self.line_10.setMaximumSize(QSize(16777215, 16777215))
        self.line_10.setWindowOpacity(1.000000000000000)
        self.line_10.setFrameShape(QFrame.Shape.HLine)
        self.line_10.setFrameShadow(QFrame.Shadow.Sunken)

        self.cleanup_right_layout.addWidget(self.line_10)

        self.results_frame_outer = QFrame(self.cleanup_body)
        self.results_frame_outer.setObjectName(u"results_frame_outer")
        sizePolicy6 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy6.setHorizontalStretch(0)
        sizePolicy6.setVerticalStretch(1)
        sizePolicy6.setHeightForWidth(self.results_frame_outer.sizePolicy().hasHeightForWidth())
        self.results_frame_outer.setSizePolicy(sizePolicy6)
        self.results_frame_outer.setMinimumSize(QSize(0, 150))
        self.results_frame_outer.setMaximumSize(QSize(16777215, 16777215))
        self.results_frame_outer.setWindowOpacity(1.000000000000000)
        self.results_frame_outer.setFrameShape(QFrame.Shape.Box)
        self.results_frame_outer.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_22 = QVBoxLayout(self.results_frame_outer)
        self.verticalLayout_22.setSpacing(4)
        self.verticalLayout_22.setObjectName(u"verticalLayout_22")
        self.verticalLayout_22.setContentsMargins(12, 3, 3, 12)
        self.results_frame_inner = QFrame(self.results_frame_outer)
        self.results_frame_inner.setObjectName(u"results_frame_inner")
        self.results_frame_inner.setMinimumSize(QSize(0, 100))
        self.results_frame_inner.setMaximumSize(QSize(16777215, 16777215))
        self.results_frame_inner.setWindowOpacity(1.000000000000000)
        self.verticalLayout_23 = QVBoxLayout(self.results_frame_inner)
        self.verticalLayout_23.setObjectName(u"verticalLayout_23")
        self.resultsTable = QTableView(self.results_frame_inner)
        self.resultsTable.setObjectName(u"resultsTable")
        sizePolicy7 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy7.setHorizontalStretch(0)
        sizePolicy7.setVerticalStretch(0)
        sizePolicy7.setHeightForWidth(self.resultsTable.sizePolicy().hasHeightForWidth())
        self.resultsTable.setSizePolicy(sizePolicy7)
        self.resultsTable.setMinimumSize(QSize(150, 160))
        self.resultsTable.setSizeIncrement(QSize(0, 0))
        self.resultsTable.setBaseSize(QSize(0, 0))
        self.resultsTable.setWindowOpacity(1.000000000000000)
        self.resultsTable.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.resultsTable.setSortingEnabled(False)

        self.verticalLayout_23.addWidget(self.resultsTable)

        self.summary_frame = QFrame(self.results_frame_inner)
        self.summary_frame.setObjectName(u"summary_frame")
        self.summary_frame.setMinimumSize(QSize(0, 35))
        self.summary_frame.setWindowOpacity(1.000000000000000)
        self.summary_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.summary_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_16 = QHBoxLayout(self.summary_frame)
        self.horizontalLayout_16.setObjectName(u"horizontalLayout_16")
        self.splitter_2 = QSplitter(self.summary_frame)
        self.splitter_2.setObjectName(u"splitter_2")
        self.splitter_2.setMinimumSize(QSize(0, 0))
        self.splitter_2.setMaximumSize(QSize(305, 35))
        self.splitter_2.setOrientation(Qt.Orientation.Horizontal)
        self.splitter_2.setHandleWidth(5)
        self.selectall_button = QPushButton(self.splitter_2)
        self.selectall_button.setObjectName(u"selectall_button")
        sizePolicy.setHeightForWidth(self.selectall_button.sizePolicy().hasHeightForWidth())
        self.selectall_button.setSizePolicy(sizePolicy)
        self.selectall_button.setMinimumSize(QSize(0, 5))
        self.selectall_button.setMaximumSize(QSize(150, 35))
        font27 = QFont()
        font27.setPointSize(13)
        font27.setBold(True)
        font27.setItalic(False)
        self.selectall_button.setFont(font27)
        self.splitter_2.addWidget(self.selectall_button)
        self.deselectall_button = QPushButton(self.splitter_2)
        self.deselectall_button.setObjectName(u"deselectall_button")
        sizePolicy.setHeightForWidth(self.deselectall_button.sizePolicy().hasHeightForWidth())
        self.deselectall_button.setSizePolicy(sizePolicy)
        self.deselectall_button.setMinimumSize(QSize(0, 5))
        self.deselectall_button.setMaximumSize(QSize(150, 35))
        self.deselectall_button.setFont(font27)
        self.splitter_2.addWidget(self.deselectall_button)

        self.horizontalLayout_16.addWidget(self.splitter_2)

        self.line_12 = QFrame(self.summary_frame)
        self.line_12.setObjectName(u"line_12")
        self.line_12.setFrameShape(QFrame.Shape.VLine)
        self.line_12.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_16.addWidget(self.line_12)

        self.items_found = QLabel(self.summary_frame)
        self.items_found.setObjectName(u"items_found")
        self.items_found.setEnabled(True)
        font28 = QFont()
        font28.setPointSize(12)
        font28.setBold(False)
        font28.setItalic(False)
        self.items_found.setFont(font28)
        self.items_found.setWindowOpacity(1.000000000000000)
        self.items_found.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_16.addWidget(self.items_found)

        self.total_size = QLabel(self.summary_frame)
        self.total_size.setObjectName(u"total_size")
        self.total_size.setFont(font28)
        self.total_size.setWindowOpacity(1.000000000000000)
        self.total_size.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_16.addWidget(self.total_size)


        self.verticalLayout_23.addWidget(self.summary_frame)


        self.verticalLayout_22.addWidget(self.results_frame_inner)

        self.frame_7 = QFrame(self.results_frame_outer)
        self.frame_7.setObjectName(u"frame_7")
        self.frame_7.setMinimumSize(QSize(0, 0))
        self.frame_7.setMaximumSize(QSize(350, 16777215))
        self.frame_7.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_7.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_7 = QGridLayout(self.frame_7)
        self.gridLayout_7.setObjectName(u"gridLayout_7")
        self.splitter = QSplitter(self.frame_7)
        self.splitter.setObjectName(u"splitter")
        self.splitter.setMinimumSize(QSize(0, 0))
        self.splitter.setMaximumSize(QSize(305, 35))
        self.splitter.setOrientation(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(5)
        self.scan_button = QPushButton(self.splitter)
        self.scan_button.setObjectName(u"scan_button")
        sizePolicy.setHeightForWidth(self.scan_button.sizePolicy().hasHeightForWidth())
        self.scan_button.setSizePolicy(sizePolicy)
        self.scan_button.setMinimumSize(QSize(0, 5))
        self.scan_button.setMaximumSize(QSize(150, 35))
        self.scan_button.setFont(font27)
        icon7 = QIcon(QIcon.fromTheme(QIcon.ThemeIcon.SystemSearch))
        self.scan_button.setIcon(icon7)
        self.scan_button.setIconSize(QSize(19, 19))
        self.scan_button.setCheckable(False)
        self.splitter.addWidget(self.scan_button)
        self.clean_button = QPushButton(self.splitter)
        self.clean_button.setObjectName(u"clean_button")
        sizePolicy.setHeightForWidth(self.clean_button.sizePolicy().hasHeightForWidth())
        self.clean_button.setSizePolicy(sizePolicy)
        self.clean_button.setMinimumSize(QSize(0, 5))
        self.clean_button.setMaximumSize(QSize(150, 35))
        self.clean_button.setFont(font27)
        self.clean_button.setIcon(icon3)
        self.clean_button.setIconSize(QSize(19, 19))
        self.splitter.addWidget(self.clean_button)

        self.gridLayout_7.addWidget(self.splitter, 1, 0, 1, 1)

        self.scan_clean_progress = QProgressBar(self.frame_7)
        self.scan_clean_progress.setObjectName(u"scan_clean_progress")
        self.scan_clean_progress.setMaximumSize(QSize(350, 16777215))
        self.scan_clean_progress.setValue(24)
        self.scan_clean_progress.setTextVisible(True)
        self.scan_clean_progress.setInvertedAppearance(False)
        self.scan_clean_progress.setTextDirection(QProgressBar.Direction.TopToBottom)

        self.gridLayout_7.addWidget(self.scan_clean_progress, 0, 0, 1, 1)


        self.verticalLayout_22.addWidget(self.frame_7)


        self.cleanup_right_layout.addWidget(self.results_frame_outer)


        self.cleanup_body_layout.addLayout(self.cleanup_right_layout)

        self.cleanup_body_layout.setStretch(0, 1)
        self.cleanup_body_layout.setStretch(1, 2)

        self.verticalLayout_12.addWidget(self.cleanup_body)

        self.cleanup_vspacer = QSpacerItem(1331, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_12.addItem(self.cleanup_vspacer)

        self.cleanup_scroll.setWidget(self.cleanup_content)

        self.cleanup_layout.addWidget(self.cleanup_scroll)

        self.stacked_widget.addWidget(self.cleanup_page)
        self.analysis_page = QWidget()
        self.analysis_page.setObjectName(u"analysis_page")
        self.analysis_layout = QVBoxLayout(self.analysis_page)
        self.analysis_layout.setSpacing(5)
        self.analysis_layout.setObjectName(u"analysis_layout")
        self.analysis_layout.setContentsMargins(12, 12, 12, 12)
        self.analysis_header_frame = QFrame(self.analysis_page)
        self.analysis_header_frame.setObjectName(u"analysis_header_frame")
        self.analysis_header_frame.setMaximumSize(QSize(16777215, 150))
        self.analysis_header_frame.setFrameShape(QFrame.Shape.Box)
        self.analysis_header_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.analysis_header_frame_layout = QVBoxLayout(self.analysis_header_frame)
        self.analysis_header_frame_layout.setSpacing(10)
        self.analysis_header_frame_layout.setObjectName(u"analysis_header_frame_layout")
        self.analysis_header_frame_layout.setContentsMargins(12, 12, 12, 12)
        self.analysis_title = QLabel(self.analysis_header_frame)
        self.analysis_title.setObjectName(u"analysis_title")
        self.analysis_title.setFont(font15)

        self.analysis_header_frame_layout.addWidget(self.analysis_title)

        self.analysis_subtitle = QLabel(self.analysis_header_frame)
        self.analysis_subtitle.setObjectName(u"analysis_subtitle")
        self.analysis_subtitle.setFont(font7)
        self.analysis_subtitle.setWordWrap(True)

        self.analysis_header_frame_layout.addWidget(self.analysis_subtitle)

        self.analysis_controls_frame = QFrame(self.analysis_header_frame)
        self.analysis_controls_frame.setObjectName(u"analysis_controls_frame")
        self.analysis_controls_frame.setMinimumSize(QSize(0, 0))
        self.analysis_controls_frame.setMaximumSize(QSize(1401, 16777215))
        self.analysis_controls_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.analysis_controls_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.analysis_controls_layout = QHBoxLayout(self.analysis_controls_frame)
        self.analysis_controls_layout.setSpacing(12)
        self.analysis_controls_layout.setObjectName(u"analysis_controls_layout")
        self.analysis_controls_layout.setContentsMargins(12, 12, 12, 12)
        self.analysis_range_label = QLabel(self.analysis_controls_frame)
        self.analysis_range_label.setObjectName(u"analysis_range_label")
        self.analysis_range_label.setMinimumSize(QSize(67, 18))
        self.analysis_range_label.setMaximumSize(QSize(67, 18))
        font29 = QFont()
        font29.setBold(True)
        self.analysis_range_label.setFont(font29)

        self.analysis_controls_layout.addWidget(self.analysis_range_label)

        self.analysis_range_combo = QComboBox(self.analysis_controls_frame)
        self.analysis_range_combo.addItem("")
        self.analysis_range_combo.addItem("")
        self.analysis_range_combo.addItem("")
        self.analysis_range_combo.addItem("")
        self.analysis_range_combo.setObjectName(u"analysis_range_combo")
        self.analysis_range_combo.setMinimumSize(QSize(91, 20))
        self.analysis_range_combo.setMaximumSize(QSize(16777215, 16777215))
        font30 = QFont()
        font30.setPointSize(9)
        font30.setBold(False)
        self.analysis_range_combo.setFont(font30)

        self.analysis_controls_layout.addWidget(self.analysis_range_combo)

        self.analysis_metric_label = QLabel(self.analysis_controls_frame)
        self.analysis_metric_label.setObjectName(u"analysis_metric_label")
        self.analysis_metric_label.setMinimumSize(QSize(32, 18))
        self.analysis_metric_label.setMaximumSize(QSize(32, 18))
        self.analysis_metric_label.setFont(font29)

        self.analysis_controls_layout.addWidget(self.analysis_metric_label)

        self.analysis_metric_combo = QComboBox(self.analysis_controls_frame)
        self.analysis_metric_combo.addItem("")
        self.analysis_metric_combo.addItem("")
        self.analysis_metric_combo.addItem("")
        self.analysis_metric_combo.addItem("")
        self.analysis_metric_combo.setObjectName(u"analysis_metric_combo")
        self.analysis_metric_combo.setMinimumSize(QSize(98, 20))
        self.analysis_metric_combo.setMaximumSize(QSize(16777215, 16777215))
        self.analysis_metric_combo.setFont(font30)

        self.analysis_controls_layout.addWidget(self.analysis_metric_combo)

        self.analysis_controls_spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.analysis_controls_layout.addItem(self.analysis_controls_spacer)


        self.analysis_header_frame_layout.addWidget(self.analysis_controls_frame, 0, Qt.AlignmentFlag.AlignVCenter)


        self.analysis_layout.addWidget(self.analysis_header_frame)

        self.analysis_scroll = QScrollArea(self.analysis_page)
        self.analysis_scroll.setObjectName(u"analysis_scroll")
        self.analysis_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.analysis_scroll.setWidgetResizable(True)
        self.analysis_scroll_contents = QWidget()
        self.analysis_scroll_contents.setObjectName(u"analysis_scroll_contents")
        self.analysis_scroll_contents.setGeometry(QRect(0, 0, 630, 1224))
        self.analysis_scroll_contents_layout = QVBoxLayout(self.analysis_scroll_contents)
        self.analysis_scroll_contents_layout.setSpacing(10)
        self.analysis_scroll_contents_layout.setObjectName(u"analysis_scroll_contents_layout")
        self.analysis_scroll_contents_layout.setContentsMargins(6, 6, 6, 6)
        self.analysis_graph_frame = QFrame(self.analysis_scroll_contents)
        self.analysis_graph_frame.setObjectName(u"analysis_graph_frame")
        self.analysis_graph_frame.setFrameShape(QFrame.Shape.Box)
        self.analysis_graph_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.gridLayout_8 = QGridLayout(self.analysis_graph_frame)
        self.gridLayout_8.setObjectName(u"gridLayout_8")
        self.gridLayout_8.setContentsMargins(12, 12, 12, 12)
        self.show_boxes_analysis = QFrame(self.analysis_graph_frame)
        self.show_boxes_analysis.setObjectName(u"show_boxes_analysis")
        self.show_boxes_analysis.setMaximumSize(QSize(220, 60))
        self.show_boxes_analysis.setFont(font11)
        self.show_boxes_analysis.setFrameShape(QFrame.Shape.StyledPanel)
        self.show_boxes_analysis.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_5 = QGridLayout(self.show_boxes_analysis)
        self.gridLayout_5.setObjectName(u"gridLayout_5")
        self.show_ram_analysis = QCheckBox(self.show_boxes_analysis)
        self.show_ram_analysis.setObjectName(u"show_ram_analysis")
        self.show_ram_analysis.setMinimumSize(QSize(54, 17))

        self.gridLayout_5.addWidget(self.show_ram_analysis, 2, 0, 2, 1)

        self.show_disk_analysis = QCheckBox(self.show_boxes_analysis)
        self.show_disk_analysis.setObjectName(u"show_disk_analysis")
        self.show_disk_analysis.setMinimumSize(QSize(52, 17))

        self.gridLayout_5.addWidget(self.show_disk_analysis, 2, 1, 2, 2)

        self.show_cpu_analysis = QCheckBox(self.show_boxes_analysis)
        self.show_cpu_analysis.setObjectName(u"show_cpu_analysis")
        self.show_cpu_analysis.setMinimumSize(QSize(54, 17))
        self.show_cpu_analysis.setMaximumSize(QSize(58, 16777215))
        self.show_cpu_analysis.setFont(font11)

        self.gridLayout_5.addWidget(self.show_cpu_analysis, 0, 0, 2, 1)

        self.show_gpu_analysis = QCheckBox(self.show_boxes_analysis)
        self.show_gpu_analysis.setObjectName(u"show_gpu_analysis")
        self.show_gpu_analysis.setMinimumSize(QSize(52, 17))

        self.gridLayout_5.addWidget(self.show_gpu_analysis, 0, 1, 2, 2)

        self.show_gpu_temp_analysis = QCheckBox(self.show_boxes_analysis)
        self.show_gpu_temp_analysis.setObjectName(u"show_gpu_temp_analysis")
        self.show_gpu_temp_analysis.setMinimumSize(QSize(82, 17))

        self.gridLayout_5.addWidget(self.show_gpu_temp_analysis, 0, 3, 1, 1)

        self.show_cpu_temp_analysis = QCheckBox(self.show_boxes_analysis)
        self.show_cpu_temp_analysis.setObjectName(u"show_cpu_temp_analysis")
        self.show_cpu_temp_analysis.setMinimumSize(QSize(82, 17))

        self.gridLayout_5.addWidget(self.show_cpu_temp_analysis, 2, 3, 1, 1)


        self.gridLayout_8.addWidget(self.show_boxes_analysis, 2, 0, 1, 1)

        self.analysis_graph_subtitle = QLabel(self.analysis_graph_frame)
        self.analysis_graph_subtitle.setObjectName(u"analysis_graph_subtitle")
        self.analysis_graph_subtitle.setFont(font11)
        self.analysis_graph_subtitle.setWordWrap(True)

        self.gridLayout_8.addWidget(self.analysis_graph_subtitle, 1, 0, 1, 1)

        self.analysis_chart_container = QFrame(self.analysis_graph_frame)
        self.analysis_chart_container.setObjectName(u"analysis_chart_container")
        self.analysis_chart_container.setMinimumSize(QSize(0, 320))
        self.analysis_chart_container.setFrameShape(QFrame.Shape.StyledPanel)
        self.analysis_chart_container.setFrameShadow(QFrame.Shadow.Raised)
        self.analysis_chart_container_layout = QVBoxLayout(self.analysis_chart_container)
        self.analysis_chart_container_layout.setObjectName(u"analysis_chart_container_layout")
        self.analysis_chart_container_layout.setContentsMargins(0, 0, 0, 0)
        self.analysis_chart_placeholder = QLabel(self.analysis_chart_container)
        self.analysis_chart_placeholder.setObjectName(u"analysis_chart_placeholder")
        self.analysis_chart_placeholder.setFont(font14)
        self.analysis_chart_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.analysis_chart_container_layout.addWidget(self.analysis_chart_placeholder)


        self.gridLayout_8.addWidget(self.analysis_chart_container, 3, 0, 1, 1)

        self.analysis_graph_title = QLabel(self.analysis_graph_frame)
        self.analysis_graph_title.setObjectName(u"analysis_graph_title")
        self.analysis_graph_title.setFont(font9)

        self.gridLayout_8.addWidget(self.analysis_graph_title, 0, 0, 1, 1)

        self.analysis_graph_summary_layout = QHBoxLayout()
        self.analysis_graph_summary_layout.setSpacing(12)
        self.analysis_graph_summary_layout.setObjectName(u"analysis_graph_summary_layout")
        self.analysis_graph_summary_cpu = QLabel(self.analysis_graph_frame)
        self.analysis_graph_summary_cpu.setObjectName(u"analysis_graph_summary_cpu")
        font31 = QFont()
        font31.setPointSize(10)
        font31.setBold(True)
        font31.setItalic(True)
        self.analysis_graph_summary_cpu.setFont(font31)

        self.analysis_graph_summary_layout.addWidget(self.analysis_graph_summary_cpu)

        self.analysis_graph_summary_ram = QLabel(self.analysis_graph_frame)
        self.analysis_graph_summary_ram.setObjectName(u"analysis_graph_summary_ram")
        self.analysis_graph_summary_ram.setFont(font31)

        self.analysis_graph_summary_layout.addWidget(self.analysis_graph_summary_ram)

        self.analysis_graph_summary_disk = QLabel(self.analysis_graph_frame)
        self.analysis_graph_summary_disk.setObjectName(u"analysis_graph_summary_disk")
        self.analysis_graph_summary_disk.setFont(font31)

        self.analysis_graph_summary_layout.addWidget(self.analysis_graph_summary_disk)

        self.analysis_graph_summary_spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.analysis_graph_summary_layout.addItem(self.analysis_graph_summary_spacer)


        self.gridLayout_8.addLayout(self.analysis_graph_summary_layout, 4, 0, 1, 1)


        self.analysis_scroll_contents_layout.addWidget(self.analysis_graph_frame)

        self.analysis_main_layout = QHBoxLayout()
        self.analysis_main_layout.setSpacing(12)
        self.analysis_main_layout.setObjectName(u"analysis_main_layout")
        self.analysis_left_col = QVBoxLayout()
        self.analysis_left_col.setSpacing(12)
        self.analysis_left_col.setObjectName(u"analysis_left_col")
        self.bottleneck_status_frame = QFrame(self.analysis_scroll_contents)
        self.bottleneck_status_frame.setObjectName(u"bottleneck_status_frame")
        self.bottleneck_status_frame.setFrameShape(QFrame.Shape.Box)
        self.bottleneck_status_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.bottleneck_status_frame_layout = QVBoxLayout(self.bottleneck_status_frame)
        self.bottleneck_status_frame_layout.setSpacing(8)
        self.bottleneck_status_frame_layout.setObjectName(u"bottleneck_status_frame_layout")
        self.bottleneck_status_frame_layout.setContentsMargins(12, 12, 12, 12)
        self.bottleneck_status_title = QLabel(self.bottleneck_status_frame)
        self.bottleneck_status_title.setObjectName(u"bottleneck_status_title")
        self.bottleneck_status_title.setFont(font9)

        self.bottleneck_status_frame_layout.addWidget(self.bottleneck_status_title)

        self.bottleneck_indicators_list = QListWidget(self.bottleneck_status_frame)
        QListWidgetItem(self.bottleneck_indicators_list)
        QListWidgetItem(self.bottleneck_indicators_list)
        QListWidgetItem(self.bottleneck_indicators_list)
        QListWidgetItem(self.bottleneck_indicators_list)
        self.bottleneck_indicators_list.setObjectName(u"bottleneck_indicators_list")
        self.bottleneck_indicators_list.setFont(font11)

        self.bottleneck_status_frame_layout.addWidget(self.bottleneck_indicators_list)


        self.analysis_left_col.addWidget(self.bottleneck_status_frame)


        self.analysis_main_layout.addLayout(self.analysis_left_col)

        self.analysis_right_col = QVBoxLayout()
        self.analysis_right_col.setSpacing(12)
        self.analysis_right_col.setObjectName(u"analysis_right_col")
        self.recommendations_frame = QFrame(self.analysis_scroll_contents)
        self.recommendations_frame.setObjectName(u"recommendations_frame")
        self.recommendations_frame.setFrameShape(QFrame.Shape.Box)
        self.recommendations_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.recommendations_frame_layout = QVBoxLayout(self.recommendations_frame)
        self.recommendations_frame_layout.setSpacing(8)
        self.recommendations_frame_layout.setObjectName(u"recommendations_frame_layout")
        self.recommendations_frame_layout.setContentsMargins(12, 12, 12, 12)
        self.recommendations_title = QLabel(self.recommendations_frame)
        self.recommendations_title.setObjectName(u"recommendations_title")
        self.recommendations_title.setFont(font9)

        self.recommendations_frame_layout.addWidget(self.recommendations_title, 0, Qt.AlignmentFlag.AlignTop)

        self.recommendations_table = QTableWidget(self.recommendations_frame)
        if (self.recommendations_table.columnCount() < 5):
            self.recommendations_table.setColumnCount(5)
        __qtablewidgetitem = QTableWidgetItem()
        self.recommendations_table.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        self.recommendations_table.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        __qtablewidgetitem2 = QTableWidgetItem()
        self.recommendations_table.setHorizontalHeaderItem(2, __qtablewidgetitem2)
        __qtablewidgetitem3 = QTableWidgetItem()
        self.recommendations_table.setHorizontalHeaderItem(3, __qtablewidgetitem3)
        __qtablewidgetitem4 = QTableWidgetItem()
        self.recommendations_table.setHorizontalHeaderItem(4, __qtablewidgetitem4)
        self.recommendations_table.setObjectName(u"recommendations_table")
        self.recommendations_table.setMinimumSize(QSize(450, 0))
        self.recommendations_table.setMaximumSize(QSize(16777215, 500))
        self.recommendations_table.setSortingEnabled(False)
        self.recommendations_table.setRowCount(0)
        self.recommendations_table.setColumnCount(5)
        self.recommendations_table.horizontalHeader().setMinimumSectionSize(45)
        self.recommendations_table.horizontalHeader().setDefaultSectionSize(130)

        self.recommendations_frame_layout.addWidget(self.recommendations_table, 0, Qt.AlignmentFlag.AlignTop)


        self.analysis_right_col.addWidget(self.recommendations_frame, 0, Qt.AlignmentFlag.AlignTop)


        self.analysis_main_layout.addLayout(self.analysis_right_col)


        self.analysis_scroll_contents_layout.addLayout(self.analysis_main_layout)

        self.ai_analysis_frame = QFrame(self.analysis_scroll_contents)
        self.ai_analysis_frame.setObjectName(u"ai_analysis_frame")
        self.ai_analysis_frame.setEnabled(True)
        self.ai_analysis_frame.setMinimumSize(QSize(150, 250))
        self.ai_analysis_frame.setMaximumSize(QSize(352353, 16777215))
        self.ai_analysis_frame.setFont(font)
        self.ai_analysis_frame.setFrameShape(QFrame.Shape.Box)
        self.ai_analysis_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.ai_analysis_frame_layout = QVBoxLayout(self.ai_analysis_frame)
        self.ai_analysis_frame_layout.setSpacing(10)
        self.ai_analysis_frame_layout.setObjectName(u"ai_analysis_frame_layout")
        self.ai_analysis_frame_layout.setContentsMargins(12, 12, 12, 12)
        self.ai_analysis_header_layout = QHBoxLayout()
        self.ai_analysis_header_layout.setSpacing(12)
        self.ai_analysis_header_layout.setObjectName(u"ai_analysis_header_layout")
        self.ai_analysis_titles_layout = QVBoxLayout()
        self.ai_analysis_titles_layout.setSpacing(4)
        self.ai_analysis_titles_layout.setObjectName(u"ai_analysis_titles_layout")
        self.ai_analysis_title = QLabel(self.ai_analysis_frame)
        self.ai_analysis_title.setObjectName(u"ai_analysis_title")
        self.ai_analysis_title.setFont(font9)

        self.ai_analysis_titles_layout.addWidget(self.ai_analysis_title)

        self.ai_analysis_subtitle = QLabel(self.ai_analysis_frame)
        self.ai_analysis_subtitle.setObjectName(u"ai_analysis_subtitle")
        self.ai_analysis_subtitle.setFont(font11)
        self.ai_analysis_subtitle.setWordWrap(True)

        self.ai_analysis_titles_layout.addWidget(self.ai_analysis_subtitle)


        self.ai_analysis_header_layout.addLayout(self.ai_analysis_titles_layout)


        self.ai_analysis_frame_layout.addLayout(self.ai_analysis_header_layout)

        self.ai_analysis_context_frame = QFrame(self.ai_analysis_frame)
        self.ai_analysis_context_frame.setObjectName(u"ai_analysis_context_frame")
        self.ai_analysis_context_frame.setMaximumSize(QSize(510, 16777215))
        self.ai_analysis_context_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.ai_analysis_context_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.ai_analysis_context_layout = QGridLayout(self.ai_analysis_context_frame)
        self.ai_analysis_context_layout.setObjectName(u"ai_analysis_context_layout")
        self.ai_analysis_context_layout.setHorizontalSpacing(12)
        self.ai_analysis_context_layout.setVerticalSpacing(6)
        self.ai_analysis_context_layout.setContentsMargins(10, 10, 10, 10)
        self.run_ai_analysis_button = QToolButton(self.ai_analysis_context_frame)
        self.run_ai_analysis_button.setObjectName(u"run_ai_analysis_button")
        self.run_ai_analysis_button.setMinimumSize(QSize(140, 32))
        self.run_ai_analysis_button.setMaximumSize(QSize(150, 16777215))
        self.run_ai_analysis_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.ai_analysis_context_layout.addWidget(self.run_ai_analysis_button, 1, 2, 1, 1)

        self.ai_analysis_range_value = QLabel(self.ai_analysis_context_frame)
        self.ai_analysis_range_value.setObjectName(u"ai_analysis_range_value")

        self.ai_analysis_context_layout.addWidget(self.ai_analysis_range_value, 0, 1, 1, 1)

        self.ai_analysis_status_title = QLabel(self.ai_analysis_context_frame)
        self.ai_analysis_status_title.setObjectName(u"ai_analysis_status_title")
        self.ai_analysis_status_title.setFont(font29)

        self.ai_analysis_context_layout.addWidget(self.ai_analysis_status_title, 1, 0, 1, 1)

        self.ai_analysis_range_title = QLabel(self.ai_analysis_context_frame)
        self.ai_analysis_range_title.setObjectName(u"ai_analysis_range_title")
        self.ai_analysis_range_title.setFont(font29)

        self.ai_analysis_context_layout.addWidget(self.ai_analysis_range_title, 0, 0, 1, 1)

        self.ai_analysis_status_value = QLabel(self.ai_analysis_context_frame)
        self.ai_analysis_status_value.setObjectName(u"ai_analysis_status_value")

        self.ai_analysis_context_layout.addWidget(self.ai_analysis_status_value, 1, 1, 1, 1)


        self.ai_analysis_frame_layout.addWidget(self.ai_analysis_context_frame, 0, Qt.AlignmentFlag.AlignLeft)

        self.ai_analysis_outputs = QTabWidget(self.ai_analysis_frame)
        self.ai_analysis_outputs.setObjectName(u"ai_analysis_outputs")
        self.ai_analysis_outputs.setFont(font11)
        self.ai_analysis_outputs.setUsesScrollButtons(False)
        self.Summary = QWidget()
        self.Summary.setObjectName(u"Summary")
        self.verticalLayout_27 = QVBoxLayout(self.Summary)
        self.verticalLayout_27.setObjectName(u"verticalLayout_27")
        self.ai_summary_output = QTextEdit(self.Summary)
        self.ai_summary_output.setObjectName(u"ai_summary_output")
        self.ai_summary_output.setMinimumSize(QSize(0, 170))
        self.ai_summary_output.setFont(font7)
        self.ai_summary_output.setTabChangesFocus(False)
        self.ai_summary_output.setReadOnly(True)

        self.verticalLayout_27.addWidget(self.ai_summary_output)

        self.ai_analysis_outputs.addTab(self.Summary, "")
        self.Issues = QWidget()
        self.Issues.setObjectName(u"Issues")
        self.verticalLayout_28 = QVBoxLayout(self.Issues)
        self.verticalLayout_28.setObjectName(u"verticalLayout_28")
        self.ai_issues_output = QTextEdit(self.Issues)
        self.ai_issues_output.setObjectName(u"ai_issues_output")
        self.ai_issues_output.setMinimumSize(QSize(0, 170))
        self.ai_issues_output.setFont(font7)
        self.ai_issues_output.setReadOnly(True)

        self.verticalLayout_28.addWidget(self.ai_issues_output)

        self.ai_analysis_outputs.addTab(self.Issues, "")
        self.Recommendations = QWidget()
        self.Recommendations.setObjectName(u"Recommendations")
        self.verticalLayout_29 = QVBoxLayout(self.Recommendations)
        self.verticalLayout_29.setObjectName(u"verticalLayout_29")
        self.ai_recommendations_output = QTextEdit(self.Recommendations)
        self.ai_recommendations_output.setObjectName(u"ai_recommendations_output")
        self.ai_recommendations_output.setMinimumSize(QSize(0, 170))
        self.ai_recommendations_output.setFont(font7)
        self.ai_recommendations_output.setReadOnly(True)

        self.verticalLayout_29.addWidget(self.ai_recommendations_output)

        self.ai_analysis_outputs.addTab(self.Recommendations, "")

        self.ai_analysis_frame_layout.addWidget(self.ai_analysis_outputs)

        self.export_report_button = QToolButton(self.ai_analysis_frame)
        self.export_report_button.setObjectName(u"export_report_button")
        self.export_report_button.setMaximumSize(QSize(120, 16777215))
        self.export_report_button.setFont(font11)

        self.ai_analysis_frame_layout.addWidget(self.export_report_button, 0, Qt.AlignmentFlag.AlignRight)


        self.analysis_scroll_contents_layout.addWidget(self.ai_analysis_frame)

        self.analysis_scroll.setWidget(self.analysis_scroll_contents)

        self.analysis_layout.addWidget(self.analysis_scroll)

        self.stacked_widget.addWidget(self.analysis_page)
        self.history_page = QWidget()
        self.history_page.setObjectName(u"history_page")
        self.history_layout = QVBoxLayout(self.history_page)
        self.history_layout.setSpacing(5)
        self.history_layout.setObjectName(u"history_layout")
        self.history_layout.setContentsMargins(12, 12, 12, 12)
        self.history_scroll = QScrollArea(self.history_page)
        self.history_scroll.setObjectName(u"history_scroll")
        self.history_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.history_scroll.setWidgetResizable(True)
        self.history_scroll_contents = QWidget()
        self.history_scroll_contents.setObjectName(u"history_scroll_contents")
        self.history_scroll_contents.setGeometry(QRect(0, 0, 1415, 778))
        self.history_scroll_contents_layout = QVBoxLayout(self.history_scroll_contents)
        self.history_scroll_contents_layout.setSpacing(12)
        self.history_scroll_contents_layout.setObjectName(u"history_scroll_contents_layout")
        self.history_scroll_contents_layout.setContentsMargins(6, 6, 6, 6)
        self.history_card = QFrame(self.history_scroll_contents)
        self.history_card.setObjectName(u"history_card")
        self.history_card.setFrameShape(QFrame.Shape.Box)
        self.history_card.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_35 = QVBoxLayout(self.history_card)
        self.verticalLayout_35.setObjectName(u"verticalLayout_35")
        self.history_title = QLabel(self.history_card)
        self.history_title.setObjectName(u"history_title")
        self.history_title.setFont(font15)

        self.verticalLayout_35.addWidget(self.history_title)

        self.history_subtitle = QLabel(self.history_card)
        self.history_subtitle.setObjectName(u"history_subtitle")
        self.history_subtitle.setFont(font7)
        self.history_subtitle.setWordWrap(True)

        self.verticalLayout_35.addWidget(self.history_subtitle)

        self.history_line = QFrame(self.history_card)
        self.history_line.setObjectName(u"history_line")
        self.history_line.setFrameShape(QFrame.Shape.HLine)
        self.history_line.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_35.addWidget(self.history_line)

        self.history_filters_frame = QFrame(self.history_card)
        self.history_filters_frame.setObjectName(u"history_filters_frame")
        self.history_filters_frame_layout = QHBoxLayout(self.history_filters_frame)
        self.history_filters_frame_layout.setSpacing(12)
        self.history_filters_frame_layout.setObjectName(u"history_filters_frame_layout")
        self.history_filters_frame_layout.setContentsMargins(12, 12, 12, 12)
        self.history_view_label = QLabel(self.history_filters_frame)
        self.history_view_label.setObjectName(u"history_view_label")
        self.history_view_label.setFont(font12)

        self.history_filters_frame_layout.addWidget(self.history_view_label)

        self.history_view_combo = QComboBox(self.history_filters_frame)
        self.history_view_combo.addItem("")
        self.history_view_combo.addItem("")
        self.history_view_combo.addItem("")
        self.history_view_combo.addItem("")
        self.history_view_combo.setObjectName(u"history_view_combo")

        self.history_filters_frame_layout.addWidget(self.history_view_combo)

        self.history_range_label = QLabel(self.history_filters_frame)
        self.history_range_label.setObjectName(u"history_range_label")
        self.history_range_label.setFont(font12)

        self.history_filters_frame_layout.addWidget(self.history_range_label)

        self.history_range_combo = QComboBox(self.history_filters_frame)
        self.history_range_combo.addItem("")
        self.history_range_combo.addItem("")
        self.history_range_combo.addItem("")
        self.history_range_combo.addItem("")
        self.history_range_combo.setObjectName(u"history_range_combo")

        self.history_filters_frame_layout.addWidget(self.history_range_combo)

        self.history_filters_spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.history_filters_frame_layout.addItem(self.history_filters_spacer)

        self.history_refresh_button = QPushButton(self.history_filters_frame)
        self.history_refresh_button.setObjectName(u"history_refresh_button")

        self.history_filters_frame_layout.addWidget(self.history_refresh_button)


        self.verticalLayout_35.addWidget(self.history_filters_frame)

        self.history_table = QTableWidget(self.history_card)
        if (self.history_table.columnCount() < 4):
            self.history_table.setColumnCount(4)
        self.history_table.setObjectName(u"history_table")
        self.history_table.setMaximumSize(QSize(16777215, 580))
        self.history_table.setFont(font)
        self.history_table.setRowCount(0)
        self.history_table.setColumnCount(4)

        self.verticalLayout_35.addWidget(self.history_table)


        self.history_scroll_contents_layout.addWidget(self.history_card)

        self.totals_frame = QFrame(self.history_scroll_contents)
        self.totals_frame.setObjectName(u"totals_frame")
        self.totals_frame.setMaximumSize(QSize(520, 16777215))
        self.totals_frame.setFrameShadow(QFrame.Shadow.Sunken)
        self.horizontalLayout_19 = QHBoxLayout(self.totals_frame)
        self.horizontalLayout_19.setObjectName(u"horizontalLayout_19")
        self.total_cleanups = QFrame(self.totals_frame)
        self.total_cleanups.setObjectName(u"total_cleanups")
        self.total_cleanups.setMaximumSize(QSize(16777215, 53533))
        self.total_cleanups.setBaseSize(QSize(500, 0))
        self.total_cleanups.setFrameShape(QFrame.Shape.Box)
        self.total_cleanups.setFrameShadow(QFrame.Shadow.Plain)
        self.t = QVBoxLayout(self.total_cleanups)
        self.t.setSpacing(6)
        self.t.setObjectName(u"t")
        self.t.setContentsMargins(10, 10, 10, 10)
        self.cleanup_scans_title = QLabel(self.total_cleanups)
        self.cleanup_scans_title.setObjectName(u"cleanup_scans_title")
        self.cleanup_scans_title.setFont(font9)
        self.cleanup_scans_title.setScaledContents(True)
        self.cleanup_scans_title.setWordWrap(False)

        self.t.addWidget(self.cleanup_scans_title)

        self.cleanup_scans_value = QLabel(self.total_cleanups)
        self.cleanup_scans_value.setObjectName(u"cleanup_scans_value")
        self.cleanup_scans_value.setFont(font10)

        self.t.addWidget(self.cleanup_scans_value)


        self.horizontalLayout_19.addWidget(self.total_cleanups)

        self.total_space_freed = QFrame(self.totals_frame)
        self.total_space_freed.setObjectName(u"total_space_freed")
        self.total_space_freed.setMinimumSize(QSize(162, 0))
        self.total_space_freed.setMaximumSize(QSize(16777215, 53533))
        self.total_space_freed.setFrameShape(QFrame.Shape.Box)
        self.total_space_freed.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_ram_card_layout_2 = QVBoxLayout(self.total_space_freed)
        self.dashboard_ram_card_layout_2.setSpacing(6)
        self.dashboard_ram_card_layout_2.setObjectName(u"dashboard_ram_card_layout_2")
        self.dashboard_ram_card_layout_2.setContentsMargins(10, 10, 10, 10)
        self.total_space_freed_title = QLabel(self.total_space_freed)
        self.total_space_freed_title.setObjectName(u"total_space_freed_title")
        self.total_space_freed_title.setMinimumSize(QSize(140, 0))
        self.total_space_freed_title.setFont(font9)
        self.total_space_freed_title.setScaledContents(True)
        self.total_space_freed_title.setWordWrap(False)

        self.dashboard_ram_card_layout_2.addWidget(self.total_space_freed_title)

        self.total_space_freed_value = QLabel(self.total_space_freed)
        self.total_space_freed_value.setObjectName(u"total_space_freed_value")
        self.total_space_freed_value.setFont(font10)

        self.dashboard_ram_card_layout_2.addWidget(self.total_space_freed_value)


        self.horizontalLayout_19.addWidget(self.total_space_freed)

        self.total_alerts = QFrame(self.totals_frame)
        self.total_alerts.setObjectName(u"total_alerts")
        self.total_alerts.setMinimumSize(QSize(70, 77))
        self.total_alerts.setMaximumSize(QSize(16777215, 53533))
        self.total_alerts.setFrameShape(QFrame.Shape.Box)
        self.total_alerts.setFrameShadow(QFrame.Shadow.Plain)
        self.dashboard_gpu_card_layout_2 = QVBoxLayout(self.total_alerts)
        self.dashboard_gpu_card_layout_2.setSpacing(6)
        self.dashboard_gpu_card_layout_2.setObjectName(u"dashboard_gpu_card_layout_2")
        self.dashboard_gpu_card_layout_2.setContentsMargins(10, 10, 10, 10)
        self.total_alerts_title = QLabel(self.total_alerts)
        self.total_alerts_title.setObjectName(u"total_alerts_title")
        self.total_alerts_title.setFont(font9)
        self.total_alerts_title.setScaledContents(True)
        self.total_alerts_title.setWordWrap(False)

        self.dashboard_gpu_card_layout_2.addWidget(self.total_alerts_title)

        self.total_alerts_value = QLabel(self.total_alerts)
        self.total_alerts_value.setObjectName(u"total_alerts_value")
        self.total_alerts_value.setFont(font10)

        self.dashboard_gpu_card_layout_2.addWidget(self.total_alerts_value)


        self.horizontalLayout_19.addWidget(self.total_alerts)


        self.history_scroll_contents_layout.addWidget(self.totals_frame)

        self.history_scroll.setWidget(self.history_scroll_contents)

        self.history_layout.addWidget(self.history_scroll)

        self.stacked_widget.addWidget(self.history_page)
        self.cpu_detail_page = QWidget()
        self.cpu_detail_page.setObjectName(u"cpu_detail_page")
        self.cpu_detail_layout = QVBoxLayout(self.cpu_detail_page)
        self.cpu_detail_layout.setSpacing(10)
        self.cpu_detail_layout.setObjectName(u"cpu_detail_layout")
        self.cpu_detail_layout.setContentsMargins(20, 20, 20, 20)
        self.cpu_back_button = QToolButton(self.cpu_detail_page)
        self.cpu_back_button.setObjectName(u"cpu_back_button")
        self.cpu_back_button.setMaximumSize(QSize(120, 29))
        self.cpu_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.cpu_detail_layout.addWidget(self.cpu_back_button)

        self.cpu_detail_title = QLabel(self.cpu_detail_page)
        self.cpu_detail_title.setObjectName(u"cpu_detail_title")
        self.cpu_detail_title.setMinimumSize(QSize(225, 60))
        self.cpu_detail_title.setMaximumSize(QSize(225, 600))
        self.cpu_detail_title.setBaseSize(QSize(0, 0))
        self.cpu_detail_title.setFont(font5)
        self.cpu_detail_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.cpu_detail_layout.addWidget(self.cpu_detail_title)

        self.frame_8 = QFrame(self.cpu_detail_page)
        self.frame_8.setObjectName(u"frame_8")
        self.frame_8.setMaximumSize(QSize(500, 16777215))
        self.frame_8.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_8.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_30 = QVBoxLayout(self.frame_8)
        self.verticalLayout_30.setObjectName(u"verticalLayout_30")
        self.cpu_info_label = QLabel(self.frame_8)
        self.cpu_info_label.setObjectName(u"cpu_info_label")
        font32 = QFont()
        font32.setPointSize(15)
        font32.setBold(False)
        self.cpu_info_label.setFont(font32)
        self.cpu_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.cpu_info_label.setWordWrap(True)

        self.verticalLayout_30.addWidget(self.cpu_info_label)


        self.cpu_detail_layout.addWidget(self.frame_8)

        self.cpu_tabWidget = QTabWidget(self.cpu_detail_page)
        self.cpu_tabWidget.setObjectName(u"cpu_tabWidget")
        self.cpu_tabWidget.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.cpu_tabWidget.setTabPosition(QTabWidget.TabPosition.North)
        self.cpu_tabWidget.setTabShape(QTabWidget.TabShape.Rounded)
        self.cpu_tabWidget.setElideMode(Qt.TextElideMode.ElideNone)
        self.cpu_tabWidget.setUsesScrollButtons(False)
        self.cpu_tabWidget.setDocumentMode(False)
        self.cpu_tabWidget.setTabsClosable(False)
        self.cpu_tabWidget.setMovable(False)
        self.cpu_tabWidget.setTabBarAutoHide(False)
        self.load = QWidget()
        self.load.setObjectName(u"load")
        self.load.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.cpu_tabWidget.addTab(self.load, "")
        self.temperature = QWidget()
        self.temperature.setObjectName(u"temperature")
        self.temperature.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.cpu_tabWidget.addTab(self.temperature, "")
        self.fan_speed = QWidget()
        self.fan_speed.setObjectName(u"fan_speed")
        self.fan_speed.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.cpu_tabWidget.addTab(self.fan_speed, "")

        self.cpu_detail_layout.addWidget(self.cpu_tabWidget)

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
        self.gpu_back_button.setMaximumSize(QSize(120, 29))
        self.gpu_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.gpu_detail_layout.addWidget(self.gpu_back_button)

        self.gpu_detail_title = QLabel(self.gpu_detail_page)
        self.gpu_detail_title.setObjectName(u"gpu_detail_title")
        self.gpu_detail_title.setMinimumSize(QSize(225, 60))
        self.gpu_detail_title.setMaximumSize(QSize(225, 600))
        self.gpu_detail_title.setFont(font5)
        self.gpu_detail_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gpu_detail_layout.addWidget(self.gpu_detail_title, 0, Qt.AlignmentFlag.AlignLeft)

        self.frame_9 = QFrame(self.gpu_detail_page)
        self.frame_9.setObjectName(u"frame_9")
        self.frame_9.setMaximumSize(QSize(500, 16777215))
        self.frame_9.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_9.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_36 = QVBoxLayout(self.frame_9)
        self.verticalLayout_36.setObjectName(u"verticalLayout_36")
        self.gpu_info_label = QLabel(self.frame_9)
        self.gpu_info_label.setObjectName(u"gpu_info_label")
        self.gpu_info_label.setFont(font32)
        self.gpu_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.gpu_info_label.setWordWrap(True)

        self.verticalLayout_36.addWidget(self.gpu_info_label)


        self.gpu_detail_layout.addWidget(self.frame_9)

        self.gpu_tabWidget = QTabWidget(self.gpu_detail_page)
        self.gpu_tabWidget.setObjectName(u"gpu_tabWidget")
        self.gpu_tabWidget.setUsesScrollButtons(False)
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
        self.ram_back_button.setMaximumSize(QSize(120, 29))
        self.ram_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.ram_detail_layout.addWidget(self.ram_back_button)

        self.ram_detail_scroll = QScrollArea(self.ram_detail_page)
        self.ram_detail_scroll.setObjectName(u"ram_detail_scroll")
        self.ram_detail_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.ram_detail_scroll.setWidgetResizable(True)
        self.ram_detail_content = QWidget()
        self.ram_detail_content.setObjectName(u"ram_detail_content")
        self.ram_detail_content.setGeometry(QRect(0, 0, 675, 664))
        self.ram_detail_content_layout = QVBoxLayout(self.ram_detail_content)
        self.ram_detail_content_layout.setSpacing(12)
        self.ram_detail_content_layout.setObjectName(u"ram_detail_content_layout")
        self.ram_detail_content_layout.setContentsMargins(6, 6, 6, 6)
        self.ram_header_frame = QFrame(self.ram_detail_content)
        self.ram_header_frame.setObjectName(u"ram_header_frame")
        self.ram_header_frame.setFrameShape(QFrame.Shape.Box)
        self.ram_header_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.ram_header_layout = QVBoxLayout(self.ram_header_frame)
        self.ram_header_layout.setSpacing(6)
        self.ram_header_layout.setObjectName(u"ram_header_layout")
        self.ram_header_layout.setContentsMargins(12, 12, 12, 12)
        self.ram_detail_title = QLabel(self.ram_header_frame)
        self.ram_detail_title.setObjectName(u"ram_detail_title")
        self.ram_detail_title.setFont(font5)

        self.ram_header_layout.addWidget(self.ram_detail_title)

        self.ram_info_label = QLabel(self.ram_header_frame)
        self.ram_info_label.setObjectName(u"ram_info_label")
        self.ram_info_label.setFont(font13)
        self.ram_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.ram_info_label.setWordWrap(True)

        self.ram_header_layout.addWidget(self.ram_info_label)


        self.ram_detail_content_layout.addWidget(self.ram_header_frame)

        self.ram_top_row_layout = QHBoxLayout()
        self.ram_top_row_layout.setSpacing(12)
        self.ram_top_row_layout.setObjectName(u"ram_top_row_layout")
        self.ram_overview_frame = QFrame(self.ram_detail_content)
        self.ram_overview_frame.setObjectName(u"ram_overview_frame")
        self.ram_overview_frame.setMinimumSize(QSize(0, 180))
        self.ram_overview_frame.setFrameShape(QFrame.Shape.Box)
        self.ram_overview_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.ram_overview_layout = QVBoxLayout(self.ram_overview_frame)
        self.ram_overview_layout.setSpacing(8)
        self.ram_overview_layout.setObjectName(u"ram_overview_layout")
        self.ram_overview_layout.setContentsMargins(12, 12, 12, 12)
        self.ram_overview_title = QLabel(self.ram_overview_frame)
        self.ram_overview_title.setObjectName(u"ram_overview_title")
        self.ram_overview_title.setFont(font8)

        self.ram_overview_layout.addWidget(self.ram_overview_title)

        self.ram_overview_grid_frame = QFrame(self.ram_overview_frame)
        self.ram_overview_grid_frame.setObjectName(u"ram_overview_grid_frame")
        self.ram_overview_grid_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.ram_overview_grid = QGridLayout(self.ram_overview_grid_frame)
        self.ram_overview_grid.setObjectName(u"ram_overview_grid")
        self.ram_overview_grid.setHorizontalSpacing(14)
        self.ram_overview_grid.setVerticalSpacing(8)
        self.ram_physical_used_value_label = QLabel(self.ram_overview_grid_frame)
        self.ram_physical_used_value_label.setObjectName(u"ram_physical_used_value_label")
        self.ram_physical_used_value_label.setFont(font12)

        self.ram_overview_grid.addWidget(self.ram_physical_used_value_label, 0, 0, 1, 1)

        self.ram_physical_used_value = QLabel(self.ram_overview_grid_frame)
        self.ram_physical_used_value.setObjectName(u"ram_physical_used_value")
        self.ram_physical_used_value.setFont(font11)
        self.ram_physical_used_value.setWordWrap(True)

        self.ram_overview_grid.addWidget(self.ram_physical_used_value, 0, 1, 1, 1)

        self.ram_physical_available_value_label = QLabel(self.ram_overview_grid_frame)
        self.ram_physical_available_value_label.setObjectName(u"ram_physical_available_value_label")
        self.ram_physical_available_value_label.setFont(font12)

        self.ram_overview_grid.addWidget(self.ram_physical_available_value_label, 0, 2, 1, 1)

        self.ram_physical_available_value = QLabel(self.ram_overview_grid_frame)
        self.ram_physical_available_value.setObjectName(u"ram_physical_available_value")
        self.ram_physical_available_value.setFont(font11)
        self.ram_physical_available_value.setWordWrap(True)

        self.ram_overview_grid.addWidget(self.ram_physical_available_value, 0, 3, 1, 1)

        self.ram_physical_usage_value_label = QLabel(self.ram_overview_grid_frame)
        self.ram_physical_usage_value_label.setObjectName(u"ram_physical_usage_value_label")
        self.ram_physical_usage_value_label.setFont(font12)

        self.ram_overview_grid.addWidget(self.ram_physical_usage_value_label, 1, 0, 1, 1)

        self.ram_physical_usage_value = QLabel(self.ram_overview_grid_frame)
        self.ram_physical_usage_value.setObjectName(u"ram_physical_usage_value")
        self.ram_physical_usage_value.setFont(font11)
        self.ram_physical_usage_value.setWordWrap(True)

        self.ram_overview_grid.addWidget(self.ram_physical_usage_value, 1, 1, 1, 1)

        self.ram_virtual_used_value_label = QLabel(self.ram_overview_grid_frame)
        self.ram_virtual_used_value_label.setObjectName(u"ram_virtual_used_value_label")
        self.ram_virtual_used_value_label.setFont(font12)

        self.ram_overview_grid.addWidget(self.ram_virtual_used_value_label, 1, 2, 1, 1)

        self.ram_virtual_used_value = QLabel(self.ram_overview_grid_frame)
        self.ram_virtual_used_value.setObjectName(u"ram_virtual_used_value")
        self.ram_virtual_used_value.setFont(font11)
        self.ram_virtual_used_value.setWordWrap(True)

        self.ram_overview_grid.addWidget(self.ram_virtual_used_value, 1, 3, 1, 1)

        self.ram_virtual_available_value_label = QLabel(self.ram_overview_grid_frame)
        self.ram_virtual_available_value_label.setObjectName(u"ram_virtual_available_value_label")
        self.ram_virtual_available_value_label.setFont(font12)

        self.ram_overview_grid.addWidget(self.ram_virtual_available_value_label, 2, 0, 1, 1)

        self.ram_virtual_available_value = QLabel(self.ram_overview_grid_frame)
        self.ram_virtual_available_value.setObjectName(u"ram_virtual_available_value")
        self.ram_virtual_available_value.setFont(font11)
        self.ram_virtual_available_value.setWordWrap(True)

        self.ram_overview_grid.addWidget(self.ram_virtual_available_value, 2, 1, 1, 1)

        self.ram_virtual_usage_value_label = QLabel(self.ram_overview_grid_frame)
        self.ram_virtual_usage_value_label.setObjectName(u"ram_virtual_usage_value_label")
        self.ram_virtual_usage_value_label.setFont(font12)

        self.ram_overview_grid.addWidget(self.ram_virtual_usage_value_label, 2, 2, 1, 1)

        self.ram_virtual_usage_value = QLabel(self.ram_overview_grid_frame)
        self.ram_virtual_usage_value.setObjectName(u"ram_virtual_usage_value")
        self.ram_virtual_usage_value.setFont(font11)
        self.ram_virtual_usage_value.setWordWrap(True)

        self.ram_overview_grid.addWidget(self.ram_virtual_usage_value, 2, 3, 1, 1)


        self.ram_overview_layout.addWidget(self.ram_overview_grid_frame)


        self.ram_top_row_layout.addWidget(self.ram_overview_frame)

        self.ram_health_frame = QFrame(self.ram_detail_content)
        self.ram_health_frame.setObjectName(u"ram_health_frame")
        self.ram_health_frame.setMinimumSize(QSize(320, 180))
        self.ram_health_frame.setFrameShape(QFrame.Shape.Box)
        self.ram_health_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.ram_health_layout = QVBoxLayout(self.ram_health_frame)
        self.ram_health_layout.setSpacing(8)
        self.ram_health_layout.setObjectName(u"ram_health_layout")
        self.ram_health_layout.setContentsMargins(12, 12, 12, 12)
        self.ram_health_title = QLabel(self.ram_health_frame)
        self.ram_health_title.setObjectName(u"ram_health_title")
        self.ram_health_title.setFont(font8)

        self.ram_health_layout.addWidget(self.ram_health_title)

        self.ram_health_content_frame = QFrame(self.ram_health_frame)
        self.ram_health_content_frame.setObjectName(u"ram_health_content_frame")
        self.ram_health_content_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.ram_health_form = QFormLayout(self.ram_health_content_frame)
        self.ram_health_form.setObjectName(u"ram_health_form")
        self.ram_health_form.setHorizontalSpacing(14)
        self.ram_health_form.setVerticalSpacing(8)
        self.ram_health_status_value_label = QLabel(self.ram_health_content_frame)
        self.ram_health_status_value_label.setObjectName(u"ram_health_status_value_label")
        self.ram_health_status_value_label.setFont(font12)

        self.ram_health_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.ram_health_status_value_label)

        self.ram_health_status_value = QLabel(self.ram_health_content_frame)
        self.ram_health_status_value.setObjectName(u"ram_health_status_value")
        self.ram_health_status_value.setFont(font11)
        self.ram_health_status_value.setWordWrap(True)

        self.ram_health_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.ram_health_status_value)

        self.ram_pressure_value_label = QLabel(self.ram_health_content_frame)
        self.ram_pressure_value_label.setObjectName(u"ram_pressure_value_label")
        self.ram_pressure_value_label.setFont(font12)

        self.ram_health_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.ram_pressure_value_label)

        self.ram_pressure_value = QLabel(self.ram_health_content_frame)
        self.ram_pressure_value.setObjectName(u"ram_pressure_value")
        self.ram_pressure_value.setFont(font11)
        self.ram_pressure_value.setWordWrap(True)

        self.ram_health_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.ram_pressure_value)

        self.ram_paging_value_label = QLabel(self.ram_health_content_frame)
        self.ram_paging_value_label.setObjectName(u"ram_paging_value_label")
        self.ram_paging_value_label.setFont(font12)

        self.ram_health_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.ram_paging_value_label)

        self.ram_paging_value = QLabel(self.ram_health_content_frame)
        self.ram_paging_value.setObjectName(u"ram_paging_value")
        self.ram_paging_value.setFont(font11)
        self.ram_paging_value.setWordWrap(True)

        self.ram_health_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.ram_paging_value)


        self.ram_health_layout.addWidget(self.ram_health_content_frame)


        self.ram_top_row_layout.addWidget(self.ram_health_frame)


        self.ram_detail_content_layout.addLayout(self.ram_top_row_layout)

        self.ram_trend_frame = QFrame(self.ram_detail_content)
        self.ram_trend_frame.setObjectName(u"ram_trend_frame")
        self.ram_trend_frame.setMinimumSize(QSize(0, 320))
        self.ram_trend_frame.setFrameShape(QFrame.Shape.Box)
        self.ram_trend_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.ram_trend_layout = QVBoxLayout(self.ram_trend_frame)
        self.ram_trend_layout.setSpacing(8)
        self.ram_trend_layout.setObjectName(u"ram_trend_layout")
        self.ram_trend_layout.setContentsMargins(12, 12, 12, 12)
        self.ram_trend_title = QLabel(self.ram_trend_frame)
        self.ram_trend_title.setObjectName(u"ram_trend_title")
        self.ram_trend_title.setFont(font8)

        self.ram_trend_layout.addWidget(self.ram_trend_title)

        self.ram_trend_subtitle = QLabel(self.ram_trend_frame)
        self.ram_trend_subtitle.setObjectName(u"ram_trend_subtitle")
        self.ram_trend_subtitle.setFont(font11)
        self.ram_trend_subtitle.setWordWrap(True)

        self.ram_trend_layout.addWidget(self.ram_trend_subtitle)

        self.ram_chart_container = QFrame(self.ram_trend_frame)
        self.ram_chart_container.setObjectName(u"ram_chart_container")
        self.ram_chart_container.setMinimumSize(QSize(0, 240))
        self.ram_chart_container.setFrameShape(QFrame.Shape.StyledPanel)
        self.ram_chart_container.setFrameShadow(QFrame.Shadow.Raised)
        self.ram_chart_container_layout = QVBoxLayout(self.ram_chart_container)
        self.ram_chart_container_layout.setSpacing(0)
        self.ram_chart_container_layout.setObjectName(u"ram_chart_container_layout")
        self.ram_chart_container_layout.setContentsMargins(0, 0, 0, 0)
        self.ram_chart_placeholder = QLabel(self.ram_chart_container)
        self.ram_chart_placeholder.setObjectName(u"ram_chart_placeholder")
        self.ram_chart_placeholder.setFont(font14)
        self.ram_chart_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.ram_chart_container_layout.addWidget(self.ram_chart_placeholder)


        self.ram_trend_layout.addWidget(self.ram_chart_container)


        self.ram_detail_content_layout.addWidget(self.ram_trend_frame)

        self.ram_detail_spacer = QSpacerItem(20, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.ram_detail_content_layout.addItem(self.ram_detail_spacer)

        self.ram_detail_scroll.setWidget(self.ram_detail_content)

        self.ram_detail_layout.addWidget(self.ram_detail_scroll)

        self.stacked_widget.addWidget(self.ram_detail_page)
        self.disk_detail_page = QWidget()
        self.disk_detail_page.setObjectName(u"disk_detail_page")
        self.disk_detail_layout = QVBoxLayout(self.disk_detail_page)
        self.disk_detail_layout.setSpacing(10)
        self.disk_detail_layout.setObjectName(u"disk_detail_layout")
        self.disk_detail_layout.setContentsMargins(20, 20, 20, 20)
        self.disk_back_button = QToolButton(self.disk_detail_page)
        self.disk_back_button.setObjectName(u"disk_back_button")
        self.disk_back_button.setMaximumSize(QSize(120, 29))
        self.disk_back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.disk_detail_layout.addWidget(self.disk_back_button)

        self.disk_detail_scroll = QScrollArea(self.disk_detail_page)
        self.disk_detail_scroll.setObjectName(u"disk_detail_scroll")
        self.disk_detail_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.disk_detail_scroll.setWidgetResizable(True)
        self.disk_detail_content = QWidget()
        self.disk_detail_content.setObjectName(u"disk_detail_content")
        self.disk_detail_content.setGeometry(QRect(0, 0, 533, 866))
        self.disk_detail_content_layout = QVBoxLayout(self.disk_detail_content)
        self.disk_detail_content_layout.setSpacing(12)
        self.disk_detail_content_layout.setObjectName(u"disk_detail_content_layout")
        self.disk_detail_content_layout.setContentsMargins(6, 6, 6, 6)
        self.disk_header_frame = QFrame(self.disk_detail_content)
        self.disk_header_frame.setObjectName(u"disk_header_frame")
        self.disk_header_frame.setFrameShape(QFrame.Shape.Box)
        self.disk_header_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.disk_header_layout = QVBoxLayout(self.disk_header_frame)
        self.disk_header_layout.setSpacing(6)
        self.disk_header_layout.setObjectName(u"disk_header_layout")
        self.disk_header_layout.setContentsMargins(12, 12, 12, 12)
        self.disk_detail_title = QLabel(self.disk_header_frame)
        self.disk_detail_title.setObjectName(u"disk_detail_title")
        self.disk_detail_title.setFont(font5)

        self.disk_header_layout.addWidget(self.disk_detail_title)

        self.disk_info_label = QLabel(self.disk_header_frame)
        self.disk_info_label.setObjectName(u"disk_info_label")
        self.disk_info_label.setFont(font13)
        self.disk_info_label.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.disk_info_label.setWordWrap(True)

        self.disk_header_layout.addWidget(self.disk_info_label)


        self.disk_detail_content_layout.addWidget(self.disk_header_frame)

        self.disk_top_row_layout = QHBoxLayout()
        self.disk_top_row_layout.setSpacing(12)
        self.disk_top_row_layout.setObjectName(u"disk_top_row_layout")
        self.disk_overview_frame = QFrame(self.disk_detail_content)
        self.disk_overview_frame.setObjectName(u"disk_overview_frame")
        self.disk_overview_frame.setMinimumSize(QSize(0, 220))
        self.disk_overview_frame.setFrameShape(QFrame.Shape.Box)
        self.disk_overview_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.verticalLayout_32 = QVBoxLayout(self.disk_overview_frame)
        self.verticalLayout_32.setSpacing(8)
        self.verticalLayout_32.setObjectName(u"verticalLayout_32")
        self.verticalLayout_32.setContentsMargins(12, 12, 12, 12)
        self.disk_overview_title = QLabel(self.disk_overview_frame)
        self.disk_overview_title.setObjectName(u"disk_overview_title")
        self.disk_overview_title.setFont(font8)

        self.verticalLayout_32.addWidget(self.disk_overview_title)

        self.disk_detail_usage_bar = QProgressBar(self.disk_overview_frame)
        self.disk_detail_usage_bar.setObjectName(u"disk_detail_usage_bar")
        self.disk_detail_usage_bar.setMaximumSize(QSize(16777215, 35))
        font33 = QFont()
        font33.setPointSize(11)
        font33.setBold(True)
        self.disk_detail_usage_bar.setFont(font33)
        self.disk_detail_usage_bar.setValue(0)

        self.verticalLayout_32.addWidget(self.disk_detail_usage_bar)

        self.disk_overview_grid_frame = QFrame(self.disk_overview_frame)
        self.disk_overview_grid_frame.setObjectName(u"disk_overview_grid_frame")
        self.disk_overview_grid_frame.setMaximumSize(QSize(350, 16777215))
        self.disk_overview_grid_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.disk_overview_grid = QGridLayout(self.disk_overview_grid_frame)
        self.disk_overview_grid.setObjectName(u"disk_overview_grid")
        self.disk_overview_grid.setHorizontalSpacing(14)
        self.disk_overview_grid.setVerticalSpacing(8)
        self.disk_drive_value_label = QLabel(self.disk_overview_grid_frame)
        self.disk_drive_value_label.setObjectName(u"disk_drive_value_label")
        self.disk_drive_value_label.setFont(font12)

        self.disk_overview_grid.addWidget(self.disk_drive_value_label, 0, 0, 1, 1)

        self.disk_drive_value = QLabel(self.disk_overview_grid_frame)
        self.disk_drive_value.setObjectName(u"disk_drive_value")
        self.disk_drive_value.setFont(font11)
        self.disk_drive_value.setWordWrap(True)

        self.disk_overview_grid.addWidget(self.disk_drive_value, 0, 1, 1, 1)

        self.disk_used_value_label = QLabel(self.disk_overview_grid_frame)
        self.disk_used_value_label.setObjectName(u"disk_used_value_label")
        self.disk_used_value_label.setFont(font12)

        self.disk_overview_grid.addWidget(self.disk_used_value_label, 0, 2, 1, 1)

        self.disk_used_value = QLabel(self.disk_overview_grid_frame)
        self.disk_used_value.setObjectName(u"disk_used_value")
        self.disk_used_value.setFont(font11)
        self.disk_used_value.setWordWrap(True)

        self.disk_overview_grid.addWidget(self.disk_used_value, 0, 3, 1, 1)

        self.disk_free_value_label = QLabel(self.disk_overview_grid_frame)
        self.disk_free_value_label.setObjectName(u"disk_free_value_label")
        self.disk_free_value_label.setFont(font12)

        self.disk_overview_grid.addWidget(self.disk_free_value_label, 1, 0, 1, 1)

        self.disk_free_value = QLabel(self.disk_overview_grid_frame)
        self.disk_free_value.setObjectName(u"disk_free_value")
        self.disk_free_value.setFont(font11)
        self.disk_free_value.setWordWrap(True)

        self.disk_overview_grid.addWidget(self.disk_free_value, 1, 1, 1, 1)

        self.disk_total_value_label = QLabel(self.disk_overview_grid_frame)
        self.disk_total_value_label.setObjectName(u"disk_total_value_label")
        self.disk_total_value_label.setFont(font12)

        self.disk_overview_grid.addWidget(self.disk_total_value_label, 1, 2, 1, 1)

        self.disk_total_value = QLabel(self.disk_overview_grid_frame)
        self.disk_total_value.setObjectName(u"disk_total_value")
        self.disk_total_value.setFont(font11)
        self.disk_total_value.setWordWrap(True)

        self.disk_overview_grid.addWidget(self.disk_total_value, 1, 3, 1, 1)

        self.disk_usage_value_label = QLabel(self.disk_overview_grid_frame)
        self.disk_usage_value_label.setObjectName(u"disk_usage_value_label")
        self.disk_usage_value_label.setFont(font12)

        self.disk_overview_grid.addWidget(self.disk_usage_value_label, 2, 0, 1, 1)

        self.disk_usage_value = QLabel(self.disk_overview_grid_frame)
        self.disk_usage_value.setObjectName(u"disk_usage_value")
        self.disk_usage_value.setFont(font11)
        self.disk_usage_value.setWordWrap(True)

        self.disk_overview_grid.addWidget(self.disk_usage_value, 2, 1, 1, 3)


        self.verticalLayout_32.addWidget(self.disk_overview_grid_frame)


        self.disk_top_row_layout.addWidget(self.disk_overview_frame)

        self.disk_activity_frame = QFrame(self.disk_detail_content)
        self.disk_activity_frame.setObjectName(u"disk_activity_frame")
        self.disk_activity_frame.setMinimumSize(QSize(320, 220))
        self.disk_activity_frame.setFrameShape(QFrame.Shape.Box)
        self.disk_activity_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.disk_activity_layout = QVBoxLayout(self.disk_activity_frame)
        self.disk_activity_layout.setSpacing(8)
        self.disk_activity_layout.setObjectName(u"disk_activity_layout")
        self.disk_activity_layout.setContentsMargins(12, 12, 12, 12)
        self.disk_activity_title = QLabel(self.disk_activity_frame)
        self.disk_activity_title.setObjectName(u"disk_activity_title")
        self.disk_activity_title.setFont(font8)

        self.disk_activity_layout.addWidget(self.disk_activity_title)

        self.disk_activity_content_frame = QFrame(self.disk_activity_frame)
        self.disk_activity_content_frame.setObjectName(u"disk_activity_content_frame")
        self.disk_activity_content_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.disk_activity_form = QFormLayout(self.disk_activity_content_frame)
        self.disk_activity_form.setObjectName(u"disk_activity_form")
        self.disk_activity_form.setHorizontalSpacing(14)
        self.disk_activity_form.setVerticalSpacing(8)
        self.disk_read_speed_value_label = QLabel(self.disk_activity_content_frame)
        self.disk_read_speed_value_label.setObjectName(u"disk_read_speed_value_label")
        self.disk_read_speed_value_label.setFont(font12)

        self.disk_activity_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.disk_read_speed_value_label)

        self.disk_read_speed_value = QLabel(self.disk_activity_content_frame)
        self.disk_read_speed_value.setObjectName(u"disk_read_speed_value")
        self.disk_read_speed_value.setFont(font11)
        self.disk_read_speed_value.setWordWrap(True)

        self.disk_activity_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.disk_read_speed_value)

        self.disk_write_speed_value_label = QLabel(self.disk_activity_content_frame)
        self.disk_write_speed_value_label.setObjectName(u"disk_write_speed_value_label")
        self.disk_write_speed_value_label.setFont(font12)

        self.disk_activity_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.disk_write_speed_value_label)

        self.disk_write_speed_value = QLabel(self.disk_activity_content_frame)
        self.disk_write_speed_value.setObjectName(u"disk_write_speed_value")
        self.disk_write_speed_value.setFont(font11)
        self.disk_write_speed_value.setWordWrap(True)

        self.disk_activity_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.disk_write_speed_value)

        self.disk_active_time_value_label = QLabel(self.disk_activity_content_frame)
        self.disk_active_time_value_label.setObjectName(u"disk_active_time_value_label")
        self.disk_active_time_value_label.setFont(font12)

        self.disk_activity_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.disk_active_time_value_label)

        self.disk_active_time_value = QLabel(self.disk_activity_content_frame)
        self.disk_active_time_value.setObjectName(u"disk_active_time_value")
        self.disk_active_time_value.setFont(font11)
        self.disk_active_time_value.setWordWrap(True)

        self.disk_activity_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.disk_active_time_value)


        self.disk_activity_layout.addWidget(self.disk_activity_content_frame)


        self.disk_top_row_layout.addWidget(self.disk_activity_frame)


        self.disk_detail_content_layout.addLayout(self.disk_top_row_layout)

        self.disk_health_frame = QFrame(self.disk_detail_content)
        self.disk_health_frame.setObjectName(u"disk_health_frame")
        self.disk_health_frame.setMinimumSize(QSize(0, 150))
        self.disk_health_frame.setFrameShape(QFrame.Shape.Box)
        self.disk_health_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.disk_health_layout = QVBoxLayout(self.disk_health_frame)
        self.disk_health_layout.setSpacing(8)
        self.disk_health_layout.setObjectName(u"disk_health_layout")
        self.disk_health_layout.setContentsMargins(12, 12, 12, 12)
        self.disk_health_title = QLabel(self.disk_health_frame)
        self.disk_health_title.setObjectName(u"disk_health_title")
        self.disk_health_title.setFont(font8)

        self.disk_health_layout.addWidget(self.disk_health_title)

        self.disk_health_content_frame = QFrame(self.disk_health_frame)
        self.disk_health_content_frame.setObjectName(u"disk_health_content_frame")
        self.disk_health_content_frame.setFrameShape(QFrame.Shape.NoFrame)
        self.disk_health_form = QFormLayout(self.disk_health_content_frame)
        self.disk_health_form.setObjectName(u"disk_health_form")
        self.disk_health_form.setHorizontalSpacing(14)
        self.disk_health_form.setVerticalSpacing(8)
        self.disk_health_status_value_label = QLabel(self.disk_health_content_frame)
        self.disk_health_status_value_label.setObjectName(u"disk_health_status_value_label")
        self.disk_health_status_value_label.setFont(font12)

        self.disk_health_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.disk_health_status_value_label)

        self.disk_health_status_value = QLabel(self.disk_health_content_frame)
        self.disk_health_status_value.setObjectName(u"disk_health_status_value")
        self.disk_health_status_value.setFont(font11)
        self.disk_health_status_value.setWordWrap(True)

        self.disk_health_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.disk_health_status_value)

        self.disk_capacity_warning_value_label = QLabel(self.disk_health_content_frame)
        self.disk_capacity_warning_value_label.setObjectName(u"disk_capacity_warning_value_label")
        self.disk_capacity_warning_value_label.setFont(font12)

        self.disk_health_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.disk_capacity_warning_value_label)

        self.disk_capacity_warning_value = QLabel(self.disk_health_content_frame)
        self.disk_capacity_warning_value.setObjectName(u"disk_capacity_warning_value")
        self.disk_capacity_warning_value.setFont(font11)
        self.disk_capacity_warning_value.setWordWrap(True)

        self.disk_health_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.disk_capacity_warning_value)

        self.disk_cleanup_hint_value_label = QLabel(self.disk_health_content_frame)
        self.disk_cleanup_hint_value_label.setObjectName(u"disk_cleanup_hint_value_label")
        self.disk_cleanup_hint_value_label.setFont(font12)

        self.disk_health_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.disk_cleanup_hint_value_label)

        self.disk_cleanup_hint_value = QLabel(self.disk_health_content_frame)
        self.disk_cleanup_hint_value.setObjectName(u"disk_cleanup_hint_value")
        self.disk_cleanup_hint_value.setFont(font11)
        self.disk_cleanup_hint_value.setWordWrap(True)

        self.disk_health_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.disk_cleanup_hint_value)


        self.disk_health_layout.addWidget(self.disk_health_content_frame)


        self.disk_detail_content_layout.addWidget(self.disk_health_frame)

        self.disk_trend_frame = QFrame(self.disk_detail_content)
        self.disk_trend_frame.setObjectName(u"disk_trend_frame")
        self.disk_trend_frame.setMinimumSize(QSize(0, 320))
        self.disk_trend_frame.setFrameShape(QFrame.Shape.Box)
        self.disk_trend_frame.setFrameShadow(QFrame.Shadow.Plain)
        self.disk_trend_layout = QVBoxLayout(self.disk_trend_frame)
        self.disk_trend_layout.setSpacing(8)
        self.disk_trend_layout.setObjectName(u"disk_trend_layout")
        self.disk_trend_layout.setContentsMargins(12, 12, 12, 12)
        self.disk_trend_title = QLabel(self.disk_trend_frame)
        self.disk_trend_title.setObjectName(u"disk_trend_title")
        self.disk_trend_title.setFont(font8)

        self.disk_trend_layout.addWidget(self.disk_trend_title)

        self.disk_trend_subtitle = QLabel(self.disk_trend_frame)
        self.disk_trend_subtitle.setObjectName(u"disk_trend_subtitle")
        self.disk_trend_subtitle.setFont(font11)
        self.disk_trend_subtitle.setWordWrap(True)

        self.disk_trend_layout.addWidget(self.disk_trend_subtitle)

        self.disk_chart_container = QFrame(self.disk_trend_frame)
        self.disk_chart_container.setObjectName(u"disk_chart_container")
        self.disk_chart_container.setMinimumSize(QSize(0, 240))
        self.disk_chart_container.setFrameShape(QFrame.Shape.StyledPanel)
        self.disk_chart_container.setFrameShadow(QFrame.Shadow.Raised)
        self.disk_chart_container_layout = QVBoxLayout(self.disk_chart_container)
        self.disk_chart_container_layout.setSpacing(0)
        self.disk_chart_container_layout.setObjectName(u"disk_chart_container_layout")
        self.disk_chart_container_layout.setContentsMargins(0, 0, 0, 0)
        self.disk_chart_placeholder = QLabel(self.disk_chart_container)
        self.disk_chart_placeholder.setObjectName(u"disk_chart_placeholder")
        self.disk_chart_placeholder.setFont(font14)
        self.disk_chart_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.disk_chart_container_layout.addWidget(self.disk_chart_placeholder)


        self.disk_trend_layout.addWidget(self.disk_chart_container)


        self.disk_detail_content_layout.addWidget(self.disk_trend_frame)

        self.disk_detail_spacer = QSpacerItem(20, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.disk_detail_content_layout.addItem(self.disk_detail_spacer)

        self.disk_detail_scroll.setWidget(self.disk_detail_content)

        self.disk_detail_layout.addWidget(self.disk_detail_scroll)

        self.stacked_widget.addWidget(self.disk_detail_page)
        self.settings_page = QWidget()
        self.settings_page.setObjectName(u"settings_page")
        self.settings_page.setMinimumSize(QSize(0, 55))
        self.settings_page.setAutoFillBackground(False)
        self.settings_layout = QVBoxLayout(self.settings_page)
        self.settings_layout.setSpacing(5)
        self.settings_layout.setObjectName(u"settings_layout")
        self.settings_layout.setContentsMargins(12, 12, 12, 12)
        self.scrollArea = QScrollArea(self.settings_page)
        self.scrollArea.setObjectName(u"scrollArea")
        self.scrollArea.setEnabled(True)
        self.scrollArea.setFrameShape(QFrame.Shape.Box)
        self.scrollArea.setWidgetResizable(True)
        self.scrollAreaWidgetContents_2 = QWidget()
        self.scrollAreaWidgetContents_2.setObjectName(u"scrollAreaWidgetContents_2")
        self.scrollAreaWidgetContents_2.setGeometry(QRect(0, 0, 1411, 774))
        self.scrollAreaWidgetContents_2.setMinimumSize(QSize(0, 50))
        self.verticalLayout_39 = QVBoxLayout(self.scrollAreaWidgetContents_2)
        self.verticalLayout_39.setSpacing(12)
        self.verticalLayout_39.setObjectName(u"verticalLayout_39")
        self.settings_title = QLabel(self.scrollAreaWidgetContents_2)
        self.settings_title.setObjectName(u"settings_title")
        self.settings_title.setMinimumSize(QSize(150, 55))
        self.settings_title.setMaximumSize(QSize(150, 255))
        self.settings_title.setFont(font15)
        self.settings_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_39.addWidget(self.settings_title)

        self.general_title = QLabel(self.scrollAreaWidgetContents_2)
        self.general_title.setObjectName(u"general_title")
        self.general_title.setMinimumSize(QSize(0, 0))
        self.general_title.setMaximumSize(QSize(150, 25))
        font34 = QFont()
        font34.setPointSize(15)
        font34.setBold(True)
        self.general_title.setFont(font34)
        self.general_title.setScaledContents(True)
        self.general_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_39.addWidget(self.general_title)

        self.line_6 = QFrame(self.scrollAreaWidgetContents_2)
        self.line_6.setObjectName(u"line_6")
        self.line_6.setMaximumSize(QSize(350, 16777215))
        self.line_6.setFrameShape(QFrame.Shape.HLine)
        self.line_6.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_39.addWidget(self.line_6)

        self.temperature_frame = QFrame(self.scrollAreaWidgetContents_2)
        self.temperature_frame.setObjectName(u"temperature_frame")
        self.temperature_frame.setMinimumSize(QSize(5, 0))
        self.temperature_frame.setMaximumSize(QSize(450, 1000))
        self.temperature_frame.setFrameShape(QFrame.Shape.Box)
        self.temperature_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_31 = QVBoxLayout(self.temperature_frame)
        self.verticalLayout_31.setObjectName(u"verticalLayout_31")
        self.verticalLayout_31.setContentsMargins(7, 7, 7, 7)
        self.frame5 = QFrame(self.temperature_frame)
        self.frame5.setObjectName(u"frame5")
        self.verticalLayout_13 = QVBoxLayout(self.frame5)
        self.verticalLayout_13.setSpacing(8)
        self.verticalLayout_13.setObjectName(u"verticalLayout_13")
        self.label_2 = QLabel(self.frame5)
        self.label_2.setObjectName(u"label_2")

        self.verticalLayout_13.addWidget(self.label_2)

        self.startup_option = QCheckBox(self.frame5)
        self.startup_option.setObjectName(u"startup_option")

        self.verticalLayout_13.addWidget(self.startup_option)

        self.display_text = QLabel(self.frame5)
        self.display_text.setObjectName(u"display_text")
        self.display_text.setMaximumSize(QSize(160, 35))
        self.display_text.setScaledContents(True)
        self.display_text.setWordWrap(False)

        self.verticalLayout_13.addWidget(self.display_text)

        self.display_options = QComboBox(self.frame5)
        self.display_options.addItem("")
        self.display_options.addItem("")
        self.display_options.setObjectName(u"display_options")
        self.display_options.setMaximumSize(QSize(150, 35))

        self.verticalLayout_13.addWidget(self.display_options)


        self.verticalLayout_31.addWidget(self.frame5)

        self.frame6 = QFrame(self.temperature_frame)
        self.frame6.setObjectName(u"frame6")
        self.frame6.setMinimumSize(QSize(0, 0))
        self.verticalLayout_26 = QVBoxLayout(self.frame6)
        self.verticalLayout_26.setSpacing(8)
        self.verticalLayout_26.setObjectName(u"verticalLayout_26")
        self.verticalLayout_26.setContentsMargins(0, 0, 0, 0)

        self.verticalLayout_31.addWidget(self.frame6)


        self.verticalLayout_39.addWidget(self.temperature_frame)

        self.themes_title = QLabel(self.scrollAreaWidgetContents_2)
        self.themes_title.setObjectName(u"themes_title")
        self.themes_title.setMinimumSize(QSize(0, 0))
        self.themes_title.setMaximumSize(QSize(150, 25))
        self.themes_title.setFont(font34)
        self.themes_title.setScaledContents(True)
        self.themes_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_39.addWidget(self.themes_title)

        self.line_5 = QFrame(self.scrollAreaWidgetContents_2)
        self.line_5.setObjectName(u"line_5")
        self.line_5.setMaximumSize(QSize(350, 16777215))
        self.line_5.setFrameShape(QFrame.Shape.HLine)
        self.line_5.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_39.addWidget(self.line_5)

        self.theme_frame_outer = QFrame(self.scrollAreaWidgetContents_2)
        self.theme_frame_outer.setObjectName(u"theme_frame_outer")
        self.theme_frame_outer.setMinimumSize(QSize(5, 100))
        self.theme_frame_outer.setMaximumSize(QSize(450, 255))
        self.theme_frame_outer.setFrameShape(QFrame.Shape.Box)
        self.theme_frame_outer.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_17 = QVBoxLayout(self.theme_frame_outer)
        self.verticalLayout_17.setSpacing(7)
        self.verticalLayout_17.setObjectName(u"verticalLayout_17")
        self.verticalLayout_17.setContentsMargins(7, 7, 7, 7)
        self.theme_frame_inner = QFrame(self.theme_frame_outer)
        self.theme_frame_inner.setObjectName(u"theme_frame_inner")
        self.theme_frame_inner.setMinimumSize(QSize(0, 70))
        self.theme_frame_inner.setMaximumSize(QSize(350, 16777215))
        self.verticalLayout_14 = QVBoxLayout(self.theme_frame_inner)
        self.verticalLayout_14.setObjectName(u"verticalLayout_14")
        self.theme_text = QLabel(self.theme_frame_inner)
        self.theme_text.setObjectName(u"theme_text")
        sizePolicy5.setHeightForWidth(self.theme_text.sizePolicy().hasHeightForWidth())
        self.theme_text.setSizePolicy(sizePolicy5)
        self.theme_text.setMinimumSize(QSize(250, 0))
        self.theme_text.setMaximumSize(QSize(180, 35))
        self.theme_text.setScaledContents(True)
        self.theme_text.setWordWrap(False)

        self.verticalLayout_14.addWidget(self.theme_text)

        self.theme_choices = QFrame(self.theme_frame_inner)
        self.theme_choices.setObjectName(u"theme_choices")
        self.theme_choices.setMinimumSize(QSize(0, 45))
        self.horizontalLayout_12 = QHBoxLayout(self.theme_choices)
        self.horizontalLayout_12.setSpacing(0)
        self.horizontalLayout_12.setObjectName(u"horizontalLayout_12")
        self.horizontalLayout_12.setContentsMargins(5, 5, 5, 5)
        self.auto_option = QRadioButton(self.theme_choices)
        self.theme_buttons = QButtonGroup(MainWindow)
        self.theme_buttons.setObjectName(u"theme_buttons")
        self.theme_buttons.addButton(self.auto_option)
        self.auto_option.setObjectName(u"auto_option")
        self.auto_option.setMinimumSize(QSize(0, 25))
        self.auto_option.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_12.addWidget(self.auto_option)

        self.dark_option = QRadioButton(self.theme_choices)
        self.theme_buttons.addButton(self.dark_option)
        self.dark_option.setObjectName(u"dark_option")
        self.dark_option.setMinimumSize(QSize(0, 25))
        self.dark_option.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_12.addWidget(self.dark_option)

        self.light_option = QRadioButton(self.theme_choices)
        self.theme_buttons.addButton(self.light_option)
        self.light_option.setObjectName(u"light_option")
        self.light_option.setMinimumSize(QSize(0, 25))
        self.light_option.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_12.addWidget(self.light_option)


        self.verticalLayout_14.addWidget(self.theme_choices)


        self.verticalLayout_17.addWidget(self.theme_frame_inner)


        self.verticalLayout_39.addWidget(self.theme_frame_outer)

        self.general_title_4 = QLabel(self.scrollAreaWidgetContents_2)
        self.general_title_4.setObjectName(u"general_title_4")
        self.general_title_4.setMinimumSize(QSize(0, 0))
        self.general_title_4.setMaximumSize(QSize(150, 25))
        self.general_title_4.setFont(font34)
        self.general_title_4.setScaledContents(True)
        self.general_title_4.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_39.addWidget(self.general_title_4)

        self.line_16 = QFrame(self.scrollAreaWidgetContents_2)
        self.line_16.setObjectName(u"line_16")
        self.line_16.setMaximumSize(QSize(350, 16777215))
        self.line_16.setFrameShape(QFrame.Shape.HLine)
        self.line_16.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_39.addWidget(self.line_16)

        self.logging_frame_outer = QFrame(self.scrollAreaWidgetContents_2)
        self.logging_frame_outer.setObjectName(u"logging_frame_outer")
        self.logging_frame_outer.setMinimumSize(QSize(5, 100))
        self.logging_frame_outer.setMaximumSize(QSize(450, 255))
        self.logging_frame_outer.setFrameShape(QFrame.Shape.Box)
        self.logging_frame_outer.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_38 = QVBoxLayout(self.logging_frame_outer)
        self.verticalLayout_38.setSpacing(7)
        self.verticalLayout_38.setObjectName(u"verticalLayout_38")
        self.verticalLayout_38.setContentsMargins(7, 7, 7, 7)
        self.logging_frame_inner = QFrame(self.logging_frame_outer)
        self.logging_frame_inner.setObjectName(u"logging_frame_inner")
        self.logging_frame_inner.setMinimumSize(QSize(0, 70))
        self.logging_frame_inner.setMaximumSize(QSize(350, 16777215))
        self.verticalLayout_15 = QVBoxLayout(self.logging_frame_inner)
        self.verticalLayout_15.setObjectName(u"verticalLayout_15")
        self.theme_text_3 = QLabel(self.logging_frame_inner)
        self.theme_text_3.setObjectName(u"theme_text_3")
        sizePolicy5.setHeightForWidth(self.theme_text_3.sizePolicy().hasHeightForWidth())
        self.theme_text_3.setSizePolicy(sizePolicy5)
        self.theme_text_3.setMinimumSize(QSize(0, 0))
        self.theme_text_3.setMaximumSize(QSize(350, 35))
        self.theme_text_3.setScaledContents(True)
        self.theme_text_3.setWordWrap(False)

        self.verticalLayout_15.addWidget(self.theme_text_3)

        self.logging_choices = QFrame(self.logging_frame_inner)
        self.logging_choices.setObjectName(u"logging_choices")
        self.logging_choices.setMinimumSize(QSize(0, 45))
        self.horizontalLayout_24 = QHBoxLayout(self.logging_choices)
        self.horizontalLayout_24.setSpacing(0)
        self.horizontalLayout_24.setObjectName(u"horizontalLayout_24")
        self.horizontalLayout_24.setContentsMargins(5, 5, 5, 5)
        self.cleanup_logging = QCheckBox(self.logging_choices)
        self.cleanup_logging.setObjectName(u"cleanup_logging")
        self.cleanup_logging.setMinimumSize(QSize(0, 25))
        self.cleanup_logging.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_24.addWidget(self.cleanup_logging)

        self.alerts_logging = QCheckBox(self.logging_choices)
        self.alerts_logging.setObjectName(u"alerts_logging")
        self.alerts_logging.setMinimumSize(QSize(0, 25))
        self.alerts_logging.setMaximumSize(QSize(100, 16777215))

        self.horizontalLayout_24.addWidget(self.alerts_logging)

        self.reports_logging = QCheckBox(self.logging_choices)
        self.reports_logging.setObjectName(u"reports_logging")
        self.reports_logging.setMinimumSize(QSize(0, 25))
        self.reports_logging.setMaximumSize(QSize(120, 16777215))

        self.horizontalLayout_24.addWidget(self.reports_logging)


        self.verticalLayout_15.addWidget(self.logging_choices)


        self.verticalLayout_38.addWidget(self.logging_frame_inner)


        self.verticalLayout_39.addWidget(self.logging_frame_outer)

        self.general_title_3 = QLabel(self.scrollAreaWidgetContents_2)
        self.general_title_3.setObjectName(u"general_title_3")
        self.general_title_3.setMinimumSize(QSize(0, 0))
        self.general_title_3.setMaximumSize(QSize(150, 25))
        self.general_title_3.setFont(font34)
        self.general_title_3.setScaledContents(True)
        self.general_title_3.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_39.addWidget(self.general_title_3)

        self.line_14 = QFrame(self.scrollAreaWidgetContents_2)
        self.line_14.setObjectName(u"line_14")
        self.line_14.setMaximumSize(QSize(350, 16777215))
        self.line_14.setFrameShape(QFrame.Shape.HLine)
        self.line_14.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_39.addWidget(self.line_14)

        self.controls_frame = QFrame(self.scrollAreaWidgetContents_2)
        self.controls_frame.setObjectName(u"controls_frame")
        self.controls_frame.setMinimumSize(QSize(0, 0))
        self.controls_frame.setMaximumSize(QSize(420, 1000))
        self.controls_frame.setFrameShape(QFrame.Shape.Box)
        self.controls_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_37 = QVBoxLayout(self.controls_frame)
        self.verticalLayout_37.setSpacing(12)
        self.verticalLayout_37.setObjectName(u"verticalLayout_37")
        self.controls_frame_inner = QFrame(self.controls_frame)
        self.controls_frame_inner.setObjectName(u"controls_frame_inner")
        self.horizontalLayout_21 = QHBoxLayout(self.controls_frame_inner)
        self.horizontalLayout_21.setSpacing(20)
        self.horizontalLayout_21.setObjectName(u"horizontalLayout_21")
        self.pause_monitoring_button = QToolButton(self.controls_frame_inner)
        self.pause_monitoring_button.setObjectName(u"pause_monitoring_button")
        sizePolicy8 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        sizePolicy8.setHorizontalStretch(0)
        sizePolicy8.setVerticalStretch(0)
        sizePolicy8.setHeightForWidth(self.pause_monitoring_button.sizePolicy().hasHeightForWidth())
        self.pause_monitoring_button.setSizePolicy(sizePolicy8)
        self.pause_monitoring_button.setMinimumSize(QSize(0, 0))
        self.pause_monitoring_button.setMaximumSize(QSize(200, 16777215))
        self.pause_monitoring_button.setSizeIncrement(QSize(0, 0))
        self.pause_monitoring_button.setFont(font28)
        self.pause_monitoring_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.pause_monitoring_button.setAutoFillBackground(False)
        icon8 = QIcon(QIcon.fromTheme(QIcon.ThemeIcon.MediaPlaybackPause))
        self.pause_monitoring_button.setIcon(icon8)
        self.pause_monitoring_button.setAutoRepeatDelay(301)
        self.pause_monitoring_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.pause_monitoring_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.pause_monitoring_button.setAutoRaise(False)

        self.horizontalLayout_21.addWidget(self.pause_monitoring_button)

        self.delete_all_data_button = QToolButton(self.controls_frame_inner)
        self.delete_all_data_button.setObjectName(u"delete_all_data_button")
        sizePolicy8.setHeightForWidth(self.delete_all_data_button.sizePolicy().hasHeightForWidth())
        self.delete_all_data_button.setSizePolicy(sizePolicy8)
        self.delete_all_data_button.setMaximumSize(QSize(200, 16777215))
        self.delete_all_data_button.setFont(font28)
        icon9 = QIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditDelete))
        self.delete_all_data_button.setIcon(icon9)
        self.delete_all_data_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.delete_all_data_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.delete_all_data_button.setAutoRaise(False)

        self.horizontalLayout_21.addWidget(self.delete_all_data_button, 0, Qt.AlignmentFlag.AlignRight)


        self.verticalLayout_37.addWidget(self.controls_frame_inner)


        self.verticalLayout_39.addWidget(self.controls_frame)

        self.verticalSpacer_2 = QSpacerItem(17, 542, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_39.addItem(self.verticalSpacer_2)

        self.scrollArea.setWidget(self.scrollAreaWidgetContents_2)

        self.settings_layout.addWidget(self.scrollArea)

        self.stacked_widget.addWidget(self.settings_page)

        self.horizontalLayout_14.addWidget(self.stacked_widget)


        self.gridLayout_3.addWidget(self.horizontalWidget, 1, 0, 1, 1)

        self.line_2 = QFrame(self.central_widget)
        self.line_2.setObjectName(u"line_2")
        self.line_2.setMaximumSize(QSize(3, 919))
        self.line_2.setWindowOpacity(1.000000000000000)
        self.line_2.setFrameShadow(QFrame.Shadow.Plain)
        self.line_2.setFrameShape(QFrame.Shape.VLine)

        self.gridLayout_3.addWidget(self.line_2, 2, 1, 1, 1)

        MainWindow.setCentralWidget(self.central_widget)

        self.retranslateUi(MainWindow)

        self.ai_analysis_outputs.setCurrentIndex(2)
        self.cpu_tabWidget.setCurrentIndex(2)
        self.gpu_tabWidget.setCurrentIndex(1)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"SeeSyst", None))
        self.icon_main_2.setText("")
        self.title_main_2.setText(QCoreApplication.translate("MainWindow", u"SeeSyst", None))
        self.label_3.setText(QCoreApplication.translate("MainWindow", u"System Monitoring & Optimisation Tool", None))
        self.paused_hint_global.setText(QCoreApplication.translate("MainWindow", u"- Monitoring is paused, resume in settings", None))
        self.sidebar_button.setText("")
#if QT_CONFIG(tooltip)
        self.dash_button.setToolTip(QCoreApplication.translate("MainWindow", u"Overview", None))
#endif // QT_CONFIG(tooltip)
        self.dash_button.setText(QCoreApplication.translate("MainWindow", u"  Dashboard", None))
#if QT_CONFIG(tooltip)
        self.monitoring_button.setToolTip(QCoreApplication.translate("MainWindow", u"Monitoring", None))
#endif // QT_CONFIG(tooltip)
        self.monitoring_button.setText(QCoreApplication.translate("MainWindow", u"  Monitoring", None))
#if QT_CONFIG(tooltip)
        self.cleanup_button.setToolTip(QCoreApplication.translate("MainWindow", u"Cleanup", None))
#endif // QT_CONFIG(tooltip)
        self.cleanup_button.setText(QCoreApplication.translate("MainWindow", u"  Cleanup", None))
#if QT_CONFIG(tooltip)
        self.analysis_button.setToolTip(QCoreApplication.translate("MainWindow", u"Analysis", None))
#endif // QT_CONFIG(tooltip)
        self.analysis_button.setText(QCoreApplication.translate("MainWindow", u"  Analysis", None))
#if QT_CONFIG(tooltip)
        self.history_button.setToolTip(QCoreApplication.translate("MainWindow", u"History", None))
#endif // QT_CONFIG(tooltip)
        self.history_button.setText(QCoreApplication.translate("MainWindow", u"  History", None))
#if QT_CONFIG(tooltip)
        self.settings_button.setToolTip(QCoreApplication.translate("MainWindow", u"Settings", None))
#endif // QT_CONFIG(tooltip)
        self.settings_button.setText(QCoreApplication.translate("MainWindow", u"  Settings", None))
        self.dashboard_title.setText(QCoreApplication.translate("MainWindow", u"Dashboard", None))
        self.greeting_label.setText("")
        self.dashboard_subtitle.setText(QCoreApplication.translate("MainWindow", u"Dashboard for viewing a high level summary of system's health, component trends & recommendations.", None))
        self.priority_metrics_title.setText(QCoreApplication.translate("MainWindow", u"Live Metrics", None))
        self.dashboard_cpu_card.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.dashboard_cpu_card_title.setText(QCoreApplication.translate("MainWindow", u"CPU", None))
        self.dashboard_cpu_card_primary.setText(QCoreApplication.translate("MainWindow", u"0%", None))
        self.dashboard_cpu_card_secondary.setText(QCoreApplication.translate("MainWindow", u"Usage \u2022 Temp \u2022 Load trend", None))
        self.dashboard_gpu_card.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.dashboard_gpu_card_title.setText(QCoreApplication.translate("MainWindow", u"GPU", None))
        self.dashboard_gpu_card_primary.setText(QCoreApplication.translate("MainWindow", u"0%", None))
        self.dashboard_gpu_card_secondary.setText(QCoreApplication.translate("MainWindow", u"Usage \u2022 Temp \u2022 Load trend", None))
        self.dashboard_ram_card.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.dashboard_ram_card_title.setText(QCoreApplication.translate("MainWindow", u"RAM", None))
        self.dashboard_ram_card_primary.setText(QCoreApplication.translate("MainWindow", u"0 GB", None))
        self.dashboard_ram_card_secondary.setText(QCoreApplication.translate("MainWindow", u"Used \u2022 Free \u2022 Pressure", None))
        self.dashboard_disk_card.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.dashboard_disk_card_title.setText(QCoreApplication.translate("MainWindow", u"Disk", None))
        self.dashboard_disk_card_primary.setText(QCoreApplication.translate("MainWindow", u"0%", None))
        self.dashboard_disk_card_secondary.setText(QCoreApplication.translate("MainWindow", u"Activity \u2022 Space \u2022 I/O trend", None))
        self.health_summary_card.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.health_summary_card_title.setText(QCoreApplication.translate("MainWindow", u"Overall Health", None))
        self.overall_health_label.setText(QCoreApplication.translate("MainWindow", u"Status:", None))
        self.overall_health_value.setText(QCoreApplication.translate("MainWindow", u"Healthy", None))
        self.health_score_label.setText(QCoreApplication.translate("MainWindow", u"Health Score:", None))
        self.health_score_value.setText(QCoreApplication.translate("MainWindow", u"92 / 100", None))
        self.storage_summary_card.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.storage_summary_card_title.setText(QCoreApplication.translate("MainWindow", u"Storage & Alerts", None))
        self.disk_space_label.setText(QCoreApplication.translate("MainWindow", u"Disk Free:", None))
        self.disk_space_value.setText(QCoreApplication.translate("MainWindow", u"\u2014 GB", None))
        self.active_alerts_label.setText(QCoreApplication.translate("MainWindow", u"Active Alerts:", None))
        self.active_alerts_value.setText(QCoreApplication.translate("MainWindow", u"0", None))
        self.dashboard_system_profile.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.hardware_profile_title.setText(QCoreApplication.translate("MainWindow", u"System Profile", None))
        self.cpu_profile_value_label.setText(QCoreApplication.translate("MainWindow", u"CPU:", None))
        self.cpu_profile_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.gpu_profile_value_label.setText(QCoreApplication.translate("MainWindow", u"GPU:", None))
        self.gpu_profile_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.ram_profile_value_label.setText(QCoreApplication.translate("MainWindow", u"RAM:", None))
        self.ram_profile_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_profile_value_label.setText(QCoreApplication.translate("MainWindow", u"Primary Disk:", None))
        self.disk_profile_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.motherboard_label.setText(QCoreApplication.translate("MainWindow", u"Motherboard:", None))
        self.motherboard_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.dashboard_alerts_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.dashboard_alerts_title.setText(QCoreApplication.translate("MainWindow", u"Active Alerts", None))

        __sortingEnabled = self.dashboard_alerts_list.isSortingEnabled()
        self.dashboard_alerts_list.setSortingEnabled(False)
        ___qlistwidgetitem = self.dashboard_alerts_list.item(0)
        ___qlistwidgetitem.setText(QCoreApplication.translate("MainWindow", u"Monitor average CPU temperature across sessions", None));
        ___qlistwidgetitem1 = self.dashboard_alerts_list.item(1)
        ___qlistwidgetitem1.setText(QCoreApplication.translate("MainWindow", u"Surface weekly health score trend on dashboard", None));
        ___qlistwidgetitem2 = self.dashboard_alerts_list.item(2)
        ___qlistwidgetitem2.setText(QCoreApplication.translate("MainWindow", u"Highlight most frequent alert category", None));
        ___qlistwidgetitem3 = self.dashboard_alerts_list.item(3)
        ___qlistwidgetitem3.setText(QCoreApplication.translate("MainWindow", u"Add a \u201clast scan status\u201d badge with timestamp", None));
        self.dashboard_alerts_list.setSortingEnabled(__sortingEnabled)

        self.system_health_breakdown_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.system_health_breakdown_title.setText(QCoreApplication.translate("MainWindow", u"System Health Breakdown", None))

        __sortingEnabled1 = self.system_health_breakdown_list.isSortingEnabled()
        self.system_health_breakdown_list.setSortingEnabled(False)
        ___qlistwidgetitem4 = self.system_health_breakdown_list.item(0)
        ___qlistwidgetitem4.setText(QCoreApplication.translate("MainWindow", u"CPU: Stable utilisation with no critical alerts", None));
        ___qlistwidgetitem5 = self.system_health_breakdown_list.item(1)
        ___qlistwidgetitem5.setText(QCoreApplication.translate("MainWindow", u"GPU: Normal operating range", None));
        ___qlistwidgetitem6 = self.system_health_breakdown_list.item(2)
        ___qlistwidgetitem6.setText(QCoreApplication.translate("MainWindow", u"Memory: Moderate pressure during multitasking", None));
        ___qlistwidgetitem7 = self.system_health_breakdown_list.item(3)
        ___qlistwidgetitem7.setText(QCoreApplication.translate("MainWindow", u"Storage: Healthy capacity remaining", None));
        self.system_health_breakdown_list.setSortingEnabled(__sortingEnabled1)

        self.dashboard_trend_summary_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.dashboard_trend_summary_title.setText(QCoreApplication.translate("MainWindow", u"Recent Usage Trends", None))
        self.dashboard_trend_summary_text.setText(QCoreApplication.translate("MainWindow", u"Plot CPU, GPU, RAM, and disk usage side by side in a wider chart area for a clearer live comparison.", None))
        self.show_cpu.setText(QCoreApplication.translate("MainWindow", u"CPU", None))
        self.show_gpu.setText(QCoreApplication.translate("MainWindow", u"GPU", None))
        self.show_disk.setText(QCoreApplication.translate("MainWindow", u"Disk", None))
        self.show_ram.setText(QCoreApplication.translate("MainWindow", u"RAM", None))
        self.dashboard_trend_chart_placeholder.setText(QCoreApplication.translate("MainWindow", u"Wide multi-component usage graph placeholder", None))
        self.monitoring_title.setText(QCoreApplication.translate("MainWindow", u"Monitoring", None))
        self.monitoring_subtitle.setText(QCoreApplication.translate("MainWindow", u"Monitor hardware component's details and view trends over time", None))
#if QT_CONFIG(tooltip)
        self.cpu_frame.setToolTip(QCoreApplication.translate("MainWindow", u"CPU details, click to see more advanced details.", None))
#endif // QT_CONFIG(tooltip)
        self.cpu_label.setText(QCoreApplication.translate("MainWindow", u"CPU", None))
#if QT_CONFIG(tooltip)
        self.cpu_load_bar.setToolTip(QCoreApplication.translate("MainWindow", u"CPU's usage", None))
#endif // QT_CONFIG(tooltip)
        self.cpu_temp_label.setText(QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.cpu_temp_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.cpu_fan_label.setText(QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.cpu_fan_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.cpu_clock_label.setText(QCoreApplication.translate("MainWindow", u"Clock Speed", None))
        self.cpu_clock_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
#if QT_CONFIG(tooltip)
        self.gpu_frame.setToolTip(QCoreApplication.translate("MainWindow", u"GPU details, click to see more advanced details.", None))
#endif // QT_CONFIG(tooltip)
        self.gpu_label.setText(QCoreApplication.translate("MainWindow", u"GPU", None))
#if QT_CONFIG(tooltip)
        self.gpu_load_bar.setToolTip(QCoreApplication.translate("MainWindow", u"GPU's usage", None))
#endif // QT_CONFIG(tooltip)
        self.gpu_temp_label.setText(QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.gpu_temp_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.gpu_fan_label.setText(QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.gpu_fan_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
        self.gpu_clock_label.setText(QCoreApplication.translate("MainWindow", u"Clock Speed", None))
        self.gpu_clock_value.setText(QCoreApplication.translate("MainWindow", u"??", None))
#if QT_CONFIG(tooltip)
        self.ram_frame.setToolTip(QCoreApplication.translate("MainWindow", u"RAM details, click to see more advanced details.", None))
#endif // QT_CONFIG(tooltip)
        self.ram_label.setText(QCoreApplication.translate("MainWindow", u"RAM", None))
#if QT_CONFIG(tooltip)
        self.ram_bar.setToolTip(QCoreApplication.translate("MainWindow", u"RAM usage", None))
#endif // QT_CONFIG(tooltip)
        self.ram_gb_free.setText(QCoreApplication.translate("MainWindow", u"Capacity: 15.7GB / 32GB Memory Free", None))
#if QT_CONFIG(tooltip)
        self.disk_frame.setToolTip(QCoreApplication.translate("MainWindow", u"Storage details, click to see more advanced details.", None))
#endif // QT_CONFIG(tooltip)
        self.disk_label.setText(QCoreApplication.translate("MainWindow", u"Storage", None))
#if QT_CONFIG(tooltip)
        self.disk_bar.setToolTip(QCoreApplication.translate("MainWindow", u"Storage capacity", None))
#endif // QT_CONFIG(tooltip)
        self.read_speed.setText(QCoreApplication.translate("MainWindow", u"Read Speed:", None))
        self.write_speed.setText(QCoreApplication.translate("MainWindow", u"Write Speed:", None))
        self.cleanup_title.setText(QCoreApplication.translate("MainWindow", u"Cleanup", None))
        self.cleanup_subtitle.setText(QCoreApplication.translate("MainWindow", u"Scan and clean target areas to free up disk space", None))
        self.general_title_2.setText(QCoreApplication.translate("MainWindow", u"Overview", None))
        self.overview_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.display_text_2.setText(QCoreApplication.translate("MainWindow", u"Primary Disk:", None))
        self.used_text.setText(QCoreApplication.translate("MainWindow", u"Used: 100GB", None))
        self.free_text.setText(QCoreApplication.translate("MainWindow", u"Free: 5GB", None))
        self.last_scan_text.setText(QCoreApplication.translate("MainWindow", u"Last scan: Never", None))
        self.status_text.setText(QCoreApplication.translate("MainWindow", u"Status: Ready", None))
        self.targets_title.setText(QCoreApplication.translate("MainWindow", u"Targets", None))
        self.targets_frame_outer.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.theme_text_2.setText(QCoreApplication.translate("MainWindow", u"Choose the areas that you wish to scan.", None))
#if QT_CONFIG(tooltip)
        self.target_choices.setToolTip("")
#endif // QT_CONFIG(tooltip)
        self.temp_files_option.setText(QCoreApplication.translate("MainWindow", u"Temporary Files", None))
        self.recycle_bin_option.setText(QCoreApplication.translate("MainWindow", u"Recycle Bin", None))
        self.app_caches_option.setText(QCoreApplication.translate("MainWindow", u"App Caches", None))
        self.log_files_option.setText(QCoreApplication.translate("MainWindow", u"Log Files", None))
        self.targets_title_2.setText(QCoreApplication.translate("MainWindow", u"Results", None))
        self.results_frame_outer.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.selectall_button.setText(QCoreApplication.translate("MainWindow", u"Select All", None))
        self.deselectall_button.setText(QCoreApplication.translate("MainWindow", u"Deselect All", None))
        self.items_found.setText(QCoreApplication.translate("MainWindow", u"Files Found:", None))
        self.total_size.setText(QCoreApplication.translate("MainWindow", u"Total Size:", None))
#if QT_CONFIG(tooltip)
        self.scan_button.setToolTip(QCoreApplication.translate("MainWindow", u"Scan your system using the selected targets.", None))
#endif // QT_CONFIG(tooltip)
        self.scan_button.setText(QCoreApplication.translate("MainWindow", u" Scan", None))
#if QT_CONFIG(tooltip)
        self.clean_button.setToolTip(QCoreApplication.translate("MainWindow", u"Clean the selected files from results.", None))
#endif // QT_CONFIG(tooltip)
        self.clean_button.setText(QCoreApplication.translate("MainWindow", u" Clean", None))
        self.analysis_header_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.analysis_title.setText(QCoreApplication.translate("MainWindow", u"Analysis", None))
        self.analysis_subtitle.setText(QCoreApplication.translate("MainWindow", u"Analyse long term system trends, detect persistent issues, and create recommendations from historical data.", None))
        self.analysis_controls_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.analysis_range_label.setText(QCoreApplication.translate("MainWindow", u"Time Range", None))
        self.analysis_range_combo.setItemText(0, QCoreApplication.translate("MainWindow", u"7 Days", None))
        self.analysis_range_combo.setItemText(1, QCoreApplication.translate("MainWindow", u"30 Days", None))
        self.analysis_range_combo.setItemText(2, QCoreApplication.translate("MainWindow", u"6 Months", None))
        self.analysis_range_combo.setItemText(3, QCoreApplication.translate("MainWindow", u"1 Year", None))

        self.analysis_metric_label.setText(QCoreApplication.translate("MainWindow", u"Focus", None))
        self.analysis_metric_combo.setItemText(0, QCoreApplication.translate("MainWindow", u"All Metrics", None))
        self.analysis_metric_combo.setItemText(1, QCoreApplication.translate("MainWindow", u"Thermals", None))
        self.analysis_metric_combo.setItemText(2, QCoreApplication.translate("MainWindow", u"Usage", None))
        self.analysis_metric_combo.setItemText(3, QCoreApplication.translate("MainWindow", u"Storage", None))

        self.analysis_graph_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.show_ram_analysis.setText(QCoreApplication.translate("MainWindow", u"RAM", None))
        self.show_disk_analysis.setText(QCoreApplication.translate("MainWindow", u"Disk", None))
        self.show_cpu_analysis.setText(QCoreApplication.translate("MainWindow", u"CPU", None))
        self.show_gpu_analysis.setText(QCoreApplication.translate("MainWindow", u"GPU", None))
        self.show_gpu_temp_analysis.setText(QCoreApplication.translate("MainWindow", u"GPU Temp", None))
        self.show_cpu_temp_analysis.setText(QCoreApplication.translate("MainWindow", u"CPU Temp", None))
        self.analysis_graph_subtitle.setText(QCoreApplication.translate("MainWindow", u"Long term trends of component usage & temperatures, data is of daily averages recorded.", None))
        self.analysis_chart_placeholder.setText("")
        self.analysis_graph_title.setText(QCoreApplication.translate("MainWindow", u"Long Term Trends", None))
        self.analysis_graph_summary_cpu.setText(QCoreApplication.translate("MainWindow", u"Avg CPU Temp: --", None))
        self.analysis_graph_summary_ram.setText(QCoreApplication.translate("MainWindow", u"Avg RAM Usage: --", None))
        self.analysis_graph_summary_disk.setText(QCoreApplication.translate("MainWindow", u"Disk Trend: --", None))
        self.bottleneck_status_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.bottleneck_status_title.setText(QCoreApplication.translate("MainWindow", u"Trend Alerts", None))

        __sortingEnabled2 = self.bottleneck_indicators_list.isSortingEnabled()
        self.bottleneck_indicators_list.setSortingEnabled(False)
        ___qlistwidgetitem8 = self.bottleneck_indicators_list.item(0)
        ___qlistwidgetitem8.setText(QCoreApplication.translate("MainWindow", u"Average CPU temperature above threshold across recent sessions", None));
        ___qlistwidgetitem9 = self.bottleneck_indicators_list.item(1)
        ___qlistwidgetitem9.setText(QCoreApplication.translate("MainWindow", u"Memory usage sustained at a high average", None));
        ___qlistwidgetitem10 = self.bottleneck_indicators_list.item(2)
        ___qlistwidgetitem10.setText(QCoreApplication.translate("MainWindow", u"Disk free space decreasing week over week", None));
        ___qlistwidgetitem11 = self.bottleneck_indicators_list.item(3)
        ___qlistwidgetitem11.setText(QCoreApplication.translate("MainWindow", u"Frequent thermal spikes detected during heavy load", None));
        self.bottleneck_indicators_list.setSortingEnabled(__sortingEnabled2)

        self.recommendations_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.recommendations_title.setText(QCoreApplication.translate("MainWindow", u"Analysis Observations", None))
        ___qtablewidgetitem = self.recommendations_table.horizontalHeaderItem(0)
        ___qtablewidgetitem.setText(QCoreApplication.translate("MainWindow", u"Metric", None));
        ___qtablewidgetitem1 = self.recommendations_table.horizontalHeaderItem(1)
        ___qtablewidgetitem1.setText(QCoreApplication.translate("MainWindow", u"Condition", None));
        ___qtablewidgetitem2 = self.recommendations_table.horizontalHeaderItem(2)
        ___qtablewidgetitem2.setText(QCoreApplication.translate("MainWindow", u"Observed Trend", None));
        ___qtablewidgetitem3 = self.recommendations_table.horizontalHeaderItem(3)
        ___qtablewidgetitem3.setText(QCoreApplication.translate("MainWindow", u"Impact", None));
        ___qtablewidgetitem4 = self.recommendations_table.horizontalHeaderItem(4)
        ___qtablewidgetitem4.setText(QCoreApplication.translate("MainWindow", u"Recommendation", None));
        self.ai_analysis_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.ai_analysis_title.setText(QCoreApplication.translate("MainWindow", u"AI Analysis", None))
        self.ai_analysis_subtitle.setText(QCoreApplication.translate("MainWindow", u"Generate an AI summary using the currently selected time range.", None))
        self.run_ai_analysis_button.setText(QCoreApplication.translate("MainWindow", u"Run AI Analysis", None))
        self.ai_analysis_range_value.setText(QCoreApplication.translate("MainWindow", u"7 Days", None))
        self.ai_analysis_status_title.setText(QCoreApplication.translate("MainWindow", u"Status", None))
        self.ai_analysis_range_title.setText(QCoreApplication.translate("MainWindow", u"Selected Range", None))
        self.ai_analysis_status_value.setText(QCoreApplication.translate("MainWindow", u"Ready to run", None))
        self.ai_summary_output.setHtml(QCoreApplication.translate("MainWindow", u"<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><meta charset=\"utf-8\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"hr { height: 1px; border-width: 0; }\n"
"li.unchecked::marker { content: \"\\2610\"; }\n"
"li.checked::marker { content: \"\\2612\"; }\n"
"</style></head><body style=\" font-family:'Segoe UI'; font-size:11pt; font-weight:400; font-style:normal;\">\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><br /></p></body></html>", None))
        self.ai_summary_output.setPlaceholderText(QCoreApplication.translate("MainWindow", u"No analysis created, press 'Run AI Analysis' to generate.", None))
        self.ai_analysis_outputs.setTabText(self.ai_analysis_outputs.indexOf(self.Summary), QCoreApplication.translate("MainWindow", u"Summary", None))
        self.ai_issues_output.setPlaceholderText(QCoreApplication.translate("MainWindow", u"No analysis created, press 'Run AI Analysis' to generate.", None))
        self.ai_analysis_outputs.setTabText(self.ai_analysis_outputs.indexOf(self.Issues), QCoreApplication.translate("MainWindow", u"Issues", None))
        self.ai_recommendations_output.setPlaceholderText(QCoreApplication.translate("MainWindow", u"No analysis created, press 'Run AI Analysis' to generate.", None))
        self.ai_analysis_outputs.setTabText(self.ai_analysis_outputs.indexOf(self.Recommendations), QCoreApplication.translate("MainWindow", u"Recommendations", None))
        self.export_report_button.setText(QCoreApplication.translate("MainWindow", u"Export Report", None))
        self.history_card.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.history_title.setText(QCoreApplication.translate("MainWindow", u"History", None))
        self.history_subtitle.setText(QCoreApplication.translate("MainWindow", u"Review scans, alerts, and cleanup actions over time.", None))
        self.history_view_label.setText(QCoreApplication.translate("MainWindow", u"View:", None))
        self.history_view_combo.setItemText(0, QCoreApplication.translate("MainWindow", u"All Events", None))
        self.history_view_combo.setItemText(1, QCoreApplication.translate("MainWindow", u"Monitoring Alerts", None))
        self.history_view_combo.setItemText(2, QCoreApplication.translate("MainWindow", u"Cleanup Scans", None))
        self.history_view_combo.setItemText(3, QCoreApplication.translate("MainWindow", u"Analysis Reports", None))

        self.history_range_label.setText(QCoreApplication.translate("MainWindow", u"Range:", None))
        self.history_range_combo.setItemText(0, QCoreApplication.translate("MainWindow", u"Last 24h", None))
        self.history_range_combo.setItemText(1, QCoreApplication.translate("MainWindow", u"Last 7 days", None))
        self.history_range_combo.setItemText(2, QCoreApplication.translate("MainWindow", u"Last 30 days", None))
        self.history_range_combo.setItemText(3, QCoreApplication.translate("MainWindow", u"All time", None))

        self.history_refresh_button.setText(QCoreApplication.translate("MainWindow", u"Refresh", None))
        self.cleanup_scans_title.setText(QCoreApplication.translate("MainWindow", u"Cleanup Scans", None))
        self.cleanup_scans_value.setText(QCoreApplication.translate("MainWindow", u"0%", None))
        self.total_space_freed_title.setText(QCoreApplication.translate("MainWindow", u"Total Space Freed", None))
        self.total_space_freed_value.setText(QCoreApplication.translate("MainWindow", u"0 GB", None))
        self.total_alerts_title.setText(QCoreApplication.translate("MainWindow", u"Alerts", None))
        self.total_alerts_value.setText(QCoreApplication.translate("MainWindow", u"0%", None))
        self.cpu_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.cpu_detail_title.setText(QCoreApplication.translate("MainWindow", u"CPU Details", None))
        self.frame_8.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.cpu_info_label.setText(QCoreApplication.translate("MainWindow", u"Details will appear here.", None))
        self.cpu_tabWidget.setTabText(self.cpu_tabWidget.indexOf(self.load), QCoreApplication.translate("MainWindow", u"Load", None))
        self.cpu_tabWidget.setTabText(self.cpu_tabWidget.indexOf(self.temperature), QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.cpu_tabWidget.setTabText(self.cpu_tabWidget.indexOf(self.fan_speed), QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.gpu_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.gpu_detail_title.setText(QCoreApplication.translate("MainWindow", u"GPU Details", None))
        self.frame_9.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.gpu_info_label.setText(QCoreApplication.translate("MainWindow", u"Details will appear here.", None))
        self.gpu_tabWidget.setTabText(self.gpu_tabWidget.indexOf(self.gpu_load_tab), QCoreApplication.translate("MainWindow", u"Load", None))
        self.gpu_tabWidget.setTabText(self.gpu_tabWidget.indexOf(self.gpu_temp_tab), QCoreApplication.translate("MainWindow", u"Temperature", None))
        self.gpu_tabWidget.setTabText(self.gpu_tabWidget.indexOf(self.gpu_fan_tab), QCoreApplication.translate("MainWindow", u"Fan Speed", None))
        self.ram_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.ram_header_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.ram_detail_title.setText(QCoreApplication.translate("MainWindow", u"RAM Details", None))
        self.ram_info_label.setText(QCoreApplication.translate("MainWindow", u"View live memory usage, available RAM, virtual memory pressure, and memory health indicators.", None))
        self.ram_overview_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.ram_overview_title.setText(QCoreApplication.translate("MainWindow", u"Memory Overview", None))
        self.ram_physical_used_value_label.setText(QCoreApplication.translate("MainWindow", u"Physical Used:", None))
        self.ram_physical_used_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.ram_physical_available_value_label.setText(QCoreApplication.translate("MainWindow", u"Physical Available:", None))
        self.ram_physical_available_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.ram_physical_usage_value_label.setText(QCoreApplication.translate("MainWindow", u"Physical Usage:", None))
        self.ram_physical_usage_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.ram_virtual_used_value_label.setText(QCoreApplication.translate("MainWindow", u"Virtual Used:", None))
        self.ram_virtual_used_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.ram_virtual_available_value_label.setText(QCoreApplication.translate("MainWindow", u"Virtual Available:", None))
        self.ram_virtual_available_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.ram_virtual_usage_value_label.setText(QCoreApplication.translate("MainWindow", u"Virtual Usage:", None))
        self.ram_virtual_usage_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.ram_health_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.ram_health_title.setText(QCoreApplication.translate("MainWindow", u"Memory Health", None))
        self.ram_health_status_value_label.setText(QCoreApplication.translate("MainWindow", u"Status:", None))
        self.ram_health_status_value.setText(QCoreApplication.translate("MainWindow", u"Healthy", None))
        self.ram_pressure_value_label.setText(QCoreApplication.translate("MainWindow", u"Pressure:", None))
        self.ram_pressure_value.setText(QCoreApplication.translate("MainWindow", u"Normal", None))
        self.ram_paging_value_label.setText(QCoreApplication.translate("MainWindow", u"Paging:", None))
        self.ram_paging_value.setText(QCoreApplication.translate("MainWindow", u"Low", None))
        self.ram_trend_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.ram_trend_title.setText(QCoreApplication.translate("MainWindow", u"Usage Trend", None))
        self.ram_trend_subtitle.setText(QCoreApplication.translate("MainWindow", u"Track memory usage over time to spot sustained pressure or unusual spikes.", None))
        self.ram_chart_placeholder.setText(QCoreApplication.translate("MainWindow", u"Memory usage chart placeholder", None))
        self.disk_back_button.setText(QCoreApplication.translate("MainWindow", u"< Back to stats", None))
        self.disk_header_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.disk_detail_title.setText(QCoreApplication.translate("MainWindow", u"Disk Details", None))
        self.disk_info_label.setText(QCoreApplication.translate("MainWindow", u"View storage usage, free space, disk activity, and health indicators for your primary drive.", None))
        self.disk_overview_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.disk_overview_title.setText(QCoreApplication.translate("MainWindow", u"Disk Overview", None))
        self.disk_drive_value_label.setText(QCoreApplication.translate("MainWindow", u"Drive:", None))
        self.disk_drive_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_used_value_label.setText(QCoreApplication.translate("MainWindow", u"Used:", None))
        self.disk_used_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_free_value_label.setText(QCoreApplication.translate("MainWindow", u"Free:", None))
        self.disk_free_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_total_value_label.setText(QCoreApplication.translate("MainWindow", u"Total:", None))
        self.disk_total_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_usage_value_label.setText(QCoreApplication.translate("MainWindow", u"Usage:", None))
        self.disk_usage_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_activity_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.disk_activity_title.setText(QCoreApplication.translate("MainWindow", u"Disk Activity", None))
        self.disk_read_speed_value_label.setText(QCoreApplication.translate("MainWindow", u"Read Speed:", None))
        self.disk_read_speed_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_write_speed_value_label.setText(QCoreApplication.translate("MainWindow", u"Write Speed:", None))
        self.disk_write_speed_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_active_time_value_label.setText(QCoreApplication.translate("MainWindow", u"Active Time:", None))
        self.disk_active_time_value.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.disk_health_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.disk_health_title.setText(QCoreApplication.translate("MainWindow", u"Storage Health", None))
        self.disk_health_status_value_label.setText(QCoreApplication.translate("MainWindow", u"Status:", None))
        self.disk_health_status_value.setText(QCoreApplication.translate("MainWindow", u"Healthy", None))
        self.disk_capacity_warning_value_label.setText(QCoreApplication.translate("MainWindow", u"Capacity Warning:", None))
        self.disk_capacity_warning_value.setText(QCoreApplication.translate("MainWindow", u"No warning", None))
        self.disk_cleanup_hint_value_label.setText(QCoreApplication.translate("MainWindow", u"Cleanup Hint:", None))
        self.disk_cleanup_hint_value.setText(QCoreApplication.translate("MainWindow", u"Run cleanup if free space becomes low.", None))
        self.disk_trend_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.disk_trend_title.setText(QCoreApplication.translate("MainWindow", u"Usage Trend", None))
        self.disk_trend_subtitle.setText(QCoreApplication.translate("MainWindow", u"Track storage usage and disk activity over time to spot shrinking free space.", None))
        self.disk_chart_placeholder.setText(QCoreApplication.translate("MainWindow", u"Disk usage chart placeholder", None))
        self.settings_title.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.general_title.setText(QCoreApplication.translate("MainWindow", u"General", None))
        self.temperature_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.label_2.setText(QCoreApplication.translate("MainWindow", u"Startup", None))
        self.startup_option.setText(QCoreApplication.translate("MainWindow", u" Run on startup (Recommended)", None))
        self.display_text.setText(QCoreApplication.translate("MainWindow", u"Temperature Display", None))
        self.display_options.setItemText(0, QCoreApplication.translate("MainWindow", u"Celsius", None))
        self.display_options.setItemText(1, QCoreApplication.translate("MainWindow", u"Fahrenheit", None))

        self.themes_title.setText(QCoreApplication.translate("MainWindow", u"Themes", None))
        self.theme_frame_outer.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.theme_text.setText(QCoreApplication.translate("MainWindow", u"Choose your desired theme", None))
        self.auto_option.setText(QCoreApplication.translate("MainWindow", u"Auto", None))
        self.dark_option.setText(QCoreApplication.translate("MainWindow", u"Dark", None))
        self.light_option.setText(QCoreApplication.translate("MainWindow", u"Light", None))
        self.general_title_4.setText(QCoreApplication.translate("MainWindow", u"Logging", None))
        self.logging_frame_outer.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.theme_text_3.setText(QCoreApplication.translate("MainWindow", u"Select which events are stored in history", None))
        self.cleanup_logging.setText(QCoreApplication.translate("MainWindow", u"Cleanups", None))
        self.alerts_logging.setText(QCoreApplication.translate("MainWindow", u"Alerts", None))
        self.reports_logging.setText(QCoreApplication.translate("MainWindow", u"Report Exports", None))
        self.general_title_3.setText(QCoreApplication.translate("MainWindow", u"Controls", None))
        self.controls_frame.setProperty(u"card", QCoreApplication.translate("MainWindow", u"card", None))
        self.pause_monitoring_button.setText(QCoreApplication.translate("MainWindow", u" Pause Monitoring", None))
        self.delete_all_data_button.setText(QCoreApplication.translate("MainWindow", u" Delete All Data", None))
    # retranslateUi

