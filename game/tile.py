"""
麻将牌数据模型

定义了花色（Suit）和牌（Tile）的基础数据结构。
花色包含：条子(TIAO)、筒子(TONG)、万子(WAN)
每种花色有 1-9 共 9 种数字，每种 4 张，总共 108 张。
"""

from enum import Enum
from typing import List


class Suit(Enum):
    """花色枚举"""
    TIAO = "条"
    TONG = "筒"
    WAN = "万"


# 中文数字映射
_CHINESE_NUMBERS = {
    1: "一", 2: "二", 3: "三", 4: "四", 5: "五",
    6: "六", 7: "七", 8: "八", 9: "九"
}


class Tile:
    """
    麻将牌

    Attributes:
        suit: 花色
        number: 数字 (1-9)
    """

    __slots__ = ('suit', 'number')

    def __init__(self, suit: Suit, number: int):
        if not 1 <= number <= 9:
            raise ValueError(f"牌的数字必须在 1-9 之间，收到: {number}")
        self.suit = suit
        self.number = number

    @property
    def chinese_name(self) -> str:
        """中文名称，如 '三万'"""
        return f"{_CHINESE_NUMBERS[self.number]}{self.suit.value}"

    @property
    def short_name(self) -> str:
        """短名称，如 '3万'"""
        return f"{self.number}{self.suit.value}"

    def __eq__(self, other):
        if not isinstance(other, Tile):
            return False
        return self.suit == other.suit and self.number == other.number

    def __hash__(self):
        return hash((self.suit, self.number))

    def __repr__(self):
        return f"Tile({self.chinese_name})"

    def __str__(self):
        return self.chinese_name

    def __lt__(self, other):
        """排序：先按花色，再按数字"""
        if not isinstance(other, Tile):
            return NotImplemented
        if self.suit != other.suit:
            return list(Suit).index(self.suit) < list(Suit).index(other.suit)
        return self.number < other.number


def create_all_tiles() -> List[Tile]:
    """生成全部 108 张麻将牌（3花色 × 9数字 × 4张）"""
    tiles = []
    for suit in Suit:
        for number in range(1, 10):
            for _ in range(4):
                tiles.append(Tile(suit, number))
    return tiles
