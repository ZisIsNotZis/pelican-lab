# Pelican Lab 复核入口

从[行为理论与证据](THEORY.md)进入。[AGENTS.md](AGENTS.md) 给出研究主问题与判断标准。第六轮从外部候选区分误改和修复。第七轮已完成预算独立检验。第八、九轮已完成排版假说的探索与复核。当前发布包括以下跨任务资料。

**绘画探针**　[筛查](DESIGN10.md)、[独立复验](ELEVENTH.md)与[压缩实验](TWELFTH.md)均已完成，无需重跑。完整解压 [pelicans.zip](pelicans.zip) 后打开 index.html。保留仓库根目录的压缩包，运行 `python3 art_archive.py` 即可离线重算评分与中断批次差异。运行 python3 visual_audit.py 核对匿名结构登记，python3 prompt_audit.py 检查早期模板，python3 audit_art.py 重算第三轮换位结果。只有持有私有原件时才使用 build 或 export 参数。旧采集程序固定历史后端版本，复核无需联网。

|轮次|题数与回执|入口|
|---|---|---|
|四|50 题，310 份，含同题复测和 54 份匿名写作评分|[预设及变更](TRANSFER.md)、[报告](FOURTH.md)、[去敏包](checkpoint.zip)|
|五|18 题，72 份|[预设](DESIGN5.md)、[报告](FIFTH.md)、[回执](receipts5.json)|
|六|14 题，162 份|[预设](DESIGN6.md)、[报告](SIXTH.md)、[首批](receipts6.json)、[难题](harder6.json)、[提高上限](wide6.json)|
|七|40 题，800 份|[预设](DESIGN7.md)、[报告](SEVENTH.md)、[回执](receipts7.json)|
|八、九|两批各 24 题，240 与 288 份|[首次预设](DESIGN8.md)、[复验预设](DESIGN9.md)、[报告](FORMAT.md)、[首次](receipts8.json)、[复验](receipts9.json)|

## 看图与逐题核对

下载 [transfer.zip](transfer.zip)，完整解压后打开 dashboard.html 查看第五至九轮。点击“五域与绘画”进入 transfer.html。选择样本集、领域和判定口径，再选题对照原文。包内 transfer-data.json 保存各题正文、评分和用量。图片只用 PNG。所有模型输出均视为不可信输入。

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
python3 study7.py
python3 sensitivity7.py
python3 study8.py
python3 study9.py
python3 audit_transfer.py
python3 prepare4.py
```

study5.py 可单独使用仓库内的 receipts5.json 重算第五轮，默认不联网。audit4.py 会核对每个预定条件、题面、种子、生成参数、写作条目和用量，重算各组及敏感性结果。写作沿用冻结的匿名审核代理评分，程序只复查长度和条目完整性。prepare4.py 从原始交付、报告、预先渲染的图片与 third.zip 重建离线包。压缩包时间戳可能不同。

如需核对交互，先将 transfer.zip 解压到空目录。Node.js 需能加载 playwright-core，CHROMIUM_PATH 指向 chrome-headless-shell。仅在明确无头环境执行以下命令，将路径换成解压后的实际位置。

```sh
env -u DISPLAY -u WAYLAND_DISPLAY node adopt4.cjs /path/to/dashboard.html
```

## 数据边界

checkpoint.zip 仅保留公开字段，不能恢复推理正文。不要将私有历史合并到公开分支，也不要镜像推送。新实验应独立存放，避免覆盖既有回执或把新任务混入冻结分母。

第六轮的三个 study6.py 命令分别对应首批、难题与提高上限。compare6.py 还需要第四轮解压数据。公开回执省略解释段落，保留足以重算原样、加粗和首尾数值的字段。服务预算标记单独保留。不要把本地 work6 加入版本控制。

第七轮通过 study7.design() 重建完整用户消息，程序逐一比对输入摘要、种子和参数。主检验与重抽分开，sensitivity7.py 属事后分析。采集进程在 591 份完整回执后中断一次，四次未返回的用量未知。第八、九轮用相同数值评分代码。第六至九轮只发布可复算的数字行与格式标记，省略其他正文。audit_transfer.py 不调用服务，从公开数据核对总成本。运行上述命令不会恢复采集。历史上限与模型信息见各轮预设。
