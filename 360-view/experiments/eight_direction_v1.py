"""
8 Direction Pixel Object Experiment V1
Generates 8 directional views of an object by combining appearance with direction references.
"""

import os
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
from PIL import Image

from prompt import PromptConfig
from experiments.base import View360Experiment

PROMPT_NORTH = """
A pixel art necromancer character is standing, facing North (we see the back of the character). 
The character has a dark cloak, glowing eyes, and is holding a staff topped with a skull. 
The background is a simple gradient. 
Refer the second image for its facing direction. 
Refer the first image for its appearance.
"""

PROMPT_EAST = """
A pixel art necromancer character is standing, facing East (looking right).
The character has a dark cloak, glowing eyes, and is holding a staff topped with a skull.
The background is a simple gradient.
Refer the second image for its facing direction.
Refer the first image for its appearance.
"""

PROMPT_SOUTH = """
A pixel art necromancer character is standing, facing South (we see the front of the character).
The character has a dark cloak, glowing eyes, and is holding a staff topped with a skull.
The background is a simple gradient.
Refer the second image for its facing direction.
Refer the first image for its appearance.
"""

PROMPT_WEST = """
A pixel art necromancer character is standing, facing West (looking left).
The character has a dark cloak, glowing eyes, and is holding a staff topped with a skull.
The background is a simple gradient.
Refer the second image for its facing direction.
Refer the first image for its appearance.
"""



