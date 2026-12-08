# -*- coding: utf-8 -*-
"""QGIS plugin entry point."""

from .plugin import CopyVisionPlugin


def classFactory(iface):  # pylint: disable=invalid-name
    return CopyVisionPlugin(iface)


def name():
    return "AI Copilot 截图问答"


def description():
    return "框选屏幕区域截图，把截图和问题发送给 AI Copilot 绑定的模型并流式显示回答。"


def version():
    return "1.1.0"


def authorName():
    return "DS"


def icon():
    import os

    return os.path.join(os.path.dirname(__file__), "icon.png")
