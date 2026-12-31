# Pelican Lab 复核入口

[机制研究正在进行](THEORY.md)。前五轮的使用建议是阶段结论。第六轮已完成[候选与预算筛查](SIXTH.md)，尚未独立确认。

第五轮 18 道新题、72 份[回执](receipts5.json)见[对象任务报告](FIFTH.md)。第四轮 50 道题共 310 份回执，含换种子复测的 90 份。54 份写作交付均有匿名条目分和评语。结论和适用边界见 [研究报告](FOURTH.md)，预设与评分变更见 [跨任务方案](TRANSFER.md)。

## 看图与逐题核对

下载 [transfer.zip](transfer.zip)，完整解压后打开 dashboard.html 查看第五轮。点击“五域与绘画”进入 transfer.html。选择样本集、领域和判定口径，再选题对照原文。包内 transfer-data.json 保存各题正文、评分和用量。图片只用 PNG。所有模型输出均视为不可信输入。

## 离线重算

请在全新克隆中使用 Python 3.11 或更新版本，依赖见 requirements.txt。只解压可信仓库内的包。本地已有 work4 和 mechanism 的研究副本请跳过解压，保留原件。

```sh
python3 -c "from pathlib import Path; import zipfile; assert not any(Path(p).exists() for p in ('work4','mechanism')); zipfile.ZipFile('checkpoint.zip').extractall('.')"
python3 study5.py
python3 audit4.py
python3 study6.py
python3 study6.py --second
python3 study6.py --wide
python3 compare6.py
python3 prepare4.py
```

study5.py 可单独使用仓库内的 receipts5.json 重算第五轮，默认不联网。audit4.py 会核对每个预定条件、题面、种子、生成参数、写作条目和用量，重算各组及敏感性结果。写作沿用冻结的匿名审核代理评分，程序只复查长度和条目完整性。prepare4.py 从原始交付、报告、预先渲染的图片与 third.zip 重建离线包。压缩包时间戳可能不同。

如需核对交互，先将 transfer.zip 解压到空目录。Node.js 需能加载 playwright-core，CHROMIUM_PATH 指向 chrome-headless-shell。仅在明确无头环境执行以下命令，将路径换成解压后的实际位置。

```sh
env -u DISPLAY -u WAYLAND_DISPLAY node adopt4.cjs /path/to/dashboard.html
```

## 数据边界

checkpoint.zip 仅保留公开字段，不能恢复推理正文。不要将私有历史合并到公开分支，也不要镜像推送。新实验应独立存放，避免覆盖既有回执或把新任务混入冻结分母。

第六轮三个命令分别对应首批、难题与提高上限。compare6.py 还需要第四轮解压数据。公开回执省略解释段落，保留足以重算原样、加粗和首尾数值的字段。服务预算标记单独保留。不要把本地 work6 加入版本控制。
