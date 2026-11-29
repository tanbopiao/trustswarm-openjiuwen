# -*- coding: utf-8 -*-
"""生成 3 分钟 TrustSwarm DEMO 视频（幻灯片式，无旁白音轨）

依赖：Pillow + imageio-ffmpeg（自带 ffmpeg 二进制）
用法：python3 tools/build_demo_video.py
输出：demo-video/TrustSwarm-DEMO-3min.mp4 + slides/*.png + 演示脚本-3分钟.md
"""
import os
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover
    FFMPEG = "ffmpeg"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "demo-video")
SLIDES = os.path.join(OUT, "slides")
W, H = 1920, 1080
BG = (12, 18, 28)
PANEL = (22, 31, 45)
ACCENT = (0, 200, 180)
TEXT = (236, 241, 246)
MUTED = (150, 165, 182)

FONT_BOLD = "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc"
FONT_REG = "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc"

SECONDS_PER_SLIDE = 15
TOTAL_SECONDS = 180

DECK = [
    ("TrustSwarm · 蜂群可信协同层", "3 分钟 DEMO ｜ openJiuwen 智能体创新大赛", [
        "记忆即凭证：篡改在校验环节必然暴露",
        "链式哈希 + Merkle 路径证明",
        "十组闭环实验 + 17 项单测全绿",
        "Python / TypeScript SDK v0 一行接入",
    ]),
    ("为什么需要它", "多智能体从“能用”到“好用”的最后一公里", [
        "故障传播：单点异常沿链路扩散",
        "演进不可靠：反馈噪声、变更不可解释",
        "成本高：每个 Agent 重复推理、上下文膨胀",
        "安全粗放：注入、越权、数据出域",
    ]),
    ("六层架构", "不重造蜂群，只补信任层", [
        "L1 编排：WorkSwarm / Planner / Researcher / Writer / Auditor",
        "L2 接入：Python SDK v0 · TypeScript SDK v0 · 适配器骨架",
        "L3 记忆与信任：Token / 上报 / 查询 / 校验 / Merkle",
        "L4 稳态校验：规则裁决 · 生命周期 · 巡检",
        "L5 成本（规划）· L6 合规底座",
    ]),
    ("四步可信协议", "注册授权 → 记忆写入 → 联邦读取 → 演进审计", [
        "issue_token：作用域 Token，默认 8h 过期",
        "report：写入记忆，返回 entry_hash + Merkle 路径",
        "query：跨 Agent 查询，返回可信级别与凭证",
        "verify：采信前强制校验，失败即阻断",
    ]),
    ("记忆即凭证", "链式哈希防篡改，Merkle 路径可独立验证", [
        "entry_hash = sha256(prev_hash + canonical(memory))",
        "Merkle 树：叶子 → 路径 → 根，第三方仅凭三者验证",
        "篡改 payload：链式校验 FAIL",
        "篡改 Merkle 路径：valid = false",
    ]),
    ("十组闭环实验", "正向 / 异常 / 离线 / HTTP 契约 / 持久化全覆盖", [
        "exp1 故障传播阻断 · exp2 反馈噪声过滤",
        "exp3 受控演进 · exp4 零信任越权拦截",
        "exp5 成本对比 + 离线降级 · exp6 生命周期",
        "exp7 AxiomGate 三态 · exp8 巡检防抖",
        "exp9 真实 HTTP 契约 · exp10 落盘持久化三关",
    ]),
    ("实测指标", "全部为本地实跑，不伪造成功", [
        "bash run_all.sh：EXIT=0，约 1.6 秒",
        "17 个 unittest：全过",
        "提交包：60 文件 / 约 1MB，解压冒烟通过",
        "痕迹扫描：公开范围 P0 = 0",
    ]),
    ("SDK 一行接入", "Python 与 TypeScript 双端对齐", [
        "from trustswarm import connect",
        "mem.report(...) → mem.query(...) → mem.verify(...)",
        "mem.merkle_proof(memory_id)：溯源证明",
        "TypeScript：connect / report / query / verify / merkleProof",
    ]),
    ("零信任与安全加固", "最小作用域 + 过期 + 鉴权 + 审计", [
        "Token 绑定 scope，越权 DENY",
        "Token 过期 → TOKEN_EXPIRED",
        "api_key 校验；无效 Token 的 verify 拒绝",
        "分级审计：INFO / TRUST_PASS / TRUST_FAIL / ALERT / DENY",
    ]),
    ("能力边界（诚实）", "代码有 ≠ 能力达", [
        "已实测：网关 / Merkle / 持久化 / 双端 SDK / 提交包",
        "未联调：真实 huodouai 网关（就绪脚本已交付，待凭据）",
        "规划中：多模型路由 / 摘要压缩 / 红蓝对抗 / 多租户",
        "公开叙事已做痕迹分级，内部锚点不展开",
    ]),
    ("DEMO 路线", "从创意材料到可交付系统", [
        "P0 已完成：可运行、可测试、可打包",
        "P1 进行中：真实网关联调 + 3 分钟视频",
        "P2 规划：TypeScript SDK 完善 + 溯源可视化",
        "合并权在裁决人；自动提交候补分支 + PR",
    ]),
    ("一键复现", "atomgit.com/zongyuangen/trustswarm-openjiuwen", [
        "bash run_all.sh：编译 + 单测 + 10 组闭环",
        "cd sdk-ts && npm test：TypeScript SDK",
        "python3 tools/scan_internal_traces.py：痕迹扫描",
        "所有结果可复现、可审计、可回滚",
    ]),
]


