# -*- coding: utf-8 -*-
"""生成 TrustSwarm 初赛创意 PPT（10 页，16:9）。

版式结构对齐大赛官方中文模板的必备项：
创意名称 / 创意描述 / 所属主题 / 应用场景 / 方案详情。
运行：python3 ppt/build_ppt.py
"""
import os

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---------- 设计令牌 ----------
NAVY = RGBColor(0x0F, 0x2A, 0x4A)
BLUE = RGBColor(0x1F, 0x4E, 0x79)
TEAL = RGBColor(0x0E, 0x9C, 0x8A)
LIGHT = RGBColor(0xF4, 0xF7, 0xFA)
GRAY = RGBColor(0x5B, 0x6B, 0x7C)
ORANGE = RGBColor(0xF2, 0x99, 0x4A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CARD = RGBColor(0xE9, 0xEF, 0xF5)
FONT = "Microsoft YaHei"

SW, SH = 13.333, 7.5


def set_font(run, size, bold=False, color=NAVY, font=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    rPr = run._r.get_or_add_rPr()
    latin = rPr.find(qn("a:latin"))
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
        if latin is not None:
            latin.addnext(ea)
    ea.set("typeface", font)


def text(slide, s, x, y, w, h, size=14, bold=False, color=NAVY,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = s.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        r = p.add_run()
        r.text = line
        set_font(r, size, bold, color)
    return tb


def rect(slide, x, y, w, h, fill, line=None, radius=0.08, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    sp.shadow.inherit = False
    return sp


def circle(slide, x, y, d, fill, label, size=16, color=WHITE):
    sp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sp.fill.solid()
    sp.fill.fore_color.rgb = fill
    sp.line.fill.background()
    sp.shadow.inherit = False
    tf = sp.text_frame
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    set_font(r, size, True, color)
    return sp


def bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def new_slide(prs, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg(slide, NAVY if dark else WHITE)
    return slide


def header(slide, kicker, title, color=NAVY, sub_color=GRAY):
    text(slide, kicker, 0.7, 0.45, 11.9, 0.3, 12, True, TEAL)
    text(slide, title, 0.7, 0.78, 11.9, 0.7, 32, True, color)


def footer(slide, page, dark=False):
    text(slide, "TrustSwarm · 蜂群可信协同层", 0.7, 7.08, 8.0, 0.25, 9, False,
         RGBColor(0x8F, 0xA3, 0xB8) if dark else GRAY)
    text(slide, f"{page:02d} / 10", 11.8, 7.08, 0.8, 0.25, 9, False,
         RGBColor(0x8F, 0xA3, 0xB8) if dark else GRAY, PP_ALIGN.RIGHT)


# ---------- 构建 ----------
prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)

# 1 封面
s = new_slide(prs, dark=True)
circle(s, 10.9, 1.1, 1.6, RGBColor(0x1A, 0x3E, 0x63), "TS", 34, RGBColor(0x6F, 0xD1, 0xC4))
text(s, "首届 openJiuwen 智能体创新大赛 · 创意作品", 0.85, 1.55, 9.5, 0.35, 14, False,
     RGBColor(0x9F, 0xD8, 0xD0))
text(s, "TrustSwarm", 0.85, 2.0, 9.5, 1.0, 54, True, WHITE)
text(s, "蜂群可信协同层", 0.85, 3.05, 9.5, 0.7, 34, True, WHITE)
rect(s, 0.85, 4.0, 0.09, 0.85, TEAL, shape=MSO_SHAPE.RECTANGLE)
text(s, "让多智能体协同「稳得住、省得下、验得真、控得住」", 1.15, 4.05, 9.8, 0.75, 19, False,
     RGBColor(0xD6, 0xE4, 0xF0))
text(s, "元极恒一（稳态校验）× FedMemory（可信记忆）", 0.85, 5.35, 9.5, 0.35, 14, False,
     RGBColor(0x9F, 0xD8, 0xD0))
rect(s, 0.85, 6.0, 3.0, 0.42, RGBColor(0x1A, 0x3E, 0x63), radius=0.5)
text(s, "Coding · 办公 · 科研", 0.95, 6.05, 2.8, 0.32, 13, True, WHITE, PP_ALIGN.CENTER)
text(s, "队伍：元极恒一队", 0.85, 6.6, 5.0, 0.3, 12, False, RGBColor(0x9F, 0xD8, 0xD0))

# 2 五大痛点
s = new_slide(prs)
header(s, "WHY NOW", "openJiuwen 从「技术亮点」到「生产级」的五道坎")
rows = [
    ("01", "协同复杂 · 故障传播", "任务冲突、通信开销；单点错误沿协同链路扩散", "可信记忆单一真值源 + 采信前校验"),
    ("02", "自演进不可靠", "反馈噪声、过度优化、提示词变更不可解释", "反馈过校验门 + 偏差分级 + 留痕可回滚"),
    ("03", "算力成本高", "每个 Agent 重复推理，长上下文与 KV Cache 压力", "记忆复用 + 摘要压缩 + 分层路由降级"),
    ("04", "生态待成熟", "记忆/信任类基础组件与模板稀缺，接入门槛高", "SDK + WorkSwarm/MCP 适配器 + 场景模板"),
    ("05", "安全与隐私", "提示注入、敏感信息泄露、跨 Agent 权限粗放", "作用域 Token + 来源白名单 + 数据不出域"),
]
y = 1.62
for num, title, pain, fix in rows:
    rect(s, 0.7, y, 11.93, 0.86, LIGHT, radius=0.12)
    circle(s, 0.92, y + 0.16, 0.54, BLUE if num in ("01", "02") else TEAL, num, 14)
    text(s, title, 1.62, y + 0.12, 3.0, 0.3, 15, True, NAVY)
    text(s, pain, 1.62, y + 0.45, 4.6, 0.3, 11.5, False, GRAY)
    text(s, "→ " + fix, 6.5, y + 0.25, 5.9, 0.4, 12.5, True, TEAL)
    y += 1.0
footer(s, 2)

# 3 一句话创意
s = new_slide(prs, dark=True)
header(s, "THE IDEA", "一句话创意", WHITE, RGBColor(0x9F, 0xD8, 0xD0))
text(s, "把协同从「传话」升级为「共证」，", 0.85, 1.95, 11.6, 0.75, 30, True, WHITE)
text(s, "把自演进从「黑盒调参」升级为「受控进化」。", 0.85, 2.75, 11.6, 0.75, 30, True, WHITE)
kw = [("记忆即凭证", "无凭证不采信"), ("门控演进", "变更可解释可回滚"), ("零信任蜂群", "最小作用域")]
x = 0.85
for k, d in kw:
    rect(s, x, 4.15, 3.6, 1.25, RGBColor(0x1A, 0x3E, 0x63), radius=0.12)
    text(s, k, x + 0.25, 4.32, 3.1, 0.4, 18, True, RGBColor(0x6F, 0xD1, 0xC4))
    text(s, d, x + 0.25, 4.78, 3.1, 0.35, 12.5, False, RGBColor(0xD6, 0xE4, 0xF0))
    x += 3.9
text(s, "不重造蜂群，只补它最缺的一层——可信协同底座。", 0.85, 5.95, 11.6, 0.4, 15, False,
     RGBColor(0x9F, 0xD8, 0xD0))
footer(s, 3, dark=True)

# 4 所属主题与目标用户
s = new_slide(prs)
header(s, "POSITIONING", "所属主题与目标用户")
dirs = [
    ("Coding（主）", "多 Agent 开发协作：代码审查、Bug 修复链路中的记忆共享与校验", TEAL),
    ("办公（辅）", "企业知识库互联：跨部门记忆可信共享，数据不出域", BLUE),
    ("科研（辅）", "文献与数据核验：结论可溯源，证据链可验证", NAVY),
]
x = 0.7
for name, desc, color in dirs:
    rect(s, x, 1.65, 3.87, 1.55, LIGHT, radius=0.1)
    rect(s, x, 1.65, 3.87, 0.12, color, radius=0, shape=MSO_SHAPE.RECTANGLE)
    text(s, name, x + 0.28, 1.92, 3.3, 0.35, 17, True, color)
    text(s, desc, x + 0.28, 2.33, 3.3, 0.75, 12, False, GRAY)
    x += 4.03
text(s, "目标用户", 0.7, 3.55, 3.0, 0.35, 18, True, NAVY)
users = [
    ("构建多 Agent 应用的开发者与团队", "用 openJiuwen / WorkSwarm 快速落地的人群"),
    ("数据不能出域的企业", "需要多部门知识互联、又要私有化与审计"),
    ("需要可追责的组织", "Agent 决策必须可审计、可回溯"),
]
y = 3.98
for i, (u, d) in enumerate(users, 1):
    circle(s, 0.7, y + 0.05, 0.42, TEAL, str(i), 12)
    text(s, u, 1.28, y, 4.4, 0.32, 14.5, True, NAVY)
    text(s, d, 5.9, y, 6.7, 0.32, 12, False, GRAY)
    y += 0.78
footer(s, 4)

# 5 六层架构
s = new_slide(prs)
header(s, "ARCHITECTURE", "六层架构：在蜂群之上补齐信任层")
layers = [
    ("L1 应用/编排", "openJiuwen WorkSwarm · Planner/Researcher/Writer/Auditor", RGBColor(0x1F, 0x4E, 0x79)),
    ("L2 协同接入", "TrustSwarm SDK（Python/TS）· WorkSwarm 适配器 · MCP", RGBColor(0x2A, 0x6B, 0x9E)),
    ("L3 记忆与信任", "A2A 网关 · Token · 真值上报 · 联邦查询 · Merkle 凭证 · RAG", RGBColor(0x0E, 0x9C, 0x8A)),
    ("L4 稳态校验", "四项核心校验 · 三级偏差处置 · 红蓝对抗 · 稳态不变量", RGBColor(0x0B, 0x7F, 0x74)),
    ("L5 模型与成本", "多模型路由 · 故障降级 · 缓存与摘要压缩", RGBColor(0x5B, 0x6B, 0x7C)),
    ("L6 合规底座", "私有化 · 权限审计 · 数据不出域 · SHA-256 指纹", RGBColor(0x3A, 0x4A, 0x5A)),
]
y = 1.55
for name, desc, color in layers:
    rect(s, 0.7, y, 7.2, 0.72, color, radius=0.08)
    text(s, name, 0.92, y + 0.12, 2.0, 0.3, 14, True, WHITE)
    text(s, desc, 2.9, y + 0.13, 4.8, 0.5, 10.5, False, RGBColor(0xEA, 0xF2, 0xF8))
    y += 0.82
rect(s, 8.25, 1.55, 4.38, 4.55, LIGHT, radius=0.08)
text(s, "数据流", 8.5, 1.75, 3.8, 0.3, 14, True, NAVY)
text(s, "Agent 产出主张\n→ 上报\n→ 稳态校验与分级\n→ 生成凭证入池\n→ 其他 Agent 查询\n→ 采信前校验\n→ 审计留痕",
     8.5, 2.12, 3.9, 3.0, 12.5, False, GRAY, spacing=8)
text(s, "关键原则：无凭证不采信 · 变更必留痕 · 失败可降级", 0.7, 6.35, 11.9, 0.35, 13, True, TEAL)
footer(s, 5)

# 6 四步协议
s = new_slide(prs)
header(s, "PROTOCOL", "可信协同四步协议")
steps = [
    ("1", "注册授权", "签发作用域 Token\nreport / query / verify\n短时有效、可续期", BLUE),
    ("2", "记忆写入", "格式与来源白名单\n四项校验 + 可信分级\n生成 Merkle 凭证", TEAL),
    ("3", "联邦读取", "返回记忆 + 凭证\n + 可信级别\n采信前强制校验", RGBColor(0x2A, 0x6B, 0x9E)),
    ("4", "演进审计", "反馈 → 红蓝对抗\n偏差三级处置\n凭证留痕可回滚", NAVY),
]
x = 0.7
for num, name, desc, color in steps:
    rect(s, x, 1.75, 2.86, 2.75, LIGHT, radius=0.1)
    circle(s, x + 0.28, 1.98, 0.56, color, num, 18)
    text(s, name, x + 0.95, 2.08, 1.8, 0.35, 17, True, color)
    text(s, desc, x + 0.3, 2.78, 2.3, 1.4, 12.5, False, GRAY, spacing=6)
    x += 3.02
for i in range(3):
    ax = 0.7 + (i + 1) * 3.02 - 0.03
    arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(ax), Inches(3.02), Inches(0.18), Inches(0.2))
    arrow.fill.solid()
    arrow.fill.fore_color.rgb = RGBColor(0xC5, 0xD3, 0xE0)
    arrow.line.fill.background()
    arrow.shadow.inherit = False
rect(s, 0.7, 4.8, 11.93, 0.95, NAVY, radius=0.1)
text(s, "无凭证不采信 · 低可信只读不引用 · 越权作用域直接拒绝 · 所有演进生成回滚点",
     0.95, 5.02, 11.4, 0.5, 15, True, WHITE, PP_ALIGN.CENTER)
text(s, "十项处置规则贯穿全链路，把「稳定性」变成可计算的工程约束。", 0.7, 6.05, 11.9, 0.35, 13, False, GRAY)
footer(s, 6)

# 7 四大创新点 + 对比表
s = new_slide(prs)
header(s, "INNOVATION", "四大创新点与差异化对比")
innov = [
    ("记忆即凭证", "跨 Agent 传递可验证记忆，篡改必然暴露", TEAL),
    ("门控式受控演进", "反馈过校验门，偏差分级，留痕可回滚", BLUE),
    ("成本感知协同", "记忆复用 + 摘要压缩 + 分层路由", RGBColor(0x2A, 0x6B, 0x9E)),
    ("零信任蜂群", "作用域 Token + 来源白名单 + 数据不出域", NAVY),
]
y = 1.62
for name, desc, color in innov:
    rect(s, 0.7, y, 5.85, 0.98, LIGHT, radius=0.1)
    rect(s, 0.82, y + 0.2, 0.08, 0.58, color, radius=0, shape=MSO_SHAPE.RECTANGLE)
    text(s, name, 1.05, y + 0.13, 5.3, 0.32, 15.5, True, color)
    text(s, desc, 1.05, y + 0.52, 5.3, 0.32, 11.5, False, GRAY)
    y += 1.08
# 对比表
rows, cols = 6, 5
tbl_shape = s.shapes.add_table(rows, cols, Inches(6.95), Inches(1.62), Inches(5.68), Inches(4.55))
tbl = tbl_shape.table
widths = [1.25, 1.0, 1.0, 1.05, 1.38]
for i, w in enumerate(widths):
    tbl.columns[i].width = Inches(w)
data = [
    ["维度", "上下文硬传", "传统 RAG", "openJiuwen 自演进", "TrustSwarm"],
    ["真伪可验证", "否", "否", "否", "是"],
    ["故障阻断", "否", "否", "否", "是"],
    ["演进可回滚", "—", "—", "弱", "是"],
    ["跨 Agent 权限", "无", "无", "粗", "作用域"],
    ["成本优化", "差", "中", "中", "记忆复用"],
]
for r in range(rows):
    tbl.rows[r].height = Inches(0.55 if r == 0 else 0.6)
    for c in range(cols):
        cell = tbl.cell(r, c)
        cell.text = ""
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if r == 0 else (WHITE if r % 2 else LIGHT)
        cell.margin_left = cell.margin_right = Inches(0.06)
        cell.margin_top = cell.margin_bottom = Inches(0.02)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = data[r][c]
        color = WHITE if r == 0 else (TEAL if c == 4 and r > 0 else NAVY)
        set_font(run, 10 if r == 0 else 10.5, r == 0 or c == 4, color)
footer(s, 7)

# 8 五实验
s = new_slide(prs)
header(s, "DEMO", "五个对照实验：用可复现的证据说话")
exps = [
    ("exp1", "故障传播阻断", "被篡改的记忆校验失败，下游拒绝采信", TEAL),
    ("exp2", "反馈噪声过滤", "恶意/错误反馈判为噪声，不触发演进", BLUE),
    ("exp3", "演进可解释", "输出 diff、触发依据、演进凭证与回滚点", RGBColor(0x2A, 0x6B, 0x9E)),
    ("exp4", "零信任越权/注入", "query-only 调 report 被拒；白名单外来源被拒", NAVY),
    ("exp5", "成本对比", "记忆复用 vs 全上下文传递的 Token/时延", RGBColor(0x0B, 0x7F, 0x74)),
]
y = 1.62
for tag, name, proof, color in exps:
    rect(s, 0.7, y, 11.93, 0.84, LIGHT, radius=0.1)
    rect(s, 0.88, y + 0.14, 0.9, 0.56, color, radius=0.1)
    text(s, tag, 0.88, y + 0.27, 0.9, 0.3, 12, True, WHITE, PP_ALIGN.CENTER)
    text(s, name, 1.98, y + 0.13, 3.1, 0.32, 15, True, NAVY)
    text(s, proof, 1.98, y + 0.48, 5.4, 0.3, 11.5, False, GRAY)
    text(s, "可复现 · 可截图 · 可计时", 9.9, y + 0.27, 2.5, 0.3, 11, True, color, PP_ALIGN.RIGHT)
    y += 0.97
text(s, "演示话术：在蜂群里，错误不是风险，是必然暴露；演进不是黑盒，是每一步都有凭证。",
     0.7, 6.5, 11.9, 0.35, 13, False, GRAY)
footer(s, 8)

# 9 指标与路线
s = new_slide(prs)
header(s, "METRICS & ROADMAP", "目标指标与五阶段路线")
metrics = [
    ("< 500ms", "凭证校验 P95"),
    ("≥ 30%", "协同 Token 降幅"),
    ("100%", "故障传播拦截率"),
    ("100%", "演进留痕/可回滚"),
]
x = 0.7
for big, label in metrics:
    rect(s, x, 1.6, 2.86, 1.35, NAVY, radius=0.1)
    text(s, big, x + 0.25, 1.78, 2.4, 0.55, 28, True, RGBColor(0x6F, 0xD1, 0xC4))
    text(s, label, x + 0.25, 2.4, 2.4, 0.3, 12, False, RGBColor(0xD6, 0xE4, 0xF0))
    x += 3.02
text(s, "注：以上为目标值，DEMO 阶段以实测数据回填，杜绝夸大。", 0.7, 3.08, 11.9, 0.3, 11, False, GRAY)
phases = [
    ("初赛创意", "2026-11-10 前", "PPT + 简介 + 创意说明 + 技术方案"),
    ("DEMO", "11-24 ~ 01-31", "适配器 v0 + 五实验 + 3 分钟视频"),
    ("公开测试", "2026 Q1", "SDK + MCP 适配 + 社区镜像"),
    ("生产 GA", "2026 Q2", "多租户 + SLA + 审计合规包"),
    ("联邦网络", "2026 H2", "信用评分 + 共识真值 + 商业化"),
]
x = 0.7
for i, (name, when, deliver) in enumerate(phases):
    color = TEAL if i < 2 else RGBColor(0x2A, 0x6B, 0x9E)
    rect(s, x, 3.75, 2.24, 2.4, LIGHT, radius=0.1)
    circle(s, x + 0.22, 3.95, 0.44, color, str(i + 1), 12)
    text(s, name, x + 0.78, 4.0, 1.35, 0.3, 13.5, True, color)
    text(s, when, x + 0.22, 4.55, 1.85, 0.3, 10.5, True, GRAY)
    text(s, deliver, x + 0.22, 4.95, 1.85, 1.0, 10.5, False, GRAY, spacing=4)
    x += 2.4
footer(s, 9)

# 10 团队与开源承诺
s = new_slide(prs, dark=True)
header(s, "TEAM & COMMITMENT", "让蜂群协同，从亮点走向生产", WHITE, RGBColor(0x9F, 0xD8, 0xD0))
items = [
    ("团队", "元极恒一队 ｜ 1 人 + AI 工具链协作（OPC）"),
    ("体系底座", "元极恒一（稳态校验）× FedMemory（可信记忆）"),
    ("开源承诺", "若获奖，按大赛要求整体开源并签署 CLA"),
    ("下一步", "DEMO 阶段交付 WorkSwarm 适配器 v0 + 五实验 + 3 分钟视频"),
]
y = 1.9
for k, v in items:
    text(s, k, 0.85, y, 1.8, 0.35, 14, True, RGBColor(0x6F, 0xD1, 0xC4))
    text(s, v, 2.7, y, 9.9, 0.45, 15.5, False, RGBColor(0xD6, 0xE4, 0xF0))
    y += 0.78
rect(s, 0.85, 5.25, 6.1, 0.5, RGBColor(0x1A, 0x3E, 0x63), radius=0.5)
text(s, "多智能体协作的可信协同层", 0.95, 5.33, 5.9, 0.34, 14, True, WHITE, PP_ALIGN.CENTER)
text(s, "Ω₀⊂⊙∞⊂Ω · DID-BR-000002", 0.85, 6.55, 6.0, 0.3, 11, False, RGBColor(0x8F, 0xA3, 0xB8))
footer(s, 10, dark=True)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TrustSwarm-创意PPT.pptx")
prs.save(out)
print("saved:", out)
print("slides:", len(prs.slides))