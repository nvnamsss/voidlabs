"""
Utility functions for evaluating and visualizing 360-view experiments.
"""

import json
from pathlib import Path
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
import math


def create_comparison_grid(
    output_dir: Path,
    angles: Optional[List[int]] = None,
    grid_file: str = "comparison_grid.png",
    images_per_row: int = 4,
    cell_size: Tuple[int, int] = (512, 512),
    add_labels: bool = True
) -> Optional[Path]:
    """
    Create a comparison grid of all generated angles.
    
    Args:
        output_dir: Directory containing generated images
        angles: List of angles (default: 8 standard angles)
        grid_file: Output filename for the grid
        images_per_row: Number of images per row
        cell_size: Size to resize each image to
        add_labels: Whether to add angle labels
        
    Returns:
        Path to created grid image, or None if failed
    """
    if angles is None:
        angles = [0, 45, 90, 135, 180, 225, 270, 315]
    
    # Load images
    images = []
    for angle in angles:
        image_path = output_dir / f"angle_{angle:03d}.png"
        if image_path.exists():
            try:
                img = Image.open(image_path)
                img = img.resize(cell_size, Image.Resampling.LANCZOS)
                images.append((angle, img))
            except Exception as e:
                print(f"Warning: Could not load {image_path}: {e}")
        else:
            print(f"Warning: Missing image for angle {angle}°")
    
    if not images:
        print("Error: No images found to create grid")
        return None
    
    # Calculate grid dimensions
    num_images = len(images)
    num_rows = math.ceil(num_images / images_per_row)
    
    # Create blank canvas
    label_height = 40 if add_labels else 0
    grid_width = cell_size[0] * images_per_row
    grid_height = (cell_size[1] + label_height) * num_rows
    
    grid = Image.new('RGB', (grid_width, grid_height), color='white')
    draw = ImageDraw.Draw(grid) if add_labels else None
    
    # Try to load a font
    font = None
    if add_labels:
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        except:
            try:
                font = ImageFont.truetype("arial.ttf", 24)
            except:
                font = ImageFont.load_default()
    
    # Place images in grid
    for idx, (angle, img) in enumerate(images):
        row = idx // images_per_row
        col = idx % images_per_row
        
        x = col * cell_size[0]
        y = row * (cell_size[1] + label_height)
        
        # Paste image
        grid.paste(img, (x, y))
        
        # Add label
        if add_labels and draw:
            label = f"{angle}°"
            text_y = y + cell_size[1] + 5
            
            # Center text
            bbox = draw.textbbox((0, 0), label, font=font)
            text_width = bbox[2] - bbox[0]
            text_x = x + (cell_size[0] - text_width) // 2
            
            draw.text((text_x, text_y), label, fill='black', font=font)
    
    # Save grid
    grid_path = output_dir / grid_file
    grid.save(grid_path, quality=95)
    print(f"Comparison grid saved to: {grid_path}")
    
    return grid_path


def create_rotation_animation(
    output_dir: Path,
    angles: Optional[List[int]] = None,
    gif_file: str = "rotation_360.gif",
    duration: int = 500,
    loop: int = 0
) -> Optional[Path]:
    """
    Create an animated GIF showing the 360-degree rotation.
    
    Args:
        output_dir: Directory containing generated images
        angles: List of angles in order
        gif_file: Output filename for the GIF
        duration: Duration of each frame in milliseconds
        loop: Number of loops (0 = infinite)
        
    Returns:
        Path to created GIF, or None if failed
    """
    if angles is None:
        angles = [0, 45, 90, 135, 180, 225, 270, 315]
    
    # Load images in order
    images = []
    for angle in angles:
        image_path = output_dir / f"angle_{angle:03d}.png"
        if image_path.exists():
            try:
                img = Image.open(image_path)
                images.append(img)
            except Exception as e:
                print(f"Warning: Could not load {image_path}: {e}")
        else:
            print(f"Warning: Missing image for angle {angle}°")
    
    if len(images) < 2:
        print("Error: Need at least 2 images to create animation")
        return None
    
    # Add reverse sequence for smooth looping
    images_loop = images + images[-2:0:-1]
    
    # Save as GIF
    gif_path = output_dir / gif_file
    images_loop[0].save(
        gif_path,
        save_all=True,
        append_images=images_loop[1:],
        duration=duration,
        loop=loop,
        optimize=True
    )
    
    print(f"Rotation animation saved to: {gif_path}")
    return gif_path


