# TrustSwarm 3 分钟演示视频

- 视频：`TrustSwarm-DEMO-3min.mp4`（180 秒，1920×1080，H.264，约 1.5MB）
- 分镜脚本：`演示脚本-3分钟.md`（12 页，每页 15 秒）
- 覆盖：痛点 → 六层架构 → 四步协议 → 记忆即凭证/Merkle → 十组实验 → 实测指标 → 双端 SDK → 安全加固 → 能力边界 → DEMO 路线 → 一键复现

## 重新生成

```bash
python3 tools/build_demo_video.py
```

依赖 Pillow 与 imageio-ffmpeg（自带 ffmpeg 二进制）；幻灯片 PNG 与 concat 清单为中间产物，已由 `.gitignore` 排除。

## 边界

- 本视频为**幻灯片式演示**（无旁白音轨），用于评审快速了解作品全貌。
- 若需实操录屏，可按分镜脚本逐页替换为终端/浏览器录屏。