"""配置管理模块 - 集中管理所有配置项

分工：
- .env：存真实值（API Key 等敏感信息），不提交 Git
- config.py：读取 .env，提供默认值，统一出口
- 其他代码：from config import config 取值
"""
import os
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量（在项目根目录）
load_dotenv()


class Config:
    """应用配置类 - 集中管理所有配置项"""

    # ==========================================
    # 大模型配置（DeepSeek）
    # ==========================================
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY", "")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL") or os.getenv("MODEL_NAME", "deepseek-chat")
    DEEPSEEK_BASE_URL = (
        os.getenv("DEEPSEEK_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
        or "https://api.deepseek.com"
    )

    # ==========================================
    # 服务器配置
    # ==========================================
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", 8000))

    # ==========================================
    # 对话配置
    # ==========================================
    MAX_HISTORY = int(os.getenv("MAX_HISTORY", 3))
    DEFAULT_TEMPERATURE = float(os.getenv("DEFAULT_TEMPERATURE", 0.7))

    # ==========================================
    # 验证配置
    # ==========================================
    @classmethod
    def validate(cls) -> bool:
        """验证必要的配置是否已设置"""
        if not cls.DEEPSEEK_API_KEY:
            print("⚠️ 警告：DEEPSEEK_API_KEY 未设置，请在 .env 中配置")
            return False
        print(f"✅ 配置加载成功：模型={cls.DEEPSEEK_MODEL}，历史轮数={cls.MAX_HISTORY}")
        return True


# 创建全局配置实例，其他文件直接 from config import config
config = Config()
