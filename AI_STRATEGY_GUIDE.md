# AI 策略扩展指南

本文档说明如何自定义 AI 出牌逻辑。

## 概述

AI 决策通过**策略模式**实现。所有 AI 行为定义在 `game/ai/base.py` 的 `AIStrategy` 抽象基类中。你只需创建一个新的 Python 文件，继承 `AIStrategy` 并实现所有方法即可。

## 快速上手

### 1. 创建新的 AI 策略文件

在 `game/ai/` 目录下创建你的策略文件，例如 `smart_ai.py`：

```python
from game.tile import Tile, Suit
from game.ai.base import AIStrategy, GameContext

class SmartAI(AIStrategy):
    
    def choose_lack_suit(self, hand):
        # 选择手牌中数量最少的花色来缺
        suit_counts = {suit: 0 for suit in Suit}
        for tile in hand:
            suit_counts[tile.suit] += 1
        return min(suit_counts, key=suit_counts.get)

    def choose_discard(self, context):
        # 这里编写你的出牌逻辑
        # context.hand - 当前手牌
        # context.melds - 碰杠牌组
        # context.all_discards - 所有玩家出牌记录
        # context.remaining_tiles - 剩余牌数
        # 需要返回一张手牌中的 Tile
        pass  

    def should_pong(self, tile, context):
        # 是否碰牌？返回 True/False
        return True  

    def should_kong(self, tile, context):
        # 是否明杠？
        return True  

    def should_concealed_kong(self, tile, context):
        # 是否暗杠？
        return True  

    def should_added_kong(self, tile, context):
        # 是否补杠？
        return True  
```

### 2. 在主程序中使用新策略

修改 `main.py`：

```python
from game.ai.smart_ai import SmartAI

ai_strategies = [SmartAI(), SmartAI(), SmartAI()]
```

## GameContext 详解

`choose_discard` 方法接收的 `context` 参数包含以下信息：

| 字段 | 类型 | 说明 |
|---|---|---|
| `player_index` | `int` | 当前 AI 的座位号 (0-3) |
| `hand` | `List[Tile]` | 当前手牌 |
| `melds` | `List[Meld]` | 碰杠牌组 |
| `lack_suit` | `Suit` | 缺的花色 |
| `all_discards` | `dict{int: List[Tile]}` | 所有玩家出牌记录 |
| `remaining_tiles` | `int` | 牌堆剩余牌数 |
| `all_melds` | `dict{int: List[Meld]}` | 所有玩家碰杠记录 |

## Tile 和 Meld 数据结构

```python
# Tile 属性
tile.suit       # 花色: Suit.TIAO / Suit.TONG / Suit.WAN
tile.number     # 数字: 1-9
tile.chinese_name  # 中文名: "三万"

# Meld 属性
meld.meld_type  # 类型: MeldType.PONG / KONG_OPEN / KONG_CONCEALED / KONG_ADDED
meld.tile       # 构成牌
meld.count      # 数量 (碰=3, 杠=4)
```

## 出牌策略思路

出牌的核心逻辑就是：**传入当前手牌和场面信息 → 返回要打出的一张牌**。

一些可考虑的策略维度：
- **优先打缺门花色**的牌（必须先打完缺门才能胡）
- **优先打孤张**（没有搭子的牌）
- **保留搭子**（如 2-3 等待 1 或 4 来组成顺子）
- **根据别人出过的牌**判断安全性（别人出过的牌比较安全）
- **离胡牌越近的手牌越不应该拆**
