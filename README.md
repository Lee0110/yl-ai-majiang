# 四川麻将 (Sichuan Mahjong)

这是一个使用 Python 和 Pygame 开发的单机四川麻将游戏。游戏中包含 1 名人类玩家与 3 名 AI 玩家对抗，AI 支持接入大语言模型（如通义千问、DeepSeek 等）来进行智能打牌决策！

## 🌟 游戏特色

- **经典川麻规则**：支持缺一门、碰、明杠、暗杠、补杠。
- **支持碰杠自摸**：完整的行牌逻辑与结算系统。
- **大模型 AI 接入**：通过 OpenAI 兼容接口，支持配置不同的 LLM 作为 AI 大脑。
- **自定义 AI 策略**：预留了 AI 策略接口，您可以轻松编写自己的出牌算法（详见 `AI_STRATEGY_GUIDE.md`）。

## 📸 运行截图
*(你可以稍后在这里补充真实的游戏截图)*

---

## 🚀 快速开始

### 1. 环境准备

确保您的电脑上已经安装了 **Python 3.10** 或更高版本。

### 2. 克隆项目 & 安装依赖

拉取代码后，在项目根目录下打开终端，执行以下命令安装所需的依赖库：

```bash
# 推荐使用虚拟环境 (可选)
python -m venv venv
source venv/bin/activate  # Mac/Linux 环境
# venv\Scripts\activate   # Windows 环境

# 安装所需依赖
pip install -r requirements.txt
```

> **注意**：本项目的所有外部依赖（`pygame` 和 `openai`）均已记录在 `requirements.txt` 中。

### 3. 配置 AI 大脑 (可选但推荐)

游戏中的 AI 使用 `openai` 库调用大模型的兼容接口（默认指向阿里云百炼 DashScope 的 `qwen-plus`）。
若想体验智能 AI，请在终端中设置您的 API Key：

**对于 Mac / Linux:**
```bash
export DASHSCOPE_API_KEY="您的_API_KEY_在这里"
```

**对于 Windows (PowerShell):**
```powershell
$env:DASHSCOPE_API_KEY="您的_API_KEY_在这里"
```

若不配置 API Key，AI 在请求失败时会降级为**随机出牌**策略。
*进阶：您也可以在 `main.py` 中分别给 3 个 AI 配置不同的 Base URL 和 Model，让他们神仙打架！*

### 4. 运行游戏

配置好环境后，直接运行主程序即可启动游戏：

```bash
python main.py
```

## 📦 打包为独立可执行程序 (发给朋友玩)

如果你想把游戏发给没有安装 Python 的朋友，你可以使用 `PyInstaller` 将其打包成为独立的程序。

1. **安装打包工具**：
   ```bash
   pip install pyinstaller
   ```

2. **执行打包命令**：
   ```bash
   pyinstaller --noconsole --onedir main.py
   ```
   - `--noconsole`: 隐藏背后的黑色命令行窗口。
   - `--onedir`: 将程序和依赖打包到一个目录中（启动比单文件快）。

3. **复制资源文件**：
   打包完成后，在 `dist/main` 文件夹里会生成可执行文件。由于 Pyinstaller 主要打包代码，**请务必检查**是否需要将项目可能用到的图片、字体等资源文件夹（如 `assets`、`ui` 内的特定资源如果您有的话）拷贝到 `dist/main` 下。

4. **分享游戏**：
   将 `dist/main` 整个文件夹压缩打包发给您的朋友即可！

---
## 📝 开发与扩展

如果您有兴趣扩展此游戏：
- 核心麻将规则在 `game/rules.py` 中。
- UI 渲染部分在 `ui/renderer.py` 中。
- 想要改造 AI？请参考 `AI_STRATEGY_GUIDE.md` 开始编写您自己的绝世 AI 吧！
