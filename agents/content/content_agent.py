"""
Content Generation Agent
Creates video scripts, product copy, social posts for e-commerce
"""

import os
import sys
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from models.llm_wrapper import ModelWrapper, Provider

class ContentType(Enum):
    VIDEO_SCRIPT = "video_script"
    PRODUCT_COPY = "product_copy"
    SOCIAL_POST = "social_post"
    SEO_KEYWORDS = "seo_keywords"
    AB_VARIANTS = "ab_variants"

class Platform(Enum):
    TIKTOK = "tiktok"
    XIAOHONGSHU = "xiaohongshu"  # 小红书
    TAOBAO = "taobao"
    JD = "jd"
    WECHAT = "wechat"

@dataclass
class VideoContent:
    """Video script/content"""
    title: str
    hook: str  # Opening hook (first 3 seconds)
    script: str
    duration_seconds: int
    scenes: List[Dict]
    captions: List[str]
    hashtags: List[str]
    bgm_suggestions: List[str]
    
    def to_dict(self) -> Dict:
        return {
            "title": self.title,
            "hook": self.hook,
            "script": self.script,
            "duration_seconds": self.duration_seconds,
            "scenes": self.scenes,
            "captions": self.captions,
            "hashtags": self.hashtags,
            "bgm_suggestions": self.bgm_suggestions
        }

@dataclass
class CopyContent:
    """Product copy/content"""
    title: str
    description: str
    highlights: List[str]
    tags: List[str]
    call_to_action: str
    
    def to_dict(self) -> Dict:
        return {
            "title": self.title,
            "description": self.description,
            "highlights": self.highlights,
            "tags": self.tags,
            "call_to_action": self.call_to_action
        }

@dataclass
class ContentResult:
    """All content output"""
    video: Optional[VideoContent]
    copies: List[CopyContent]
    social_posts: List[Dict]
    seo_keywords: List[str]
    ab_variants: Dict  # A/B test variants
    timestamp: str
    
    def to_dict(self) -> Dict:
        return {
            "video": self.video.to_dict() if self.video else None,
            "copies": [c.to_dict() for c in self.copies],
            "social_posts": self.social_posts,
            "seo_keywords": self.seo_keywords,
            "ab_variants": self.ab_variants,
            "timestamp": self.timestamp
        }

