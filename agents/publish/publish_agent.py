"""
Publish Agent
Schedules and publishes content to e-commerce platforms
"""

import os
import sys
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from models.llm_wrapper import ModelWrapper, Provider

class Platform(Enum):
    TIKTOK = "tiktok"
    XIAOHONGSHU = "xiaohongshu"
    TAOBAO = "taobao"
    JD = "jd"
    WECHAT = "wechat"

@dataclass
class PostSchedule:
    """Scheduled post"""
    platform: str
    content_type: str  # video, image, text
    scheduled_time: str
    status: str  # pending, scheduled, posted, failed
    content_path: str
    
    def to_dict(self) -> Dict:
        return {
            "platform": self.platform,
            "content_type": self.content_type,
            "scheduled_time": self.scheduled_time,
            "status": self.status,
            "content_path": self.content_path
        }

@dataclass
class PublishResult:
    """Publishing output"""
    scheduled_posts: List[PostSchedule]
    post_urls: List[str]  # URLs after posting
    performance_predictions: Dict
    timestamp: str
    
    def to_dict(self) -> Dict:
        return {
            "scheduled_posts": [p.to_dict() for p in self.scheduled_posts],
            "post_urls": self.post_urls,
            "performance_predictions": self.performance_predictions,
            "timestamp": self.timestamp
        }

