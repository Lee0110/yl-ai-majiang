"""
四川麻将 - 主程序入口

使用 Pygame 实现的四川麻将游戏。
- 1 个人类玩家 + 3 个 AI（随机策略）
- 支持碰、明杠、暗杠、补杠
- 支持自摸和点炮胡牌
- 缺一门规则
"""

import pygame
import sys
import os

from game.game import Game
from game.ai.llm_ai import LLMAI
from ui.renderer import GameRenderer
from ui.constants import WINDOW_WIDTH, WINDOW_HEIGHT, FPS, TITLE


def main():
    """主函数"""
    # 初始化 Pygame
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    # 读取环境变量，给每个 AI 配置不同的“大脑”
    # AI 1: 默认使用阿里云百炼 (派蒙)
    ai1_key = os.getenv("AI1_API_KEY", os.getenv("DASHSCOPE_API_KEY", ""))
    ai1_url = os.getenv("AI1_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    ai1_model = os.getenv("AI1_MODEL", "qwen-plus")
    
    # AI 2: 例如可以配置为 DeepSeek (荒泷)
    ai2_key = os.getenv("AI2_API_KEY", os.getenv("DASHSCOPE_API_KEY", ""))
    ai2_url = os.getenv("AI2_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")  # 如果用 DeepSeek，可以改为 https://api.deepseek.com/v1
    ai2_model = os.getenv("AI2_MODEL", "qwen-plus") # 如果用 DeepSeek，改为 deepseek-chat
    
    # AI 3: 例如可以配置为 智谱 GLM 或 Kimi (八重)
    ai3_key = os.getenv("AI3_API_KEY", os.getenv("DASHSCOPE_API_KEY", ""))
    ai3_url = os.getenv("AI3_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    ai3_model = os.getenv("AI3_MODEL", "qwen-plus")

    # 创建 3 个 面向不同平台的独立 AI
    ai_strategies = [
        LLMAI(ai_type="fast", player_name="派蒙 (AI-1)", 
              api_key=ai1_key, base_url=ai1_url, model_name=ai1_model),
              
        LLMAI(ai_type="smart", player_name="荒泷 (AI-2)", 
              api_key=ai2_key, base_url=ai2_url, model_name=ai2_model),
              
        LLMAI(ai_type="fast", player_name="八重 (AI-3)", 
              api_key=ai3_key, base_url=ai3_url, model_name=ai3_model)
    ]

    # 创建一个辅助AI（复用派蒙的配置，但专门用于提供建议）
    assist_ai = LLMAI(ai_type="smart", player_name="派蒙 (辅助)", 
                      api_key=ai1_key, base_url=ai1_url, model_name="qwen-max")

    # 创建游戏和渲染器
    game = Game(ai_strategies, assist_ai=assist_ai)
    renderer = GameRenderer(screen)

    # 开始第一局
    game.start_new_round()

    # 主循环
    running = True
    while running:
        mouse_pos = pygame.mouse.get_pos()

        # 事件处理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                renderer.handle_click(game, mouse_pos)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.MOUSEWHEEL:
                if renderer.show_log_target:
                    renderer.log_scroll_y += event.y * 30
                    if renderer.log_scroll_y > 0:
                        renderer.log_scroll_y = 0
                elif game.assist_result is not None and not renderer.assist_popup_minimized:
                    renderer.assist_scroll_y += event.y * 30
                    if renderer.assist_scroll_y > 0:
                        renderer.assist_scroll_y = 0

        # 更新游戏状态（处理 AI 延迟操作）
        game.update()

        # 更新悬停状态
        renderer.update_hover(mouse_pos)

        # 渲染
        renderer.render(game)

        # 刷新显示
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