def font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def draw_slide(index: int, title: str, subtitle: str, bullets: list[str]) -> str:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 12], fill=ACCENT)
    d.rectangle([0, H - 8, W, H], fill=(30, 45, 60))
    # 右侧装饰块
    d.rounded_rectangle([1380, 150, 1800, 820], radius=28, fill=PANEL, outline=(40, 60, 78), width=2)
    d.text((1420, 200), "TRUST", font=font(FONT_BOLD, 58), fill=ACCENT)
    d.text((1420, 275), "SWARM", font=font(FONT_BOLD, 58), fill=TEXT)
    d.text((1420, 380), "记忆即凭证", font=font(FONT_REG, 34), fill=MUTED)
    d.text((1420, 435), "链式哈希 + Merkle", font=font(FONT_REG, 30), fill=MUTED)
    d.text((1420, 490), "十组闭环 · 17 单测", font=font(FONT_REG, 30), fill=MUTED)
    d.text((1420, 545), "Python / TS SDK", font=font(FONT_REG, 30), fill=MUTED)
    d.text((1420, 700), f"{index:02d} / 12", font=font(FONT_BOLD, 44), fill=ACCENT)

    d.text((110, 130), title, font=font(FONT_BOLD, 68), fill=TEXT)
    d.text((110, 220), subtitle, font=font(FONT_REG, 34), fill=MUTED)
    y = 340
    for b in bullets:
        d.ellipse([110, y + 12, 128, y + 30], fill=ACCENT)
        lines = textwrap.wrap(b, width=26) or [b]
        for i, line in enumerate(lines):
            d.text((150, y + i * 44), line, font=font(FONT_REG, 38), fill=TEXT)
        y += 44 * len(lines) + 38
    d.text((110, H - 70), "TrustSwarm · DEMO 3min · 2026-11-29", font=font(FONT_REG, 26), fill=MUTED)
    path = os.path.join(SLIDES, f"slide_{index:02d}.png")
    img.save(path)
    return path


def main() -> None:
    os.makedirs(SLIDES, exist_ok=True)
    paths = [draw_slide(i + 1, t, s, b) for i, (t, s, b) in enumerate(DECK)]
    concat = os.path.join(OUT, "slides.txt")
    with open(concat, "w", encoding="utf-8") as f:
        for p in paths:
            f.write(f"file '{p}'\nduration {SECONDS_PER_SLIDE}\n")
        f.write(f"file '{paths[-1]}'\n")
    mp4 = os.path.join(OUT, "TrustSwarm-DEMO-3min.mp4")
    cmd = [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat,
           "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", str(TOTAL_SECONDS), mp4]
    subprocess.run(cmd, check=True, capture_output=True)
    size = os.path.getsize(mp4)
    print(f"[demo-video] slides={len(paths)} mp4={mp4} size={size/1024:.0f}KB duration={TOTAL_SECONDS}s")

    script_md = os.path.join(OUT, "演示脚本-3分钟.md")
    with open(script_md, "w", encoding="utf-8") as f:
        f.write("# TrustSwarm 3 分钟演示脚本\n\n> 视频：`TrustSwarm-DEMO-3min.mp4`（幻灯片式，15 秒/页，共 12 页）\n\n")
        for i, (t, s, b) in enumerate(DECK, 1):
            f.write(f"## {i:02d}. {t}（{SECONDS_PER_SLIDE}s）\n\n> {s}\n\n")
            for item in b:
                f.write(f"- {item}\n")
            f.write("\n")
    print(f"[demo-video] script={script_md}")


if __name__ == "__main__":
    main()