"""
_theme loader — 主题预设加载器
================================
加载 brand-presets/ 下的 YAML 主题文件，校验必填字段，
返回 CSS 变量映射、chart_renderer 配色参数、字体与造型 token。

依赖：PyYAML（可选，不可用时回退到简单字符串解析）

用法：
    from _loader import apply_theme, list_themes

    theme = apply_theme("consulting-classic")
    print(theme["css_variables"]["--c-primary"])  # "#708FA3"
    print(theme["series_colors"])                  # ["#708FA3", ...]
"""

import os
import re
from pathlib import Path

# 主题文件所在目录（与本文件同级）
_PRESETS_DIR = Path(__file__).resolve().parent

# ---------- YAML 解析（PyYAML 优先，不可用时回退简单解析） ----------

try:
    import yaml

    def _parse_yaml(text: str) -> dict:
        return yaml.safe_load(text)

except ImportError:
    # 极简 YAML 子集解析：仅处理缩进键值对、列表项、引号字符串
    def _parse_yaml(text: str) -> dict:  # type: ignore[misc]
        """Fallback mini-parser for flat/nested YAML (no anchors/aliases)."""
        import json, subprocess, sys
        # 尝试调用 python -c "import yaml" 作为二次确认
        try:
            subprocess.check_call(
                [sys.executable, "-c", "import yaml"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            import importlib
            yaml_mod = importlib.import_module("yaml")
            return yaml_mod.safe_load(text)
        except Exception:
            pass
        # 最终回退：逐行解析为嵌套 dict
        root: dict = {}
        stack: list[tuple[int, dict]] = [(-1, root)]
        for raw_line in text.splitlines():
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw_line) - len(raw_line.lstrip())
            # 列表项（- "value"）
            if stripped.startswith("- "):
                val = stripped[2:].strip().strip('"').strip("'")
                parent = stack[-1][1]
                last_key = list(parent.keys())[-1] if parent else None
                if last_key and isinstance(parent[last_key], list):
                    parent[last_key].append(val)
                continue
            if ":" not in stripped:
                continue
            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            # 弹出栈直到找到正确的父级缩进
            while stack and indent <= stack[-1][0]:
                stack.pop()
            parent = stack[-1][1]
            if value == "" or value.startswith("#"):
                new_dict: dict = {}
                parent[key] = new_dict
                stack.append((indent, new_dict))
            else:
                # 尝试数字转换
                try:
                    value = int(value) if "." not in value else float(value)
                except (ValueError, TypeError):
                    pass
                parent[key] = value
        return root


# ---------- 必填字段校验 ----------

_REQUIRED_PATHS = [
    ("theme", "name"), ("theme", "label"), ("theme", "mood"), ("theme", "description"),
    ("tokens", "color", "primary"), ("tokens", "color", "primary-dk"),
    ("tokens", "color", "primary-lt"), ("tokens", "color", "secondary"),
    ("tokens", "color", "accent"), ("tokens", "color", "near-black"),
    ("tokens", "color", "dark-gray"), ("tokens", "color", "body"),
    ("tokens", "color", "medium"), ("tokens", "color", "light"),
    ("tokens", "color", "border"), ("tokens", "color", "surface"),
    ("tokens", "color", "white"),
    ("tokens", "font", "heading", "family"), ("tokens", "font", "body", "family"),
    ("tokens", "font", "mono", "family"),
    ("tokens", "shape", "border-radius"), ("tokens", "shape", "decoration"),
    ("tokens", "chart-palette"),
]


def _resolve(data: dict, path: tuple) -> bool:
    """检查嵌套 dict 中是否存在指定路径的键。"""
    cur = data
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return False
        cur = cur[key]
    return True


def _validate(data: dict, theme_name: str) -> None:
    missing = [".".join(p) for p in _REQUIRED_PATHS if not _resolve(data, p)]
    if missing:
        raise ValueError(f"主题 '{theme_name}' 缺少必填字段: {', '.join(missing)}")


# ---------- Token 映射 ----------

# color token key → (CSS 变量名, chart_renderer dict key)
_COLOR_MAP = {
    "primary":    ("--c-primary",    "primary"),
    "primary-dk": ("--c-primary-dk", "primary_dk"),
    "primary-lt": ("--c-primary-lt", "primary_lt"),
    "secondary":  ("--c-secondary",  "secondary"),
    "accent":     ("--c-accent",     "accent"),
    "near-black": ("--c-near-black", "near_black"),
    "dark-gray":  ("--c-dark-gray",  "dark_gray"),
    "body":       ("--c-body",       "body"),
    "medium":     ("--c-medium",     "medium"),
    "light":      ("--c-light",      "light"),
    "border":     ("--c-border",     "border"),
    "surface":    ("--c-surface",    "surface"),
    "white":      ("--c-white",      "white"),
    "success":    ("--c-success",    "success"),
    "warning":    ("--c-warning",    "warning"),
    "danger":     ("--c-danger",     "danger"),
}

# rhythm 默认值
_RHYTHM_DEFAULTS = {
    "content-padding": 40,
    "element-gap": 20,
    "line-height": 1.5,
    "card-padding": 16,
}


def _build_result(data: dict) -> dict:
    """从已校验的 YAML 数据构建最终主题 token 字典。"""
    color = data["tokens"]["color"]
    font = data["tokens"]["font"]
    shape = data["tokens"]["shape"]
    palette = data["tokens"]["chart-palette"]
    rhythm_raw = data["tokens"].get("rhythm", {})

    # CSS 变量
    css_vars: dict[str, str] = {}
    chart_colors: dict[str, str] = {}
    for yaml_key, (css_name, chart_key) in _COLOR_MAP.items():
        hex_val = color.get(yaml_key, color.get(yaml_key.replace("-", "_"), ""))
        css_vars[css_name] = hex_val
        chart_colors[chart_key] = hex_val

    # 节奏 CSS 变量
    for rkey, rdefault in _RHYTHM_DEFAULTS.items():
        rval = rhythm_raw.get(rkey, rdefault)
        css_vars[f"--r-{rkey}"] = str(rval)

    # 造型 CSS 变量
    css_vars["--s-border-radius"] = str(shape["border-radius"])
    css_vars["--s-accent-line-width"] = str(shape.get("accent-line-width", 3))
    css_vars["--s-card-stroke-width"] = str(shape.get("card-stroke-width", 0.5))

    # 字体
    fonts = {
        "heading": font["heading"]["family"],
        "body": font["body"]["family"],
        "mono": font["mono"]["family"],
    }

    # 造型
    shape_out = {
        "border_radius": int(shape["border-radius"]),
        "decoration": shape["decoration"],
        "accent_line_width": int(shape.get("accent-line-width", 3)),
        "card_stroke_width": float(shape.get("card-stroke-width", 0.5)),
    }

    # 节奏（合并默认值）
    rhythm = {}
    for key, default in _RHYTHM_DEFAULTS.items():
        rhythm[key.replace("-", "_")] = rhythm_raw.get(key, default)

    # 图表适配度
    chart_affinity = data.get("tokens", {}).get("chart-affinity", {})

    # 覆盖参数
    overrides = data.get("overrides", {})

    return {
        "css_variables": css_vars,
        "chart_colors": chart_colors,
        "series_colors": list(palette),
        "fonts": fonts,
        "shape": shape_out,
        "rhythm": rhythm,
        "chart_affinity": chart_affinity if chart_affinity else {},
        "overrides": overrides if overrides else {},
    }


# ---------- 公开 API ----------

def apply_theme(theme_name: str) -> dict:
    """
    加载并校验指定主题，返回完整 token 字典。

    Parameters
    ----------
    theme_name : str
        主题标识符（如 "consulting-classic"），对应 <name>.yaml 文件名。

    Returns
    -------
    dict
        包含 css_variables, chart_colors, series_colors, fonts, shape,
        rhythm, chart_affinity, overrides 八个子字典的主题 token。

    Raises
    ------
    FileNotFoundError
        主题文件不存在。
    ValueError
        主题文件缺少必填字段。
    """
    filepath = _PRESETS_DIR / f"{theme_name}.yaml"
    if not filepath.is_file():
        raise FileNotFoundError(f"主题文件不存在: {filepath}")
    text = filepath.read_text(encoding="utf-8")
    data = _parse_yaml(text)
    _validate(data, theme_name)
    return _build_result(data)


def list_themes() -> list[dict]:
    """
    扫描 brand-presets/ 目录，返回所有可用主题的摘要列表。

    Returns
    -------
    list[dict]
        每项包含 name, label, mood, description 四个字段。
    """
    results = []
    for fp in sorted(_PRESETS_DIR.glob("*.yaml")):
        if fp.name.startswith("_"):
            continue
        try:
            data = _parse_yaml(fp.read_text(encoding="utf-8"))
            t = data.get("theme", {})
            results.append({
                "name": t.get("name", fp.stem),
                "label": t.get("label", fp.stem),
                "mood": t.get("mood", ""),
                "description": t.get("description", ""),
            })
        except Exception:
            results.append({"name": fp.stem, "label": fp.stem, "mood": "", "description": "(解析失败)"})
    return results


# ---------- CLI 快捷测试 ----------

if __name__ == "__main__":
    print("=== 可用主题 ===")
    for t in list_themes():
        print(f"  {t['name']:24s}  {t['label']:8s}  {t['description'][:40]}")
    print()
    default = "consulting-classic"
    print(f"=== 加载主题: {default} ===")
    result = apply_theme(default)
    for section, content in result.items():
        print(f"  [{section}]")
        if isinstance(content, dict):
            for k, v in content.items():
                print(f"    {k}: {v}")
        else:
            print(f"    {content}")
