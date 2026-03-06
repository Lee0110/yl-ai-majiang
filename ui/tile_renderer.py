"""
牌面渲染器

用纯 Pygame 绘制麻将牌，不需要图片资源。
牌面使用中文数字 + 花色字，花色用不同颜色区分。
"""

import pygame
from game.tile import Tile, Suit
from ui.constants import (
    TILE_WIDTH, TILE_HEIGHT, TILE_CORNER_RADIUS,
    SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT,
    DISCARD_TILE_WIDTH, DISCARD_TILE_HEIGHT,
    TILE_BG_COLOR, TILE_BORDER_COLOR, TILE_SHADOW_COLOR,
    TILE_SELECTED_COLOR, TILE_HOVER_COLOR,
    TILE_BACK_COLOR, TILE_BACK_BORDER,
    SUIT_COLORS, TEXT_DARK,
)

# 中文数字映射
_CHINESE_NUMBERS = {
    1: "一", 2: "二", 3: "三", 4: "四", 5: "五",
    6: "六", 7: "七", 8: "八", 9: "九"
}


class TileRenderer:
    """
    麻将牌渲染器

    提供不同尺寸和状态的牌面绘制功能。
    """

    def __init__(self):
        """初始化字体"""
        self._fonts = {}

    def _get_font(self, size: int) -> pygame.font.Font:
        """获取或创建指定大小的字体"""
        if size not in self._fonts:
            # 尝试使用系统中文字体
            font_names = [
                "stheitilight", "stheitimedium", "songti", "arialunicode", # macOS
                "microsoftyahei", "simhei", "wenquanyimicrohei",          # Windows/Linux
                "PingFang SC",    # macOS
                "Heiti SC",       # macOS
                "STHeiti",        # macOS
                "Microsoft YaHei",# Windows
                "SimHei",         # Windows
                "WenQuanYi Micro Hei" # Linux
            ]
            font = None
            for name in font_names:
                try:
                    font = pygame.font.SysFont(name, size)
                    # 测试是否真正能渲染中文
                    test = font.render("万", True, (0, 0, 0))
                    if test.get_width() > 0:
                        break
                except Exception:
                    continue

            if font is None:
                font = pygame.font.Font(None, size)

            self._fonts[size] = font
        return self._fonts[size]

    def draw_tile_front(self, surface: pygame.Surface, tile: Tile,
                        x: int, y: int,
                        width: int = TILE_WIDTH, height: int = TILE_HEIGHT,
                        selected: bool = False, hover: bool = False):
        """
        绘制牌的正面

        Args:
            surface: 绘制目标
            tile: 要绘制的牌
            x, y: 左上角坐标
            width, height: 牌的尺寸
            selected: 是否选中状态（高亮）
            hover: 是否悬停状态
        """
        rect = pygame.Rect(x, y, width, height)

        # 阴影
        shadow_rect = pygame.Rect(x + 2, y + 2, width, height)
        pygame.draw.rect(surface, TILE_SHADOW_COLOR, shadow_rect, border_radius=TILE_CORNER_RADIUS)

        # 牌面背景
        if selected:
            bg_color = TILE_SELECTED_COLOR
        elif hover:
            bg_color = TILE_HOVER_COLOR
        else:
            bg_color = TILE_BG_COLOR

        pygame.draw.rect(surface, bg_color, rect, border_radius=TILE_CORNER_RADIUS)
        pygame.draw.rect(surface, TILE_BORDER_COLOR, rect, width=1, border_radius=TILE_CORNER_RADIUS)

        # 文字：数字 + 花色
        suit_color = SUIT_COLORS.get(tile.suit.value, TEXT_DARK)

        # 根据牌的大小选择字体大小
        if width >= TILE_WIDTH:
            num_size = 18
            suit_size = 14
        elif width >= DISCARD_TILE_WIDTH:
            num_size = 13
            suit_size = 10
        else:
            num_size = 11
            suit_size = 9

        num_font = self._get_font(num_size)
        suit_font = self._get_font(suit_size)

        # 绘制数字（上半部分）
        num_text = _CHINESE_NUMBERS[tile.number]
        num_surface = num_font.render(num_text, True, suit_color)
        num_rect = num_surface.get_rect(centerx=x + width // 2, centery=y + height * 2 // 5)
        surface.blit(num_surface, num_rect)

        # 绘制花色（下半部分）
        suit_surface = suit_font.render(tile.suit.value, True, suit_color)
        suit_rect = suit_surface.get_rect(centerx=x + width // 2, centery=y + height * 3 // 4)
        surface.blit(suit_surface, suit_rect)

    def draw_tile_back(self, surface: pygame.Surface,
                       x: int, y: int,
                       width: int = SMALL_TILE_WIDTH, height: int = SMALL_TILE_HEIGHT):
        """
        绘制牌的背面

        Args:
            surface: 绘制目标
            x, y: 左上角坐标
            width, height: 牌的尺寸
        """
        rect = pygame.Rect(x, y, width, height)

        # 阴影
        shadow_rect = pygame.Rect(x + 1, y + 1, width, height)
        pygame.draw.rect(surface, TILE_SHADOW_COLOR, shadow_rect, border_radius=TILE_CORNER_RADIUS)

        # 牌背
        pygame.draw.rect(surface, TILE_BACK_COLOR, rect, border_radius=TILE_CORNER_RADIUS)
        pygame.draw.rect(surface, TILE_BACK_BORDER, rect, width=1, border_radius=TILE_CORNER_RADIUS)

        # 背面装饰：中间画一个小圆
        center_x = x + width // 2
        center_y = y + height // 2
        radius = min(width, height) // 5
        pygame.draw.circle(surface, (60, 150, 110), (center_x, center_y), radius)
        pygame.draw.circle(surface, (50, 130, 95), (center_x, center_y), radius, width=1)

    def get_tile_rect(self, x: int, y: int,
                      width: int = TILE_WIDTH, height: int = TILE_HEIGHT) -> pygame.Rect:
        """获取牌的矩形区域，用于点击检测"""
        return pygame.Rect(x, y, width, height)
