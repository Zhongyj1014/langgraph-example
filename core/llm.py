from langchain_openai import ChatOpenAI
from functools import lru_cache
from dotenv import load_dotenv
import os

load_dotenv()


@lru_cache(maxsize=4)
def get_llm():
    # 增加默认值，防止环境变量缺失
    model_name = os.getenv("MODEL_NAME", "qwen3-max")
    api_key = os.getenv("API_KEY")
    base_url = os.getenv("BASE_URL")

    if not api_key:
        raise ValueError("API_KEY environment variable is not set!")

    return ChatOpenAI(
        model=model_name,
        temperature=0.3,
        api_key=api_key,
        base_url=base_url,
        streaming=True,
    )


# 将测试代码放入 main 块，仅在直接运行此文件时执行
if __name__ == "__main__":
    try:
        response = get_llm().stream("你好，介绍一下你自己？")
        for chunk in response:
            print(chunk.content, end="", flush=True)
    except Exception as e:
        print(f"Error initializing LLM: {e}")
