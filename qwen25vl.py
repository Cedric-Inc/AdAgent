from openai import OpenAI
import base64
import requests
from dotenv import load_dotenv
import os


def get_image_base64(image_source):

    if image_source.startswith(('http://', 'https://')):

        response = requests.get(image_source)
        return base64.b64encode(response.content).decode('utf-8')
    else:

        with open(image_source, "rb") as f:
            return base64.b64encode(f.read()).decode('utf-8')


def get_description(obj, image_source=r"harden7.png"):
    load_dotenv()
    api_key = os.getenv("GITEE_QWEN25VL")
    client = OpenAI(
      base_url="https://ai.gitee.com/v1",
      api_key=api_key,
    )

    image_base64 = get_image_base64(image_source)

    prompt = f"请先找到我们的目标：{obj}，随后描述这个物体的相关信息。"
    response = client.chat.completions.create(
      messages=[
        {
          "role": "system",
          "content": "你是一个图像信息提取助手，因为我们提供的文案不不足以描述这件商品，请描述目标的相关信息。"
        },
        {
          "role": "user",
          "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
          ]
        }
      ],
      model="Qwen2.5-VL-32B-Instruct",
      stream=False,
      max_tokens=500,
      temperature=0.7,
    )

    return response.choices[0].message.content
