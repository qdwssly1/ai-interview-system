import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    print("没有读取到 DEEPSEEK_API_KEY，请检查 .env 文件")
    exit()

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)

response = client.chat.completions.create(
    model="deepseek-v4-flash",
    messages=[
        {
            "role": "system",
            "content": "你是一个中文助手。"
        },
        {
            "role": "user",
            "content": "请用一句话说明你已经成功接入 DeepSeek API。"
        }
    ],
    stream=False
)

print(response.choices[0].message.content)