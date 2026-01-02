"""
Image Understanding Experiment
Analyzes how Gemini perceives and describes images to help optimize prompts.
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime
import json

try:
    from dotenv import load_dotenv
    from google import genai
    from google.genai import types
except ImportError as e:
    print(f"Error: Missing required package - {e}")
    print("Please install dependencies: pip install google-genai python-dotenv")
    sys.exit(1)


def analyze_image(client, image_path: str, prompt: str = "Describe this image in detail.") -> str:
    """
    Analyze an image using Gemini and return the description.
    
    Args:
        client: Gemini client instance
        image_path: Path to the image file
        prompt: Custom prompt for analysis
        
    Returns:
        Text description from Gemini
    """
    print(f"\nAnalyzing: {image_path}")
    print(f"Prompt: {prompt}")
    print("-" * 60)
    
    # Read image file
    with open(image_path, 'rb') as f:
        image_bytes = f.read()
    
    # Create image part
    image_part = types.Part.from_bytes(
        data=image_bytes,
        mime_type='image/jpeg' if image_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
    )
    
    # Generate content
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=[prompt, image_part]
    )
    
    return response.text


def analyze_multiple_images(client, image_paths: list, prompt: str = "Describe these images and their relationship.") -> str:
    """
    Analyze multiple images together.
    
    Args:
        client: Gemini client instance
        image_paths: List of paths to image files
        prompt: Custom prompt for analysis
        
    Returns:
        Text description from Gemini
    """
    print(f"\nAnalyzing {len(image_paths)} images together:")
    for path in image_paths:
        print(f"  - {path}")
    print(f"Prompt: {prompt}")
    print("-" * 60)
    
    # Prepare contents list
    contents = [prompt]
    
    # Add all images
    for image_path in image_paths:
        with open(image_path, 'rb') as f:
            image_bytes = f.read()
        
        image_part = types.Part.from_bytes(
            data=image_bytes,
            mime_type='image/jpeg' if image_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
        )
        contents.append(image_part)
    
    # Generate content
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=contents
    )
    
    return response.text


def run_understanding_experiment(
    api_key: str,
    image_paths: list,
    prompts: list = None,
    output_dir: Path = None
):
    """
    Run comprehensive image understanding experiment.
    
    Args:
        api_key: Gemini API key
        image_paths: List of image paths to analyze
        prompts: List of prompts to test (uses defaults if None)
        output_dir: Directory to save results
    """
    # Initialize client
    client = genai.Client(api_key=api_key)
    
    # Default prompts if none provided
    if prompts is None:
        prompts = [
            "Describe this image in detail.",
            "What is the camera angle and perspective in this image?",
            "Describe the architectural style and features of the building in this image.",
            "What is the viewing angle (e.g., front view, side view, 45-degree angle) of this building?",
            "Describe the camera position relative to the subject in this image."
        ]
    
    # Create output directory if needed
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "model": "gemini-2.5-flash",
        "images": [],
        "multi_image_analysis": []
    }
    
    # Analyze each image individually with all prompts
    for image_path in image_paths:
        image_result = {
            "image_path": str(image_path),
            "analyses": []
        }
        
        print(f"\n{'='*60}")
        print(f"IMAGE: {image_path}")
        print(f"{'='*60}")
        
        for prompt in prompts:
            try:
                response_text = analyze_image(client, str(image_path), prompt)
                print(f"\nResponse:\n{response_text}\n")
                
                image_result["analyses"].append({
                    "prompt": prompt,
                    "response": response_text
                })
            except Exception as e:
                print(f"ERROR: {e}\n")
                image_result["analyses"].append({
                    "prompt": prompt,
                    "error": str(e)
                })
        
        results["images"].append(image_result)
    
    # Analyze multiple images together if more than one
    if len(image_paths) > 1:
        print(f"\n{'='*60}")
        print(f"MULTI-IMAGE ANALYSIS")
        print(f"{'='*60}")
        
        multi_prompts = [
            "Describe each of these images and explain their relationship.",
            "Compare the camera angles between these images.",
            "What are the differences in perspective between these images?",
            "If image 1 shows a building, and images 2-3 show different camera angles, describe each angle."
        ]
        
        for prompt in multi_prompts:
            try:
                response_text = analyze_multiple_images(client, [str(p) for p in image_paths], prompt)
                print(f"\nResponse:\n{response_text}\n")
                
                results["multi_image_analysis"].append({
                    "prompt": prompt,
                    "response": response_text
                })
            except Exception as e:
                print(f"ERROR: {e}\n")
                results["multi_image_analysis"].append({
                    "prompt": prompt,
                    "error": str(e)
                })
    
    # Save results to file
    if output_dir:
        results_file = output_dir / "understanding_results.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\n{'='*60}")
        print(f"Results saved to: {results_file}")
        print(f"{'='*60}")
    
    return results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Analyze how Gemini understands images to optimize prompts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example usage:
  # Analyze single image
  python image_understanding.py data/pantheon.jpg
  
  # Analyze multiple images
  python image_understanding.py data/pantheon.jpg data/45-degree-view.jpeg data/270-degree-view.jpeg
  
  # Use custom prompt
  python image_understanding.py data/pantheon.jpg --prompt "What is the camera angle?"
  
  # Save results to file
  python image_understanding.py data/*.jpeg --output understanding_test_01
        """
    )
    
    parser.add_argument(
        "images",
        nargs="+",
        help="Path(s) to image file(s) to analyze"
    )
    
    parser.add_argument(
        "--prompt",
        help="Custom prompt to use (can be repeated for multiple prompts)",
        action="append",
        default=None
    )
    
    parser.add_argument(
        "--output",
        help="Output directory name for results (in outputs/understanding/)",
        default=None
    )
    
    parser.add_argument(
        "--api-key",
        help="Gemini API key (default: from GEMINI_API_KEY env var)",
        default=None
    )
    
    args = parser.parse_args()
    
    # Load environment variables
    load_dotenv()
    
    # Get API key
    api_key = args.api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found!")
        print("Set it via environment variable or --api-key argument")
        sys.exit(1)
    
    # Resolve image paths
    image_paths = []
    for img_path in args.images:
        path = Path(img_path)
        if not path.is_absolute():
            # Try relative to current dir, then data folder
            if not path.exists():
                path = Path(__file__).parent.parent / "data" / img_path
        
        if path.exists():
            image_paths.append(path)
        else:
            print(f"WARNING: Image not found: {img_path}")
    
    if not image_paths:
        print("ERROR: No valid images found!")
        sys.exit(1)
    
    # Setup output directory
    output_dir = None
    if args.output:
        output_dir = Path(__file__).parent.parent / "outputs" / "understanding" / args.output
    
    # Run experiment
    try:
        run_understanding_experiment(
            api_key=api_key,
            image_paths=image_paths,
            prompts=args.prompt,
            output_dir=output_dir
        )
    except KeyboardInterrupt:
        print("\n\nExperiment interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nExperiment failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
