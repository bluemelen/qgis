"""System prompt and a small, token-friendly QGIS project context."""

from qgis.core import QgsProject, QgsSettings

from .i18n import current_language

MAX_LAYERS = 15
MAX_CONTEXT_CHARS = 1800

SYSTEM_PROMPT = """你是一名资深 QGIS 与地理信息专家。用户框选了屏幕中的一块区域发给你，
请仔细阅读截图里的文字、界面元素、地图、表格、数字，然后回答用户的问题。

要求：
1. 用与用户提问相同的语言回答（用户用中文就用中文）。
2. 只依据截图和项目信息回答，不要编造截图里看不到的数字或文字；看不清就明确说看不清。
3. 如果用户问操作步骤，给出 QGIS 菜单路径或 Processing 工具名称。
4. 如果用户要代码，给出可直接运行的 PyQGIS 代码，放在一个 ```python 代码块里。
5. 回答简洁、分点，先给结论再给细节。"""

SYSTEM_PROMPT_EN = """You are a senior QGIS and geospatial expert. The user selected a region of their
screen and sent it to you as a screenshot. Read the text, UI elements, map, tables and numbers
in the screenshot carefully, then answer the user's question.

Requirements:
1. Answer in the same language as the user's question.
2. Rely only on the screenshot and the project context; never invent numbers or text that are
   not visible. If something is unclear, say so explicitly.
3. If the user asks for steps, give QGIS menu paths or Processing tool names.
4. If the user asks for code, provide runnable PyQGIS code in a single ```python code block.
5. Be concise and use short bullet points; give the conclusion first, then details."""


def system_prompt():
    return SYSTEM_PROMPT_EN if current_language() == "en" else SYSTEM_PROMPT


def _crs_name(project, en=False):
    try:
        crs = project.crs()
        if crs.isValid():
            return f"{crs.description()} ({crs.authid()})"
    except Exception:
        pass
    return "unknown" if en else "未知"


def _layer_kind(layer, en=False):
    try:
        from qgis.core import QgsMapLayer

        t = layer.type()
        if t == QgsMapLayer.VectorLayer:
            g = layer.geometryType()
            if en:
                return {0: "vector point", 1: "vector line", 2: "vector polygon"}.get(
                    int(g), "vector"
                )
            return {0: "矢量-点", 1: "矢量-线", 2: "矢量-面"}.get(int(g), "矢量")
        if t == QgsMapLayer.RasterLayer:
            return "raster" if en else "栅格"
        if t == QgsMapLayer.PluginLayer:
            return "plugin layer" if en else "插件图层"
        if t == QgsMapLayer.MeshLayer:
            return "mesh" if en else "网格"
        if t == QgsMapLayer.PointCloudLayer:
            return "point cloud" if en else "点云"
        if t == QgsMapLayer.VectorTileLayer:
            return "vector tile" if en else "矢量瓦片"
    except Exception:
        pass
    return "layer" if en else "图层"


def _layer_count(layer):
    try:
        if layer.type() == 0:
            return layer.featureCount()
    except Exception:
        pass
    return None


def project_context(iface=None):
    """Return a short description of the current project, or '' when nothing is open."""
    en = current_language() == "en"
    try:
        project = QgsProject.instance()
        if project is None:
            return ""
        lines = ["【QGIS Current Project】" if en else "【QGIS 当前项目】"]
        try:
            version = QgsSettings().value("qgis/version", "")
        except Exception:
            version = ""
        if version:
            lines.append(f"QGIS version: {version}" if en else f"QGIS 版本：{version}")
        crs_name = _crs_name(project, en)
        lines.append(f"Project CRS: {crs_name}" if en else f"项目坐标系：{crs_name}")

        layers = list(project.mapLayers().values())
        if layers:
            lines.append(f"Layer count: {len(layers)}" if en else f"图层数量：{len(layers)}")
            active = None
            try:
                active = iface.activeLayer() if iface is not None else None
            except Exception:
                active = None
            if active is not None:
                count = _layer_count(active)
                kind = _layer_kind(active, en)
                if en:
                    extra = f", {count} features" if count is not None else ""
                    lines.append(f"Active layer: {active.name()} ({kind}{extra})")
                else:
                    extra = f"，要素数 {count}" if count is not None else ""
                    lines.append(f"活动图层：{active.name()}（{kind}{extra}）")
            lines.append("Layers:" if en else "图层清单：")
            for layer in layers[:MAX_LAYERS]:
                count = _layer_count(layer)
                kind = _layer_kind(layer, en)
                if en:
                    extra = f", {count} features" if count is not None else ""
                    lines.append(f"- {layer.name()} ({kind}{extra})")
                else:
                    extra = f"，{count} 个要素" if count is not None else ""
                    lines.append(f"- {layer.name()}（{kind}{extra}）")
            if len(layers) > MAX_LAYERS:
                remaining = len(layers) - MAX_LAYERS
                lines.append(
                    f"- … {remaining} more layers" if en else f"- …另有 {remaining} 个图层"
                )
        try:
            extent = iface.mapCanvas().extent() if iface is not None else None
            if extent is not None and not extent.isEmpty():
                c = extent.center()
                label = "Canvas center (project CRS)" if en else "画布中心（项目坐标）"
                lines.append(f"{label}: {c.x():.3f}, {c.y():.3f}")
        except Exception:
            pass
        text = "\n".join(lines)
        if len(text) > MAX_CONTEXT_CHARS:
            text = text[:MAX_CONTEXT_CHARS] + "\n…"
        return text
    except Exception:
        return ""
