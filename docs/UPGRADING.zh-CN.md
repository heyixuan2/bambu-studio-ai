# 升级说明

[English](UPGRADING.md)

## 从 v3 升级

- **去掉了生成服务。** `generate.py` 和 Meshy、Tripo、Rodin 三家接口都已删除，改由 AI 写代码建模。
  没下载完的任务请在升级前取回。以前存的 API key 不再使用，`configure.py show` 会列出来，方便你删除。
- **去掉了 `parametric.py`。** 改为由 AI 写 build123d 或 manifold3d 代码，用 `cad.py` 运行。
- **新的主命令是 `prepare.py`。** `analyze.py`、`slice.py`、`colorize`、`preview.py` 用法不变。
- 想留在 v3，请从 [`v3` 分支](https://github.com/heyixuan2/bambu-studio-ai/tree/v3)安装：`npx skills add heyixuan2/bambu-studio-ai#v3`。

## 从 v2 升级

依赖有变化，请重新运行 `python3 -m pip install -r requirements.txt`。用到已删除的选项时，程序会告诉你
该换成什么：

- **去掉了打印控制和云端登录。** 打印、暂停、取消请在 Bambu Studio 或拓竹 Handy 里操作。`bambu.py`
  保留 `status`、`ams`、`info` 和 `open`，`monitor.py` 只负责提醒。
- **切片**改用 Bambu Studio，不再用 OrcaSlicer；`--filament` 改名为 `--material`。
- **搜索**只查 MakerWorld 和 Printables，`--limit` 是总数，不再是每个网站的数量。
- **`colorize`** 直接输出已上色的 Bambu Studio 工程，不再需要 Blender。

## 从 v1.x（OpenClaw 版）升级

- 从 v2 起这是标准 Agent Skill，去掉了 OpenClaw 专用的安装元数据，Python 依赖请用
  `pip install -r requirements.txt` 安装。OpenClaw 仍然可以加载。
- 设置从 skill 目录移到了 `~/.bambu-studio-ai/`。旧文件仍会被读取，
  运行 `python3 scripts/configure.py migrate` 可以一键迁移。
- 输出目录从 `<skill>/output/` 改为 `./bambu-output/`。
- 需要 Python 3.10+。