class PublishAgent:
    """Content publishing and scheduling agent"""
    
    def __init__(self, output_dir: str = "./output"):
        self.llm = ModelWrapper()
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Platform API configs (to be configured by user)
        self.platform_configs = {
            Platform.TIKTOK: {
                "api_key": os.getenv("TIKTOK_API_KEY"),
                "secret": os.getenv("TIKTOK_SECRET"),
                "enabled": False
            },
            Platform.XIAOHONGSHU: {
                "cookie": os.getenv("XHS_COOKIE"),
                "enabled": False
            },
            Platform.TAOBAO: {
                "app_key": os.getenv("TAOBAO_APP_KEY"),
                "app_secret": os.getenv("TAOBAO_APP_SECRET"),
                "enabled": False
            },
            Platform.JD: {
                "api_key": os.getenv("JD_API_KEY"),
                "enabled": False
            }
        }
    
    def schedule_posts(
        self,
        content: Dict,
        platforms: List[Platform] = None,
        schedule_strategy: str = "optimal"  # optimal, immediate, custom
    ) -> PublishResult:
        """
        Schedule content for publishing
        
        Args:
            content: Content from ContentGenerationAgent
            platforms: Target platforms
            schedule_strategy: When to post
        """
        platforms = platforms or [Platform.TIKTOK, Platform.XIAOHONGSHU]
        
        print(f"📤 Scheduling posts...")
        print(f"   Platforms: {[p.value for p in platforms]}")
        
        # Determine optimal posting times
        post_times = self._calculate_post_times(platforms, schedule_strategy)
        
        # Create scheduled posts
        scheduled_posts = []
        for platform in platforms:
            schedule = post_times.get(platform.value, {})
            
            # Video content
            if content.get("video"):
                post = PostSchedule(
                    platform=platform.value,
                    content_type="video",
                    scheduled_time=schedule.get("video_time", ""),
                    status="pending",
                    content_path=self._save_content(platform, "video", content["video"])
                )
                scheduled_posts.append(post)
            
            # Image/copy content
            if content.get("copies"):
                for i, copy in enumerate(content["copies"][:3]):  # Max 3 posts
                    post = PostSchedule(
                        platform=platform.value,
                        content_type="image" if i == 0 else "text",
                        scheduled_time=schedule.get(f"copy_{i}_time", ""),
                        status="pending",
                        content_path=self._save_content(platform, "copy", copy)
                    )
                    scheduled_posts.append(post)
        
        # Predict performance
        predictions = self._predict_performance(scheduled_posts, content)
        
        result = PublishResult(
            scheduled_posts=scheduled_posts,
            post_urls=[],
            performance_predictions=predictions,
            timestamp=datetime.now().isoformat()
        )
        
        self._save_schedule(result)
        
        return result
    
    def post_now(
        self,
        content: Dict,
        platform: Platform
    ) -> Dict:
        """
        Post content immediately (requires API config)
        
        Args:
            content: Content to post
            platform: Target platform
        """
        config = self.platform_configs.get(platform)
        
        if not config or not config.get("enabled"):
            return {
                "success": False,
                "error": f"Platform {platform.value} not configured. Please set API keys in config."
            }
        
        print(f"📤 Posting to {platform.value}...")
        
        # Platform-specific posting logic
        if platform == Platform.TIKTOK:
            return self._post_tiktok(content, config)
        elif platform == Platform.XIAOHONGSHU:
            return self._post_xiaohongshu(content, config)
        elif platform == Platform.TAOBAO:
            return self._post_taobao(content, config)
        else:
            return {"success": False, "error": f"Platform {platform.value} posting not implemented"}
    
    def _calculate_post_times(
        self, 
        platforms: List[Platform], 
        strategy: str
    ) -> Dict[str, Dict]:
        """Calculate optimal posting times"""
        
        if strategy == "immediate":
            now = datetime.now()
            return {
                p.value: {
                    "video_time": now.isoformat(),
                    "copy_0_time": now.isoformat(),
                    "copy_1_time": now.isoformat()
                }
                for p in platforms
            }
        
        # Optimal times based on platform analytics
        optimal_times = {
            "tiktok": {
                "video_time": self._optimal_time([12, 13, 18, 19, 20, 21]),  # Lunch + Evening
                "copy_0_time": self._optimal_time([8, 12, 18]),
                "copy_1_time": self._optimal_time([9, 13, 19])
            },
            "xiaohongshu": {
                "video_time": self._optimal_time([10, 11, 14, 15, 20, 21]),
                "copy_0_time": self._optimal_time([7, 12, 19]),
                "copy_1_time": self._optimal_time([8, 13, 20])
            },
            "taobao": {
                "video_time": self._optimal_time([10, 14, 20]),
                "copy_0_time": self._optimal_time([9, 15, 21]),
                "copy_1_time": self._optimal_time([10, 16, 22])
            }
        }
        
        return {p.value: optimal_times.get(p.value, {}) for p in platforms}
    
    def _optimal_time(self, hours: List[int]) -> str:
        """Get optimal time string"""
        # Use next occurrence of these hours
        now = datetime.now()
        
        for hour in hours:
            candidate = now.replace(hour=hour, minute=0, second=0)
            if candidate > now:
                return candidate.isoformat()
        
        # If all passed today, use tomorrow
        return (now + timedelta(days=1)).replace(hour=hours[0], minute=0, second=0).isoformat()
    
    def _save_content(self, platform: Platform, content_type: str, content: Any) -> str:
        """Save content to file"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{platform.value}_{content_type}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, "content", filename)
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, "w", encoding="utf-8") as f:
            if hasattr(content, "to_dict"):
                json.dump(content.to_dict(), f, ensure_ascii=False, indent=2)
            else:
                json.dump(content, f, ensure_ascii=False, indent=2)
        
        return filepath
    
    def _save_schedule(self, result: PublishResult):
        """Save schedule to file"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"schedule_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)
        
        # Also save latest
        latest_path = os.path.join(self.output_dir, "schedule_latest.json")
        with open(latest_path, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)
        
        print(f"\n📁 Schedule saved to: {filepath}")
    
    def _predict_performance(self, posts: List[PostSchedule], content: Dict) -> Dict:
        """Predict post performance using LLM"""
        
        prompt = f"""预测以下帖子发布后的表现：

帖子列表：{json.dumps([p.to_dict() for p in posts], ensure_ascii=False)}

内容：{json.dumps(content, ensure_ascii=False)}

请给出预测（JSON格式）：
{{
  "estimated_views": "预估播放量",
  "estimated_likes": "预估点赞数",
  "estimated_conversion": "预估转化率",
  "best_posting_time": "最佳发布时间",
  "optimization_tips": ["优化建议1", "建议2"]
}}
"""
        
        try:
            result = self.llm.complete(prompt, provider=Provider.MINIMAX, temperature=0.5)
            return json.loads(result)
        except:
            return {
                "estimated_views": "1000-5000",
                "estimated_likes": "50-200",
                "estimated_conversion": "1-3%",
                "optimization_tips": ["建议使用热门音乐", "注意发布时间"]
            }
    
    # Platform-specific posting methods
    def _post_tiktok(self, content: Dict, config: Dict) -> Dict:
        """Post to TikTok (requires TikTok API)"""
        # Placeholder - implement with TikTok Marketing API
        return {
            "success": False,
            "error": "TikTok API integration not implemented. Configure TIKTOK_API_KEY in .env"
        }
    
    def _post_xiaohongshu(self, content: Dict, config: Dict) -> Dict:
        """Post to Xiaohongshu (requires cookie auth)"""
        # Placeholder - implement with Xiaohongshu API
        return {
            "success": False,
            "error": "Xiaohongshu API integration not implemented. Configure XHS_COOKIE in .env"
        }
    
    def _post_taobao(self, content: Dict, config: Dict) -> Dict:
        """Post to Taobao (requires Taobao Open Platform API)"""
        # Placeholder - implement with Taobao API
        return {
            "success": False,
            "error": "Taobao API integration not implemented. Configure TAOBAO_APP_KEY in .env"
        }
    
    def get_schedule_status(self) -> Dict:
        """Get current schedule status"""
        
        latest_path = os.path.join(self.output_dir, "schedule_latest.json")
        
        if os.path.exists(latest_path):
            with open(latest_path, "r", encoding="utf-8") as f:
                return json.load(f)
        
        return {"status": "no_schedule", "message": "No posts scheduled"}


def main():
    """CLI for publish agent"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Publish Agent")
    parser.add_argument("--action", choices=["schedule", "post", "status"], default="status")
    parser.add_argument("--content", type=json.loads, help="Content JSON")
    parser.add_argument("--platforms", nargs="+", default=["tiktok", "xiaohongshu"])
    parser.add_argument("--output", default="./output")
    
    args = parser.parse_args()
    
    agent = PublishAgent(output_dir=args.output)
    
    if args.action == "schedule":
        platforms = [Platform(p) for p in args.platforms]
        result = agent.schedule_posts(args.content, platforms)
        print(f"✅ Scheduled {len(result.scheduled_posts)} posts")
        
    elif args.action == "post":
        # Post to first platform
        platform = Platform(args.platforms[0])
        result = agent.post_now(args.content, platform)
        print(result)
        
    elif args.action == "status":
        status = agent.get_schedule_status()
        print(json.dumps(status, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
