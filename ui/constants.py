"""
UI 常量定义

包含窗口尺寸、颜色配置、牌面尺寸、布局坐标等。
"""

# ==================== 窗口设置 ====================
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
FPS = 60
TITLE = "四川麻将"

# ==================== 颜色方案（现代风格） ====================
# 牌桌背景
TABLE_BG_COLOR = (21, 71, 52)        # 深绿色
TABLE_BG_LIGHT = (28, 90, 65)        # 稍浅的绿色（渐变用）

# 牌面颜色
TILE_BG_COLOR = (248, 245, 235)      # 象牙白
TILE_BORDER_COLOR = (200, 195, 180)  # 牌边框
TILE_SHADOW_COLOR = (15, 55, 40)     # 牌阴影
TILE_SELECTED_COLOR = (255, 230, 150) # 选中高亮
TILE_HOVER_COLOR = (220, 240, 255)    # 悬停高亮
TILE_BACK_COLOR = (45, 120, 90)       # 牌背面
TILE_BACK_BORDER = (35, 100, 75)      # 背面边框

# 花色颜色
SUIT_COLORS = {
    "万": (200, 50, 50),    # 红色
    "条": (40, 140, 60),    # 绿色
    "筒": (50, 80, 180),    # 蓝色
}

# 按钮颜色
BTN_NORMAL = (60, 140, 100)
BTN_HOVER = (80, 170, 120)
BTN_TEXT = (255, 255, 255)
BTN_DISABLED = (100, 100, 100)

# 文字颜色
TEXT_WHITE = (255, 255, 255)
TEXT_LIGHT = (200, 220, 210)
TEXT_GOLD = (255, 215, 0)
TEXT_DARK = (40, 40, 40)

# 消息背景
MSG_BG = (0, 0, 0, 160)  # 半透明黑

# ==================== 牌面尺寸 ====================
TILE_WIDTH = 36
TILE_HEIGHT = 50
TILE_CORNER_RADIUS = 4

# 小牌（其他玩家）
SMALL_TILE_WIDTH = 22
SMALL_TILE_HEIGHT = 32

# 出牌区域的小牌
DISCARD_TILE_WIDTH = 26
DISCARD_TILE_HEIGHT = 36

# ==================== 布局坐标 ====================
# 玩家手牌区域（底部居中）
PLAYER_HAND_Y = 520
PLAYER_HAND_X_START = 100  # 起始 X，会根据手牌数量动态居中

# 上家手牌（顶部居中）
TOP_HAND_Y = 50
TOP_HAND_X_START = 200

# 左家手牌（左侧纵向）
LEFT_HAND_X = 10
LEFT_HAND_Y_START = 150

# 右家手牌（右侧纵向）
RIGHT_HAND_X = 770
RIGHT_HAND_Y_START = 150

# 出牌区域（中间）
DISCARD_AREA_CENTER_X = 400
DISCARD_AREA_CENTER_Y = 300

# 碰杠牌组显示
MELD_OFFSET_FROM_HAND = 10

# 按钮区域
ACTION_BTN_Y = 470
ACTION_BTN_X_START = 300
ACTION_BTN_WIDTH = 70
ACTION_BTN_HEIGHT = 35
ACTION_BTN_GAP = 10

# 定缺按钮
LACK_BTN_Y = 280
LACK_BTN_WIDTH = 100
LACK_BTN_HEIGHT = 50
LACK_BTN_GAP = 30
