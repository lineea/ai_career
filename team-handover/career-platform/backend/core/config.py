"""环境配置：所有可变项走环境变量，代码里不写死密钥"""
import os


class Settings:
    APP_NAME = "AI 职业发展平台"
    VERSION = "0.1.0"

    # 安全
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    # 大模型（DeepSeek，OpenAI 兼容接口）
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
    LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-flash")

    # live = 真实调用模型；mock = 返回预置样例（演示兜底）
    AI_MODE = os.getenv("AI_MODE", "live")


settings = Settings()
