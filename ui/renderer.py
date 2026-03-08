"""
游戏主界面渲染器

负责将游戏状态渲染到 Pygame 窗口上。
"""

import pygame
from typing import List, Optional, Tuple

from game.tile import Tile, Suit
from game.player import Player, MeldType
from game.game import Game, GameState, ActionType
from game.ai_logger import ai_logger
from ui.constants import *
from ui.tile_renderer import TileRenderer
from ui.button import Button


class GameRenderer:
    """
    游戏主界面渲染器

    负责绘制牌桌、手牌、出牌区、碰杠牌组、操作按钮等。
    同时处理鼠标交互（点击手牌出牌、点击按钮操作）。
    """

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.tile_renderer = TileRenderer()

        # 字体
        self._init_fonts()

        # 操作按钮
        self.action_buttons = {}
        self._init_action_buttons()

        # 定缺按钮
        self.lack_buttons = {}
        self._init_lack_buttons()

        # "再来一局" 按钮
        self.restart_button = Button(
            WINDOW_WIDTH // 2 - 60, WINDOW_HEIGHT // 2 + 50,
            120, 40, "再来一局",
            color=(180, 100, 40), hover_color=(210, 130, 60)
        )
        self.restart_button.visible = False

        # 存储玩家手牌的矩形区域（用于点击检测）
        self._hand_rects: List[Tuple[pygame.Rect, Tile]] = []

        # 悬停的手牌索引
        self._hovered_tile_index = -1

        # 辅助按钮
        self.assist_button = Button(
            WINDOW_WIDTH - 150, WINDOW_HEIGHT - 150,
            120, 40, "AI建议",
            color=(100, 180, 100), hover_color=(130, 210, 130)
        )
        self.assist_button.visible = False
        
        # 辅助功能 UI 状态
        self.assist_popup_minimized = False
        self.assist_scroll_y = 0
        self.close_assist_btn = Button(0, 0, 30, 24, "X", color=(180, 50, 50), hover_color=(210, 80, 80), font_size=16)
        self.close_assist_btn.visible = False
        self.toggle_assist_btn = Button(0, 0, 40, 24, "-", color=(100, 150, 100), hover_color=(130, 180, 130), font_size=16)
        self.toggle_assist_btn.visible = False
        
        # AI 日志查看界面相关
        self.show_log_target = None
        self.log_scroll_y = 0
        self.log_buttons = {
            "ai1": Button(10, 10, 100, 30, "下家(UI)日志", color=(80,80,80), hover_color=(120,120,120)),
            "ai2": Button(120, 10, 100, 30, "对家(UI)日志", color=(80,80,80), hover_color=(120,120,120)),
            "ai3": Button(230, 10, 100, 30, "上家(UI)日志", color=(80,80,80), hover_color=(120,120,120)),
            "error": Button(340, 10, 120, 30, "错误信息收集", color=(180, 50, 50), hover_color=(210, 80, 80))
        }
        for btn in self.log_buttons.values(): btn.visible = True
        self.close_log_btn = Button(WINDOW_WIDTH - 90, 60, 40, 30, "X", color=(150, 50, 50), hover_color=(180, 80, 80))
        self.close_log_btn.visible = True

    def _init_fonts(self):
        """初始化字体"""
        font_names = [
            "stheitilight", "stheitimedium", "songti", "arialunicode", # macOS
            "microsoftyahei", "simhei", "wenquanyimicrohei",          # Windows/Linux
            "PingFang SC", "Heiti SC", "STHeiti",
            "Microsoft YaHei", "SimHei", "WenQuanYi Micro Hei"
        ]
        self.font = None
        self.font_small = None
        self.font_large = None

        for name in font_names:
            try:
                self.font = pygame.font.SysFont(name, 20)
                self.font_small = pygame.font.SysFont(name, 14)
                self.font_large = pygame.font.SysFont(name, 28)
                # 测试中文渲染
                test = self.font.render("万", True, (0, 0, 0))
                if test.get_width() > 5:
                    break
            except Exception:
                continue

        if self.font is None:
            self.font = pygame.font.Font(None, 20)
            self.font_small = pygame.font.Font(None, 14)
            self.font_large = pygame.font.Font(None, 28)

    def _init_action_buttons(self):
        """初始化操作按钮"""
        actions = [
            (ActionType.WIN, "胡", (200, 50, 50), (230, 80, 80)),
            (ActionType.KONG, "杠", (50, 120, 180), (80, 150, 210)),
            (ActionType.KONG_CONCEALED, "暗杠", (50, 120, 180), (80, 150, 210)),
            (ActionType.KONG_ADDED, "补杠", (50, 120, 180), (80, 150, 210)),
            (ActionType.PONG, "碰", (180, 130, 40), (210, 160, 70)),
            (ActionType.PASS, "过", (100, 100, 100), (130, 130, 130)),
        ]
        for i, (action_type, text, color, hover_color) in enumerate(actions):
            btn = Button(0, ACTION_BTN_Y, ACTION_BTN_WIDTH, ACTION_BTN_HEIGHT,
                         text, color=color, hover_color=hover_color)
            btn.visible = False
            self.action_buttons[action_type] = btn

    def _init_lack_buttons(self):
        """初始化定缺按钮"""
        suits = [
            (Suit.TIAO, "缺条", SUIT_COLORS["条"]),
            (Suit.TONG, "缺筒", SUIT_COLORS["筒"]),
            (Suit.WAN, "缺万", SUIT_COLORS["万"]),
        ]
        total_width = len(suits) * LACK_BTN_WIDTH + (len(suits) - 1) * LACK_BTN_GAP
        start_x = (WINDOW_WIDTH - total_width) // 2

        for i, (suit, text, color) in enumerate(suits):
            x = start_x + i * (LACK_BTN_WIDTH + LACK_BTN_GAP)
            hover = tuple(min(c + 40, 255) for c in color)
            btn = Button(x, LACK_BTN_Y, LACK_BTN_WIDTH, LACK_BTN_HEIGHT,
                         text, color=color, hover_color=hover, font_size=22)
            btn.visible = False
            self.lack_buttons[suit] = btn

    # ==================== 渲染主方法 ====================

    def render(self, game: Game):
        """渲染完整的游戏画面"""
        # 背景
        self._draw_background()

        # 信息栏
        self._draw_info_bar(game)

        # 各玩家的碰杠牌组
        for player in game.players:
            self._draw_melds(player)

        # 出牌区域
        for player in game.players:
            self._draw_discards(player, game)

        # 其他玩家的手牌（背面）
        for i in range(1, 4):
            self._draw_other_hand(game.players[i], i)

        # 玩家手牌（正面）
        self._draw_player_hand(game.players[0])

        # 定缺按钮
        if game.state == GameState.CHOOSING_LACK:
            for btn in self.lack_buttons.values():
                btn.visible = True
                btn.draw(self.screen, self.font)
        else:
            for btn in self.lack_buttons.values():
                btn.visible = False

        # 操作按钮
        self._update_action_buttons(game)
        for btn in self.action_buttons.values():
            btn.draw(self.screen, self.font)

        # 消息提示
        msg = game.get_message()
        if msg:
            self._draw_message(msg)

        # 辅助功能显示
        if game.state == GameState.PLAYER_TURN and game.assist_ai and not game.is_assisting and not game.assist_result:
            self.assist_button.visible = True
            self.assist_button.draw(self.screen, self.font)
        else:
            self.assist_button.visible = False

        if game.is_assisting:
            self._draw_assist_loading()
        elif game.assist_result is not None:
            self._draw_assist_result(game.assist_result)
        else:
            self.close_assist_btn.visible = False
            self.toggle_assist_btn.visible = False
            self.assist_popup_minimized = False
            self.assist_scroll_y = 0

        # 本局结束
        if game.state == GameState.ROUND_OVER:
            self._draw_round_result(game)
            self.restart_button.visible = True
            self.restart_button.draw(self.screen, self.font)
        else:
            self.restart_button.visible = False

        # 绘制底部/顶部的日志小按钮
        for btn in self.log_buttons.values():
            btn.draw(self.screen, self.font_small)

        if self.show_log_target:
            self._draw_log_popup()

    # ==================== 背景与信息 ====================

    def _draw_background(self):
        """绘制牌桌背景（渐变）"""
        self.screen.fill(TABLE_BG_COLOR)

        # 中间稍亮的渐变效果
        center_surface = pygame.Surface((400, 300), pygame.SRCALPHA)
        center_surface.fill((*TABLE_BG_LIGHT, 30))
        self.screen.blit(center_surface,
                         (WINDOW_WIDTH // 2 - 200, WINDOW_HEIGHT // 2 - 150))

        # 边框装饰线
        pygame.draw.rect(self.screen, (30, 80, 60),
                         (20, 20, WINDOW_WIDTH - 40, WINDOW_HEIGHT - 40), width=1, border_radius=8)

    def _draw_info_bar(self, game: Game):
        """绘制信息栏"""
        # 剩余牌数
        remaining_text = f"剩余: {game.deck.remaining} 张"
        text_surface = self.font_small.render(remaining_text, True, TEXT_LIGHT)
        self.screen.blit(text_surface, (WINDOW_WIDTH - 110, 45))

        # 当前阶段状态
        state_texts = {
            GameState.WAITING: "等待开始",
            GameState.DEALING: "发牌中...",
            GameState.CHOOSING_LACK: "定缺阶段",
            GameState.PLAYER_DRAW: "摸牌中...",
            GameState.PLAYER_TURN: "你的回合 — 请出牌",
            GameState.WAITING_ACTION: "请选择操作",
            GameState.AI_THINKING: f"{game.players[game.current_player_index].name} 思考中...",
            GameState.ROUND_OVER: "本局结束",
        }
        state_text = state_texts.get(game.state, "")
        text_surface = self.font_small.render(state_text, True, TEXT_GOLD)
        self.screen.blit(text_surface, (10, 45))

        # 玩家名称标签
        player_labels = [
            (WINDOW_WIDTH // 2, WINDOW_HEIGHT - 12, game.players[0].name),
            (WINDOW_WIDTH - 100, WINDOW_HEIGHT // 2, game.players[1].name),
            (WINDOW_WIDTH // 2, 95, game.players[2].name),
            (100, WINDOW_HEIGHT // 2, game.players[3].name),
        ]
        for x, y, label in player_labels:
            text_surface = self.font_small.render(label, True, TEXT_LIGHT)
            rect = text_surface.get_rect(center=(x, y))
            self.screen.blit(text_surface, rect)

        # 显示各玩家缺门
        for player in game.players:
            if player.lack_suit:
                lack_text = f"缺{player.lack_suit.value}"
                lack_color = SUIT_COLORS.get(player.lack_suit.value, TEXT_LIGHT)
                text_surface = self.font_small.render(lack_text, True, lack_color)
                if player.index == 0:
                    rect = text_surface.get_rect(center=(WINDOW_WIDTH // 2 + 80, WINDOW_HEIGHT - 12))
                    self.screen.blit(text_surface, rect)
                elif player.index == 1: # 下家 -> 右
                    rect = text_surface.get_rect(center=(WINDOW_WIDTH - 100, WINDOW_HEIGHT // 2 + 25))
                    self.screen.blit(text_surface, rect)
                elif player.index == 2: # 对家 -> 上
                    rect = text_surface.get_rect(center=(WINDOW_WIDTH // 2, 115))
                    self.screen.blit(text_surface, rect)
                elif player.index == 3: # 上家 -> 左
                    rect = text_surface.get_rect(center=(100, WINDOW_HEIGHT // 2 + 25))
                    self.screen.blit(text_surface, rect)

    # ==================== 手牌渲染 ====================

    def _draw_player_hand(self, player: Player):
        """绘制人类玩家的手牌（底部，正面朝上，可交互）"""
        hand = player.hand
        count = len(hand)
        if count == 0:
            self._hand_rects.clear()
            return

        # 居中计算
        total_width = count * (TILE_WIDTH + 3) - 3
        start_x = (WINDOW_WIDTH - total_width) // 2
        y = PLAYER_HAND_Y

        self._hand_rects.clear()
        mouse_pos = pygame.mouse.get_pos()

        for i, tile in enumerate(hand):
            x = start_x + i * (TILE_WIDTH + 3)
            tile_rect = pygame.Rect(x, y, TILE_WIDTH, TILE_HEIGHT)
            is_hover = tile_rect.collidepoint(mouse_pos) and not self._any_button_visible()

            # 悬停时牌上移
            draw_y = y - 8 if is_hover else y

            self.tile_renderer.draw_tile_front(
                self.screen, tile, x, draw_y,
                TILE_WIDTH, TILE_HEIGHT,
                hover=is_hover
            )
            self._hand_rects.append((pygame.Rect(x, draw_y, TILE_WIDTH, TILE_HEIGHT), tile))

    def _any_button_visible(self) -> bool:
        """是否有操作按钮可见"""
        for btn in self.action_buttons.values():
            if btn.visible:
                return True
        return False

    def _draw_other_hand(self, player: Player, position: int):
        """
        绘制其他玩家的手牌（背面）

        position: 1=下家(右), 2=对家(上), 3=上家(左)
        """
        count = len(player.hand)
        if count == 0:
            return

        if position == 3:  # 上家 → 左边纵向
            for i in range(count):
                x = LEFT_HAND_X
                y = LEFT_HAND_Y_START + i * (SMALL_TILE_HEIGHT * 0.45)
                self.tile_renderer.draw_tile_back(self.screen, x, int(y),
                                                   SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT)
        elif position == 2:  # 对家 → 上面横向
            total_w = count * (SMALL_TILE_WIDTH + 2) - 2
            start_x = (WINDOW_WIDTH - total_w) // 2
            for i in range(count):
                x = start_x + i * (SMALL_TILE_WIDTH + 2)
                self.tile_renderer.draw_tile_back(self.screen, x, TOP_HAND_Y,
                                                   SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT)
        elif position == 1:  # 下家 → 右边纵向
            for i in range(count):
                x = RIGHT_HAND_X - SMALL_TILE_WIDTH
                y = RIGHT_HAND_Y_START + i * (SMALL_TILE_HEIGHT * 0.45)
                self.tile_renderer.draw_tile_back(self.screen, x, int(y),
                                                   SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT)

    # ==================== 碰杠牌组 ====================

    def _draw_melds(self, player: Player):
        """绘制玩家的碰杠牌组"""
        if not player.melds:
            return

        w = SMALL_TILE_WIDTH
        h = SMALL_TILE_HEIGHT

        # 根据玩家位置确定碰杠牌组的起始位置
        if player.index == 0:  # 玩家 → 底部右侧
            base_x = WINDOW_WIDTH - 30
            base_y = PLAYER_HAND_Y + 5
            for meld in player.melds:
                for j in range(meld.count):
                    x = base_x - (j + 1) * (w + 1)
                    if meld.meld_type == MeldType.KONG_CONCEALED:
                        self.tile_renderer.draw_tile_back(self.screen, x, base_y, w, h)
                    else:
                        self.tile_renderer.draw_tile_front(self.screen, meld.tile, x, base_y, w, h)
                base_x -= meld.count * (w + 1) + 6
        elif player.index == 3:  # 上家 → 左部纵向
            base_x = 35
            base_y = 100
            offset = 0
            for meld in player.melds:
                for j in range(meld.count):
                    y = base_y + offset + j * (SMALL_TILE_HEIGHT * 0.6)
                    # 复用竖向绘制但正面向上的逻辑不完善，我们这里简单平移 y
                    if meld.meld_type == MeldType.KONG_CONCEALED:
                        self.tile_renderer.draw_tile_back(self.screen, base_x, int(y), w, h)
                    else:
                        self.tile_renderer.draw_tile_front(self.screen, meld.tile, base_x, int(y), w, h)
                offset += meld.count * (SMALL_TILE_HEIGHT * 0.6) + 12
        elif player.index == 2:  # 对家 → 顶部右侧
            base_x = WINDOW_WIDTH - 200
            base_y = TOP_HAND_Y
            for meld in player.melds:
                for j in range(meld.count):
                    x = base_x - (j + 1) * (w + 1)
                    if meld.meld_type == MeldType.KONG_CONCEALED:
                        self.tile_renderer.draw_tile_back(self.screen, x, base_y, w, h)
                    else:
                        self.tile_renderer.draw_tile_front(self.screen, meld.tile, x, base_y, w, h)
                base_x -= meld.count * (w + 1) + 6
        elif player.index == 1:  # 下家 → 右部纵向向上
            base_x = WINDOW_WIDTH - 50
            base_y = WINDOW_HEIGHT - 120
            offset = 0
            for meld in player.melds:
                for j in range(meld.count):
                    y = base_y - offset - j * (SMALL_TILE_HEIGHT * 0.6)
                    if meld.meld_type == MeldType.KONG_CONCEALED:
                        self.tile_renderer.draw_tile_back(self.screen, base_x, int(y), w, h)
                    else:
                        self.tile_renderer.draw_tile_front(self.screen, meld.tile, base_x, int(y), w, h)
                offset += meld.count * (SMALL_TILE_HEIGHT * 0.6) + 12

    # ==================== 出牌区域 ====================

    def _draw_discards(self, player: Player, game: Game):
        """绘制玩家的出牌区域"""
        discards = player.discards
        if not discards:
            return

        w = DISCARD_TILE_WIDTH
        h = DISCARD_TILE_HEIGHT
        cols = 6  # 每行最多 6 张

        # 根据玩家位置确定出牌区域
        if player.index == 0:  # 玩家 → 中下
            base_x = DISCARD_AREA_CENTER_X - (cols * (w + 1)) // 2
            base_y = DISCARD_AREA_CENTER_Y + 20
        elif player.index == 3:  # 上家 → 中左
            base_x = DISCARD_AREA_CENTER_X - 260
            base_y = DISCARD_AREA_CENTER_Y - 90
        elif player.index == 2:  # 对家 → 中上
            base_x = DISCARD_AREA_CENTER_X - (cols * (w + 1)) // 2
            base_y = DISCARD_AREA_CENTER_Y - 150
        elif player.index == 1:  # 下家 → 中右
            base_x = DISCARD_AREA_CENTER_X + 100
            base_y = DISCARD_AREA_CENTER_Y - 90

        for i, tile in enumerate(discards):
            col = i % cols
            row = i // cols
            x = base_x + col * (w + 1)
            y = base_y + row * (h + 1)
            
            is_latest = (player.index == game.last_discard_player and i == len(discards) - 1)
            self.tile_renderer.draw_tile_front(self.screen, tile, x, y, w, h, selected=is_latest)

    # ==================== 按钮更新 ====================

    def _update_action_buttons(self, game: Game):
        """更新操作按钮的显示状态和位置"""
        # 先隐藏所有按钮
        for btn in self.action_buttons.values():
            btn.visible = False

        if game.state not in (GameState.WAITING_ACTION, GameState.PLAYER_TURN):
            return

        visible_actions = []

        if game.state == GameState.WAITING_ACTION:
            visible_actions = [a for a in game.available_actions]
        elif game.state == GameState.PLAYER_TURN:
            # 玩家回合：检查暗杠/补杠/自摸
            for a in game.available_actions:
                if a in (ActionType.WIN, ActionType.KONG_CONCEALED, ActionType.KONG_ADDED):
                    visible_actions.append(a)

        if not visible_actions:
            return

        # 计算按钮位置（居中排列）
        total_width = len(visible_actions) * (ACTION_BTN_WIDTH + ACTION_BTN_GAP) - ACTION_BTN_GAP
        start_x = (WINDOW_WIDTH - total_width) // 2

        for i, action_type in enumerate(visible_actions):
            btn = self.action_buttons.get(action_type)
            if btn:
                btn.set_position(start_x + i * (ACTION_BTN_WIDTH + ACTION_BTN_GAP), ACTION_BTN_Y)
                btn.visible = True

    def _draw_message(self, msg: str):
        """在屏幕中央绘制消息"""
        text_surface = self.font.render(msg, True, TEXT_WHITE)
        text_rect = text_surface.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 100))

        # 半透明背景
        bg_rect = text_rect.inflate(30, 16)
        bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, 140))
        self.screen.blit(bg_surface, bg_rect)

        self.screen.blit(text_surface, text_rect)

    def _draw_round_result(self, game: Game):
        """绘制本局结果"""
        # 半透明遮罩
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        self.screen.blit(overlay, (0, 0))

        # 结果文字
        if game.winner is not None:
            winner = game.players[game.winner]
            result_text = f"🎉 {winner.name} {game.win_type}胡牌！"
            color = TEXT_GOLD
        else:
            result_text = "流局 — 没有人胡牌"
            color = TEXT_WHITE

        text_surface = self.font_large.render(result_text, True, color)
        text_rect = text_surface.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 20))
        self.screen.blit(text_surface, text_rect)

        # 如果有赢家，展示赢家的手牌
        if game.winner is not None:
            winner = game.players[game.winner]
            w = SMALL_TILE_WIDTH
            h = SMALL_TILE_HEIGHT
            total_w = len(winner.hand) * (w + 2) - 2
            start_x = (WINDOW_WIDTH - total_w) // 2
            y = WINDOW_HEIGHT // 2 + 15

            for i, tile in enumerate(winner.hand):
                x = start_x + i * (w + 2)
                self.tile_renderer.draw_tile_front(self.screen, tile, x, y, w, h)

    # ==================== 辅助 UI ====================

    def _draw_assist_loading(self):
        """绘制辅助思考中提示"""
        text_surface = self.font.render("正在思考推荐打法...(≧▽≦)", True, (255, 200, 100))
        text_rect = text_surface.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 150))
        
        bg_rect = text_rect.inflate(40, 20)
        bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, 180))
        self.screen.blit(bg_surface, bg_rect)
        self.screen.blit(text_surface, text_rect)

    def _draw_assist_result(self, result: dict):
        """绘制辅助结果气泡"""
        w, h = 400, 250
        x = (WINDOW_WIDTH - w) // 2
        y = WINDOW_HEIGHT // 2 - 200
        
        if self.assist_popup_minimized:
            min_w, min_h = 240, 40
            popup_rect = pygame.Rect(x + (w - min_w) // 2, y, min_w, min_h)
            bg = pygame.Surface((min_w, min_h), pygame.SRCALPHA)
            bg.fill((40, 50, 40, 230))
            self.screen.blit(bg, popup_rect.topleft)
            pygame.draw.rect(self.screen, (100, 200, 100), popup_rect, 2)
            
            title_surf = self.font.render("建议 (已折叠)", True, (150, 255, 150))
            self.screen.blit(title_surf, (popup_rect.x + 10, popup_rect.y + 10))
            
            self.toggle_assist_btn.set_position(popup_rect.right - 85, popup_rect.y + 8)
            self.toggle_assist_btn.text = "展开"
            self.toggle_assist_btn.visible = True
            self.toggle_assist_btn.draw(self.screen, self.font_small)
            
            self.close_assist_btn.set_position(popup_rect.right - 40, popup_rect.y + 8)
            self.close_assist_btn.visible = True
            self.close_assist_btn.draw(self.screen, self.font_small)
            return

        popup_rect = pygame.Rect(x, y, w, h)
        bg = pygame.Surface((w, h), pygame.SRCALPHA)
        bg.fill((40, 50, 40, 230))
        self.screen.blit(bg, popup_rect.topleft)
        pygame.draw.rect(self.screen, (100, 200, 100), popup_rect, 2)
        
        # 标题
        title_surf = self.font_large.render("建议 (｡･ω･｡)ﾉ♡", True, (150, 255, 150))
        self.screen.blit(title_surf, (x + 20, y + 15))
        
        self.toggle_assist_btn.set_position(popup_rect.right - 85, y + 18)
        self.toggle_assist_btn.text = "缩小"
        self.toggle_assist_btn.visible = True
        self.toggle_assist_btn.draw(self.screen, self.font_small)
        
        self.close_assist_btn.set_position(popup_rect.right - 40, y + 18)
        self.close_assist_btn.visible = True
        self.close_assist_btn.draw(self.screen, self.font_small)
        
        # 内容滚动区
        content_rect = pygame.Rect(x + 10, y + 55, w - 20, h - 65)
        self.screen.set_clip(content_rect)
        
        cy = content_rect.y + self.assist_scroll_y
        
        if "error" in result:
            err_surf = self.font.render(result["error"], True, (255, 100, 100))
            self.screen.blit(err_surf, (x + 20, cy))
        else:
            discard_tile = result.get("discard", "未知")
            reason = result.get("reason", "没有任何原因耶...")
            
            p1 = self.font.render(f"建议打出：{discard_tile}", True, (255, 255, 255))
            self.screen.blit(p1, (x + 20, cy))
            cy += 30
            
            p2 = self.font.render("原因：", True, (200, 200, 200))
            self.screen.blit(p2, (x + 20, cy))
            cy += 25
            
            # 简单的换行绘制原因
            lines = self._wrap_text(reason, self.font_small, content_rect.width - 20)
            for line in lines:
                s = self.font_small.render(line, True, (220, 220, 220))
                self.screen.blit(s, (x + 20, cy))
                cy += 20
                
        self.screen.set_clip(None)

    def _wrap_text(self, text: str, font: pygame.font.Font, max_width: int) -> List[str]:
        """辅助方法：按像素宽度自动换行"""
        if not text:
            return []
        wrapped = []
        current_line = ""
        for char in text:
            test_line = current_line + char
            if font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                wrapped.append(current_line)
                current_line = char
        if current_line:
            wrapped.append(current_line)
        return wrapped

    # ==================== 日志弹窗 ====================
    def _draw_log_popup(self):
        """绘制日志弹窗"""
        rect_w = WINDOW_WIDTH - 100
        rect_h = WINDOW_HEIGHT - 100
        popup_rect = pygame.Rect(50, 50, rect_w, rect_h)
        
        # 半透明底色
        bg = pygame.Surface((rect_w, rect_h), pygame.SRCALPHA)
        bg.fill((30, 30, 30, 230))
        self.screen.blit(bg, popup_rect.topleft)
        pygame.draw.rect(self.screen, (200, 200, 200), popup_rect, 2)
        
        # 标题
        title = ""
        if self.show_log_target == "ai1": title = "下家 AI 日志 (玩家1)"
        elif self.show_log_target == "ai2": title = "对家 AI 日志 (玩家2)"
        elif self.show_log_target == "ai3": title = "上家 AI 日志 (玩家3)"
        elif self.show_log_target == "error": title = "错误信息收集控制台"
        
        title_surf = self.font_large.render(title, True, (255, 200, 100))
        self.screen.blit(title_surf, (popup_rect.x + 20, popup_rect.y + 15))
        
        self.close_log_btn.draw(self.screen, self.font)
        
        # 内容区域
        content_rect = pygame.Rect(popup_rect.x + 20, popup_rect.y + 60, rect_w - 40, rect_h - 80)
        self.screen.set_clip(content_rect)
        
        y_offset = content_rect.y + self.log_scroll_y
        
        # 获取日志内容
        lines = []
        max_width = content_rect.width - 20
        
        def wrap_text(text_line, font, max_w):
            return self._wrap_text(text_line, font, max_w)

        if self.show_log_target == "error":
            for err in getattr(ai_logger, "error_logs", []):
                lines.append((f"【玩家{err['player_index']} 错误】 {err['error']}", (255,100,100)))
                if err["raw_response"]:
                    for w in wrap_text(f"原始响应: {err['raw_response']}", self.font_small, max_width):
                        lines.append((w, (200, 200, 200)))
                lines.append(("-" * 30, (150, 150, 150)))
            if not lines:
                lines.append(("当前没有错误日志，AI运行很健康(≧▽≦)ﾉｼ", (200, 255, 200)))
        else:
            p_idx = int(self.show_log_target[-1]) # e.g., "ai1" -> 1
            logs = getattr(ai_logger, "logs", {}).get(p_idx, [])
            for log in logs:
                role = "【大模型】" if log["role"] == "assistant" else "【请求】"
                color = (150, 255, 150) if log["role"] == "assistant" else (200, 200, 255)
                # 换行处理
                text_lines = log["content"].split("\n")
                lines.append((role, color))
                for tl in text_lines:
                    # 动态按像素宽度换行
                    wrapped_lines = wrap_text(tl, self.font_small, max_width)
                    for w in wrapped_lines:
                        lines.append((w, color))
                lines.append(("", (255, 255, 255)))
                
        # 绘制逐行
        for item in lines:
            if isinstance(item, tuple):
                text, color = item
            else:
                text, color = item, (220, 220, 220)
                
            if y_offset + 25 > content_rect.y and y_offset < content_rect.bottom:
                surf = self.font_small.render(text, True, color)
                self.screen.blit(surf, (content_rect.x, y_offset))
            y_offset += 25
            
        self.screen.set_clip(None)

    # ==================== 交互处理 ====================

    def handle_click(self, game: Game, mouse_pos: Tuple[int, int]) -> Optional[str]:
        """
        处理鼠标点击

        Returns:
            执行的动作描述，或 None
        """
        # 日志按钮检测
        for key, btn in self.log_buttons.items():
            if btn.visible and btn.rect.collidepoint(mouse_pos):
                self.show_log_target = key
                self.log_scroll_y = 0
                return f"打开 {key} 日志"
                
        if self.show_log_target:
            if self.close_log_btn.rect.collidepoint(mouse_pos):
                self.show_log_target = None
                return "关闭日志"
            else:
                # 阻断点击底层按钮（弹窗吸收点击）
                return "点击日志区域"

        # 辅助弹窗里的按钮
        if game.assist_result is not None:
            if self.close_assist_btn.visible and self.close_assist_btn.rect.collidepoint(mouse_pos):
                game.assist_result = None
                self.assist_scroll_y = 0
                return "关闭辅助窗口"
            if self.toggle_assist_btn.visible and self.toggle_assist_btn.rect.collidepoint(mouse_pos):
                self.assist_popup_minimized = not self.assist_popup_minimized
                return "切换辅助窗口大小"

        # 辅助按钮
        if self.assist_button.visible and self.assist_button.rect.collidepoint(mouse_pos):
            game.request_assist()
            return "请求辅助"

        # 定缺阶段
        if game.state == GameState.CHOOSING_LACK:
            for suit, btn in self.lack_buttons.items():
                if btn.visible and btn.rect.collidepoint(mouse_pos):
                    game.choose_lack_suit_human(suit)
                    return f"选择缺 {suit.value}"

        # 操作按钮
        for action_type, btn in self.action_buttons.items():
            if btn.visible and btn.rect.collidepoint(mouse_pos):
                self._execute_action(game, action_type)
                return f"执行 {action_type.name}"

        # 再来一局
        if self.restart_button.visible and self.restart_button.rect.collidepoint(mouse_pos):
            game.start_new_round()
            return "新一局"

        # 玩家出牌
        if game.state == GameState.PLAYER_TURN:
            for tile_rect, tile in self._hand_rects:
                if tile_rect.collidepoint(mouse_pos):
                    game.human_discard(tile)
                    return f"出牌 {tile.chinese_name}"

        return None

    def _execute_action(self, game: Game, action_type: ActionType):
        """执行按钮动作"""
        if action_type == ActionType.WIN:
            game.human_win()
        elif action_type == ActionType.PONG:
            game.human_pong()
        elif action_type == ActionType.KONG:
            game.human_open_kong()
        elif action_type == ActionType.KONG_CONCEALED:
            if game.kong_candidates:
                game.human_concealed_kong(game.kong_candidates[0])
        elif action_type == ActionType.KONG_ADDED:
            if game.kong_candidates:
                # 找补杠的候选
                from game import rules
                added_kongs = rules.get_added_kong_tiles(
                    game.players[0].hand, game.players[0].melds
                )
                if added_kongs:
                    game.human_added_kong(added_kongs[0])
        elif action_type == ActionType.PASS:
            game.human_pass()

    def update_hover(self, mouse_pos: Tuple[int, int]):
        """更新按钮悬停状态"""
        for btn in self.action_buttons.values():
            btn.update(mouse_pos)
        for btn in self.lack_buttons.values():
            btn.update(mouse_pos)
        for btn in self.log_buttons.values():
            btn.update(mouse_pos)
        self.close_log_btn.update(mouse_pos)
        self.restart_button.update(mouse_pos)
        self.assist_button.update(mouse_pos)
        self.close_assist_btn.update(mouse_pos)
        self.toggle_assist_btn.update(mouse_pos)
