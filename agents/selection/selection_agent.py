"""
Product Selection Agent
Analyzes research data to recommend optimal products for e-commerce
"""

import os
import sys
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from models.llm_wrapper import ModelWrapper, Provider

@dataclass
class ProductRecommendation:
    """Single product recommendation"""
    name: str
    category: str
    target_audience: str
    estimated_margin: float
    competition_level: str  # low, medium, high
    trend_score: float
    risk_level: str  # low, medium, high
    reasoning: str
    score: float  # overall score 0-100
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "category": self.category,
            "target_audience": self.target_audience,
            "estimated_margin": self.estimated_margin,
            "competition_level": self.competition_level,
            "trend_score": self.trend_score,
            "risk_level": self.risk_level,
            "reasoning": self.reasoning,
            "score": self.score
        }

@dataclass
class SelectionResult:
    """Product selection output"""
    recommendations: List[ProductRecommendation]
    market_analysis: str
    risk_assessment: str
    pricing_strategy: str
    timestamp: str
    
    def to_dict(self) -> Dict:
        return {
            "recommendations": [r.to_dict() for r in self.recommendations],
            "market_analysis": self.market_analysis,
            "risk_assessment": self.risk_assessment,
            "pricing_strategy": self.pricing_strategy,
            "timestamp": self.timestamp
        }