def analyze_experiment(output_dir: Path) -> dict:
    """
    Analyze experiment results and generate statistics.
    
    Args:
        output_dir: Directory containing experiment outputs
        
    Returns:
        Dictionary with analysis results
    """
    metadata_file = output_dir / "metadata.json"
    
    if not metadata_file.exists():
        print(f"Error: metadata.json not found in {output_dir}")
        return {}
    
    # Load metadata
    with open(metadata_file, 'r') as f:
        metadata = json.load(f)
    
    # Calculate statistics
    generations = metadata.get("generations", [])
    successful = [g for g in generations if "error" not in g]
    failed = [g for g in generations if "error" in g]
    
    if successful:
        avg_time = sum(g["generation_time_seconds"] for g in successful) / len(successful)
        total_time = sum(g["generation_time_seconds"] for g in successful)
    else:
        avg_time = 0
        total_time = 0
    
    analysis = {
        "experiment_name": metadata.get("experiment_name", "Unknown"),
        "timestamp": metadata.get("timestamp", "Unknown"),
        "total_angles": len(generations),
        "successful_generations": len(successful),
        "failed_generations": len(failed),
        "success_rate": f"{len(successful)/len(generations)*100:.1f}%" if generations else "0%",
        "average_generation_time": f"{avg_time:.2f}s",
        "total_generation_time": f"{total_time:.2f}s",
        "model_used": metadata.get("model", "Unknown"),
        "camera_style": metadata.get("camera_style", "Unknown"),
        "used_context_images": metadata.get("use_previous_images", False),
        "max_context_images": metadata.get("max_context_images", 0)
    }
    
    # Print analysis
    print(f"\n{'='*60}")
    print(f"Experiment Analysis: {analysis['experiment_name']}")
    print(f"{'='*60}")
    print(f"Timestamp: {analysis['timestamp']}")
    print(f"Success Rate: {analysis['successful_generations']}/{analysis['total_angles']} ({analysis['success_rate']})")
    print(f"Average Generation Time: {analysis['average_generation_time']}")
    print(f"Total Generation Time: {analysis['total_generation_time']}")
    print(f"Model: {analysis['model_used']}")
    print(f"Camera Style: {analysis['camera_style']}")
    print(f"Context Images: {analysis['used_context_images']} (max: {analysis['max_context_images']})")
    
    if failed:
        print(f"\nFailed Angles:")
        for g in failed:
            print(f"  - {g['angle']}°: {g.get('error', 'Unknown error')}")
    
    print(f"{'='*60}\n")
    
    # Save analysis
    analysis_file = output_dir / "analysis.json"
    with open(analysis_file, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"Analysis saved to: {analysis_file}")
    
    return analysis


def compare_experiments(
    experiment_dirs: List[Path],
    output_file: Optional[Path] = None
) -> dict:
    """
    Compare multiple experiments side by side.
    
    Args:
        experiment_dirs: List of experiment directories to compare
        output_file: Optional file to save comparison results
        
    Returns:
        Dictionary with comparison data
    """
    comparisons = []
    
    for exp_dir in experiment_dirs:
        metadata_file = exp_dir / "metadata.json"
        
        if not metadata_file.exists():
            print(f"Warning: Skipping {exp_dir.name} - no metadata found")
            continue
        
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        generations = metadata.get("generations", [])
        successful = [g for g in generations if "error" not in g]
        
        avg_time = (sum(g["generation_time_seconds"] for g in successful) / len(successful)
                   if successful else 0)
        
        comparisons.append({
            "name": exp_dir.name,
            "experiment_name": metadata.get("experiment_name", "Unknown"),
            "timestamp": metadata.get("timestamp", "Unknown"),
            "success_rate": f"{len(successful)/len(generations)*100:.1f}%" if generations else "0%",
            "avg_time": f"{avg_time:.2f}s",
            "model": metadata.get("model", "Unknown"),
            "camera_style": metadata.get("camera_style", "Unknown"),
            "total_images": len(successful)
        })
    
    # Print comparison table
    print(f"\n{'='*80}")
    print("Experiment Comparison")
    print(f"{'='*80}")
    print(f"{'Name':<25} {'Success Rate':<15} {'Avg Time':<12} {'Images':<10} {'Model':<20}")
    print(f"{'-'*80}")
    
    for comp in comparisons:
        print(f"{comp['name']:<25} {comp['success_rate']:<15} {comp['avg_time']:<12} "
              f"{comp['total_images']:<10} {comp['model']:<20}")
    
    print(f"{'='*80}\n")
    
    # Save comparison
    if output_file:
        with open(output_file, 'w') as f:
            json.dump(comparisons, f, indent=2)
        print(f"Comparison saved to: {output_file}")
    
    return {"comparisons": comparisons}


def main():
    """Standalone utility for post-processing experiments."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Utility for evaluating 360-view experiments"
    )
    
    parser.add_argument(
        "command",
        choices=["grid", "animate", "analyze", "compare"],
        help="Command to run"
    )
    
    parser.add_argument(
        "experiment_dir",
        help="Path to experiment directory (or comma-separated list for 'compare')"
    )
    
    parser.add_argument(
        "--output",
        help="Output file name (optional)",
        default=None
    )
    
    args = parser.parse_args()
    
    if args.command == "compare":
        # Handle multiple directories
        dirs = [Path(d.strip()) for d in args.experiment_dir.split(",")]
        output_file = Path(args.output) if args.output else None
        compare_experiments(dirs, output_file)
    else:
        # Single directory commands
        exp_dir = Path(args.experiment_dir)
        
        if not exp_dir.exists():
            print(f"Error: Directory not found: {exp_dir}")
            return
        
        if args.command == "grid":
            create_comparison_grid(exp_dir, grid_file=args.output or "comparison_grid.png")
        elif args.command == "animate":
            create_rotation_animation(exp_dir, gif_file=args.output or "rotation_360.gif")
        elif args.command == "analyze":
            analyze_experiment(exp_dir)


if __name__ == "__main__":
    main()
