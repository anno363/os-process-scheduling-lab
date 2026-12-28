#!/usr/bin/env python3
"""生成课程演示幻灯片（可选脚本，需要 python-pptx）。

用法：
    python scripts/make_presentation.py
输出：
    docs/演示幻灯片.pptx
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "演示幻灯片.pptx"
SCREENSHOT = ROOT / "docs" / "screenshot-demo-section.png"
FONT = "微软雅黑"

NAVY = RGBColor(7, 26, 52)
NAVY_SOFT = RGBColor(12, 42, 88)
BLUE = RGBColor(37, 99, 235)
BLUE_LIGHT = RGBColor(239, 246, 255)
CYAN = RGBColor(125, 211, 252)
GREEN = RGBColor(5, 150, 105)
GREEN_LIGHT = RGBColor(220, 252, 231)
AMBER = RGBColor(217, 119, 6)
AMBER_LIGHT = RGBColor(254, 243, 199)
RED = RGBColor(190, 40, 40)
INK = RGBColor(15, 23, 42)
INK_SOFT = RGBColor(51, 65, 85)
MUTED = RGBColor(100, 116, 139)
LINE = RGBColor(226, 232, 240)
WHITE = RGBColor(255, 255, 255)
CANVAS = RGBColor(248, 250, 252)


def set_font(run, size=16, bold=False, color=INK, font=FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", font)


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=16,
    bold=False,
    color=INK,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    line_spacing=1.15,
    margins=(0, 0, 0, 0),
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    set_font(run, size=size, bold=bold, color=color)
    return box


def add_bullets(slide, x, y, w, h, items, size=16, color=INK, bullet_color=BLUE, spacing=8):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for index, item in enumerate(items):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.space_after = Pt(spacing)
        p.line_spacing = 1.18
        run = p.add_run()
        run.text = "•  " + item
        set_font(run, size=size, color=color)
    return box


def add_rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, radius=False):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def add_shape_text(shape, text, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, margin=0.14):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    set_font(run, size=size, bold=bold, color=color)


def add_header(slide, kicker, title, number):
    add_text(slide, 0.65, 0.28, 8.0, 0.3, kicker.upper(), size=10.5, bold=True, color=BLUE)
    add_text(slide, 0.65, 0.55, 12.0, 0.75, title, size=29, bold=True, color=INK)
    add_rect(slide, 0.65, 1.32, 0.75, 0.055, BLUE)
    add_text(
        slide,
        11.95,
        7.08,
        0.75,
        0.25,
        f"{number:02d}",
        size=10,
        bold=True,
        color=MUTED,
        align=PP_ALIGN.RIGHT,
    )


def add_footer(slide, text="OS Scheduling Lab · 题目一 · 进程调度策略的比较与验证"):
    add_text(slide, 0.65, 7.1, 9.0, 0.25, text, size=9, color=MUTED)


def add_card(slide, x, y, w, h, number, title, body, tint=BLUE_LIGHT, accent=BLUE):
    card = add_rect(slide, x, y, w, h, tint, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
    add_rect(slide, x, y, 0.08, h, accent)
    add_text(slide, x + 0.25, y + 0.16, 0.6, 0.35, number, size=12, bold=True, color=accent)
    add_text(slide, x + 0.72, y + 0.14, w - 0.95, 0.4, title, size=17, bold=True, color=INK)
    add_text(slide, x + 0.25, y + 0.62, w - 0.5, h - 0.75, body, size=12.5, color=INK_SOFT)
    return card


def set_cell(cell, text, size=11.5, bold=False, color=INK, fill=None, align=PP_ALIGN.CENTER):
    cell.text_frame.clear()
    cell.text_frame.word_wrap = True
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.08)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.05)
    cell.margin_bottom = Inches(0.05)
    p = cell.text_frame.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    set_font(run, size=size, bold=bold, color=color)
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill


def add_table(slide, x, y, w, col_widths, rows, row_heights, header=True, font_size=11.5):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(sum(row_heights)))
    table = shape.table
    for col, width in enumerate(col_widths):
        table.columns[col].width = Inches(width)
    for row, height in enumerate(row_heights):
        table.rows[row].height = Inches(height)
    for r, row_data in enumerate(rows):
        for c, value in enumerate(row_data):
            fill = NAVY if (header and r == 0) else (WHITE if r % 2 == 1 else RGBColor(246, 249, 253))
            color = WHITE if (header and r == 0) else INK
            set_cell(
                table.cell(r, c),
                str(value),
                size=font_size,
                bold=(header and r == 0),
                color=color,
                fill=fill,
            )
    return table


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]


def new_slide(bg=WHITE):
    slide = prs.slides.add_slide(blank)
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg
    return slide


# ---------------------------------------------------------------- 1 Title
slide = new_slide(NAVY)
add_rect(slide, 0.0, 0.0, 0.22, 7.5, BLUE)
add_text(slide, 0.9, 0.75, 7.5, 0.3, "操作系统原理 · 课内实践", size=12, bold=True, color=CYAN)
add_text(slide, 0.9, 1.35, 7.2, 1.65, "进程调度策略的\n比较与验证", size=42, bold=True, color=WHITE, line_spacing=1.05)
add_text(
    slide,
    0.92,
    3.25,
    6.5,
    0.95,
    "单 CPU 离散时间模型 · FCFS · 非抢占 SJF · RR\n用同一组输入，观察指标如何一起变化",
    size=17,
    color=RGBColor(197, 213, 234),
    line_spacing=1.35,
)
# right rule card
add_rect(slide, 8.15, 1.15, 4.45, 4.55, NAVY_SOFT, RGBColor(56, 98, 155), MSO_SHAPE.ROUNDED_RECTANGLE)
add_text(slide, 8.45, 1.38, 3.8, 0.3, "single-cpu / discrete-time", size=10.5, color=CYAN)
add_text(slide, 8.45, 1.9, 3.75, 0.35, "01  到达即入队", size=15, bold=True, color=WHITE)
add_text(slide, 8.45, 2.26, 3.75, 0.55, "所有进程只在整数到达时刻进入就绪队列。", size=11.5, color=RGBColor(175, 195, 220))
add_text(slide, 8.45, 3.0, 3.75, 0.35, "02  同刻先到先服务", size=15, bold=True, color=WHITE)
add_text(slide, 8.45, 3.36, 3.75, 0.62, "FCFS 同到达按输入顺序；SJF 同执行时间按到达时间再按输入顺序。", size=11.5, color=RGBColor(175, 195, 220))
add_rect(slide, 8.35, 4.2, 4.0, 1.05, RGBColor(18, 59, 122), RGBColor(63, 114, 187), MSO_SHAPE.ROUNDED_RECTANGLE)
add_text(slide, 8.55, 4.34, 3.55, 0.3, "03  RR 的关键同刻规则", size=14, bold=True, color=WHITE)
add_text(slide, 8.55, 4.66, 3.55, 0.48, "时间片到期与新进程到达同刻：新进程先入队，当前进程再回队尾。", size=10.8, color=RGBColor(202, 221, 245))
# pills
for i, label in enumerate(["FCFS", "SJF", "RR", "3—6 个进程"]):
    pill = add_rect(slide, 0.92 + i * 1.62, 5.55, 1.45, 0.46, RGBColor(18, 51, 98), RGBColor(56, 98, 155), MSO_SHAPE.ROUNDED_RECTANGLE)
    add_shape_text(pill, label, size=10.5, bold=True, color=RGBColor(188, 210, 239), align=PP_ALIGN.CENTER, margin=0.06)
add_text(slide, 0.92, 6.55, 7.0, 0.3, "6 人项目组 · 课程演示", size=11, color=RGBColor(137, 163, 196))
slide.notes_slide.notes_text_frame.text = (
    "开场：我们做题目一。核心问题不是简单比较哪个算法更好，而是平均等待、响应时间和逐进程等待之间的关系。"
)

# ---------------------------------------------------------------- 2 Problem
slide = new_slide()
add_header(slide, "Problem & hypotheses", "平均更好，是否每个进程都更好？", 2)
add_text(slide, 0.65, 1.52, 11.9, 0.55, "把直觉写成可检验的假设，而不是先说出结论。", size=16, color=MUTED)
add_card(slide, 0.65, 2.15, 5.85, 1.7, "H1", "SJF 降低平均等待", "但长任务可能被短任务反复推迟，个别进程反而更差。")
add_card(slide, 6.75, 2.15, 5.85, 1.7, "H2", "RR 改善首次响应", "但可能增加平均等待与调度片段数。", RGBColor(255, 251, 235), AMBER)
add_card(slide, 0.65, 4.08, 5.85, 1.7, "H3", "时间片变小", "平均响应可能改善，但平均等待的方向并不固定。", RGBColor(240, 253, 244), GREEN)
add_card(slide, 6.75, 4.08, 5.85, 1.7, "H4", "有限案例的边界", "可以证明存在反例或当前输入下更优，不能证明普遍最优。", RGBColor(254, 242, 242), RED)
add_text(slide, 0.65, 6.22, 11.9, 0.55, "关键动作：先固定模型与规则，再用同一组输入对照。", size=15, bold=True, color=BLUE)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "四个假设分别对应平均值、响应、时间片和结论边界。后面每一页都用数据回应其中一个。"

# ---------------------------------------------------------------- 3 Rules
slide = new_slide()
add_header(slide, "Model & rules", "统一模型与规则", 3)
add_text(slide, 0.65, 1.55, 4.3, 0.35, "模型约束", size=16, bold=True, color=BLUE)
constraints = [
    ("单 CPU", "一次只运行一个进程"),
    ("离散整数时间", "到达/执行/时间片均为整数"),
    ("无 I/O、无切换开销", "只观察调度本身"),
    ("每例 3—6 个进程", "输入规模可控、可手算"),
]
for i, (head, body) in enumerate(constraints):
    y = 1.98 + i * 1.02
    add_rect(slide, 0.65, y, 4.4, 0.82, CANVAS, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(slide, 0.87, y + 0.12, 1.65, 0.3, head, size=12.5, bold=True, color=INK)
    add_text(slide, 0.87, y + 0.44, 3.85, 0.28, body, size=10.8, color=MUTED)

rows = [
    ["算法", "选择规则", "平局 / 抢占"],
    ["FCFS", "先到达者先运行", "同到达按输入顺序；不抢占"],
    ["SJF", "执行时间短者先运行", "同执行时间按到达、输入顺序；不抢占"],
    ["RR", "队首运行一个时间片", "仅时间片到期时切换"],
]
table = add_table(slide, 5.45, 1.62, 7.2, [1.1, 2.5, 3.6], rows, [0.5, 0.68, 0.78, 0.68], font_size=11)
add_rect(slide, 5.45, 4.5, 7.2, 1.55, BLUE_LIGHT, RGBColor(191, 219, 254), MSO_SHAPE.ROUNDED_RECTANGLE)
add_text(slide, 5.72, 4.68, 6.6, 0.3, "RR 的同刻事件规则", size=14, bold=True, color=BLUE)
add_text(slide, 5.72, 5.02, 6.65, 0.75, "时间片到期与新进程到达同时发生：\n新进程先入队 → 当前进程再放回队尾。当前进程恰好完成则不再入队。", size=12.5, color=INK_SOFT)
add_text(slide, 5.45, 6.35, 7.2, 0.35, "规则是人为约定；公开约定，才能比较实现。", size=11.5, color=MUTED)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "强调 RR 同刻规则。换一种约定，轨迹会变，所以规则本身也是实验的一部分。"

# ---------------------------------------------------------------- 4 Demo
slide = new_slide()
add_header(slide, "Interactive lab", "一个可复现的实验台", 4)
if SCREENSHOT.exists():
    slide.shapes.add_picture(str(SCREENSHOT), Inches(0.55), Inches(1.55), width=Inches(6.75))
    add_text(slide, 0.58, 6.78, 6.7, 0.25, "截图：同时到达案例，FCFS；页面可改进程表并重新运行。", size=9.5, color=MUTED)
steps = [
    ("01", "输入", "直接改进程名、到达时间、执行时间；每例 3—6 个进程。"),
    ("02", "切换", "FCFS / 非抢占 SJF / RR；RR 可改时间片。"),
    ("03", "观察", "甘特图式轨迹、逐进程指标、平均与最大等待。"),
    ("04", "对照", "同一输入对比 FCFS、SJF、RR(q1)、RR(q2)。"),
]
for i, (num, head, body) in enumerate(steps):
    y = 1.62 + i * 1.23
    add_text(slide, 7.65, y, 0.55, 0.35, num, size=13, bold=True, color=BLUE)
    add_text(slide, 8.18, y - 0.02, 4.3, 0.35, head, size=15, bold=True, color=INK)
    add_text(slide, 8.18, y + 0.34, 4.3, 0.55, body, size=11.2, color=MUTED)
add_rect(slide, 7.62, 6.25, 4.85, 0.52, CANVAS, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
add_text(slide, 7.82, 6.36, 4.45, 0.3, "重置 · 保存输入 · 保存结果", size=11.5, bold=True, color=INK_SOFT)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "演示：改一个到达时间或时间片，运行后看轨迹与指标变化；再点生成对比。"

# ---------------------------------------------------------------- 5 Results
slide = new_slide()
add_header(slide, "Results", "四组案例：平均值与最坏值", 5)
add_text(slide, 0.65, 1.48, 11.9, 0.4, "格式：平均等待 / 最大等待；RR 使用每个案例的两个时间片。", size=13, color=MUTED)
rows = [
    ["案例", "FCFS", "SJF", "RR(q1)", "RR(q2)"],
    ["同时到达", "7.25 / 16", "4.25 / 10", "q=2：8.25 / 10", "q=3：7.5 / 10"],
    ["长短混合", "9 / 14", "3.8 / 13", "q=2：8.2 / 13", "q=3：9 / 13"],
    ["错时到达", "2.4 / 5", "2.2 / 7", "q=2：2.6 / 7", "q=3：3 / 8"],
    ["指标取舍", "7 / 11", "1.33 / 3", "q=1：2.33 / 3", "q=2：2.67 / 3"],
]
add_table(slide, 0.65, 2.02, 11.9, [2.1, 2.45, 2.35, 2.5, 2.5], rows, [0.52, 0.68, 0.68, 0.68, 0.68], font_size=13)
add_rect(slide, 0.65, 5.52, 11.9, 0.95, RGBColor(240, 253, 244), RGBColor(187, 247, 208), MSO_SHAPE.ROUNDED_RECTANGLE)
add_text(slide, 0.95, 5.68, 11.3, 0.35, "SJF 在四组案例中的平均等待都最低；但这不等于每个进程都更好。", size=15, bold=True, color=GREEN)
add_text(slide, 0.95, 6.04, 11.3, 0.28, "下一步：把平均值拆到逐进程，观察谁承担了代价。", size=11.5, color=INK_SOFT)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "这页给全貌。SJF 平均等待低，但下一张看个体；RR 的平均等待并不总是更低。"

# ---------------------------------------------------------------- 6 Tradeoff
slide = new_slide()
add_header(slide, "Tradeoff case", "关键发现 1：平均值会掩盖个体", 6)
add_text(slide, 0.65, 1.5, 11.9, 0.4, "三个同时到达的进程：P1=10，P2=1，P3=2。", size=13, color=MUTED)

def timeline(slide, label, y, segments):
    add_text(slide, 0.65, y - 0.02, 0.85, 0.35, label, size=13, bold=True, color=INK)
    total = sum(seg[1] for seg in segments)
    x = 1.55
    width_total = 10.9
    colors = {"P1": BLUE, "P2": AMBER, "P3": GREEN}
    for pid, burst in segments:
        width = width_total * burst / total
        shp = add_rect(slide, x, y, max(width, 0.15), 0.55, colors[pid])
        add_shape_text(shp, f"{pid}  {burst}", size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER, margin=0.04)
        x += width

timeline(slide, "FCFS", 1.98, [("P1", 10), ("P2", 1), ("P3", 2)])
timeline(slide, "SJF", 2.72, [("P2", 1), ("P3", 2), ("P1", 10)])
add_text(slide, 1.55, 3.42, 10.9, 0.3, "0  ←  时间  →  13", size=10, color=MUTED, align=PP_ALIGN.CENTER)

kpis = [
    ("平均等待", "7  →  1.33", "改善", GREEN_LIGHT, GREEN),
    ("最大等待", "11  →  3", "改善", GREEN_LIGHT, GREEN),
    ("P1 等待", "0  →  3", "变差", AMBER_LIGHT, AMBER),
]
for i, (label, value, note, bg, accent) in enumerate(kpis):
    x = 0.65 + i * 4.0
    add_rect(slide, x, 4.05, 3.7, 1.45, bg, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(slide, x + 0.25, 4.2, 3.2, 0.3, label, size=11.5, bold=True, color=accent)
    add_text(slide, x + 0.25, 4.55, 3.2, 0.55, value, size=23, bold=True, color=INK)
    add_text(slide, x + 0.25, 5.15, 3.2, 0.25, note, size=10.5, color=accent)
add_rect(slide, 0.65, 5.82, 11.9, 0.78, RGBColor(239, 246, 255), RGBColor(191, 219, 254), MSO_SHAPE.ROUNDED_RECTANGLE)
add_text(slide, 0.95, 5.99, 11.25, 0.35, "平均和最大都改善了，长进程 P1 的等待仍然变差。", size=16, bold=True, color=BLUE)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "这是核心反例。注意不是‘SJF 不好’，而是平均值不能代表每个进程。"

# ---------------------------------------------------------------- 7 RR
slide = new_slide()
add_header(slide, "RR & time slice", "关键发现 2：响应更快，等待不一定更短", 7)
add_text(slide, 0.65, 1.48, 7.4, 0.4, "同时到达案例：FCFS 与 RR 的两个时间片。", size=13, color=MUTED)
chart_data = CategoryChartData()
chart_data.categories = ["FCFS", "RR(q=2)", "RR(q=3)"]
chart_data.add_series("平均等待", (7.25, 8.25, 7.5))
chart_data.add_series("平均响应", (7.25, 3, 4.5))
chart = slide.shapes.add_chart(
    XL_CHART_TYPE.COLUMN_CLUSTERED,
    Inches(0.65),
    Inches(1.95),
    Inches(7.2),
    Inches(4.65),
    chart_data,
).chart
chart.has_title = False
chart.has_legend = True
chart.legend.position = XL_LEGEND_POSITION.BOTTOM
chart.legend.include_in_layout = False
chart.font.name = FONT
chart.font.size = Pt(11)
chart.series[0].format.fill.solid()
chart.series[0].format.fill.fore_color.rgb = BLUE
chart.series[1].format.fill.solid()
chart.series[1].format.fill.fore_color.rgb = GREEN
plot = chart.plots[0]
plot.gap_width = 70
plot.has_data_labels = True
plot.data_labels.font.size = Pt(10)
plot.data_labels.font.color.rgb = INK_SOFT
plot.data_labels.number_format = "0.00"
plot.data_labels.number_format_is_linked = False
chart.value_axis.maximum_scale = 10
chart.value_axis.minimum_scale = 0
chart.value_axis.major_unit = 2
chart.value_axis.has_major_gridlines = True

rr_kpis = [
    ("平均响应", "7.25 → 3", GREEN),
    ("平均等待", "7.25 → 8.25", AMBER),
    ("调度片段", "4 → 10", AMBER),
    ("最大等待", "16 → 10", GREEN),
]
for i, (label, value, color) in enumerate(rr_kpis):
    y = 1.98 + i * 1.05
    add_rect(slide, 8.15, y, 4.35, 0.82, CANVAS, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(slide, 8.35, y + 0.12, 3.95, 0.28, label, size=10.5, bold=True, color=MUTED)
    add_text(slide, 8.35, y + 0.39, 3.95, 0.38, value, size=19, bold=True, color=color)
add_text(slide, 8.15, 6.25, 4.3, 0.35, "RR(q=2) 的代价：更多片段、更长的平均等待。", size=10.8, color=MUTED)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "强调：响应时间短，不代表等待时间短。最大等待下降也不代表平均等待下降。"

# ---------------------------------------------------------------- 8 Sensitivity
slide = new_slide()
add_header(slide, "Sensitivity", "时间片：响应改善，等待方向不定", 8)
add_text(slide, 0.65, 1.48, 11.9, 0.4, "同一案例分别运行 q=2 与 q=3；不把切换开销计入模型。", size=13, color=MUTED)
rows = [
    ["案例", "q=2 平均响应", "q=3 平均响应", "q=2 平均等待", "q=3 平均等待"],
    ["同时到达", "3", "4.5", "8.25", "7.5"],
    ["长短混合", "3", "3.8", "8.2", "9"],
    ["错时到达", "0.6", "1.2", "2.6", "3"],
    ["指标取舍", "1", "1.67", "2.33", "2.67"],
]
add_table(slide, 0.65, 2.0, 11.9, [2.3, 2.35, 2.35, 2.45, 2.45], rows, [0.52, 0.68, 0.68, 0.68, 0.68], font_size=13)
chips = [
    ("响应", "四组案例中，q 变小都改善", GREEN_LIGHT, GREEN),
    ("等待", "有升有降，取决于负载", AMBER_LIGHT, AMBER),
    ("片段", "q 越小，片段数通常越多", BLUE_LIGHT, BLUE),
]
for i, (label, value, bg, accent) in enumerate(chips):
    x = 0.65 + i * 4.0
    add_rect(slide, x, 5.55, 3.7, 0.9, bg, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(slide, x + 0.22, 5.69, 0.65, 0.3, label, size=11.5, bold=True, color=accent)
    add_text(slide, x + 0.82, 5.68, 2.65, 0.5, value, size=11.5, color=INK_SOFT)
add_text(slide, 0.65, 6.7, 11.9, 0.3, "注意：真实系统还要考虑时间片过小带来的切换开销。", size=11, color=MUTED)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "时间片不是越小越好。四组里响应都改善，但等待方向不一致，片段数增加。"

# ---------------------------------------------------------------- 9 Verification
slide = new_slide()
add_header(slide, "Evidence", "我们怎样避免自说自话", 9)
items = [
    ("16", "组独立对照", "JavaScript 内核 vs 独立 Python 参考实现"),
    ("950", "条自动断言", "平局、同刻事件、边界、空闲、不变量"),
    ("2", "份人工推演", "FCFS 与 RR(q=2) 的完整手算"),
    ("5", "条模型交互", "采纳、修改或拒绝，都落到证据"),
]
for i, (num, label, body) in enumerate(items):
    x = 0.65 + (i % 2) * 6.1
    y = 1.65 + (i // 2) * 2.25
    add_rect(slide, x, y, 5.75, 1.85, CANVAS, LINE, MSO_SHAPE.ROUNDED_RECTANGLE)
    add_text(slide, x + 0.25, y + 0.17, 1.35, 0.8, num, size=34, bold=True, color=BLUE)
    add_text(slide, x + 1.55, y + 0.2, 3.85, 0.35, label, size=16, bold=True, color=INK)
    add_text(slide, x + 1.55, y + 0.64, 3.85, 0.65, body, size=11.5, color=MUTED)
add_rect(slide, 0.65, 6.22, 11.9, 0.62, BLUE_LIGHT, RGBColor(191, 219, 254), MSO_SHAPE.ROUNDED_RECTANGLE)
add_text(slide, 0.95, 6.38, 11.25, 0.3, "手算 / 独立实现 / 自动测试 / 模型建议：四类证据相互对应，模型回答不直接当结论。", size=12.5, bold=True, color=BLUE)
add_footer(slide)
slide.notes_slide.notes_text_frame.text = "说明并非用同一套代码验证自己：独立 Python、手算和边界断言。"

# ---------------------------------------------------------------- 10 Conclusion
slide = new_slide(NAVY)
add_text(slide, 0.9, 0.55, 8.0, 0.3, "CONCLUSION", size=11, bold=True, color=CYAN)
add_text(slide, 0.9, 1.0, 11.0, 0.8, "结论：平均值不是全部", size=36, bold=True, color=WHITE)
conclusions = [
    ("01", "SJF 降低平均等待，但长任务可能变差。"),
    ("02", "RR 改善响应，但等待与切换代价要一起看。"),
    ("03", "时间片越小响应越好，等待方向取决于负载。"),
    ("04", "有限案例只能证明反例或当前更优，不能证明普遍最优。"),
]
for i, (num, text) in enumerate(conclusions):
    y = 2.0 + i * 0.95
    add_text(slide, 0.9, y, 0.55, 0.35, num, size=13, bold=True, color=CYAN)
    add_text(slide, 1.48, y - 0.02, 10.9, 0.6, text, size=17, color=RGBColor(230, 240, 252))
add_text(
    slide,
    0.9,
    6.0,
    11.5,
    0.55,
    "模型边界：单 CPU · 离散时间 · 无 I/O · 无切换开销 · 每例 3—6 个进程",
    size=11.5,
    color=RGBColor(158, 181, 210),
)
add_text(slide, 0.9, 6.62, 6.0, 0.45, "谢谢！", size=26, bold=True, color=WHITE)
for i, label in enumerate(["FCFS", "SJF", "RR"]):
    pill = add_rect(slide, 9.55 + i * 1.05, 6.58, 0.9, 0.4, RGBColor(18, 51, 98), RGBColor(56, 98, 155), MSO_SHAPE.ROUNDED_RECTANGLE)
    add_shape_text(pill, label, size=9.5, bold=True, color=RGBColor(188, 210, 239), align=PP_ALIGN.CENTER, margin=0.02)
slide.notes_slide.notes_text_frame.text = (
    "收束：我们回答的不是‘哪个算法最好’，而是在什么输入、规则和目标下，哪个指标更好、谁承担代价。"
)

prs.save(OUT)
print(f"Wrote {OUT} with {len(prs.slides)} slides")
