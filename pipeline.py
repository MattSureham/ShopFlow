#!/usr/bin/env python3
"""
E-Commerce AI Pipeline
Main entry point for the complete pipeline
"""

import os
import sys
import json
import argparse
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum

# Add parent dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class PipelineMode(Enum):
    FULL = "full"
    RESEARCH = "research"
    SELECTION = "selection"
    CONTENT = "content"
    PUBLISH = "publish"

class ECommercePipeline:
    """End-to-end e-commerce AI pipeline"""
    
    def __init__(self, output_dir: str = "./output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Initialize agents
        from agents.research.research_agent import ResearchAgent
        from agents.selection.selection_agent import ProductSelectionAgent
        from agents.content.content_agent import ContentGenerationAgent
        from agents.publish.publish_agent import PublishAgent
        
        self.research_agent = ResearchAgent(output_dir)
        self.selection_agent = ProductSelectionAgent(output_dir)
        self.content_agent = ContentGenerationAgent(output_dir)
        self.publish_agent = PublishAgent(output_dir)
    
    def run_full(
        self,
        category: str,
        criteria: Dict = None,
        platforms: List[str] = None
    ) -> Dict:
        """
        Run the complete pipeline
        
        Args:
            category: Product category to research
            criteria: Selection criteria
            platforms: Target platforms
        """
        print("="*60)
        print("🚀 ShopFlow PIPELINE")
        print("="*60)
        print(f"📦 Category: {category}")
        print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print()
        
        results = {
            "category": category,
            "timestamp": datetime.now().isoformat(),
            "stages": {}
        }
        
        # Stage 1: Research
        print("="*60)
        print("📍 STAGE 1: RESEARCH")
        print("="*60)
        research = self.research_agent.research(category, depth="full")
        results["stages"]["research"] = research.to_dict()
        
        print(f"\n✅ Research complete")
        print(f"   Trends found: {len(research.trends)}")
        print(f"   Competitors: {len(research.competitors)}")
        print(f"   Pain points: {len(research.pain_points)}")
        
        # Stage 2: Product Selection
        print("\n" + "="*60)
        print("📍 STAGE 2: PRODUCT SELECTION")
        print("="*60)
        
        selection = self.selection_agent.select_products(
            research.to_dict(),
            criteria=criteria,
            top_n=10
        )
        results["stages"]["selection"] = selection.to_dict()
        
        print(f"\n✅ Selection complete")
        print(f"   Top recommendation: {selection.recommendations[0].name if selection.recommendations else 'N/A'}")
        print(f"   Score: {selection.recommendations[0].score if selection.recommendations else 0:.1f}/100")
        
        # Use top product for content
        if selection.recommendations:
            top_product = selection.recommendations[0].to_dict()
            
            # Stage 3: Content Generation
            print("\n" + "="*60)
            print("📍 STAGE 3: CONTENT GENERATION")
            print("="*60)
            
            from agents.content.content_agent import Platform as ContentPlatform
            content_platforms = [ContentPlatform(p) for p in (platforms or ["tiktok", "xiaohongshu"])]
            
            content = self.content_agent.generate_all(top_product, content_platforms)
            results["stages"]["content"] = content.to_dict()
            
            print(f"\n✅ Content generated")
            if content.video:
                print(f"   Video: {content.video.title} ({content.video.duration_seconds}s)")
            print(f"   Copies: {len(content.copies)}")
            
            # Stage 4: Publishing
            print("\n" + "="*60)
            print("📍 STAGE 4: PUBLISHING")
            print("="*60)
            
            from agents.publish.publish_agent import Platform as PublishPlatform
            publish_platforms = [PublishPlatform(p) for p in (platforms or ["tiktok", "xiaohongshu"])]
            
            schedule = self.publish_agent.schedule_posts(content.to_dict(), publish_platforms)
            results["stages"]["publish"] = schedule.to_dict()
            
            print(f"\n✅ Scheduling complete")
            print(f"   Posts scheduled: {len(schedule.scheduled_posts)}")
        
        # Save full results
        self._save_full_results(results)
        
        print("\n" + "="*60)
        print("🎉 PIPELINE COMPLETE!")
        print("="*60)
        
        return results
    
    def run_research(self, category: str, depth: str = "quick") -> Dict:
        """Run only research stage"""
        return self.research_agent.research(category, depth=depth)
    
    def run_selection(self, research_data: Dict, criteria: Dict = None) -> Dict:
        """Run only selection stage"""
        result = self.selection_agent.select_products(research_data, criteria)
        return result.to_dict()
    
    def run_content(self, product: Dict, platforms: List[str] = None) -> Dict:
        """Run only content generation"""
        from agents.content.content_agent import Platform
        content_platforms = [Platform(p) for p in (platforms or ["tiktok"])]
        result = self.content_agent.generate_all(product, content_platforms)
        return result.to_dict()
    
    def run_publish(self, content: Dict, platforms: List[str] = None) -> Dict:
        """Run only publishing"""
        from agents.publish.publish_agent import Platform
        publish_platforms = [Platform(p) for p in (platforms or ["tiktok"])]
        result = self.publish_agent.schedule_posts(content, publish_platforms)
        return result.to_dict()
    
    def _save_full_results(self, results: Dict):
        """Save complete pipeline results"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"pipeline_{results['category']}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"\n📁 Full results saved to: {filepath}")
        
        # Also save latest
        latest_path = os.path.join(self.output_dir, "pipeline_latest.json")
        with open(latest_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)


def main():
    """CLI for pipeline"""
    parser = argparse.ArgumentParser(
        description="E-Commerce AI Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run full pipeline for a category
  python pipeline.py --category "美妆" --full

  # Run only research
  python pipeline.py --research --category "3C配件"

  # Run with custom criteria
  python pipeline.py --category "家居" --criteria '{"budget": "high", "min_margin": 30}'

  # Specify platforms
  python pipeline.py --category "服装" --platforms tiktok xiaohongshu taobao
        """
    )
    
    parser.add_argument("--category", "-c", help="Product category to research")
    parser.add_argument("--full", "-f", action="store_true", help="Run full pipeline")
    parser.add_argument("--mode", choices=[m.value for m in PipelineMode], help="Pipeline mode")
    parser.add_argument("--research", action="store_true", help="Run research only")
    parser.add_argument("--selection", action="store_true", help="Run selection only")
    parser.add_argument("--content", action="store_true", help="Run content generation only")
    parser.add_argument("--publish", action="store_true", help="Run publishing only")
    parser.add_argument("--criteria", type=json.loads, default={}, help="Selection criteria JSON")
    parser.add_argument("--platforms", nargs="+", default=["tiktok", "xiaohongshu"], help="Target platforms")
    parser.add_argument("--depth", choices=["quick", "full", "deep"], default="quick", help="Research depth")
    parser.add_argument("--output", default="./output", help="Output directory")
    parser.add_argument("--product", type=json.loads, help="Product JSON (for content/publish stages)")
    
    args = parser.parse_args()
    
    # Initialize pipeline
    pipeline = ECommercePipeline(output_dir=args.output)
    
    # Determine mode
    if args.full or args.mode == "full":
        if not args.category:
            print("Error: --category required for full pipeline")
            return
        pipeline.run_full(args.category, args.criteria, args.platforms)
    
    elif args.research:
        if not args.category:
            print("Error: --category required for research")
            return
        result = pipeline.run_research(args.category, args.depth)
        print("\n📊 Research Summary:")
        print(result.summary)
    
    elif args.selection:
        print("Error: Selection requires research data. Use --full or provide --research-data")
    
    elif args.content:
        if not args.product:
            print("Error: --product required for content generation")
            return
        result = pipeline.run_content(args.product, args.platforms)
        print("\n🎬 Generated content:")
        if result.get("video"):
            print(f"   Video: {result['video']['title']}")
    
    elif args.publish:
        if not args.product:
            print("Error: --product required for publishing")
            return
        result = pipeline.run_publish(args.product, args.platforms)
        print(f"\n📤 Scheduled {len(result.get('scheduled_posts', []))} posts")
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
