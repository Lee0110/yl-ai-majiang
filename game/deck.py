"""
牌堆管理

负责洗牌和摸牌逻辑。
"""

import random
from typing import Optional, List

from game.tile import Tile, create_all_tiles


class Deck:
    """
    牌堆

    管理 108 张麻将牌的洗牌与摸牌。
    """

    def __init__(self):
        self._tiles: List[Tile] = create_all_tiles()
        self.shuffle()

    def shuffle(self):
        """洗牌"""
        random.shuffle(self._tiles)

    def draw(self) -> Optional[Tile]:
        """
        摸一张牌

        Returns:
            摸到的牌，如果牌堆为空则返回 None
        """
        if self._tiles:
            return self._tiles.pop()
        return None

    @property
    def remaining(self) -> int:
        """剩余牌数"""
        return len(self._tiles)

    @property
    def is_empty(self) -> bool:
        """牌堆是否为空"""
        return len(self._tiles) == 0
