# miaoli_poke · 喵璃の戳一戳回应

> 「喵璃」机器人本体的「戳一戳」事件处理扩展，基于 [Ncatbot](https://github.com/NapNeko/NcatBot) 插件系统。

当有人对机器人发起**戳一戳**时，插件会从一份带权重的猫娘语气回复池中随机抽取一条回应。回复的抽取频次由权重控制 —— 权重越高的句子越容易被选中，从而形成「常驻台词 + 稀奇彩蛋」的拟人化手感。

- 插件名：`miaoli_poke`
- 版本：`0.1.0`
- 作者：超可爱乃依
- 入口类：`MiaoLiPoke`
- 依赖：无第三方 pip 依赖（仅依赖 NcatBot 运行时）

---

## 目录

- [特性](#特性)
- [目录结构](#目录结构)
- [工作机制](#工作机制)
- [安装](#安装)
- [配置](#配置)
- [权重文件格式](#权重文件格式)
- [数据流](#数据流)
- [模块说明](#模块说明)
- [扩展指引](#扩展指引)
- [常见问题](#常见问题)

---

## 特性

| 特性 | 说明 |
| --- | --- |
| 权重随机回复 | 基于 `random.choices(weights=...)` 的加权抽样，无需手动归一化 |
| 群聊 / 私聊自适应 | 自动判断事件来源，走群消息或私聊接口，无需分别注册 |
| 只响应指向机器人 | 校验 `target_id == self_id`，避免误抢别人的戳一戳 |
| 空池安全降级 | 权重池为空时记录 warning 并跳过，不抛异常、不断线 |
| 路径可配置 | 权重文件路径与编码均可通过插件配置覆盖 |
| 零外部依赖 | `pip_dependencies = []`，随 NcatBot 环境即插即用 |

---

## 目录结构

```text
miaoli_poke/
├── __init__.py            # 包标记（空文件）
├── manifest.toml          # 插件元数据清单
├── main.py                # 插件入口：事件册与加载/卸载生命周期
├── core/
│   ├── __init__.py        # 导出 DataWeight
│   └── data_weight.py     # 权重数据结构：读取 / 归一化 / 抽取视图
├── utils/
│   ├── __init__.py        # 导出工具函数
│   ├── easier_sender.py   # 发送消息的薄封装（群 / 私聊统一入口）
│   └── utils.py           # is_from_group：事件来源判定
└── data/
    └── weight.json        # 回复池与权重
```

---

## 工作机制

1. **加载阶段** `on_load()`
   - 从配置读取 `encoding`（默认 `utf-8`）与 `weight_file`（默认 `data/weight.json`）；
   - 校验权重文件存在，不存在则抛出 `RuntimeError`；
   - 通过 `DataWeight.from_file()` 载入 JSON；
   - 若权重池非空则执行一次 `normalize()`（辅助/校验用途，见下）。

2. **触发阶段** `on_poke()`
   - 由 `@registrar.qq.on_poke()` 装饰器注册，接收 `PokeNotifyEvent`；
   - 空池 → 记 warning 并直接返回；
   - `target_id != self_id` → 判定为戳的是别人，跳过；
   - 通过 `is_from_group()` 判定群/私聊，确定 `chat_id` 与发送目标；
   - 调用 `choice_reply()` 抽取回复，经 `easier_send()` 发出。

3. **卸载阶段** `on_close()`：仅记录一条日志。

> **关于归一化**：`random.choices` 内部会自动对权重做归一化，因此 `normalize()` **并非必需**，插件中它只承担「提前暴露非法权重（总和 ≤ 0）」的校验职责。

---

## 安装

将插件目录整体放入 NcatBot 的插件搜索路径中（本项目位于 `NcatBot_QQ/plugins/miaoli_poke`）：

```bash
cp -r miaoli_poke <你的 NcatBot 实例>/plugins/
```

确认 `manifest.toml` 可被解析后，重启 / 重载 NcatBot 即可。加载成功时日志会输出：

```text
权重文件路径: .../miaoli_poke/data/weight.json
权重加载成功: <N> 个
喵璃の戳一戳回应 已加载
```

---

## 配置

插件通过 NcatBot 的插件配置体系读取以下键，均可选：

| 配置键 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `encoding` | `str` | `"utf-8"` | 权重文件的读取编码 |
| `weight_file` | `str` | `data/weight.json` | 权重文件的绝对路径 |

未提供配置时回退到 `_DEFAULT_WEIGHT_FILE_PATH`，即与 `main.py` 同级的 `data/weight.json`。

---

## 权重文件格式

`data/weight.json` 是一个「回复文本 → 权重」的扁平 JSON 对象：

```json
{
  "喵！谁戳我……原来是你这个杂鱼啊 (¬へ¬)": 1.0,
  "呜哇！突、突然袭击是犯规的喵！": 1.0,
  "唔！那里……那里不可以戳的喵！(⁄ ⁄•⁄ω⁄•⁄ ⁄)": 0.5
}
```

- **键**：要发送的纯文本回复（当前回复池以猫娘语气为主）。
- **值**：非负数权重。数值越大越容易被抽中；不同数值之间的**比例**决定概率，绝对值无意义。
- 当前池中共 100+ 条回复，权重落在 `0.3 ~ 1.0` 区间，形成「日常高频句 + 低概率彩蛋句」的分布。
- 权重总和必须为正数，否则 `normalize()` 会抛出 `ValueError`。
- JSON 为空对象时仅记录 warning，不拦截加载。

---

## 数据流

```text
QQ 戳一戳通知
      │
      ▼
PokeNotifyEvent ──► on_poke()
      │                 │
      │                 ├─ len(reply_weight) == 0 ? ──► warning, return
      │                 │
      │                 ├─ target_id != self_id ? ─────► return
      │                 │
      │                 ▼
      │            is_from_group(event)
      │                 │
      │       ┌─────────┴─────────┐
      │       ▼                   ▼
      │   chat_id=group_id    chat_id=user_id
      │       │                   │
      │       └─────────┬─────────┘
      │                 ▼
      │           choice_reply()
      │                 │  random.choices(data, weights, k=1)[0]
      │                 ▼
      └──────────► easier_send(ncatbot_api, chat_id, message, to_group)
                        │
                ┌───────┴────────┐
                ▼                ▼
        group_easier_send  private_easier_send
                │                │
                └───────┬────────┘
                        ▼
              NapCat 消息发送接口
```

---

## 模块说明

### `core/data_weight.py` · `DataWeight`

对「文本→权重」字典的封装。

| 成员 | 类型 | 说明 |
| --- | --- | --- |
| `__init__(weight)` | 方法 | 复制传入字典，内部状态 `_is_normalized = False` |
| `__len__()` | 方法 | 返回池中条目数 |
| `data` | property | 返回键列表（回复文本） |
| `weights` | property | 返回值列表（权重），与 `data` 顺序一致 |
| `normalize()` | 方法 | 就地归一化，总和 ≤ 0 时抛 `ValueError`；已归一化则幂等返回 |
| `from_file(path, encoding)` | classmethod | 读取文件 → `json.loads` → 实例化；空对象记 warning |

> `data` 与 `weights` 由同一字典派生，顺序天然对齐 —— 这是 `random.choices` 正确配对的前提。

### `utils/utils.py` · `is_from_group`

判定事件来源的两级策略：

1. 若事件具备可调用的 `is_group_msg()`（消息类事件），优先采用；
2. 否则探测是否存在非空 `group_id`（通知类事件，如 `PokeNotifyEvent` 的群场景）；
3. 都不满足则视为私聊。

### `utils/easier_sender.py`

- `private_easier_send(...)`：封装 `api.qq.messaging.send_private_msg`；
- `group_easier_send(...)`：封装 `api.qq.messaging.send_group_msg`；
- `easier_send(..., to_group=False)`：按 `to_group` 显式分流到上面二者。

三者均自动将 `MessageArray` 转为列表，纯文本可直接传入。

---

## 扩展指引

- **热更新回复池**：当前权重仅在 `on_load()` 加载一次。若需运行期改动生效，可把加载逻辑抽成独立方法，并在需要时重新调用。
- **新增触发方式**：`registrar.qq` 下还有 `on_group_message`、`on_private_message` 等注册器，可复用 `choice_reply()` + `easier_send()` 组合扩展。
- **多权重文件 / 分场景回复**：可实例化多个 `DataWeight`，按群号或用户维度路由，`DataWeight` 本身与来源无关，复用成本很低。

---

## 常见问题

**Q：机器人会对任何人的戳一戳都回复吗？**
A：只回复**目标是机器人自身**的戳一戳（`target_id == self_id`），戳向其他群成员的事件会被跳过。

**Q：改了 `weight.json` 需要重启吗？**
A：需要。权重文件在插件加载时读取一次，运行期不监听文件变化。

**Q：权重需要手动凑成 1.0 吗？**
A：不需要。归一化是可选的校验步骤，`random.choices` 会自行处理。

**Q：权重池为空会怎样？**
A：加载时记一条 warning；触发时再次检测到空池会跳过本次回复，不影响其他事件处理。

**Q：能发送图片 / 表情等富媒体吗？**
A：`easier_send()` 支持传入 `MessageArray`，把回复池从纯文本框升级为消息数组即可。
