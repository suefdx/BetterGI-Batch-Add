# BetterGI 批量添加工具

按**材料名称**批量扫描采集路线，一键写入 [BetterGI](https://github.com/babalae/better-genshin-impact) 调度器的新分组，告别逐个手动添加目标。

## 功能

- 输入材料名（如 `清心`、`钩钩果`、`星银矿石`），自动扫描 `User/AutoPathing` 下的全部路线
- 支持中英文逗号、分号、换行分隔；自动归一化 `「」【】` 等符号，去重保序
- 可按分类（地方特产 / 矿物 / 敌人与魔物 / 食材与炼金 等）缩小匹配范围
- 匹配结果可视化预览，可查看每个材料命中的路线明细
- 一键生成调度器新分组：自动编号、自动补齐字段、覆盖同名文件时自动备份
- 可设置调度周期（Daily/Weekly/Monthly/Once）、状态、执行次数

## 使用方法

### 方式一：直接运行 exe（推荐）

双击 `BetterGI批量添加工具.exe`，无需安装 Python。

### 方式二：运行源码

需要带 tkinter 的 Python 3：

```bash
python bgi_batch.py
```

### 操作步骤

1. 确认 BetterGI 安装目录（默认 `D:\Program Files (x86)\BetterGI`）
2. 在左侧输入材料名称，每行一个
3. 点击「扫描预览」，查看命中数量
4. 填写新分组名，点击「生成分组文件」
5. **完全退出并重启 BetterGI**，新分组才会出现在调度器中

## 实现原理

BetterGI 的调度器分组保存在 `User/ScriptGroup/*.json`，每个分组的 `projects` 数组即任务目标列表，每个目标指向 `User/AutoPathing` 下的一条路线：

```json
{
  "name": "00-清心-爬轻策山-4朵.json",
  "folderName": "地方特产\\璃月\\清心",
  "index": 1,
  "type": "Pathing",
  "status": "Enabled",
  "schedule": "Daily"
}
```

本工具就是把「材料名 → 匹配路线 → 生成 projects」这一步自动化。

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `BetterGI批量添加工具.exe` | 独立可执行程序（单文件，无需 Python） |
| `bgi_batch.py` | 源码（等价于 `BetterGI批量添加.py`） |
| `启动批量添加工具.bat` | 用系统 Python 启动源码 |
| `启动工具(无黑窗口).vbs` | 静默启动源码（无控制台窗口） |

## 注意事项

- 生成分组前请先关闭 BetterGI，避免软件退出时覆盖配置；生成后重启生效
- 覆盖同名分组会自动备份原文件到 `ScriptGroup` 目录（`.bak_时间戳` 后缀）
- 本工具仅读写 BetterGI 的本地配置文件，不修改游戏本体

## 许可证

GPL-3.0（与 BetterGI 保持一致）
