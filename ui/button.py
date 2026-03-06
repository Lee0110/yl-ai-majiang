"""
按钮组件

支持悬停效果和点击检测的简单按钮。
"""

import pygame
from ui.constants import BTN_NORMAL, BTN_HOVER, BTN_TEXT, BTN_DISABLED


class Button:
    """
    UI 按钮

    Attributes:
        rect: 按钮矩形区域
        text: 按钮文字
        visible: 是否可见
        enabled: 是否可点击
    """

    def __init__(self, x: int, y: int, width: int, height: int, text: str,
                 color=BTN_NORMAL, hover_color=BTN_HOVER, text_color=BTN_TEXT,
                 font_size: int = 20):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.font_size = font_size
        self.visible = True
        self.enabled = True
        self._hovered = False

    def update(self, mouse_pos):
        """更新悬停状态"""
        if self.visible and self.enabled:
            self._hovered = self.rect.collidepoint(mouse_pos)
        else:
            self._hovered = False

    def is_clicked(self, mouse_pos, mouse_pressed) -> bool:
        """检查按钮是否被点击"""
        if not self.visible or not self.enabled:
            return False
        return self.rect.collidepoint(mouse_pos) and mouse_pressed

    def draw(self, surface: pygame.Surface, font: pygame.font.Font):
        """绘制按钮"""
        if not self.visible:
            return

        # 按钮背景
        if not self.enabled:
            color = BTN_DISABLED
        elif self._hovered:
            color = self.hover_color
        else:
            color = self.color

        # 绘制圆角矩形
        pygame.draw.rect(surface, color, self.rect, border_radius=6)

        # 绘制边框
        border_color = tuple(min(c + 30, 255) for c in color)
        pygame.draw.rect(surface, border_color, self.rect, width=1, border_radius=6)

        # 绘制文字
        text_surface = font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        surface.blit(text_surface, text_rect)

    def set_position(self, x: int, y: int):
        """设置按钮位置"""
        self.rect.x = x
        self.rect.y = y
