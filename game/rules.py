"""
四川麻将规则判定

包含胡牌判定、碰/杠检查等核心规则逻辑。
"""

from typing import List, Optional, Set
from collections import Counter

from game.tile import Tile, Suit
from game.player import Meld


def can_pong(hand: List[Tile], tile: Tile) -> bool:
    """
    检查是否能碰

    Args:
        hand: 当前手牌
        tile: 需要碰的牌

    Returns:
        手牌中是否有 2 张或以上相同的牌
    """
    count = sum(1 for t in hand if t == tile)
    return count >= 2


def can_open_kong(hand: List[Tile], tile: Tile) -> bool:
    """
    检查是否能明杠（别人打出一张，手上有 3 张一样的）

    Args:
        hand: 当前手牌
        tile: 需要杠的牌

    Returns:
        手牌中是否有 3 张相同的牌
    """
    count = sum(1 for t in hand if t == tile)
    return count >= 3


def get_concealed_kong_tiles(hand: List[Tile]) -> List[Tile]:
    """
    获取可以暗杠的牌

    Args:
        hand: 当前手牌

    Returns:
        可以暗杠的牌列表（手中有 4 张相同的）
    """
    counter = Counter((t.suit, t.number) for t in hand)
    result = []
    for (suit, number), count in counter.items():
        if count == 4:
            result.append(Tile(suit, number))
    return result


def get_added_kong_tiles(hand: List[Tile], melds: List[Meld]) -> List[Tile]:
    """
    获取可以补杠的牌

    Args:
        hand: 当前手牌
        melds: 已有的碰杠牌组

    Returns:
        可以补杠的牌列表（碰了 3 张后手上还有第 4 张的）
    """
    from game.player import MeldType
    result = []
    pong_tiles = [m.tile for m in melds if m.meld_type == MeldType.PONG]
    for pt in pong_tiles:
        if any(t == pt for t in hand):
            result.append(pt)
    return result


def _check_lack_suit(hand: List[Tile], melds: List[Meld], lack_suit: Optional[Suit]) -> bool:
    """
    检查缺一门条件：手牌和碰杠中最多只有两种花色，且不包含缺门花色

    Args:
        hand: 手牌
        melds: 碰杠牌组
        lack_suit: 选择缺的花色

    Returns:
        是否满足缺一门条件
    """
    if lack_suit is None:
        return False

    suits: Set[Suit] = set()
    for t in hand:
        suits.add(t.suit)
    for m in melds:
        suits.add(m.tile.suit)

    # 缺门花色不能出现在手牌和碰杠中
    if lack_suit in suits:
        return False

    # 最多只能有两种花色
    return len(suits) <= 2


def can_win(hand: List[Tile], melds: List[Meld],
            new_tile: Optional[Tile] = None,
            lack_suit: Optional[Suit] = None) -> bool:
    """
    检查是否能胡牌

    支持两种胡牌模式：
    1. 标准模式：3×n + 2 （n 组顺子/刻子 + 1 对将）
    2. 七对子模式：7 对相同的牌

    Args:
        hand: 当前手牌
        melds: 碰杠牌组
        new_tile: 新摸到的牌或者别人打出的牌（如果有的话加入手牌一起判定）
        lack_suit: 缺的花色

    Returns:
        是否能胡牌
    """
    # 构建完整的手牌（手牌 + 新牌）
    check_hand = list(hand)
    if new_tile is not None:
        check_hand.append(new_tile)

    # 检查缺一门条件
    if not _check_lack_suit(check_hand, melds, lack_suit):
        return False

    # 检查七对子
    if _check_seven_pairs(check_hand):
        return True

    # 检查标准胡牌 (3×n + 2)
    if _check_standard_win(check_hand):
        return True

    return False


def _check_seven_pairs(hand: List[Tile]) -> bool:
    """
    检查七对子

    手牌必须是 14 张（7 对 × 2 张）
    """
    if len(hand) != 14:
        return False

    counter = Counter((t.suit, t.number) for t in hand)
    # 每种牌的数量必须是 2 或 4（4 张相同也算两对）
    return all(count % 2 == 0 for count in counter.values())


def _check_standard_win(hand: List[Tile]) -> bool:
    """
    检查标准胡牌 (3×n + 2)

    手牌数量必须满足 3n+2 的形式。
    先选出一对将（对子），剩下的必须能全部分成 3 张一组（顺子或刻子）。
    """
    if len(hand) < 2 or len(hand) % 3 != 2:
        return False

    # 按花色和数字统计
    counter = Counter((t.suit, t.number) for t in hand)

    # 尝试每一种可能的对子
    unique_tiles = list(counter.keys())
    for pair_key in unique_tiles:
        if counter[pair_key] >= 2:
            # 取出对子后，检查剩余牌
            remaining = dict(counter)
            remaining[pair_key] -= 2
            if remaining[pair_key] == 0:
                del remaining[pair_key]
            if _check_melds_recursive(remaining):
                return True

    return False


def _check_melds_recursive(counter: dict) -> bool:
    """
    递归检查剩余牌是否能全部分成顺子（3张连续同花色）或刻子（3张相同）

    Args:
        counter: {(suit, number): count} 字典
    """
    if not counter:
        return True

    # 取最小的牌作为起始点
    key = min(counter.keys(), key=lambda k: (list(Suit).index(k[0]), k[1]))
    suit, number = key

    # 尝试刻子（3 张相同）
    if counter[key] >= 3:
        new_counter = dict(counter)
        new_counter[key] -= 3
        if new_counter[key] == 0:
            del new_counter[key]
        if _check_melds_recursive(new_counter):
            return True

    # 尝试顺子（3 张连续同花色，如 1-2-3）
    key2 = (suit, number + 1)
    key3 = (suit, number + 2)
    if counter.get(key2, 0) >= 1 and counter.get(key3, 0) >= 1:
        new_counter = dict(counter)
        new_counter[key] -= 1
        new_counter[key2] -= 1
        new_counter[key3] -= 1
        for k in [key, key2, key3]:
            if new_counter.get(k, 0) == 0 and k in new_counter:
                del new_counter[k]
        if _check_melds_recursive(new_counter):
            return True

    return False
