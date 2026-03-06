"""
随机 AI 策略

最简单的 AI 实现：出牌、碰杠决策全部随机。
仅作为默认 AI 和功能测试使用。
"""

import random
from typing import List
from collections import Counter

from game.tile import Tile, Suit
from game.ai.base import AIStrategy, GameContext


class RandomAI(AIStrategy):
    """
    随机 AI

    - 定缺：选数量最少的花色
    - 出牌：优先打缺门的牌，否则随机
    - 碰杠：随机决定
    """

    def choose_lack_suit(self, hand: List[Tile]) -> Suit:
        """选择数量最少的花色来缺"""
        suit_counts = {suit: 0 for suit in Suit}
        for tile in hand:
            suit_counts[tile.suit] += 1
        return min(suit_counts, key=suit_counts.get)

    def choose_discard(self, context: GameContext) -> Tile:
        """
        出牌逻辑：
        1. 如果手上还有缺门花色的牌，优先打出
        2. 否则随机打一张
        """
        hand = context.hand
        lack_suit = context.lack_suit

        # 优先打缺门花色的牌
        if lack_suit:
            lack_tiles = [t for t in hand if t.suit == lack_suit]
            if lack_tiles:
                return random.choice(lack_tiles)

        # 随机打一张
        return random.choice(hand)

    def should_pong(self, tile: Tile, context: GameContext) -> bool:
        """随机决定是否碰（60% 概率碰）"""
        # 不碰缺门花色的牌
        if context.lack_suit and tile.suit == context.lack_suit:
            return False
        return random.random() < 0.6

    def should_kong(self, tile: Tile, context: GameContext) -> bool:
        """随机决定是否明杠（70% 概率杠）"""
        if context.lack_suit and tile.suit == context.lack_suit:
            return False
        return random.random() < 0.7

    def should_concealed_kong(self, tile: Tile, context: GameContext) -> bool:
        """大概率暗杠（80%）"""
        if context.lack_suit and tile.suit == context.lack_suit:
            return False
        return random.random() < 0.8

    def should_added_kong(self, tile: Tile, context: GameContext) -> bool:
        """大概率补杠（70%）"""
        if context.lack_suit and tile.suit == context.lack_suit:
            return False
        return random.random() < 0.7
