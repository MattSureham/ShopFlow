"""
Multi-Provider LLM Wrapper
Supports: OpenAI, Anthropic, Google, Minimax, Moonshot (Kimi), Qwen, Ollama
"""

import os
import json
from typing import Optional, Dict, Any, List
from enum import Enum

class Provider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    MINIMAX = "minimax"
    MOONSHOT = "moonshot"
    QWEN = "qwen"
    OLLAMA = "ollama"

class ModelWrapper:
    """Unified interface for multiple LLM providers"""
    
    def __init__(self):
        self.providers = {}
        
        # Only initialize providers with API keys
        if os.getenv("OPENAI_API_KEY"):
            self.providers[Provider.OPENAI] = self._init_openai()
        if os.getenv("ANTHROPIC_API_KEY"):
            self.providers[Provider.ANTHROPIC] = self._init_anthropic()
        if os.getenv("GOOGLE_API_KEY"):
            self.providers[Provider.GOOGLE] = self._init_google()
        if os.getenv("MINIMAX_API_KEY"):
            self.providers[Provider.MINIMAX] = self._init_minimax()
        if os.getenv("MOONSHOT_API_KEY"):
            self.providers[Provider.MOONSHOT] = self._init_moonshot()
        if os.getenv("QWEN_API_KEY"):
            self.providers[Provider.QWEN] = self._init_qwen()
        if os.getenv("OLLAMA_ENABLED", "").lower() == "true":
            self.providers[Provider.OLLAMA] = self._init_ollama()
    
    def _init_openai(self) -> Dict:
        if not os.getenv("OPENAI_API_KEY"):
            return None
        from openai import OpenAI
        return {
            "client": OpenAI(api_key=os.getenv("OPENAI_API_KEY")),
            "default_model": "gpt-4o"
        }
    
    def _init_anthropic(self) -> Dict:
        if not os.getenv("ANTHROPIC_API_KEY"):
            return None
        from anthropic import Anthropic
        return {
            "client": Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY")),
            "default_model": "claude-sonnet-4-20250514"
        }
    
    def _init_google(self) -> Dict:
        if not os.getenv("GOOGLE_API_KEY"):
            return None
        import google.generativeai as genai
        genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
        return {
            "client": genai,
            "default_model": "gemini-2.0-flash"
        }
    
    def _init_minimax(self) -> Dict:
        return {
            "api_key": os.getenv("MINIMAX_API_KEY"),
            "group_id": os.getenv("MINIMAX_GROUP_ID"),
            "base_url": "https://api.minimaxi.chat/v1",
            "default_model": "MiniMax-M2.5"
        }
    
    def _init_moonshot(self) -> Dict:
        from openai import OpenAI
        return {
            "client": OpenAI(
                api_key=os.getenv("MOONSHOT_API_KEY"),
                base_url="https://api.moonshot.cn/v1"
            ),
            "default_model": "kimi-k2.5"
        }
    
    def _init_qwen(self) -> Dict:
        from openai import OpenAI
        return {
            "client": OpenAI(
                api_key=os.getenv("QWEN_API_KEY"),
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            ),
            "default_model": "qwen-turbo"
        }
    
    def _init_ollama(self) -> Dict:
        return {
            "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            "default_model": os.getenv("OLLAMA_DEFAULT_MODEL", "qwen2.5:7b")
        }
    
    def complete(
        self,
        prompt: str,
        provider: Provider = Provider.OPENAI,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> str:
        """Generate completion from any provider"""
        
        if provider == Provider.OPENAI:
            return self._openai_complete(prompt, model, temperature, max_tokens)
        elif provider == Provider.ANTHROPIC:
            return self._anthropic_complete(prompt, model, temperature, max_tokens)
        elif provider == Provider.GOOGLE:
            return self._google_complete(prompt, model, temperature, max_tokens)
        elif provider == Provider.MINIMAX:
            return self._minimax_complete(prompt, model, temperature, max_tokens)
        elif provider == Provider.MOONSHOT:
            return self._moonshot_complete(prompt, model, temperature, max_tokens)
        elif provider == Provider.QWEN:
            return self._qwen_complete(prompt, model, temperature, max_tokens)
        elif provider == Provider.OLLAMA:
            return self._ollama_complete(prompt, model, temperature, max_tokens)
        else:
            raise ValueError(f"Unknown provider: {provider}")
    
    def _openai_complete(self, prompt: str, model: Optional[str], temperature: float, max_tokens: int) -> str:
        client = self.providers[Provider.OPENAI]["client"]
        model = model or self.providers[Provider.OPENAI]["default_model"]
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
    
    def _anthropic_complete(self, prompt: str, model: Optional[str], temperature: float, max_tokens: int) -> str:
        client = self.providers[Provider.ANTHROPIC]["client"]
        model = model or self.providers[Provider.ANTHROPIC]["default_model"]
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
    
    def _google_complete(self, prompt: str, model: Optional[str], temperature: float, max_tokens: int) -> str:
        client = self.providers[Provider.GOOGLE]["client"]
        model = model or self.providers[Provider.GOOGLE]["default_model"]
        generation_config = {
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }
        response = client.generate_content(
            model=model,
            contents=prompt,
            generation_config=generation_config
        )
        return response.text
    
    def _minimax_complete(self, prompt: str, model: Optional[str], temperature: float, max_tokens: int) -> str:
        import requests
        config = self.providers[Provider.MINIMAX]
        model = model or config["default_model"]
        
        url = f"{config['base_url']}/text/chatcompletion_v2"
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        response = requests.post(url, headers=headers, json=payload)
        return response.json()["choices"][0]["message"]["content"]
    
    def _moonshot_complete(self, prompt: str, model: Optional[str], temperature: float, max_tokens: int) -> str:
        client = self.providers[Provider.MOONSHOT]["client"]
        model = model or self.providers[Provider.MOONSHOT]["default_model"]
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
    
    def _qwen_complete(self, prompt: str, model: Optional[str], temperature: float, max_tokens: int) -> str:
        client = self.providers[Provider.QWEN]["client"]
        model = model or self.providers[Provider.QWEN]["default_model"]
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
    
    def _ollama_complete(self, prompt: str, model: Optional[str], temperature: float, max_tokens: int) -> str:
        import requests
        config = self.providers[Provider.OLLAMA]
        model = model or config["default_model"]
        
        url = f"{config['base_url']}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "temperature": temperature,
            "options": {"num_predict": max_tokens}
        }
        response = requests.post(url, json=payload)
        return response.json()["response"]
    
    def complete_with_fallback(
        self,
        prompt: str,
        providers: List[Provider],
        **kwargs
    ) -> str:
        """Try providers in order until one works"""
        for provider in providers:
            try:
                return self.complete(prompt, provider, **kwargs)
            except Exception as e:
                print(f"Provider {provider.value} failed: {e}")
                continue
        raise Exception("All providers failed")


# Convenience function
def llm(prompt: str, provider: str = "minimax", **kwargs) -> str:
    """Quick LLM call"""
    wrapper = ModelWrapper()
    provider_enum = Provider(provider)
    return wrapper.complete(prompt, provider_enum, **kwargs)


if __name__ == "__main__":
    # Test
    w = ModelWrapper()
    print("Testing Ollama...")
    try:
        result = w.complete("Say hello in Chinese", Provider.OLLAMA)
        print(f"Ollama: {result}")
    except Exception as e:
        print(f"Ollama not available: {e}")
