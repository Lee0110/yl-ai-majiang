"""
游戏状态机

管理整个麻将游戏的状态流转：发牌 → 定缺 → 出牌/摸牌 → 检测碰杠胡 → 结束
"""

from enum import Enum, auto
from typing import List, Optional, Tuple, Callable
import time
import threading

from game.tile import Tile, Suit
from game.deck import Deck
from game.player import Player, MeldType
from game.ai.base import AIStrategy, GameContext
from game import rules


class GameState(Enum):
    """游戏阶段"""
    WAITING = auto()         # 等待开始
    DEALING = auto()         # 发牌中
    CHOOSING_LACK = auto()   # 定缺阶段
    PLAYER_DRAW = auto()     # 玩家摸牌
    PLAYER_TURN = auto()     # 玩家出牌（可以出牌/暗杠/补杠/自摸）
    WAITING_ACTION = auto()  # 等待其他玩家碰/杠/胡
    AI_THINKING = auto()     # AI 思考中
    ROUND_OVER = auto()      # 本局结束


class ActionType(Enum):
    """玩家可执行的动作"""
    DISCARD = auto()    # 出牌
    PONG = auto()       # 碰
    KONG = auto()       # 明杠
    KONG_CONCEALED = auto()  # 暗杠
    KONG_ADDED = auto()      # 补杠
    WIN = auto()        # 胡牌
    PASS = auto()       # 过


