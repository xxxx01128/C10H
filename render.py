from PIL import Image, ImageDraw, ImageFont
import textwrap, os, subprocess

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONTB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
W, H = 1440, 900
BG = (16, 18, 24)
FG = (222, 226, 234)
DIM = (120, 128, 144)
GREEN = (98, 214, 132)
BLUE = (128, 176, 255)
YEL = (240, 200, 110)

def slide(title, subtitle, blocks, out):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_title = ImageFont.truetype(FONTB, 30)
    f_sub = ImageFont.truetype(FONT, 18)
    f_code = ImageFont.truetype(FONT, 20)
    # 顶栏
    d.rectangle([0, 0, W, 96], fill=(24, 27, 35))
    d.text((44, 26), title, font=f_title, fill=FG)
    d.text((44, 66), subtitle, font=f_sub, fill=DIM)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([W - 120 + i * 34, 40, W - 106 + i * 34, 54], fill=c)
    y = 128
    for kind, text in blocks:
        if kind == "h":
            d.text((44, y), text, font=ImageFont.truetype(FONTB, 21), fill=BLUE)
            y += 36
        elif kind == "c":
            for line in text.split("\n"):
                color = FG
                if line.startswith("$ "):
                    color = GREEN
                elif line.startswith(("✓", "PASS", "总体结论")):
                    color = GREEN
                elif line.startswith(("✗", "FAIL", "ERROR", "Error")):
                    color = YEL
                d.text((44, y), line[:110], font=f_code, fill=color)
                y += 28
        elif kind == "gap":
            y += 16
        if y > H - 60:
            break
    img.save(out)
    print("saved", out)

# 1 安装完成
slide("C10H · 安装 Hermes Agent", "云主机 Ubuntu 22.04 / Python 3.12 / Node 22   ·   真实安装日志 install.log 尾部", [
    ("h", "install.sh 执行结果（EXIT_CODE=0）"),
    ("c", "$ bash install.sh --non-interactive --skip-setup"),
    ("gap", ""),
    ("c", "✓ dependencies installed\n✓ config prepared in /home/user/.hermes\n✓ uv ready (uv 0.13.5 x86_64-unknown-linux-gnu)\n→ Building the hermes command and apps\n  ✓ Building the TUI\n  ✓ Building the web UI\n→ Syncing bundled skills...\n  + 44 new: blocked-page-recovery, codebase-inspection, github, ...\n✓ app products and hermes command ready\n✓ Hermes Agent install complete. Run: hermes\nEXIT_CODE=0"),
    ("gap", ""),
    ("h", "版本校验"),
    ("c", "$ hermes --version\nHermes Agent v0.23.5 (2026.9.24) · stable · local a428f5344f77\nInstall directory: /home/user/.hermes/hermes-agent"),
], "demo/01_安装完成.png")

# 2 工具调用
slide("C10H · 真实多轮工具调用", "一次 --oneshot 会话：write_file → read_file → 汇报，全部由模型自主决策", [
    ("h", "模型输出（原文）"),
    ("c", "│ c10h_probe.md\n│ @@ -0,0 +1,3 @@\n│ +版本：Hermes Agent（当前会话）\n│ +日期：2026年12月2日\n│ +本文件由我自动创建。\n\n已创建并读回 c10h_probe.md，确认版本、日期和自动创建说明三行均在。"),
    ("gap", ""),
    ("h", "落盘校验（cat 真实产物）"),
    ("c", "$ cat c10h_probe.md\n版本：Hermes Agent（当前会话）\n日期：2026年12月2日\n本文件由我自动创建。\n\n$ ls -l c10h_probe.md\n-rw-r--r-- 1 user user 96 Dec  2 03:06 c10h_probe.md"),
], "demo/02_工具调用.png")

# 3 记忆与 cron
slide("C10H · 记忆落盘 + cron 真实执行", "memory 工具写 USER.md；cron 任务 tick 后真的跑出日志", [
    ("h", "记忆（memory 工具 → USER.md）"),
    ("c", "$ cat ~/.hermes/memories/USER.md\n刘衡慧；偏好中文交流；交付前先给交付清单；不喜欢冗长解释。\n\n$ wc -c ~/.hermes/memories/USER.md\n87"),
    ("gap", ""),
    ("h", "定时任务（hermes cron）"),
    ("c", "$ hermes cron list\nfb02dd909280 [active]  C10H每日进度摘要  0 9 * * *  Asia/Shanghai\nadf3dd28d359 [active]  C10H环境健康检查  0 9 * * *  (no-agent)\n\n$ hermes cron run adf3dd28d359 && hermes cron tick\nRan now: succeeded."),
], "demo/03_记忆与cron.png")

# 4 技能自检
slide("C10H · 自建技能 hermes-env-audit", "只读体检：六层检查给出 READY / DEGRADED / BROKEN 三级结论", [
    ("h", "hermes skills list 已识别自建技能"),
    ("c", "│ hermes-env-audit │ ops │ local │ local │ enabled │"),
    ("gap", ""),
    ("h", "运行体检脚本"),
    ("c", "$ bash scripts/audit.sh --fix-hint\nHermes 环境体检 · 2026-12-02 03:21:39 +08\nPASS  version   Hermes Agent v0.23.5 (2026.9.24) · stable · local a428f5344f77\nPASS  provider  provider=custom model=openai base_url=https://text.pollinations.ai/openai\nPASS  memory    USER.md=87B MEMORY.md=0B\nPASS  statedb   state.db=655360B fts_tables=2\nPASS  cron      已登记任务=2，executions.db 在位\nPASS  gateway   gateway 存活 pid=2028\nPASS  skills    已安装技能=45\n总体结论: READY"),
], "demo/04_技能自检.png")

# 合成 mp4：每张 4 秒
listfile = "/tmp/slides.txt"
with open(listfile, "w") as f:
    for p in ["demo/01_安装完成.png", "demo/02_工具调用.png", "demo/03_记忆与cron.png", "demo/04_技能自检.png"]:
        f.write(f"file '{os.path.abspath(p)}'\nduration:4\n")
    f.write(f"file '{os.path.abspath('demo/04_技能自检.png')}'\n")
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile,
                "-vf", "scale=1440:900,fade=t=in:st=0:d=0.6", "-r", "15",
                "-pix_fmt", "yuv420p", "demo/demo.mp4"], check=True, capture_output=True)
print("mp4 ok")