class EightDirectionV1(View360Experiment):
    """
    Experiment that generates 8 directional views of an object.
    Takes an input image (appearance) and direction reference images,
    generates new views matching each direction while preserving appearance.
    """
    
    def __init__(
        self,
        generator,
        output_dir: Path,
        directions: List[str] = None
    ):
        """
        Initialize 8-direction experiment.
        
        Args:
            generator: GeminiImageGenerator instance
            output_dir: Directory to save outputs
            directions: List of direction names (default: 8 cardinal directions)
        """
        # Don't call parent __init__ since we're using directions instead of angles
        self.generator = generator
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Default 8 directions: N, NE, E, SE, S, SW, W, NW
        if directions is None:
            self.directions = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
        else:
            self.directions = directions
    
    def run_experiment(
        self,
        config: PromptConfig,
        input_image_path: str,
        direction_images: Dict[str, str] = None,
        camera_style: str = "architectural"
    ) -> Dict[str, Any]:
        """
        Run 8-direction generation experiment.
        
        Args:
            config: PromptConfig for the object/building
            input_image_path: Path to input image (appearance reference)
            direction_images: Optional dictionary mapping direction names to reference image paths.
                             If None, will automatically use {direction}.png from data directory
                             e.g., data/N.png, data/E.png, etc.
            camera_style: Camera style to use
            
        Returns:
            Dictionary with experiment results and metadata
        """
        print(f"\n{'='*60}")
        print(f"Starting 8-Direction Experiment V1: {config.name}")
        print(f"{'='*60}\n")
        
        # Validate input image exists
        if not os.path.exists(input_image_path):
            raise FileNotFoundError(f"Input image not found: {input_image_path}")
        
        # Load input image
        try:
            input_img = Image.open(input_image_path)
            print(f"Loaded input image: {input_image_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to load input image: {e}")
        
        # Auto-load direction images from data directory if not provided
        if direction_images is None:
            data_dir = Path(__file__).parent.parent.parent / "data"
            direction_images = {}
            for direction in self.directions:
                direction_file = data_dir / f"{direction}.png"
                if direction_file.exists():
                    direction_images[direction] = str(direction_file)
                    print(f"Found direction reference: {direction} -> {direction_file.name}")
                else:
                    print(f"WARNING: Direction reference not found: {direction_file}")
            
            if not direction_images:
                raise FileNotFoundError(f"No direction reference images found in {data_dir}")
        
        # Validate direction images
        valid_directions = []
        for direction in self.directions:
            if direction not in direction_images:
                print(f"WARNING: No direction reference for '{direction}', skipping...")
                continue
            
            direction_path = direction_images[direction]
            if not os.path.exists(direction_path):
                print(f"WARNING: Direction image not found: {direction_path}, skipping '{direction}'...")
                continue
            
            valid_directions.append(direction)
        
        if not valid_directions:
            raise ValueError("No valid direction images available!")
        
        print(f"Generating {len(valid_directions)} directions: {valid_directions}\n")
        
        # Create prompt for direction-based generation
        simple_prompt = """A pixel necromancer character is standing. The character is facing the direction indicated by the second image. Keep the appearancce from the first image, do not mix it with second image."""
        
        # Save prompt to file
        prompts_file = self.output_dir / "prompts.txt"
        with open(prompts_file, 'w') as f:
            f.write(f"=== Reference Images ===\n")
            f.write(f"Input Image (Appearance): {input_image_path}\n")
            f.write(f"Direction References:\n")
            for direction in valid_directions:
                f.write(f"  {direction}: {direction_images[direction]}\n")
            f.write(f"\n=== Generation Prompt ===\n")
            f.write(f"{simple_prompt}\n\n")
        
        print(f"Prompts saved to: {prompts_file}")
        
        # Generate images for each direction
        generated_images = {}
        generation_metadata = []
        
        start_time = time.time()
        
        for i, direction in enumerate(valid_directions):
            print(f"\n[{i+1}/{len(valid_directions)}] Generating direction: {direction}")
            
            # Load direction reference image
            direction_ref_path = direction_images[direction]
            # Convert relative path to absolute
            if not Path(direction_ref_path).is_absolute():
                direction_ref_path = str(Path(__file__).parent.parent.parent / direction_ref_path)
            
            try:
                direction_img = Image.open(direction_ref_path)
                print(f"Loaded direction reference: {direction_ref_path}")
            except Exception as e:
                print(f"ERROR: Failed to load direction image for '{direction}': {e}")
                generation_metadata.append({
                    "direction": direction,
                    "error": f"Failed to load direction image: {e}",
                    "timestamp": datetime.now().isoformat()
                })
                continue
            
            print(f"Prompt: {simple_prompt}")
            
            # Prepare context images: input image + direction reference
            context_images = [input_img, direction_img]
            
            print(f"Using {len(context_images)} context images (1 input + 1 direction)")
            
            # Generate image
            gen_start_time = time.time()
            try:
                images = self.generator.generate_with_retry(
                    prompt=simple_prompt,
                    reference_images=context_images,
                    num_images=1
                )
                
                if not images:
                    print(f"ERROR: No image generated for direction '{direction}'")
                    generation_metadata.append({
                        "direction": direction,
                        "error": "No image generated",
                        "timestamp": datetime.now().isoformat()
                    })
                    continue
                
                generated_image = images[0]
                generation_time = time.time() - gen_start_time
                
                # Save image
                image_filename = f"direction_{direction}.png"
                image_path = self.output_dir / image_filename
                generated_image.save(image_path, quality=95)
                
                print(f"✓ Saved: {image_filename} ({generation_time:.2f}s)")
                
                # Store for results
                generated_images[direction] = generated_image
                
                # Save metadata
                generation_metadata.append({
                    "direction": direction,
                    "filename": image_filename,
                    "generation_time_seconds": generation_time,
                    "prompt": simple_prompt,
                    "context_images_used": len(context_images),
                    "input_reference": input_image_path,
                    "direction_reference": direction_ref_path,
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                print(f"ERROR generating direction '{direction}': {e}")
                generation_metadata.append({
                    "direction": direction,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                })
        
        total_time = time.time() - start_time
        
        # Save experiment metadata
        metadata = self._save_direction_metadata(
            config=config,
            camera_style=camera_style,
            input_image_path=input_image_path,
            direction_images=direction_images,
            generated_images=generated_images,
            generation_metadata=generation_metadata,
            directions_generated=valid_directions,
            total_time=total_time
        )
        
        print(f"\n{'='*60}")
        print(f"8-Direction Experiment V1 Complete!")
        print(f"Generated: {len(generated_images)}/{len(valid_directions)} images")
        print(f"Total time: {total_time:.2f}s")
        print(f"Output directory: {self.output_dir}")
        print(f"Metadata saved to: {self.output_dir / 'metadata.json'}")
        print(f"{'='*60}\n")
        
        return metadata
    
    def _save_direction_metadata(
        self,
        config: PromptConfig,
        camera_style: str,
        input_image_path: str,
        direction_images: Dict[str, str],
        generated_images: Dict[str, Image.Image],
        generation_metadata: List[Dict[str, Any]],
        directions_generated: List[str],
        total_time: float
    ) -> Dict[str, Any]:
        """
        Save 8-direction experiment metadata to JSON file.
        
        Args:
            config: PromptConfig used
            camera_style: Camera style used
            input_image_path: Path to input image
            direction_images: Dictionary of direction references
            generated_images: Dictionary of generated images
            generation_metadata: List of generation metadata entries
            directions_generated: List of directions generated
            total_time: Total experiment time
            
        Returns:
            Metadata dictionary
        """
        import json
        
        metadata = {
            "experiment_type": "eight_direction_v1",
            "experiment_name": config.name,
            "timestamp": datetime.now().isoformat(),
            "config": config.to_dict(),
            "camera_style": camera_style,
            "directions": directions_generated,
            "input_reference": input_image_path,
            "direction_references": {d: direction_images[d] for d in directions_generated},
            "model": self.generator.model_name,
            "generations": generation_metadata,
            "total_images_generated": len(generated_images),
            "total_time_seconds": total_time,
            "success_rate": f"{len(generated_images)/len(directions_generated)*100:.1f}%" if directions_generated else "0%"
        }
        
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return metadata
