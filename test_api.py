from openai import OpenAI
import os

def test_api():
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("❌ 错误：DASHSCOPE_API_KEY 环境变量未设置！请先使用 export 设置环境变量。")
        return
        
    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        timeout=15.0
    )

    print("✅ OpenAI Client 初始化成功，开始发送带 enable_thinking 的流式请求...")
    try:
        messages = [{"role": "user", "content": "你是谁"}]
        completion = client.chat.completions.create(
            model="qwen-plus",
            messages=messages,
            extra_body={"enable_thinking": True},
            stream=True
        )
        is_answering = False
        print("\n" + "=" * 20 + "思考过程" + "=" * 20)
        for chunk in completion:
            delta = chunk.choices[0].delta
            if hasattr(delta, "reasoning_content") and delta.reasoning_content is not None:
                if not is_answering:
                    print(delta.reasoning_content, end="", flush=True)
            if hasattr(delta, "content") and delta.content:
                if not is_answering:
                    print("\n" + "=" * 20 + "完整回复" + "=" * 20)
                    is_answering = True
                print(delta.content, end="", flush=True)
        print("\n✅ 测试全部完成！")
    except Exception as e:
        print(f"\n❌ 请求失败：{e}")

if __name__ == "__main__":
    test_api()
