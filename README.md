# ShopFlow

AI-powered pipeline for e-commerce product research, selection, content generation, and publishing.

## Features

- 🔍 **Market Research** - Trend analysis, competitor research, consumer insights
- 📦 **Product Selection** - AI-powered product recommendations with scoring
- 🎬 **Content Generation** - Video scripts, product copy, social posts
- 📤 **Publishing** - Content scheduling and multi-platform posting

## Supported AI Providers

| Provider | Model | Best For |
|----------|-------|----------|
| MiniMax | M2.5 | Chinese content, native output |
| Moonshot | Kimi K2.5 | Long context, reasoning |
| Qwen | 3.5 | Chinese, fast local |
| Ollama | Llama3.2, Qwen2.5 | Local, privacy |
| OpenAI | GPT-4o | General tasks |
| Anthropic | Claude 4 | Complex reasoning |
| Google | Gemini 2.0 | Multimodal |

## Installation

```bash
git clone https://github.com/MattSureham/ShopFlow.git
cd ShopFlow
pip install -r requirements.txt
```

## Configuration

Copy `config/env.example` to `config/.env` and add your API keys:

```env
# MiniMax
MINIMAX_API_KEY=your-key
MINIMAX_CN_API_KEY=your-key

# Moonshot
MOONSHOT_API_KEY=your-key

# Qwen
QWEN_API_KEY=your-key

# Other providers
OPENAI_API_KEY=your-key
ANTHROPIC_API_KEY=your-key
GOOGLE_API_KEY=your-key

# Local (Ollama)
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://localhost:11434
```

## Quick Start

```bash
# Run full pipeline
python pipeline.py --category "美妆"

# Run research only
python pipeline.py --research --category "3C配件"

# Generate content for a product
python pipeline.py --content --product '{"name": "智能按摩仪"}'
```

## Architecture

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌────────────┐
│  RESEARCH   │───▶│ PRODUCT      │───▶│  CONTENT    │───▶│  PUBLISH   │
│             │    │ SELECTION    │    │ GENERATION  │    │            │
└─────────────┘    └──────────────┘    └─────────────┘    └────────────┘
```

## Pipeline Stages

### 1. Research
- Market trend analysis
- Competitor research
- Consumer pain point extraction
- Opportunity identification

### 2. Product Selection
- AI-powered product scoring
- Profit margin analysis
- Risk assessment
- Recommendation generation

### 3. Content Generation
- Video scripts
- Product copy
- Social media posts
- SEO keywords
- A/B variants

### 4. Publishing
- Multi-platform scheduling
- Optimal posting time calculation
- Performance prediction

## Python API

```python
from pipeline import ECommercePipeline

pipeline = ECommercePipeline()

# Full pipeline
results = pipeline.run_full("美妆", platforms=["tiktok", "xiaohongshu"])

# Individual stages
research = pipeline.run_research("3C配件", depth="full")
selection = pipeline.run_selection(research)
content = pipeline.run_content(selection["recommendations"][0])
```

## CLI Options

```
--category, -c     Product category to research
--full, -f         Run full pipeline
--research         Run research only
--selection        Run product selection
--content          Run content generation
--publish          Run publishing
--platforms        Target platforms (tiktok, xiaohongshu, taobao, jd)
--depth            Research depth (quick, full, deep)
--criteria         Selection criteria JSON
--output           Output directory
```

## Project Structure

```
ShopFlow/
├── agents/
│   ├── research/          # Market research agent
│   ├── selection/        # Product selection agent
│   ├── content/          # Content generation agent
│   └── publish/          # Publishing agent
├── config/               # Configuration
├── models/               # LLM wrapper
├── scripts/              # Utility scripts
├── output/               # Generated content
├── pipeline.py           # Main entry point
└── README.md
```

## License

MIT

## Author

Matt / Matilda
