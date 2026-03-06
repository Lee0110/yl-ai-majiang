"""
AI 策略抽象基类

定义 AI 玩家需要实现的决策接口。
扩展 AI 时，只需继承此基类并实现所有抽象方法即可。

详细的扩展指南请参考项目根目录下的 AI_STRATEGY_GUIDE.md
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from dataclasses import dataclass, field

from game.tile import Tile, Suit
from game.player import Meld


@dataclass
class GameContext:
    """
    游戏上下文信息，提供给 AI 做决策用

    Attributes:
        player_index: 当前 AI 玩家的座位号 (0-3)
        hand: 当前手牌
        melds: 当前碰杠牌组
        lack_suit: 缺的花色
        all_discards: 所有玩家的出牌记录 {玩家座位号: [出过的牌]}
        remaining_tiles: 牌堆剩余牌数
        all_melds: 所有玩家的碰杠记录 {玩家座位号: [碰杠牌组]}
    """
    player_index: int = 0
    hand: List[Tile] = field(default_factory=list)
    melds: List[Meld] = field(default_factory=list)
    lack_suit: Optional[Suit] = None
    all_discards: dict = field(default_factory=dict)
    remaining_tiles: int = 0
    all_melds: dict = field(default_factory=dict)


class AIStrategy(ABC):
    """
    AI 策略抽象基类

    所有 AI 策略必须继承此类并实现以下方法。
    """

    @abstractmethod
    def choose_lack_suit(self, hand: List[Tile]) -> Suit:
        """
        选择缺哪一门花色

        在开局发完牌后调用。

        Args:
            hand: 当前手牌（13 张）

        Returns:
            要缺的花色
        """
        pass

    @abstractmethod
    def choose_discard(self, context: GameContext) -> Tile:
        """
        选择要打出的一张牌

        轮到自己出牌时调用。

        Args:
            context: 游戏上下文（包含手牌、碰杠、各玩家出牌记录等）

        Returns:
            要打出的牌（必须是手牌中的一张）
        """
        pass

    @abstractmethod
    def should_pong(self, tile: Tile, context: GameContext) -> bool:
        """
        是否选择碰牌

        别人打出一张牌且自己手上有 2 张时调用。

        Args:
            tile: 别人打出的牌
            context: 游戏上下文

        Returns:
            True 表示碰，False 表示不碰（过）
        """
        pass

    @abstractmethod
    def should_kong(self, tile: Tile, context: GameContext) -> bool:
        """
        是否选择杠牌（明杠）

        别人打出一张牌且自己手上有 3 张时调用。

        Args:
            tile: 别人打出的牌
            context: 游戏上下文

        Returns:
            True 表示杠，False 表示不杠（过）
        """
        pass

    @abstractmethod
    def should_concealed_kong(self, tile: Tile, context: GameContext) -> bool:
        """
        是否选择暗杠

        自己摸牌后检测到手上有 4 张相同的牌时调用。

        Args:
            tile: 可以暗杠的牌
            context: 游戏上下文

        Returns:
            True 表示暗杠，False 表示不暗杠
        """
        pass

    @abstractmethod
    def should_added_kong(self, tile: Tile, context: GameContext) -> bool:
        """
        是否选择补杠

        自己摸牌后检测到可以把碰升级为杠时调用。

        Args:
            tile: 可以补杠的牌
            context: 游戏上下文

        Returns:
            True 表示补杠，False 表示不补杠
        """
        pass
