"""配置管理模块

支持从 .env 和 config.yaml 加载配置，
验证 API key，支持多后端和 dry-run 模式。
"""

import os
import sys
import json
import yaml
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field


# 支持的 LLM 提供商
LLM_PROVIDERS = ["openai", "anthropic", "gemini", "mock", "auto"]

# API key 环境变量映射
API_KEY_ENV_VARS = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GOOGLE_API_KEY",
}

# 提供商默认模型
DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-20250514",
    "gemini": "gemini-2.0-flash",
}


@dataclass
class LLMConfig:
    """LLM 配置"""
    provider: str = "mock"
    api_key: Optional[str] = None
    model: str = "mock"
    base_url: Optional[str] = None  # 用于 OpenAI 代理
    temperature: float = 0.7
    max_tokens: int = 2048

    def is_configured(self) -> bool:
        """检查是否已配置有效的 API key"""
        if self.provider == "mock":
            return True
        env_var = API_KEY_ENV_VARS.get(self.provider)
        if not env_var:
            return False
        return bool(self.api_key or os.getenv(env_var))


@dataclass
class Config:
    """应用配置"""
    # LLM 配置
    llm: LLMConfig = field(default_factory=LLMConfig)

    # 报告配置
    report_language: str = "zh-CN"
    report_detail_level: str = "detailed"  # simple / detailed

    # 调试模式
    debug: bool = False
    dry_run: bool = False
    verbose: bool = False

    # 输出配置
    output_format: str = "json"  # json / html / markdown / all
    output_dir: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """从字典创建配置"""
        config = cls()

        # LLM 配置
        if "llm" in data:
            llm_data = data["llm"]
            config.llm = LLMConfig(
                provider=llm_data.get("provider", "mock"),
                api_key=llm_data.get("api_key"),
                model=llm_data.get("model", DEFAULT_MODELS.get(llm_data.get("provider", "mock"), "mock")),
                base_url=llm_data.get("base_url"),
                temperature=llm_data.get("temperature", 0.7),
                max_tokens=llm_data.get("max_tokens", 2048),
            )

        # 报告配置
        config.report_language = data.get("report_language", "zh-CN")
        config.report_detail_level = data.get("report_detail_level", "detailed")

        # 调试模式
        config.debug = data.get("debug", False)
        config.dry_run = data.get("dry_run", False)
        config.verbose = data.get("verbose", False)

        # 输出配置
        config.output_format = data.get("output_format", "json")
        config.output_dir = data.get("output_dir")

        return config

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "llm": {
                "provider": self.llm.provider,
                "api_key": self.llm.api_key or "",
                "model": self.llm.model,
                "base_url": self.llm.base_url or "",
                "temperature": self.llm.temperature,
                "max_tokens": self.llm.max_tokens,
            },
            "report_language": self.report_language,
            "report_detail_level": self.report_detail_level,
            "debug": self.debug,
            "dry_run": self.dry_run,
            "verbose": self.verbose,
            "output_format": self.output_format,
            "output_dir": self.output_dir or "",
        }