class ContentGenerationAgent:
    """AI-powered content generation for e-commerce"""
    
    def __init__(self, output_dir: str = "./output"):
        self.llm = ModelWrapper()
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def generate_all(
        self,
        product: Dict,
        platforms: List[Platform] = None,
        content_types: List[ContentType] = None
    ) -> ContentResult:
        """
        Generate all content types for a product
        
        Args:
            product: Product info from selection agent
            platforms: Target platforms
            content_types: Types of content to generate
        """
        platforms = platforms or [Platform.TIKTOK, Platform.XIAOHONGSHU]
        content_types = content_types or [
            ContentType.VIDEO_SCRIPT,
            ContentType.PRODUCT_COPY,
            ContentType.SOCIAL_POST,
            ContentType.SEO_KEYWORDS,
            ContentType.AB_VARIANTS
        ]
        
        print(f"🎬 Generating content for: {product.get('name', 'Unknown')}")
        
        # Generate each content type
        video = None
        if ContentType.VIDEO_SCRIPT in content_types:
            video = self._generate_video_script(product, platforms)
        
        copies = []
        if ContentType.PRODUCT_COPY in content_types:
            copies = self._generate_product_copy(product, platforms)
        
        social_posts = []
        if ContentType.SOCIAL_POST in content_types:
            social_posts = self._generate_social_posts(product, platforms)
        
        seo_keywords = []
        if ContentType.SEO_KEYWORDS in content_types:
            seo_keywords = self._generate_seo_keywords(product)
        
        ab_variants = {}
        if ContentType.AB_VARIANTS in content_types:
            ab_variants = self._generate_ab_variants(product, copies)
        
        result = ContentResult(
            video=video,
            copies=copies,
            social_posts=social_posts,
            seo_keywords=seo_keywords,
            ab_variants=ab_variants,
            timestamp=datetime.now().isoformat()
        )
        
        self._save_results(product.get("name", "product"), result)
        
        return result
    
    def generate_video_script(
        self,
        product: Dict,
        platform: Platform = Platform.TIKTOK,
        style: str = "种草"  # 种草, 测评, 教程, 剧情
    ) -> VideoContent:
        """Generate video script for product"""
        
        platform_name = {
            Platform.TIKTOK: "抖音",
            Platform.XIAOHONGSHU: "小红书",
            Platform.TAOBAO: "淘宝",
            Platform.JD: "京东"
        }.get(platform, "抖音")
        
        prompt = f"""为以下产品生成{platform_name}短视频脚本：

产品信息：
- 名称: {product.get('name')}
- 品类: {product.get('category')}
- 目标用户: {product.get('target_audience')}
- 利润率: {product.get('estimated_margin')}%
- 核心卖点: {product.get('reasoning')}

风格: {style} (种草=推荐, 测评=评测, 教程=使用教程, 剧情=故事)

请返回JSON格式：
{{
  "title": "视频标题",
  "hook": "开头钩子（前3秒，必须抓眼球）",
  "script": "完整脚本（60秒左右）",
  "duration_seconds": 60,
  "scenes": [
    {{"time": "0-3s", "content": "开场画面"}},
    {{"time": "3-15s", "content": "痛点展示"}},
    {{"time": "15-45s", "content": "产品展示"}},
    {{"time": "45-60s", "content": "行动号召"}}
  ],
  "captions": ["关键字幕1", "关键字幕2"],
  "hashtags": ["#标签1", "#标签2"],
  "bgm_suggestions": ["推荐BGM 1", "推荐BGM 2"]
}}
"""
        
        try:
            result = self.llm.complete(prompt, provider=Provider.MOONSHOT, temperature=0.8)
            
            # Parse JSON
            data = json.loads(result)
            return VideoContent(
                title=data.get("title", ""),
                hook=data.get("hook", ""),
                script=data.get("script", ""),
                duration_seconds=data.get("duration_seconds", 60),
                scenes=data.get("scenes", []),
                captions=data.get("captions", []),
                hashtags=data.get("hashtags", []),
                bgm_suggestions=data.get("bgm_suggestions", [])
            )
        except:
            return self._sample_video_content(product)
    
    def _generate_video_script(self, product: Dict, platforms: List[Platform]) -> VideoContent:
        """Wrapper for video generation"""
        # Generate for primary platform
        return self.generate_video_script(product, platforms[0])
    
    def generate_product_copy(
        self,
        product: Dict,
        platform: Platform = Platform.TAOBAO
    ) -> List[CopyContent]:
        """Generate product listing copy"""
        
        platform_name = {
            Platform.TAOBAO: "淘宝",
            Platform.JD: "京东",
            Platform.XIAOHONGSHU: "小红书"
        }.get(platform, "淘宝")
        
        prompt = f"""为以下产品生成{platform_name}商品详情页文案：

产品：{product.get('name')}
品类：{product.get('category')}
卖点：{product.get('reasoning')}
目标用户：{product.get('target_audience')}

请生成3个版本的文案：

返回JSON数组格式：
[
  {{
    "title": "主标题（30字内）",
    "description": "详细描述（200字）",
    "highlights": ["卖点1", "卖点2", "卖点3"],
    "tags": ["标签1", "标签2"],
    "call_to_action": "行动号召"
  }}
]
"""
        
        try:
            result = self.llm.complete(prompt, provider=Provider.MINIMAX, temperature=0.7)
            data = json.loads(result)
            return [CopyContent(**item) for item in data]
        except:
            return [self._sample_copy_content(product)]
    
    def _generate_product_copy(self, product: Dict, platforms: List[Platform]) -> List[CopyContent]:
        """Generate product copies for multiple platforms"""
        copies = []
        for platform in platforms[:2]:  # Max 2 platforms
            copies.extend(self.generate_product_copy(product, platform))
        return copies
    
    def _generate_social_posts(self, product: Dict, platforms: List[Platform]) -> List[Dict]:
        """Generate social media posts"""
        
        prompt = f"""为以下产品生成小红书种草笔记：

产品：{product.get('name')}
卖点：{product.get('reasoning')}
目标：{product.get('target_audience')}

生成3条不同风格的笔记：
- 干货分享型
- 情感共鸣型
- 促销优惠型

返回JSON数组，每条包含：
{{
  "style": "风格",
  "title": "笔记标题",
  "content": "正文内容",
  "emoji_usage": ["👍", "❤️"],
  "hashtags": ["#标签"]
}}
"""
        
        try:
            result = self.llm.complete(prompt, provider=Provider.QWEN, temperature=0.8)
            return json.loads(result)
        except:
            return [{"style": "种草", "title": "推荐好物", "content": "真的好用！", "hashtags": ["#好物推荐"]}]
    
    def _generate_seo_keywords(self, product: Dict) -> List[str]:
        """Generate SEO keywords"""
        
        prompt = f"""为以下产品生成SEO关键词：

产品：{product.get('name')}
品类：{product.get('category')}

请给出：
- 核心关键词（5个）
- 长尾关键词（10个）
- 热门搜索词（5个）

返回JSON数组格式。
"""
        
        try:
            result = self.llm.complete(prompt, provider=Provider.GOOGLE, temperature=0.5)
            # Parse into list
            return [k.strip() for k in result.split("\n") if k.strip()]
        except:
            return [f"{product.get('name', '产品')}推荐", f"{product.get('category', '好物')}必买"]
    
    def _generate_ab_variants(self, product: Dict, copies: List[CopyContent]) -> Dict:
        """Generate A/B test variants"""
        
        prompt = f"""基于以下产品文案，生成A/B测试方案：

产品：{product.get('name')}

请生成不同版本的测试：
- 标题A vs 标题B
- 价格展示方式（原价vs促销价）
- 首图风格（场景图vs产品图）
- 行动号召文案

返回JSON格式。
"""
        
        try:
            result = self.llm.complete(prompt, provider=Provider.OLLAMA, temperature=0.7)
            return json.loads(result)
        except:
            return {
                "title_a": "【限时特惠】" + product.get("name", ""),
                "title_b": product.get("name", "") + " - 真实测评",
                "hypothesis": "促销导向标题点击率更高"
            }
    
    def _sample_video_content(self, product: Dict) -> VideoContent:
        """Sample video content"""
        return VideoContent(
            title=f"必看！{product.get('name', '好物')}分享",
            hook="这也太香了吧！",
            script=f"今天给大家推荐{product.get('name', '这款产品')}...",
            duration_seconds=60,
            scenes=[{"time": "0-3s", "content": "开场"}],
            captions=["太香了", "必看"],
            hashtags=["#好物推荐", "#必看"],
            bgm_suggestions=["热曲1"]
        )
    
    def _sample_copy_content(self, product: Dict) -> CopyContent:
        """Sample copy content"""
        return CopyContent(
            title=f"【推荐】{product.get('name', '好物')}",
            description=f"超好用的{product.get('name', '产品')}...",
            highlights=["品质好", "性价比高", "售后保障"],
            tags=["好物", "推荐"],
            call_to_action="立即购买"
        )
    
    def _save_results(self, product_name: str, result: ContentResult):
        """Save content results"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"content_{product_name}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)
        
        print(f"\n📁 Content saved to: {filepath}")


def main():
    """CLI for content generation"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Content Generation Agent")
    parser.add_argument("--product", type=json.loads, required=True)
    parser.add_argument("--platforms", nargs="+", default=["tiktok", "xiaohongshu"])
    parser.add_argument("--output", default="./output")
    
    args = parser.parse_args()
    
    agent = ContentGenerationAgent(output_dir=args.output)
    platforms = [Platform(p) for p in args.platforms]
    
    result = agent.generate_all(args.product, platforms)
    
    print("\n" + "="*50)
    print("🎬 VIDEO SCRIPT")
    print("="*50)
    if result.video:
        print(f"标题: {result.video.title}")
        print(f"钩子: {result.video.hook}")
        print(f"时长: {result.video.duration_seconds}秒")
    
    print("\n" + "="*50)
    print("📝 PRODUCT COPY")
    print("="*50)
    for i, copy in enumerate(result.copies[:2], 1):
        print(f"\n版本{i}: {copy.title}")
        print(f"  {copy.description[:100]}...")


if __name__ == "__main__":
    main()
