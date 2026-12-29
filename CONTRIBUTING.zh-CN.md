# 贡献指南

[English](CONTRIBUTING.md)

不会写代码也能帮忙，这个项目最缺的是真实打印结果。

## 打一个，告诉我们结果

这个 Skill 会计算拆支撑时零件会不会断，但还没有足够多的真实打印来验证。所以每个结果都有用，打坏的尤其有用。

1. 打印一个用它准备好的文件。
2. 拆掉支撑，看看零件怎么样。
3. [反馈打印结果](https://github.com/heyixuan2/bambu-studio-ai/issues/new?template=print-result.yml)：机型、耗材、支撑好不好拆，
   有照片更好。可以用中文写。

请不要贴出打印机的序列号、IP 地址和访问码。

## 报告问题或提建议

[新建 issue](https://github.com/heyixuan2/bambu-studio-ai/issues/new/choose)。如果是出错，请附上你运行的命令、它的输出，
以及 `python3 scripts/doctor.py` 的结果。

## 改代码

```bash
git clone https://github.com/heyixuan2/bambu-studio-ai.git
cd bambu-studio-ai
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

提 PR 前先跑这三个检查，CI 会在 Linux、macOS 和 Windows 上跑同样的内容：

```bash
.venv/bin/python -m ruff check .
.venv/bin/python -m pyright
.venv/bin/python -m pytest -q
```

- **一个 PR 只做一件事。** 比小修复更大的改动，请先开 issue 说一声，免得白做。
- **修 bug 要带测试**，没有这个修复时测试会失败。
- **改了切片相关的内容？** 再跑一次 `pytest -m slicer`，它会用你电脑上的 Bambu Studio。
- **不要复制** Bambu Studio 或其他 AGPL、GPL 项目的代码，本项目是 MIT 许可证。
- 可以用 AI 写代码，但你要自己跑过，并且能讲清楚。

细节看 [CONVENTIONS.md](docs/CONVENTIONS.md)（英文）。[路线图](docs/ROADMAP.md)里写了接下来做什么，以及不打算做什么：
其他品牌的打印机、远程开始打印、付费生成服务。

## 添加一款打印机

机型数据在 [assets/printers.json](assets/printers.json)，数字要取自 Bambu Studio 自己的文件，不要抄产品页。改完后运行
`python3 tests/datagen/model_specs.py --write` 更新表格，再用支持这款机型的 Bambu Studio 跑 `pytest -m slicer`。

## 其他产品的链接

README 和文档不接受推广链接或合作展示。