class ConfigLoader:
    """配置加载器

    按优先级加载配置（从低到高）：
    1. 默认值
    2. config.yaml 文件
    3. .env 文件（环境变量）
    4. 运行时参数
    """

    def __init__(self, config_dir: Optional[Path] = None):
        """初始化配置加载器

        Args:
            config_dir: 配置文件目录，默认从当前目录向上查找
        """
        self.config_dir = config_dir
        self._config: Optional[Config] = None

    def find_config_dir(self) -> Optional[Path]:
        """查找配置文件目录

        从当前目录向上查找含有 config.yaml 的目录
        """
        if self.config_dir:
            return self.config_dir

        # 从当前目录向上查找
        current = Path.cwd()
        for parent in [current] + list(current.parents):
            if (parent / "config.yaml").exists() or (parent / ".env").exists():
                return parent
            # 查找项目根目录标志
            if (parent / "task.json").exists() or (parent / "package.json").exists():
                return parent

        return current

    def load_yaml_config(self) -> Dict[str, Any]:
        """从 config.yaml 加载配置"""
        config_dir = self.find_config_dir()
        yaml_path = config_dir / "config.yaml" if config_dir else None

        if yaml_path and yaml_path.exists():
            try:
                with open(yaml_path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                    return data or {}
            except Exception as e:
                print(f"警告: 加载 config.yaml 失败: {e}", file=sys.stderr)
        return {}

    def load_env_config(self) -> Dict[str, Any]:
        """从环境变量加载配置"""
        config: Dict[str, Any] = {}

        # LLM 配置
        llm_config: Dict[str, Any] = {}

        # 从环境变量检测 provider
        provider = os.getenv("LLM_PROVIDER", "").lower()
        if provider in LLM_PROVIDERS:
            llm_config["provider"] = provider
        elif os.getenv("ANTHROPIC_API_KEY"):
            llm_config["provider"] = "anthropic"
        elif os.getenv("OPENAI_API_KEY"):
            llm_config["provider"] = "openai"
        elif os.getenv("GOOGLE_API_KEY"):
            llm_config["provider"] = "gemini"
        else:
            llm_config["provider"] = "mock"

        # API keys
        for prov, env_var in API_KEY_ENV_VARS.items():
            if os.getenv(env_var):
                if prov == "openai":
                    llm_config["api_key"] = os.getenv(env_var)
                    llm_config["base_url"] = os.getenv("OPENAI_BASE_URL")
                elif prov == "anthropic":
                    llm_config["api_key"] = os.getenv(env_var)
                elif prov == "gemini":
                    llm_config["api_key"] = os.getenv(env_var)

        # 模型配置
        if os.getenv("LLM_MODEL"):
            llm_config["model"] = os.getenv("LLM_MODEL")

        if os.getenv("LLM_TEMPERATURE"):
            try:
                llm_config["temperature"] = float(os.getenv("LLM_TEMPERATURE"))
            except ValueError:
                pass

        if os.getenv("LLM_MAX_TOKENS"):
            try:
                llm_config["max_tokens"] = int(os.getenv("LLM_MAX_TOKENS"))
            except ValueError:
                pass

        if llm_config:
            config["llm"] = llm_config

        # 报告配置
        if os.getenv("REPORT_LANGUAGE"):
            config["report_language"] = os.getenv("REPORT_LANGUAGE")

        if os.getenv("REPORT_DETAIL_LEVEL"):
            config["report_detail_level"] = os.getenv("REPORT_DETAIL_LEVEL")

        # 调试模式
        config["debug"] = os.getenv("DEBUG", "").lower() in ("true", "1", "yes")
        config["dry_run"] = os.getenv("DRY_RUN", "").lower() in ("true", "1", "yes")
        config["verbose"] = os.getenv("VERBOSE", "").lower() in ("true", "1", "yes")

        # 输出配置
        if os.getenv("OUTPUT_FORMAT"):
            config["output_format"] = os.getenv("OUTPUT_FORMAT")

        return config

    def load(self) -> Config:
        """加载配置（合并多个来源）"""
        if self._config:
            return self._config

        # 1. 默认配置
        config_data: Dict[str, Any] = {}

        # 2. 从 config.yaml 加载
        yaml_config = self.load_yaml_config()
        config_data.update(yaml_config)

        # 3. 从环境变量加载（覆盖 yaml）
        env_config = self.load_env_config()
        config_data = self._merge_config(config_data, env_config)

        # 4. 实例化配置对象
        self._config = Config.from_dict(config_data)

        return self._config

    def _merge_config(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """合并配置，override 覆盖 base"""
        result = base.copy()
        for key, value in override.items():
            if key == "llm" and key in result:
                result[key].update(value)
            else:
                result[key] = value
        return result

    def get_config(self) -> Config:
        """获取配置（确保已加载）"""
        return self.load()


class APIKeyValidator:
    """API Key 验证器"""

    def __init__(self, config: Config):
        self.config = config

    def validate(self) -> List[str]:
        """验证 API keys

        Returns:
            错误消息列表，如果为空则表示验证通过
        """
        errors = []
        provider = self.config.llm.provider

        if provider == "mock":
            return errors

        env_var = API_KEY_ENV_VARS.get(provider)
        if not env_var:
            errors.append(f"未知的 LLM 提供商: {provider}")
            return errors

        api_key = self.config.llm.api_key or os.getenv(env_var)
        if not api_key:
            errors.append(
                f"未配置 {provider} 的 API key。"
                f"请设置 {env_var} 环境变量，"
                f"或在 config.yaml 中配置 llm.api_key，"
                f"或使用 --provider mock 运行"
            )
        elif self._is_placeholder(api_key):
            errors.append(
                f"{provider} 的 API key 是占位符，请替换为真实 key"
            )

        return errors

    def _is_placeholder(self, api_key: str) -> bool:
        """检查是否是占位符"""
        placeholder_patterns = [
            "your_",
            "xxx",
            "test",
            "placeholder",
            "sk-...",
        ]
        lower_key = api_key.lower()
        return any(p in lower_key for p in placeholder_patterns)

    def print_validation_result(self) -> bool:
        """打印验证结果

        Returns:
            True 如果验证通过，False 否则
        """
        errors = self.validate()
        if not errors:
            return True

        print("API Key 配置问题:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return False


def create_config_loader(config_dir: Optional[Path] = None) -> ConfigLoader:
    """创建配置加载器工厂函数"""
    return ConfigLoader(config_dir)


def load_config(config_dir: Optional[Path] = None) -> Config:
    """便捷配置加载函数

    Args:
        config_dir: 配置文件目录

    Returns:
        Config 实例
    """
    loader = create_config_loader(config_dir)
    return loader.get_config()


def validate_api_keys(config: Optional[Config] = None) -> bool:
    """验证 API keys 的便捷函数

    Args:
        config: 配置对象，如果为 None 则加载默认配置

    Returns:
        True 如果验证通过
    """
    if config is None:
        config = load_config()

    validator = APIKeyValidator(config)
    return validator.print_validation_result()


def print_config_info(config: Config) -> None:
    """打印配置信息（用于调试）"""
    print("当前配置:")
    print(f"  LLM 提供商: {config.llm.provider}")
    print(f"  模型: {config.llm.model}")
    print(f"  Temperature: {config.llm.temperature}")
    print(f"  Max Tokens: {config.llm.max_tokens}")
    print(f"  Dry Run: {config.dry_run}")
    print(f"  Verbose: {config.verbose}")
    print(f"  输出格式: {config.output_format}")
    print(f"  API Key 已配置: {config.llm.is_configured()}")