class ProductSelectionAgent:
    """AI-powered product selection agent"""
    
    def __init__(self, output_dir: str = "./output"):
        self.llm = ModelWrapper()
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def select_products(
        self,
        research_data: Dict,
        criteria: Dict = None,
        top_n: int = 10
    ) -> SelectionResult:
        """
        Analyze research data and recommend products
        
        Args:
            research_data: Output from ResearchAgent
            criteria: Selection criteria (budget, margin, risk tolerance, etc.)
            top_n: Number of products to recommend
        """
        criteria = criteria or {
            "budget": "medium",  # low, medium, high
            "min_margin": 20,   # minimum margin %
            "risk_tolerance": "medium",  # low, medium, high
            "target_audience": "all"
        }
        
        print(f"📦 Analyzing products...")
        print(f"   Criteria: {criteria}")
        
        # Step 1: Analyze market data
        market_analysis = self._analyze_market(research_data)
        
        # Step 2: Score and rank products
        scored_products = self._score_products(research_data, criteria)
        
        # Step 3: Select top recommendations
        recommendations = self._select_top(scored_products, top_n)
        
        # Step 4: Risk assessment
        risk_assessment = self._assess_risk(recommendations)
        
        # Step 5: Pricing strategy
        pricing_strategy = self._generate_pricing_strategy(recommendations)
        
        result = SelectionResult(
            recommendations=recommendations,
            market_analysis=market_analysis,
            risk_assessment=risk_assessment,
            pricing_strategy=pricing_strategy,
            timestamp=datetime.now().isoformat()
        )
        
        # Save results
        self._save_results(result)
        
        return result
    
    def select_from_idea(
        self,
        idea: str,
        category: str = None,
        criteria: Dict = None
    ) -> SelectionResult:
        """
        Generate product recommendations from a simple idea
        
        Args:
            idea: Business idea or product concept
            category: Product category (optional)
            criteria: Selection criteria
        """
        # First, research the category
        from agents.research.research_agent import ResearchAgent
        
        research_agent = ResearchAgent(self.output_dir)
        research = research_agent.research(category or idea, depth="full")
        research_data = research.to_dict()
        
        # Then select products
        return self.select_products(research_data, criteria)
    
    def _analyze_market(self, research_data: Dict) -> str:
        """Analyze market from research data"""
        
        prompt = f"""基于以下市场调研数据，进行深度分析：

趋势：{json.dumps(research_data.get('trends', []), ensure_ascii=False)}
竞争对手：{json.dumps(research_data.get('competitors', []), ensure_ascii=False)}
痛点：{json.dumps(research_data.get('pain_points', []), ensure_ascii=False)}

请用中文生成300字的市场分析，包括：
1. 市场规模和增长潜力
2. 竞争格局分析
3. 消费者需求洞察
"""
        
        try:
            return self.llm.complete(prompt, provider=Provider.CLAUDE, temperature=0.5)
        except:
            return "市场分析：当前市场增长稳定，建议关注高热度趋势产品。"
    
    def _score_products(self, research_data: Dict, criteria: Dict) -> List[ProductRecommendation]:
        """Score products based on multiple factors"""
        
        # Generate potential products based on trends and pain points
        trends = research_data.get("trends", [])
        pain_points = research_data.get("pain_points", [])
        
        prompt = f"""基于以下趋势和痛点，生成潜在热销产品列表（10-20个）：

趋势：{json.dumps(trends, ensure_ascii=False)}
痛点：{json.dumps(pain_points, ensure_ascii=False)}
筛选标准：{json.dumps(criteria, ensure_ascii=False)}

请为每个产品给出：
- name: 产品名称
- category: 所属品类
- target_audience: 目标受众
- estimated_margin: 预估利润率 (%)
- competition_level: 竞争程度 (low/medium/high)
- trend_score: 趋势热度 (1-10)
- risk_level: 风险等级 (low/medium/high)
- reasoning: 推荐理由

返回JSON数组格式。
"""
        
        try:
            result = self.llm.complete(prompt, provider=Provider.MOONSHOT, temperature=0.7)
            
            # Parse JSON
            if "[" in result:
                products_data = json.loads(result)
                return [self._parse_product(p) for p in products_data]
        except Exception as e:
            print(f"Warning: LLM parsing failed: {e}")
        
        # Fallback: generate sample products
        return self._generate_sample_products()
    
    def _parse_product(self, data: Dict) -> ProductRecommendation:
        """Parse product from LLM output"""
        
        # Calculate overall score
        trend_score = data.get("trend_score", 5)
        
        # Invert competition and risk (lower is better)
        competition_map = {"low": 10, "medium": 5, "high": 2}
        risk_map = {"low": 10, "medium": 5, "high": 2}
        
        competition_score = competition_map.get(data.get("competition_level", "medium"), 5)
        risk_score = risk_map.get(data.get("risk_level", "medium"), 5)
        
        # Weighted score
        score = (trend_score * 0.4 + competition_score * 0.3 + risk_score * 0.3) * 10
        
        return ProductRecommendation(
            name=data.get("name", "未知产品"),
            category=data.get("category", "通用"),
            target_audience=data.get("target_audience", "大众"),
            estimated_margin=data.get("estimated_margin", 30),
            competition_level=data.get("competition_level", "medium"),
            trend_score=trend_score,
            risk_level=data.get("risk_level", "medium"),
            reasoning=data.get("reasoning", "基于市场分析推荐"),
            score=score
        )
    
    def _generate_sample_products(self) -> List[ProductRecommendation]:
        """Generate sample products for testing"""
        
        return [
            ProductRecommendation(
                name="智能便携按摩仪",
                category="健康个护",
                target_audience="上班族人",
                estimated_margin=35,
                competition_level="medium",
                trend_score=8,
                risk_level="low",
                reasoning="健康养生趋势+痛点解决",
                score=82
            ),
            ProductRecommendation(
                name="AI智能学习机",
                category="教育硬件",
                target_audience="家长+儿童",
                estimated_margin=40,
                competition_level="high",
                trend_score=9,
                risk_level="medium",
                reasoning="AI趋势+教育刚需",
                score=78
            ),
            ProductRecommendation(
                name="多功能收纳神器",
                category="家居用品",
                target_audience="都市白领",
                estimated_margin=45,
                competition_level="low",
                trend_score=6,
                risk_level="low",
                reasoning="解决收纳痛点+低竞争",
                score=85
            ),
        ]
    
    def _select_top(self, products: List[ProductRecommendation], top_n: int) -> List[ProductRecommendation]:
        """Select top N products by score"""
        
        sorted_products = sorted(products, key=lambda x: x.score, reverse=True)
        return sorted_products[:top_n]
    
    def _assess_risk(self, recommendations: List[ProductRecommendation]) -> str:
        """Generate risk assessment"""
        
        products_json = json.dumps([r.to_dict() for r in recommendations], ensure_ascii=False)
        
        prompt = f"""基于以下产品推荐，进行风险评估：

{products_json}

请用中文给出：
1. 整体风险等级（低/中/高）
2. 主要风险点
3. 风险缓解建议
"""
        
        try:
            return self.llm.complete(prompt, provider=Provider.ANTHROPIC, temperature=0.5)
        except:
            return "风险评估：整体风险中等，建议关注库存和供应链风险。"
    
    def _generate_pricing_strategy(self, recommendations: List[ProductRecommendation]) -> str:
        """Generate pricing strategy"""
        
        products_json = json.dumps([r.to_dict() for r in recommendations], ensure_ascii=False)
        
        prompt = f"""基于以下推荐产品，制定定价策略：

{products_json}

请给出：
1. 建议定价区间
2. 定价策略（渗透定价/撇脂定价/竞争定价）
3. 促销策略建议
"""
        
        try:
            return self.llm.complete(prompt, provider=Provider.MINIMAX, temperature=0.5)
        except:
            return "定价策略：建议中等价位起步，根据市场反馈调整。"
    
    def _save_results(self, result: SelectionResult):
        """Save selection results"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"selection_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)
        
        print(f"\n📁 Results saved to: {filepath}")
        
        # Also save latest
        latest_path = os.path.join(self.output_dir, "selection_latest.json")
        with open(latest_path, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)


def main():
    """CLI for product selection agent"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Product Selection Agent")
    parser.add_argument("--idea", help="Product idea or category")
    parser.add_argument("--research", help="Path to research data JSON")
    parser.add_argument("--top-n", type=int, default=10)
    parser.add_argument("--output", default="./output")
    parser.add_argument("--criteria", type=json.loads, default={})
    
    args = parser.parse_args()
    
    agent = ProductSelectionAgent(output_dir=args.output)
    
    if args.research:
        with open(args.research, "r", encoding="utf-8") as f:
            research_data = json.load(f)
        result = agent.select_products(research_data, args.criteria, args.top_n)
    elif args.idea:
        result = agent.select_from_idea(args.idea, criteria=args.criteria)
    else:
        print("Please provide --idea or --research")
        return
    
    print("\n" + "="*50)
    print("📦 TOP RECOMMENDATIONS")
    print("="*50)
    for i, rec in enumerate(result.recommendations[:5], 1):
        print(f"\n{i}. {rec.name}")
        print(f"   评分: {rec.score:.1f}/100 | 利润率: {rec.estimated_margin}%")
        print(f"   理由: {rec.reasoning}")


if __name__ == "__main__":
    main()
