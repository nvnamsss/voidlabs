# 360-View Image Generation Experiment

Generate and evaluate 360-degree views of buildings using Google's Gemini API with iterative image generation.

## Features

- **6 Pre-configured Building Styles**: Modern skyscraper, Victorian mansion, Japanese temple, futuristic building, cottage, Art Deco tower
- **Iterative Generation**: Each angle uses previous images as context for consistency
- **Flexible Configuration**: Easy to add custom prompts and styles
- **Comprehensive Evaluation**: Automatic grid creation, animations, and metadata tracking
- **Multiple Camera Styles**: Architectural, cinematic, photographic, artistic

## Setup

1. **Install Dependencies**:
```bash
cd 360-view
pip install -r requirements.txt
```

2. **Configure API Key**:
```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your Gemini API key
# Get your key from: https://makersuite.google.com/app/apikey
nano .env
```

## Usage

### Basic Usage

Generate a 360-degree view using a pre-configured prompt:

```bash
python main.py modern_skyscraper --test-name skyscraper_01
```

### Available Pre-configured Prompts

- `modern_skyscraper` - Glass and steel contemporary building
- `victorian_mansion` - Ornate historic mansion
- `japanese_temple` - Traditional temple with curved roofs
- `futuristic_building` - Sci-fi organic architecture
- `cottage` - Cozy stone cottage with thatched roof
- `art_deco_tower` - 1920s geometric skyscraper

### Custom Prompts

Create a custom building description:

```bash
python main.py custom \
  --description "a gothic cathedral with flying buttresses and stained glass windows" \
  --style "medieval architecture, dramatic lighting" \
  --test-name gothic_cathedral_01
```

### Advanced Options

```bash
python main.py victorian_mansion \
  --test-name victorian_test_01 \
  --camera-style cinematic \
  --angles 0,30,60,90,120,150,180,210,240,270,300,330 \
  --max-context-images 5 \
  --reference-image building_ref.jpg
```

**Options**:
- `--test-name`: Name for this test run (default: prompt + timestamp)
- `--camera-style`: `architectural`, `cinematic`, `photographic`, `artistic`
- `--angles`: Comma-separated angles (default: 0,45,90,135,180,225,270,315)
- `--max-context-images`: Number of previous images to use for consistency (default: 3)
- `--reference-image`: Path to reference image in `data/` folder
- `--no-context`: Don't use previous images (each angle independent)
- `--model`: Gemini model to use (default: gemini-2.0-flash-exp)

## Output Structure

```
outputs/360-view/
└── test_name/
    ├── angle_000.png          # Generated images
    ├── angle_045.png
    ├── angle_090.png
    ├── ...
    ├── prompts.txt            # All prompts used
    ├── metadata.json          # Experiment configuration and results
    └── analysis.json          # Statistics and analysis
```

## Evaluation Utilities

After running an experiment, use the utilities to analyze results:

### Create Comparison Grid

```bash
python utils.py grid outputs/360-view/skyscraper_01
```

Creates `comparison_grid.png` showing all angles in a grid layout.

### Create Rotation Animation

```bash
python utils.py animate outputs/360-view/skyscraper_01
```

Creates `rotation_360.gif` animated rotation.

### Analyze Results

```bash
python utils.py analyze outputs/360-view/skyscraper_01
```

Displays statistics: success rate, generation times, etc.

### Compare Multiple Experiments

```bash
python utils.py compare \
  "outputs/360-view/test_01,outputs/360-view/test_02,outputs/360-view/test_03" \
  --output comparison.json
```

## Adding New Prompts

Edit `prompt.py` and add to `PROMPT_LIBRARY`:

```python
"my_building": PromptConfig(
    name="my_building",
    base_description="detailed description of your building",
    style_modifiers="style, setting, atmosphere",
    quality_terms="highly detailed, professional photography, 8k",
    negative_elements="things to avoid"
)
```

Then use it:

```bash
python main.py my_building --test-name my_test
```

## Best Practices

1. **Be Hyper-Specific**: Include architectural details, materials, colors
2. **Provide Context**: Describe the setting, time of day, atmosphere
3. **Use Context Images**: Enable `--max-context-images` for better consistency
4. **Iterate**: Start with default settings, then refine based on results
5. **Compare**: Run multiple tests with different settings to find what works best

## Tips for Better Results

- Start with 8 angles (45° increments) for faster testing
- Use `--max-context-images 3-5` for best consistency
- Try different camera styles for varied aesthetics
- Include lighting descriptions in style modifiers
- Reference successful prompts from `prompt.py` as templates

## Troubleshooting

**API Key Issues**:
```bash
# Verify your .env file
cat .env

# Or pass API key directly
python main.py modern_skyscraper --api-key YOUR_KEY
```

**Missing Images**:
- Check `metadata.json` for error messages
- Some angles may fail - this is tracked in analysis
- Retry with different prompts or settings

**Consistency Issues**:
- Increase `--max-context-images` to 5
- Use more specific architectural descriptions
- Try `--camera-style architectural` for consistent lighting

## Examples

### Quick Test
```bash
python main.py cottage --test-name cottage_quick
```

### High-Quality Architectural Photography
```bash
python main.py modern_skyscraper \
  --camera-style photographic \
  --test-name skyscraper_hq
```

### Fine-Grained Rotation (16 angles)
```bash
python main.py japanese_temple \
  --angles 0,22,45,67,90,112,135,157,180,202,225,247,270,292,315,337 \
  --test-name temple_detailed
```

### Custom Building with Reference
```bash
python main.py custom \
  --description "a steampunk clock tower with brass gears and copper pipes" \
  --style "Victorian industrial, steam punk aesthetic, warm lighting" \
  --reference-image clocktower_ref.jpg \
  --test-name steampunk_tower
```

## License

Part of VoidLabs experiments.
