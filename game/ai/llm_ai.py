import os
import json
import random
from typing import List
from openai import OpenAI

from game.ai.base import AIStrategy, GameContext
from game.tile import Tile, Suit
from game.ai_logger import ai_logger
from game import rules

class LLMAI(AIStrategy):
    def __init__(self, 
                 ai_type: str = "fast", 
                 player_name: str = "AI",
                 api_key: str = "",
                 base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
                 model_name: str = "qwen-plus",
                 system_prompt: str = ""):
        self.ai_type = ai_type
        self.player_name = player_name
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.custom_system_prompt = system_prompt
        
        print(f"[{self.player_name}] 初始化: API_KEY={'已设置' if self.api_key else '未设置'}, 模型={self.model_name}")
        self.client = None
        if self.api_key:
            try:
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url,
                    timeout=15.0
                )
            except Exception as e:
                print(f"[{self.player_name}] OpenAI Client 初始化失败: {e}")
        self.messages = []
        self._init_prompt()

    def _init_prompt(self):
        if self.custom_system_prompt:
            system_prompt = self.custom_system_prompt
        elif self.ai_type == "smart":
            system_prompt = "你是一个四川麻将高手（已开启深度思考模式）。你需要力求胡牌的最优解，不仅看自己的手牌，还要分析其他玩家的出牌区和碰杠区来判断危险牌和自己成牌的概率。注意：你必须严格只输出合法的JSON格式对象，不要包含任何其他说明文字。"
        else:
            system_prompt = "你是一个四川麻将玩家。请根据当前场面快速做出决断。注意：你必须严格只输出合法的JSON格式对象，不要包含任何其他说明文字。"
            
        system_prompt += "\n当前胡牌不论番型，能胡牌就是最优解。你的目标是尽快胡牌或阻止别人胡牌。你的回复必须方便程序解析。"
        self.messages = [{"role": "system", "content": system_prompt}]

    def choose_lack_suit(self, hand: List[Tile]) -> Suit:
        # 直接由程序判断最少的花色
        suit_counts = {suit: 0 for suit in Suit}
        for tile in hand:
            suit_counts[tile.suit] += 1
        return min(suit_counts, key=suit_counts.get)

    def _format_context(self, context: GameContext) -> str:
        hand_str = ", ".join([tile.chinese_name for tile in context.hand])
        melds_str = "无"
        if context.melds:
            melds_str = ", ".join([f"{m.meld_type.name}({m.tile.chinese_name}x{m.count})" for m in context.melds])
            
        all_info = []
        for i in range(4):
            player_melds = context.all_melds.get(i, [])
            player_discards = context.all_discards.get(i, [])
            
            p_melds_str = ", ".join([f"{m.meld_type.name}({m.tile.chinese_name}x{m.count})" for m in player_melds]) if player_melds else "无"
            p_discards_str = ", ".join([t.chinese_name for t in player_discards]) if player_discards else "无"
            
            if i == context.player_index:
                name = "我(当前玩家)"
            else:
                name = f"玩家{i}"
            all_info.append(f" - {name}: 碰杠区=[{p_melds_str}], 出牌区=[{p_discards_str}]")
            
        all_info_str = "\n".join(all_info)
        
        return f"【我的手牌】: {hand_str}\n【我的碰杠】: {melds_str}\n【全局信息(所有人可见)】:\n{all_info_str}\n【剩余牌数】: {context.remaining_tiles}"

    def _call_llm(self, context: GameContext, prompt: str) -> dict:
        if not self.client:
            msg = "未配置 DASHSCOPE_API_KEY 或 Client 初始化失败"
            ai_logger.add_error(context.player_index, msg, "")
            return {}
            
        messages = [self.messages[0], {"role": "user", "content": prompt}]
        ai_logger.add_log(context.player_index, "user", prompt)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            ai_logger.add_log(context.player_index, "assistant", content)
            try:
                # 兼容部分模型会输出 <think>...</think> 标签的情况
                if "</think>" in content:
                    content = content.split("</think>")[-1]
                
                # 尝试解析可能会有多余字符的 json
                parsed = json.loads(content.strip('```json\n').strip('```').strip())
                return parsed
            except json.JSONDecodeError as e:
                print(f"[{self.player_name}] ❌ JSON解析失败: {e}")
                ai_logger.add_error(context.player_index, f"JSON解析失败: {e}", content)
                return {}
        except Exception as e:
            print(f"[{self.player_name}] ❌ API请求失败: {e}")
            ai_logger.add_error(context.player_index, f"API请求失败: {str(e)}", "")
            return {}

    def choose_discard(self, context: GameContext) -> Tile:
        # 有缺牌必打
        lack_tiles = [t for t in context.hand if t.suit == context.lack_suit]
        if lack_tiles:
            chosen = random.choice(lack_tiles)
            msg = f"直接打出缺门牌: {chosen.chinese_name}"
            print(f"[{self.player_name}] ⏭️ {msg}")
            ai_logger.add_log(context.player_index, "system", msg)
            return chosen
            ai_logger.add_log(context.player_index, "system", msg)
            return chosen
            
        prompt = self._format_context(context)
        prompt += "\n现在轮到你出牌，请你返回要打出的牌。不要废话，请只输出纯JSON格式：{\"discard\": \"牌名\"}，例如 {\"discard\": \"三万\"}"
        
        res = self._call_llm(context, prompt)
        discard_name = res.get("discard")
        
        if discard_name:
            for tile in context.hand:
                if tile.chinese_name == discard_name:
                    print(f"[{self.player_name}] 🤖 请求大模型决定打出: {tile.chinese_name}")
                    return tile
            msg = f"大模型决定打出 {discard_name}，但手牌里没有这张牌！"
            ai_logger.add_error(context.player_index, msg, str(res))
        else:
            msg = "大模型返回结果未包含 'discard' 字段，无法解析打牌内容。"
            ai_logger.add_error(context.player_index, msg, str(res))
        
        # 降级处理
        valid_tiles = [t for t in context.hand if t.suit != context.lack_suit]
        if valid_tiles:
            fallback = random.choice(valid_tiles)
            msg = f"请求模型失败/解析异常，随机打出: {fallback.chinese_name}"
            print(f"[{self.player_name}] ⏬ {msg}")
            ai_logger.add_log(context.player_index, "system", msg)
            return fallback
        
        fallback = random.choice(context.hand)
        msg = f"请求模型失败/解析异常，且无合法非缺门牌，被迫随机打出: {fallback.chinese_name}"
        print(f"[{self.player_name}] ⏬ {msg}")
        ai_logger.add_log(context.player_index, "system", msg)
        return fallback

    def get_assist_advice(self, context: GameContext) -> dict:
        """为人类玩家提供出牌建议和原因"""
        prompt = self._format_context(context)
        prompt += "\n现在轮到人类玩家出牌，请你返回建议打出的牌以及原因。不要废话，请只输出纯JSON格式：{\"discard\": \"牌名\", \"reason\": \"原因\"}，例如 {\"discard\": \"三万\", \"reason\": \"因为万字牌比较多，需要保留，三万是孤张\"}"
        
        print(f"[{self.player_name}] 🤖 开始请求大模型提供辅助建议...")
        res = self._call_llm(context, prompt)
        
        discard_name = res.get("discard")
        reason = res.get("reason", "")
        
        if discard_name:
            msg = f"辅助大模型建议打出: {discard_name}。原因: {reason}"
            print(f"[{self.player_name}] ✅ {msg}")
            ai_logger.add_log(context.player_index, "system", msg)
        else:
            msg = "辅助大模型返回结果未包含 'discard' 字段，无法解析打牌内容。"
            print(f"[{self.player_name}] ❌ {msg}")
            ai_logger.add_error(context.player_index, msg, str(res))
            
        return res

    def should_pong(self, tile: Tile, context: GameContext) -> bool:
        prompt = self._format_context(context)
        prompt += f"\n现在别人打出了一张 {tile.chinese_name}，你手上有两张。是否要碰？如果有明显的番型或者需要快速听牌可以碰。请只输出纯JSON格式：{{\"action\": true}} 或 {{\"action\": false}}"
        res = self._call_llm(context, prompt)
        decision = res.get("action", False)
        print(f"[{self.player_name}] 🤖 请求大模型决定(碰 {tile.chinese_name}): {'碰' if decision else '过'}")
        return decision

    def should_kong(self, tile: Tile, context: GameContext) -> bool:
        prompt = self._format_context(context)
        prompt += f"\n现在别人打出了一张 {tile.chinese_name}，你手上有三张。是否要杠(明杠)？请只输出纯JSON格式：{{\"action\": true}} 或 {{\"action\": false}}"
        res = self._call_llm(context, prompt)
        decision = res.get("action", False)
        print(f"[{self.player_name}] 🤖 请求大模型决定(杠 {tile.chinese_name}): {'杠' if decision else '过'}")
        return decision

    def should_concealed_kong(self, tile: Tile, context: GameContext) -> bool:
        return True

    def should_added_kong(self, tile: Tile, context: GameContext) -> bool:
        return True
