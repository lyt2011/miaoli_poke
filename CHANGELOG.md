# Changelog

本文件记录 `miaoli_poke` 的所有重要变更。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

---

## [Unreleased]

### Added

- `README.md` 新增「低重复手感」特性说明与去重策略实测数据。
- `README.md` 新增常见问题：「为什么用 `event.data.target_id` 而不是 `event.target_id`」。

### Changed

- `README.md` 全面重写，与当前实现对齐：
  - 目录结构移除已删除的 `core/` 包；
  - 「工作机制」按 `load_weight()` / `choice_reply(n=10)` 的真实调用链重述；
  - 权重文件统计更新为 112 条 / 7 档 / 总和 `70.8`；
  - 数据流图补上「抽 10 条 → 去重 → 终选」三步。

### Future

> 以下为**可能**支持的方向，非承诺排期，随时可能调整或放弃。

- **富媒体回复**：回复池从纯文本升级为 `MessageArray`，支持发送**表情包 / 图片 / 混合消息段**，而不再局限于文本。
  - `easier_sender` 三层入口均已接受 `Union[str, MessageArray]`，底层无需改动；
  - 主要工作量在 `data/weight.json` 的格式演进 —— 需从「文本 → 权重」扩展为能描述消息段结构的形式（如 `{"type": "image", "file": "..."}` 或 `MessageArray` 的可序列化表达），并同步调整 `load_weight()` 的反序列化逻辑。
  - 需权衡：保持 JSON 可读性（手写友好）vs. 表达力（支持多段、at、回复等组合）。
- **抽取参数可配置**：将 `choice_reply(n=10)` 中的 `n` 提升为插件配置键（当前为 `main.py` 内的 `# TODO`）。
- **权重热更新**：`load_weight()` 已独立成方法，可进一步挂接文件监听或管理指令，实现运行期刷新而无需重启。

---

## [0.1.0] - 2026-09-16

首个可用版本。

### Added

- **戳一戳事件响应**：注册 `@registrar.qq.on_poke()`，对戳向机器人自身的戳一戳作出回应。
- **加权随机回复**：回复池以「文本 → 权重」字典承载，经 `random.choices(weights=...)` 按权重抽取。
- **低重复抽取策略**：单次抽 10 条 → `set()` 去重 → 等概率终选，压掉高权重句扎堆。
- **群聊 / 私聊自适应**：`is_from_group()` 两级判定来源，自动选择 `group_id` 或 `user_id` 作为 `chat_id`。
- **目标校验**：比对 `target_id` 与 `self_id`，跳过非指向机器人的戳一戳。
- **空池安全降级**：加载与触发两处均检测空池，仅记 warning 并跳过。
- **可配置路径与编码**：支持 `weight_file` / `encoding` 两个插件配置键。
- **发送封装**：`utils/easier_sender.py` 提供 `private_easier_send` / `group_easier_send` / `easier_send` 三级入口，自动处理 `MessageArray` 转换。
- **回复池**：`data/weight.json` 内置 112 条猫娘语气回复，权重分布于 `0.3 ~ 1.0` 共 7 档。

### Fixed

- **`AttributeError: 'NotifyEvent' object has no attribute 'target_id'`**
  戳一戳目标的读取从 `event.target_id` 改走 `event.data.target_id`。

  **根因**：NcatBot 的 NapCat 适配器在 `adapter/napcat/parser.py` 中以单入口注册所有 notify 事件：

  ```python
  # Notice - Notify (single entry; sub_type filtering via hooks)
  r(PostType.NOTICE, NoticeType.NOTIFY)(NotifyEventData)
  ```

  而 `event/qq/factory.py` 的实体映射**按 `type(data)` 精确查表**：

  ```python
  entity_cls = _QQ_ENTITY_MAP.get(type(data))
  if entity_cls is None:
      entity_cls = _QQ_FALLBACK_MAP.get(data.post_type)   # NOTICE → NoticeEvent
  ```

  因此 `PokeNotifyEventData → PokeNotifyEvent` 这条映射（`factory.py` 中确实存在）**永远命中不了**：所有 notify 都被解析为 `NotifyEventData`，构造出的实体恒为 `NotifyEvent`。`on_poke()` 是靠 `SubTypeFilter(sub_type="poke")` 在 **hook 层**过滤的，与事件类的多态无关。

  `NotifyEvent` 未定义 `target_id` property，故 `event.target_id` 抛错；但其数据模型的 `model_config` 为 `extra="allow"`，原始 `target_id` 字段完整保留在 `event.data` 上，改从数据层读取即可。

  > 同类影响：`LuckyKingNotifyEvent`、`HonorNotifyEvent` 亦继承 `NotifyEvent`，其 `target_id` / `honor_type` 同样只能经 `event.data` 访问。

### Changed

- **移除 `core/` 包**：删除 `core/__init__.py`、`core/data_weight.py`（`DataWeight` 类）。权重表改用原生 `dict` 直接承载，`choice_reply()` 内联 `keys()` / `values()` 取值。

  | 旧实现 | 新实现 |
  | --- | --- |
  | `DataWeight.from_file(path, encoding)` | `load_weight(path, encoding)` |
  | `DataWeight.data` / `.weights` property | `self.reply_weight.keys()` / `.values()` |
  | `DataWeight.normalize()` | 移除（`random.choices` 自行归一化） |
  | `self.reply_weight: DataWeight` | `self.reply_weight: Dict[str, float]` |

- **`choice_reply()` 签名变更**：由 `choice_reply() -> str` 改为 `choice_reply(n: int = 1) -> List[str]`，返回列表而非单条。调用方需自行选取。

- **`on_load()` 简化**：加载失败由「抛 `RuntimeError`」改为 `load_weight()` 内抛 `FileNotFoundError`；空池由 warning 降级为非致命提醒，不再中断加载流程。

- **抽取策略升级**：`k=1` 直接取值 → `k=10` 抽池 + `set()` 去重 + `random.choice()` 终选。

---

## 变更类型说明

| 类型 | 含义 |
| --- | --- |
| `Added` | 新增功能 |
| `Changed` | 对既有功能的变更 |
| `Deprecated` | 即将移除的功能 |
| `Removed` | 已移除的功能 |
| `Fixed` | 缺陷修复 |
| `Security` | 安全相关修复 |
| `Future` | 尚在设想阶段、不保证落地的方向 |
