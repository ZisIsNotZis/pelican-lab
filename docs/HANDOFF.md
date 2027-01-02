# 从结论回到证据

下载[离线看板](https://github.com/ZisIsNotZis/pelican-lab/raw/main/docs/drawing/dashboard.html)，保存后用浏览器打开。图表、示例原图和筛选不依赖网络。完整图册按需另下。也可先读[研究问题与结论](QUESTIONS.md)。看图或重算均无需模型服务。下载压缩包后完整解压，浏览器打开包内首页，保留图片子目录。

|想核对什么|直接入口|可追溯的记录|
|---|---|---|
|细节、结构、交付与功能特征|[70 对换位比较](../galleries/details.zip) · [八件物体](../galleries/features.zip) · index.html|[预设和实测](drawing/DETAILS.md) · [逐次判断](../data/drawing/pairs26.json)|
|近义词的独立复验|[48 幅与反序交付核查](../galleries/confirmation.zip)|[第 29 轮](drawing/CONFIRMATION.md)|
|单问与联评的差别|[交付筛选](../galleries/details.zip)|[第 28 轮](drawing/DELIVERY.md) · [逐次判断](../data/drawing/pairs28.json)|
|位置与承载的外推|[第 25 轮图册](../galleries/layout.zip) · [四轮交互汇总](drawing/overview.html)|[六组新物体](drawing/LAYOUT.md) · `python3 src/drawing/support_scores.py layout pixels`|
|承载方向、语态和颜色|[原图](../galleries/support.zip) · [换色](../galleries/swap.zip) · index.html|[两轮对照](drawing/SUPPORT.md) · `python3 src/drawing/support_scores.py pixels`，换色另加 `swap`|
|部件数量与工艺|[部件图册](../galleries/parts.zip) · index.html|[三轮车反例](drawing/PARTS.md) · 安装 Pillow、NumPy、SciPy 后可运行 `python3 src/drawing/part_scores.py pixels` 从原图重数|
|提示语言、消息位置、推理档|[配置图册](../galleries/language.zip) · index.html|[工作量与计数分歧](drawing/CONFIG.md)|
|物体先验与语序|[位置图册](../galleries/space.zip) · index.html|[控制图与背景诊断](drawing/SPACE.md)|
|谁在骑谁、评委能否分清方向|[关系图册](../galleries/relations.zip) 与 [校准图册](../galleries/calibration.zip)，均打开 index.html|[第十五轮](drawing/RELATIONS.md)、[第十六轮](drawing/CALIBRATION.md)|
|词义、句式、标点、位置、组合|[图册](../galleries/pelicans.zip) · index.html|[第十轮](drawing/DESIGN10.md)、[第十一轮](drawing/ELEVENTH.md)、[第十二轮](drawing/TWELFTH.md)、[第十三、十四轮](drawing/POSITION.md)|
|空白、字母、早期筛查、绘画量表|[早期图册](../galleries/third.zip) · third.html 和 second.html|[语言分析](drawing/LANGUAGE.md)、[早期记录](../data/drawing/prompt_evidence.json)、[八维量表](../src/drawing/rubric.txt)|
|机械结构与评委误判|[结构盲核](drawing/STRUCTURE.md)|[正序](../data/drawing/visual_a.csv)、[逆序](../data/drawing/visual_b.csv)，图号按程序打乱，非种子|
|提示是否跨任务有效|[跨任务图册](../galleries/transfer.zip) · dashboard.html|[五域](transfer/FOURTH.md)、[对象任务](transfer/FIFTH.md)、[候选纠错](transfer/SIXTH.md)、[独立复验](transfer/SEVENTH.md)、[排版](transfer/FORMAT.md)|

## 复算

在仓库根目录用 Python 3.11 或更新版本。默认只重算绘画，使用标准库，无需安装依赖。

```sh
python3 reproduce.py
```

第十二轮应看到 `12 trim blank` 胜负 12/1、`12 trim filler3` 胜负 10/1，后者另有两平。检查第十一轮时应看到 39 对重叠样本有 7 对方向相反。第十三轮的 `last`、`repeat`、`mix` 和 `extra` 分别指题后、重复、组合和中性加行。

跨任务复核需要另装依赖。使用隔离环境后运行以下命令。把 transfer 换成 all 可以同时复核绘画。

```sh
python3 -m pip install -r requirements.txt
python3 reproduce.py transfer
```

应看到第四至九轮共 1872 份回执、2111874 个已记录 token，其中包括匿名评分、重复抽样和不同实验条件。四次中断请求用量未知。写作沿用冻结评分，程序不会重新评审作品。

## 数据与程序

- `galleries/` 保存离线图册。pelicans.zip 的 pairs.json 以左图和右图记录每一对，mode 保留展示次序。AB 为先左后右，BA 为先右后左。a 和 b 已按作品还原，不能根据 mode 再交换。无效图记零。costs.json 保留输入、输出和秒数。interrupted.json 保存第十一轮服务升级前收到的评分，未混入主结果。
- `data/` 按绘画与跨任务拆分，保留去敏回执和早期快照。`docs/` 中预设与报告按研究主题归档。旧报告保留当时的判断，当前结论以[问题综述](QUESTIONS.md)为准。
- `src/` 保存采集、评分和图册生成程序。根目录的 reproduce.py 在临时目录还原历史脚本所需的相对路径，退出时清理。公开数据可复核评分与用量，无法重建私有服务、完整推理正文或完全相同的采样。生成阶段需要私有环境，不属于离线复算。
