# Pelican Lab 接管

**实验暂停中。** 先读 [目标与背景](AGENTS.md)、[阶段报告](FOURTH.md)和[预设及变更](TRANSFER.md)。主问题是提示收益能否迁移并抵消额外开销。首批 30 题原题和两个词各通过 18 份，长版 23 份。允许去掉代码块后原题与长版都过 23 份，成功的题目不完全相同。

## 断点

本地保留 273 份跨任务回执。前 220 份覆盖筛查、主验证及新计算题。换种子复测仅完成 53/90，剩余 37 份，不能把当前复测当成结论。此前写作盲审已完成 36 份，换种子复测的 18 份仍需独立匿名审核。没有正在运行的队列或自动恢复任务。

## 只读验证

从本文件所在目录工作。Python 3.11 以上，依赖见 requirements.txt。只看图可把 third.zip 解压到新目录并打开 third.html。已有 work4 目录的本地交接副本保留了完整原件，不要覆盖。全新公开克隆可先运行以下命令恢复去敏数据，再核对回执数量。

```sh
python3 -c "from pathlib import Path; import zipfile; assert not Path('work4').exists(); zipfile.ZipFile('checkpoint.zip').extractall('.')"
python3 -c "from pathlib import Path; print(len(list(Path('work4').glob('*/*/*/*/*/output.json'))))"
```

本地已有 work4 时只执行第二行。不要在不可信来源的压缩包上使用解压命令。图片只看 PNG，禁止直接打开未审查的 SVG。

## 明确恢复后

为原模型服务设置环境变量 `PELICAN_HOST`，值为不带 /v1 的服务根地址。先核对模型 Swift-Qwen4-35B-A3B-NVFP4、Basalt 0.11.0、四槽、默认 high。换模型或模板需另建条件。仅在决定恢复后运行以下命令。相同题号和种子已有完整回执时会复用。

```sh
python3 transfer.py math,sql,evidence,writing,plan 2:8 blank,long,private high 1
python3 anon4.py
```

独立审稿者只看匿名正文、题面和 transfer_writing.py 的 CHECKS，不能接触分组或 writing_ids.json。按相同规则补齐 writing_scores.json 和 writing_notes.json，共 54 个匿名 ID。全部 310 份齐备后再执行 python3 audit4.py，补上复测、总成本和失败边界。随后用 prepare4.py 生成图册，并复查实际下载与离线交互。当前发布仅含已完成的旧图册和阶段资料，未生成最终跨任务图册。

本地研究历史单独保存在私有 Git 引用中。请勿镜像推送或将旧历史合并到公开分支。公开仓仅提供经检查的独立快照。未审查的新回执和临时文件不进入公开版本。