class Game:
    """
    游戏主控制器

    管理 4 个玩家、牌堆、游戏状态流转。
    UI 层通过读取 Game 的状态来渲染画面，并通过方法调用来执行玩家操作。
    """

    # AI 操作延迟（秒），让玩家看清 AI 在做什么
    AI_DELAY = 0.5

    def __init__(self, ai_strategies: List[AIStrategy], player_names: Optional[List[str]] = None, assist_ai: Optional[AIStrategy] = None):
        """
        Args:
            ai_strategies: 3 个 AI 策略实例，分别对应 玩家1(下家)、玩家2(对家)、玩家3(上家)
            player_names: 包含 4 个名字的列表，顺序对应玩家 0-3
            assist_ai: 用于辅助人类玩家的 AI 策略实例
        """
        if len(ai_strategies) != 3:
            raise ValueError("需要 3 个 AI 策略")
            
        names = player_names or ["玩家", "派蒙", "荒泷一斗", "八重神子"]

        # 创建 4 个玩家
        self.players = [
            Player(0, names[0], is_human=True),
            Player(1, f"{names[1]} (下家)", is_human=False),
            Player(2, f"{names[2]} (对家)", is_human=False),
            Player(3, f"{names[3]} (上家)", is_human=False),
        ]
        self.ai_strategies = {1: ai_strategies[0], 2: ai_strategies[1], 3: ai_strategies[2]}

        self.deck = Deck()
        self.state = GameState.WAITING
        self.current_player_index = 0  # 当前摸牌/出牌的玩家
        self.dealer_index = 0  # 庄家
        self.last_discarded_tile: Optional[Tile] = None  # 最后一张出的牌
        self.last_discard_player: Optional[int] = None  # 最后出牌的玩家
        self.winner: Optional[int] = None  # 赢家座位号
        self.win_type: Optional[str] = None  # 胡牌类型："自摸" 或 "点炮"

        # 当前可供人类玩家选择的动作
        self.available_actions: List[ActionType] = []
        # 暗杠/补杠的候选牌
        self.kong_candidates: List[Tile] = []

        # AI 操作计时和线程
        self._ai_timer = 0.0
        self._ai_action_pending = False
        self._pending_action: Optional[Callable] = None
        self._ai_thread: Optional[threading.Thread] = None

        # 定缺阶段：记录 AI 是否已选好缺门
        self._ai_lack_chosen = False

        # 辅助功能状态
        self.assist_ai = assist_ai
        self.is_assisting = False
        self.assist_result: Optional[dict] = None

        # 消息日志（UI 可以显示最近的操作信息）
        self.message: str = ""
        self.message_timer: float = 0.0

    def set_message(self, msg: str, duration: float = 2.0):
        """设置显示消息"""
        self.message = msg
        self.message_timer = time.time() + duration

    def get_message(self) -> Optional[str]:
        """获取当前消息，过期返回 None"""
        if time.time() < self.message_timer:
            return self.message
        return None

    def _build_context(self, player_index: int) -> GameContext:
        """构建游戏上下文给 AI"""
        player = self.players[player_index]
        return GameContext(
            player_index=player_index,
            hand=list(player.hand),
            melds=list(player.melds),
            lack_suit=player.lack_suit,
            all_discards={p.index: list(p.discards) for p in self.players},
            remaining_tiles=self.deck.remaining,
            all_melds={p.index: list(p.melds) for p in self.players},
        )

    # ==================== 游戏流程控制 ====================

    def start_new_round(self):
        """开始新一局"""
        # 重置所有玩家
        for p in self.players:
            p.reset()

        # 重新洗牌发牌
        self.deck = Deck()
        self.last_discarded_tile = None
        self.last_discard_player = None
        self.winner = None
        self.win_type = None
        self.available_actions.clear()
        self.kong_candidates.clear()
        self._ai_lack_chosen = False
        self.is_assisting = False
        self.assist_result = None

        # 发牌：每人 13 张
        for _ in range(13):
            for player in self.players:
                tile = self.deck.draw()
                if tile:
                    player.add_tile(tile, auto_sort=False)
                    
        # 初始发牌后统一排序
        for player in self.players:
            player.sort_hand()

        self.state = GameState.CHOOSING_LACK
        self.set_message("请选择要缺的花色", 999)

    def choose_lack_suit_human(self, suit: Suit):
        """人类玩家选择缺门花色"""
        if self.state != GameState.CHOOSING_LACK:
            return

        self.players[0].lack_suit = suit
        self.set_message(f"你选择缺 {suit.value}", 1.5)

        # AI 自动选定缺门
        for i in range(1, 4):
            strategy = self.ai_strategies[i]
            self.players[i].lack_suit = strategy.choose_lack_suit(self.players[i].hand)

        self._ai_lack_chosen = True

        # 进入摸牌阶段，庄家先摸
        self.current_player_index = self.dealer_index
        self._start_draw_phase()

    def _start_draw_phase(self):
        """开始摸牌阶段"""
        if self.deck.is_empty:
            self._round_over(None)
            return

        tile = self.deck.draw()
        if tile is None:
            self._round_over(None)
            return

        player = self.players[self.current_player_index]
        player.add_tile(tile)

        if player.is_human:
            self.state = GameState.PLAYER_TURN
            self._check_self_actions(player, tile)
        else:
            self.state = GameState.AI_THINKING
            self._ai_timer = time.time()
            self._ai_action_pending = True
            self._pending_action = lambda: self._ai_after_draw(player, tile)

    def _check_self_actions(self, player: Player, drawn_tile: Tile):
        """检查摸牌后玩家可以执行的自我动作（暗杠/补杠/自摸）"""
        self.available_actions.clear()
        self.kong_candidates.clear()

        # 检查自摸（摸牌后手牌已经 14 张，直接判断整体是否胡牌）
        if rules.can_win(player.hand, player.melds, None, player.lack_suit):
            self.available_actions.append(ActionType.WIN)

        # 检查暗杠
        concealed_kongs = rules.get_concealed_kong_tiles(player.hand)
        if concealed_kongs:
            self.kong_candidates.extend(concealed_kongs)
            self.available_actions.append(ActionType.KONG_CONCEALED)

        # 检查补杠
        added_kongs = rules.get_added_kong_tiles(player.hand, player.melds)
        if added_kongs:
            for ak in added_kongs:
                if ak not in self.kong_candidates:
                    self.kong_candidates.append(ak)
            self.available_actions.append(ActionType.KONG_ADDED)

    def _ai_after_draw(self, player: Player, drawn_tile: Tile):
        """AI 摸牌后的处理"""
        context = self._build_context(player.index)

        # 检查自摸
        if rules.can_win(player.hand, player.melds, None, player.lack_suit):
            self.set_message(f"{player.name} 自摸胡牌！")
            self._round_over(player.index, "自摸")
            return

        # 检查暗杠
        concealed_kongs = rules.get_concealed_kong_tiles(player.hand)
        for kong_tile in concealed_kongs:
            strategy = self.ai_strategies[player.index]
            if strategy.should_concealed_kong(kong_tile, context):
                player.do_concealed_kong(kong_tile)
                self.set_message(f"{player.name} 暗杠 {kong_tile.chinese_name}")
                # 杠后摸一张
                self._start_draw_phase()
                return

        # 检查补杠
        added_kongs = rules.get_added_kong_tiles(player.hand, player.melds)
        for kong_tile in added_kongs:
            strategy = self.ai_strategies[player.index]
            if strategy.should_added_kong(kong_tile, context):
                player.do_added_kong(kong_tile)
                self.set_message(f"{player.name} 补杠 {kong_tile.chinese_name}")
                self._start_draw_phase()
                return

        # AI 出牌
        strategy = self.ai_strategies[player.index]
        discard = strategy.choose_discard(context)
        player.discard_tile(discard)
        self.last_discarded_tile = discard
        self.last_discard_player = player.index
        self.set_message(f"{player.name} 打出 {discard.chinese_name}")

        # 检查其他玩家是否能碰/杠/胡
        self._check_other_actions(discard, player.index)

    def _check_other_actions(self, discarded_tile: Tile, from_player: int):
        """检查别人出牌后其他玩家能否碰/杠/胡"""
        self.available_actions.clear()

        # 检查每个玩家（按顺序）
        # 优先级：胡 > 杠 > 碰
        # 先检查是否有人能胡
        for i in range(1, 4):
            check_index = (from_player + i) % 4
            player = self.players[check_index]

            if rules.can_win(player.hand, player.melds, discarded_tile, player.lack_suit):
                if player.is_human:
                    self.state = GameState.WAITING_ACTION
                    self.available_actions.append(ActionType.WIN)
                    self.available_actions.append(ActionType.PASS)
                    return
                else:
                    # AI 总是胡
                    self.set_message(f"{player.name} 胡了！({discarded_tile.chinese_name})")
                    self._round_over(check_index, "点炮")
                    return

        # 再检查杠和碰
        for i in range(1, 4):
            check_index = (from_player + i) % 4
            player = self.players[check_index]

            # 检查明杠
            if rules.can_open_kong(player.hand, discarded_tile):
                if player.is_human:
                    self.state = GameState.WAITING_ACTION
                    if ActionType.KONG not in self.available_actions:
                        self.available_actions.append(ActionType.KONG)
                else:
                    ctx = self._build_context(check_index)
                    strategy = self.ai_strategies[check_index]
                    if strategy.should_kong(discarded_tile, ctx):
                        player.do_open_kong(discarded_tile)
                        self.players[from_player].discards.pop()  # 移除原出牌
                        self.set_message(f"{player.name} 杠 {discarded_tile.chinese_name}")
                        self.current_player_index = check_index
                        # 杠后摸一张
                        self._start_draw_phase()
                        return

            # 检查碰
            if rules.can_pong(player.hand, discarded_tile):
                if player.is_human:
                    self.state = GameState.WAITING_ACTION
                    if ActionType.PONG not in self.available_actions:
                        self.available_actions.append(ActionType.PONG)
                else:
                    ctx = self._build_context(check_index)
                    strategy = self.ai_strategies[check_index]
                    if strategy.should_pong(discarded_tile, ctx):
                        player.do_pong(discarded_tile)
                        self.players[from_player].discards.pop()  # 移除原出牌
                        self.set_message(f"{player.name} 碰 {discarded_tile.chinese_name}")
                        self.current_player_index = check_index
                        # 碰后 AI 出一张牌
                        self.state = GameState.AI_THINKING
                        self._ai_timer = time.time()
                        self._ai_action_pending = True
                        self._pending_action = lambda p=player: self._ai_discard_after_meld(p)
                        return

        # 如果人类玩家有可选动作，加上 "过"
        if self.available_actions:
            if ActionType.PASS not in self.available_actions:
                self.available_actions.append(ActionType.PASS)
            self.state = GameState.WAITING_ACTION
            return

        # 没人能操作，下家摸牌
        self._next_player_draw()

    def _ai_discard_after_meld(self, player: Player):
        """AI 碰/杠后出牌"""
        context = self._build_context(player.index)
        strategy = self.ai_strategies[player.index]
        discard = strategy.choose_discard(context)
        player.discard_tile(discard)
        self.last_discarded_tile = discard
        self.last_discard_player = player.index
        self.set_message(f"{player.name} 打出 {discard.chinese_name}")
        self._check_other_actions(discard, player.index)

    def _next_player_draw(self):
        """轮到下一个玩家摸牌"""
        self.current_player_index = (self.current_player_index + 1) % 4
        self._start_draw_phase()

    def _round_over(self, winner_index: Optional[int], win_type: str = ""):
        """本局结束"""
        self.state = GameState.ROUND_OVER
        self.winner = winner_index

        if winner_index is not None:
            self.win_type = win_type
            self.dealer_index = winner_index  # 下一局由赢家做庄
            player = self.players[winner_index]
            
            # 如果是点炮，把这张牌加到赢家手牌中用于展示
            if win_type == "点炮" and self.last_discarded_tile is not None:
                player.hand.append(self.last_discarded_tile)
                # 可选：从出牌者区域中移除这张牌
                if self.last_discard_player is not None and self.players[self.last_discard_player].discards:
                    if self.players[self.last_discard_player].discards[-1] == self.last_discarded_tile:
                        self.players[self.last_discard_player].discards.pop()

            self.set_message(f"🎉 {player.name} {win_type}胡牌！", 999)
        else:
            self.win_type = None
            # 流局，庄家不变
            self.set_message("流局！没有人胡牌", 999)

    # ==================== 人类玩家操作 ====================
        
    def request_assist(self):
        """请求辅助出牌及分析"""
        if self.state != GameState.PLAYER_TURN or not self.assist_ai or self.is_assisting:
            return
            
        self.is_assisting = True
        self.assist_result = None
        
        # 启动后台线程请求大模型，避免阻塞主循环
        assist_thread = threading.Thread(target=self._fetch_assist_thread)
        assist_thread.daemon = True
        assist_thread.start()

    def _fetch_assist_thread(self):
        """后台获取辅助结果的方法"""
        context = self._build_context(0)
        try:
            # 使用 hasattr 以兼容没有此方法的 AIStrategy
            if hasattr(self.assist_ai, "get_assist_advice"):
                result = self.assist_ai.get_assist_advice(context)
            else:
                discard = self.assist_ai.choose_discard(context)
                result = {"discard": discard.chinese_name, "reason": "该模型不支持详细分析原因。"}
                
            self.assist_result = result
        except Exception as e:
            self.assist_result = {"error": f"请求失败: {e}"}
        finally:
            self.is_assisting = False

    def human_discard(self, tile: Tile):
        """人类玩家出牌"""
        if self.state != GameState.PLAYER_TURN:
            return

        player = self.players[0]
        if not player.discard_tile(tile):
            return

        self.last_discarded_tile = tile
        self.last_discard_player = 0
        self.available_actions.clear()
        self.set_message(f"你打出 {tile.chinese_name}")

        # 检查其他玩家能否碰杠胡
        self._check_other_actions(tile, 0)

    def human_concealed_kong(self, tile: Tile):
        """人类玩家暗杠"""
        if self.state != GameState.PLAYER_TURN:
            return

        player = self.players[0]
        player.do_concealed_kong(tile)
        self.available_actions.clear()
        self.kong_candidates.clear()
        self.set_message(f"你暗杠 {tile.chinese_name}")
        # 杠后摸一张
        self._start_draw_phase()

    def human_added_kong(self, tile: Tile):
        """人类玩家补杠"""
        if self.state != GameState.PLAYER_TURN:
            return

        player = self.players[0]
        player.do_added_kong(tile)
        self.available_actions.clear()
        self.kong_candidates.clear()
        self.set_message(f"你补杠 {tile.chinese_name}")
        self._start_draw_phase()

    def human_win(self):
        """人类玩家胡牌"""
        if ActionType.WIN not in self.available_actions:
            return

        self.is_assisting = False
        self.assist_result = None

        # 判断是自摸还是点炮
        if self.state == GameState.PLAYER_TURN:
            self.set_message("🎉 你自摸胡牌！")
            self._round_over(0, "自摸")
        elif self.state == GameState.WAITING_ACTION:
            self.set_message("🎉 你胡牌！")
            self._round_over(0, "点炮")

    def human_pong(self):
        """人类玩家碰牌"""
        if self.state != GameState.WAITING_ACTION or ActionType.PONG not in self.available_actions:
            return

        self.is_assisting = False
        self.assist_result = None

        player = self.players[0]
        tile = self.last_discarded_tile
        player.do_pong(tile)
        self.players[self.last_discard_player].discards.pop()  # 移除原出牌
        self.available_actions.clear()
        self.current_player_index = 0
        self.state = GameState.PLAYER_TURN
        self.set_message(f"你碰了 {tile.chinese_name}")

    def human_open_kong(self):
        """人类玩家明杠"""
        if self.state != GameState.WAITING_ACTION or ActionType.KONG not in self.available_actions:
            return

        self.is_assisting = False
        self.assist_result = None

        player = self.players[0]
        tile = self.last_discarded_tile
        player.do_open_kong(tile)
        self.players[self.last_discard_player].discards.pop()  # 移除原出牌
        self.available_actions.clear()
        self.current_player_index = 0
        self.set_message(f"你杠了 {tile.chinese_name}")
        # 杠后摸一张
        self._start_draw_phase()

    def human_pass(self):
        """人类玩家选择过"""
        if self.state != GameState.WAITING_ACTION:
            return

        self.is_assisting = False
        self.assist_result = None

        self.available_actions.clear()
        self.set_message("过")
        # 继续下一家摸牌
        self._next_player_draw()

    # ==================== 每帧更新 ====================

    def update(self):
        """
        每帧调用的更新方法

        处理 AI 延迟操作，使 AI 的动作不至于瞬间完成
        """
        if self._ai_action_pending and self.state == GameState.AI_THINKING:
            # 如果线程正在运行，不要重复开启
            if self._ai_thread and self._ai_thread.is_alive():
                return
                
            elapsed = time.time() - self._ai_timer
            if elapsed >= self.AI_DELAY:
                self._ai_action_pending = False
                if self._pending_action:
                    action = self._pending_action
                    self._pending_action = None
                    
                    # 避免阻塞主线程，新开一个线程执行 AI 思考和动作
                    self._ai_thread = threading.Thread(target=action)
                    self._ai_thread.daemon = True
                    self._ai_thread.start()
