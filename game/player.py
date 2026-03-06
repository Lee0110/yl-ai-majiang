"""
玩家模型

管理每个玩家的手牌、碰杠牌组、出过的牌等状态。
"""

from enum import Enum
from typing import List, Optional

from game.tile import Tile, Suit


class MeldType(Enum):
    """牌组类型"""
    PONG = "碰"          # 碰：3 张相同
    KONG_OPEN = "明杠"   # 明杠：别人打的牌，手上有 3 张
    KONG_CONCEALED = "暗杠"  # 暗杠：手上 4 张相同
    KONG_ADDED = "补杠"  # 补杠：碰了之后又摸到第 4 张


class Meld:
    """
    牌组（碰/杠的结果）

    Attributes:
        meld_type: 牌组类型
        tile: 组成牌组的牌（花色+数字相同）
        count: 牌的数量（碰=3, 杠=4）
    """

    def __init__(self, meld_type: MeldType, tile: Tile):
        self.meld_type = meld_type
        self.tile = tile

    @property
    def count(self) -> int:
        if self.meld_type == MeldType.PONG:
            return 3
        return 4  # 各种杠都是 4 张

    def __repr__(self):
        return f"Meld({self.meld_type.value}: {self.tile.chinese_name})"


class Player:
    """
    玩家

    Attributes:
        index: 玩家座位号 (0-3)，0=玩家，1=下家，2=对家，3=上家
        name: 玩家名称
        is_human: 是否为人类玩家
        hand: 手牌列表
        melds: 碰杠牌组列表
        discards: 出过的牌列表
        lack_suit: 缺的花色（定缺后设置）
    """

    def __init__(self, index: int, name: str, is_human: bool = False):
        self.index = index
        self.name = name
        self.is_human = is_human
        self.hand: List[Tile] = []
        self.melds: List[Meld] = []
        self.discards: List[Tile] = []
        self.lack_suit: Optional[Suit] = None

    def add_tile(self, tile: Tile, auto_sort: bool = False):
        """摸一张牌到手上（默认不自动排序，放在最右边）"""
        self.hand.append(tile)
        if auto_sort:
            self.sort_hand()

    def remove_tile(self, tile: Tile) -> bool:
        """从手牌中移除一张牌，返回是否成功"""
        for i, t in enumerate(self.hand):
            if t == tile:
                self.hand.pop(i)
                return True
        return False

    def discard_tile(self, tile: Tile) -> bool:
        """出牌：从手上移除并加入出牌记录。出牌后自动对手牌排序。"""
        if self.remove_tile(tile):
            self.discards.append(tile)
            self.sort_hand()
            return True
        return False

    def sort_hand(self):
        """手牌排序：按花色(条、万、筒)排序，且将缺门花色排在最后，然后按数字排序"""
        # 默认顺序：条、万、筒
        base_order = [Suit.TIAO, Suit.WAN, Suit.TONG]
        
        if self.lack_suit and self.lack_suit in base_order:
            base_order.remove(self.lack_suit)
            order = base_order + [self.lack_suit]
        else:
            order = base_order
            
        self.hand.sort(key=lambda t: (order.index(t.suit) if t.suit in order else 99, t.number))

    def do_pong(self, tile: Tile):
        """
        碰牌操作

        从手上移除 2 张相同的牌，加上别人打出的牌，形成碰牌组
        """
        removed = 0
        for _ in range(2):
            if self.remove_tile(tile):
                removed += 1
        if removed == 2:
            self.melds.append(Meld(MeldType.PONG, tile))
        else:
            raise RuntimeError(f"碰牌失败：手上没有足够的 {tile.chinese_name}")

    def do_open_kong(self, tile: Tile):
        """
        明杠操作

        从手上移除 3 张相同的牌，加上别人打出的牌，形成明杠
        """
        removed = 0
        for _ in range(3):
            if self.remove_tile(tile):
                removed += 1
        if removed == 3:
            self.melds.append(Meld(MeldType.KONG_OPEN, tile))
        else:
            raise RuntimeError(f"明杠失败：手上没有足够的 {tile.chinese_name}")

    def do_concealed_kong(self, tile: Tile):
        """
        暗杠操作

        从手上移除 4 张相同的牌（自己摸到的）
        """
        removed = 0
        for _ in range(4):
            if self.remove_tile(tile):
                removed += 1
        if removed == 4:
            self.melds.append(Meld(MeldType.KONG_CONCEALED, tile))
        else:
            raise RuntimeError(f"暗杠失败：手上没有足够的 {tile.chinese_name}")

    def do_added_kong(self, tile: Tile):
        """
        补杠操作

        已经碰了 3 张，又摸到第 4 张，升级为杠
        """
        # 找到对应的碰牌组
        for meld in self.melds:
            if meld.meld_type == MeldType.PONG and meld.tile == tile:
                if self.remove_tile(tile):
                    meld.meld_type = MeldType.KONG_ADDED
                    return
                else:
                    raise RuntimeError(f"补杠失败：手上没有 {tile.chinese_name}")
        raise RuntimeError(f"补杠失败：没有碰过 {tile.chinese_name}")

    def get_suit_count(self, suit: Suit) -> int:
        """获取手牌中某个花色的数量"""
        return sum(1 for t in self.hand if t.suit == suit)

    def has_lack_suit_tiles(self) -> bool:
        """手牌中是否还有缺门花色的牌"""
        if self.lack_suit is None:
            return False
        return self.get_suit_count(self.lack_suit) > 0

    def get_all_suits_in_hand_and_melds(self) -> set:
        """获取手牌和碰杠中所有出现的花色"""
        suits = set()
        for t in self.hand:
            suits.add(t.suit)
        for meld in self.melds:
            suits.add(meld.tile.suit)
        return suits

    def count_tile_in_hand(self, tile: Tile) -> int:
        """手牌中某张牌的数量"""
        return sum(1 for t in self.hand if t == tile)

    def reset(self):
        """重置玩家状态（新一局）"""
        self.hand.clear()
        self.melds.clear()
        self.discards.clear()
        self.lack_suit = None
