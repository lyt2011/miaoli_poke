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
| 低重复手感 | 单次抽取 10 条后去重再随机，实测去重后平均 9.57 条，压掉「连着抽到同一句」 |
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
├── utils/
│   ├── __init__.py        # 统一导出工具函数
│   ├── easier_sender.py   # 发送消息的薄封装（群 / 私聊统一入口）
│   └── utils.py           # is_from_group：事件来源判定
└── data/
    └── weight.json        # 回复池与权重
```

> 权重表直接用原生 `dict` 承载，不额外包一层数据结构类。

---

## 工作机制

1. **加载阶段** `on_load()`
   - 从配置读取 `encoding`（默认 `utf-8`）与 `weight_file`（默认 `data/weight.json`）；
   - 调用 `load_weight()`：校验路径存在（不存在抛 `FileNotFoundError`），读取后 `json.loads` 返回字典；
   - 赋值给 `self.reply_weight`，非空记 info、为空记 warning。

2. **触发阶段** `on_poke()`
   - 由 `@registrar.qq.on_poke()` 装饰器注册，接收戳一戳事件；
   - 空池 → 记 warning 并直接返回；
   - `target_id != self_id` → 判定为戳的是别人，跳过；
   - 通过 `is_from_group()` 判定群/私聊，确定 `chat_id` 与发送目标；
   - 调用 `choice_reply(n=10)` 抽 10 条 → `set()` 去重 → `random.choice()` 终选；
   - 经 `easier_send()` 发出。

3. **卸载阶段** `on_close()`：仅记录一条日志。

> **关于归一化**：`random.choices` 内部会自动对权重做归一化，因此**无需任何手动预处理**。当前权重表中总和为 `70.8`，由 `random.choices` 自行折算为 `1.0`。

---

## 安装

将插件目录整体放入 NcatBot 的插件搜索路径中（本项目位于 `NcatBot_QQ/plugins/miaoli_poke`）：

```bash
cp -r miaoli_poke <你的 NcatBot 实例>/plugins/
```

确认 `manifest.toml` 可被解析后，重启 / 重载 NcatBot 即可。加载成功时日志会输出：

```text
权重加载成功: 112 个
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
- 当前池中共 **112 条**回复，权重落在 `0.3 ~ 1.0` 区间，共 **7 档**：

  | 权重 | 条数 |
  | --- | --- |
  | `1.0` | 12 |
  | `0.8` | 22 |
  | `0.7` | 6 |
  | `0.6` | 33 |
  | `0.5` | 22 |
  | `0.4` | 11 |
  | `0.3` | 6 |

- **权重总和必须大于 0**，否则 `random.choices` 会抛 `ValueError`。
- JSON 为空对象时仅记录 warning，不拦截加载；触发时空池会被跳过。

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
      │           choice_reply(n=10)
      │                 │  a = random.choices(data, weights, k=10)
      │                 │  b = set(a)              ← 去重
      │                 │  c = random.choice(tuple(b))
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

### 为什么要抽 10 条再去重

直接 `k=1` 时，高权重句子会显著扎堆 —— 应答手感偏机械。当前策略是「先按权重抽 10 条 → `set()` 去重 → 再等概率终选」：

- **保留权重倾向**：低权重彩蛋句仍更容易出现在候选池里；
- **压掉重复**：同一条被抽中多次时只保留一份，等效于**降低高权重句的边际优势**；
- **实测**：3000 次抽样中，`set(choices(k=10))` 的去重后大小为 `min=7 / max=10 / avg=9.57`，即多数情况下候选池接近满员，终选几乎等概率。

> 该参数目前硬编码为 `n=10`，见 `main.py` 中的 `# TODO: 将 n 改为从配置文件读取`。

---

## 模块说明

### `main.py` · `MiaoLiPoke`

| 成员 | 类型 | 说明 |
| --- | --- | --- |
| `reply_weight` | 属性 | `Dict[str, float]`，回复文本 → 权重 |
| `choice_reply(n=1)` | 方法 | 按权重抽 `n` 条，返回 `List[str]`；**不检查池是否为空** |
| `load_weight(path, encoding)` | 方法 | 校验路径并加载 JSON，返回字典；路径不存在抛 `FileNotFoundError` |
| `on_load()` | 生命周期 | 读取配置 → 加载权重 → 记录日志 |
| `on_poke(event)` | 事件 | 扛空池 / 非己目标两道守门，然后抽取并发送 |
| `on_close()` | 生命周期 | 记录卸载日志 |

> `choice_reply()` 刻意**不做空池检查** —— 该职责归属调用方（`on_poke` 已守门）。这是设计约定，不是缺陷。

### `utils/utils.py` · `is_from_group`

判定事件来源的两级策略：

1. 若事件具备可调用的 `is_group_msg()`（消息类事件），优先采用；
2. 否则探测是否存在非空 `group_id`（通知类事件）；
3. 都不满足则视为私聊。

### `utils/easier_sender.py`

- `private_easier_send(...)`：封装 `api.qq.messaging.send_private_msg`；
- `group_easier_send(...)`：封装 `api.qq.messaging.send_group_msg`；
- `easier_send(..., to_group=False)`：按 `to_group` 显式分流到上面二者。

三者均自动将 `MessageArray` 转为列表，纯文本可直接传入。

---

## 扩展指引

- **热更新回复池**：当前权重仅在 `on_load()` 加载一次。`load_weight()` 已是独立方法，需要时可直接重新调用以刷新 `self.reply_weight`。
- **调整去重强度**：`choice_reply(n=10)` 的 `n` 越大越接近「等概率」、越小越贴近「原始权重」。计划改为配置项。
- **新增触发方式**：`registrar.qq` 下还有 `on_group_message`、`on_private_message` 等注册器，可复用 `choice_reply()` + `easier_send()` 组合扩展。
- **多权重文件 / 分场景回复**：`reply_weight` 就是普通字典，按群号或用户维度准备多份 pool 路由即可。

---

## 常见问题

**Q：机器人会对任何人的戳一戳都回复吗？**
A：只回复**目标是机器人自身**的戳一戳（`target_id == self_id`），戳向其他群成员的事件会被跳过。

**Q：为什么用 `event.data.target_id` 而不是 `event.target_id`？**
A：NcatBot 的 NapCat 适配器把所有 `notice_type=notify` 事件统一解析成基类 `NotifyEventData` → `NotifyEvent`，而 `target_id` 只定义在子类 `PokeNotifyEvent` 上，访问 `event.target_id` 会抛 `AttributeError`。基类模型的 `model_config` 为 `extra="allow"`，原始 `target_id` 字段被保留在 `event.data` 上，因此必须从数据层读取。

**Q：改了 `weight.json` 需要重启吗？**
A：需要。权重文件在插件加载时读取一次，运行期不监听文件变化。

**Q：权重需要手动凑成 1.0 吗？**
A：不需要。`random.choices` 会自行归一化。

**Q：权重池为空会怎样？**
A：加载时记一条 warning；触发时检测到空池会跳过本次回复，不影响其他事件处理。

**Q：能发送图片 / 表情等富媒体吗？**
A：`easier_send()` 支持传入 `MessageArray`，把回复池从纯文本框升级为消息数组即可。
