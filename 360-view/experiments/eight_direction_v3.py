"""
8 Direction Pixel Character Experiment V3
Progressive generation: Uses previously generated images as references.
Generation order: S -> N -> E -> W -> SE -> SW -> NE -> NW
"""

import os
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from PIL import Image

from prompt import PromptConfig
from experiments.base import View360Experiment


class EightDirectionV3(View360Experiment):
    """
    Experiment that generates 8 directional views progressively.
    Uses previously generated images as additional references.
    
    Generation order and dependencies:
    1. S (South/Front) - uses only appearance image
    2. N (North/Back) - uses S as reference
    3. E (East/Right) - uses S as reference
    4. W (West/Left) - uses S as reference
    5. SE (Southeast) - uses S and E as references
    6. SW (Southwest) - uses S and W as references
    7. NE (Northeast) - uses S as reference
    8. NW (Northwest) - uses N as reference
    """
    
    # Direction-specific prompts with progressive context
    DIRECTION_PROMPTS = {
        'S': {
            'prompt': """Create a standing character, facing South (viewed from front, we see the front of the character).
The character maintains the same appearance as shown in the first reference image.
The character is in the center of the image.
The background is a simple gradient.
Refer to the second image for the exact facing direction and angle.
Refer to the first image for the character's appearance, style, colors, and details.""",
            'depends_on': None
        },
        
        'N': {
            'prompt': """Create a standing character, facing North (viewed from behind, we see the back of the character). 
The character maintains the same appearance as the character in the first reference image (appearance reference).
Use the second image (front view of the character) to understand the character's design and details.
Use the third image for the exact facing direction and angle (back view reference).
The character is in the center of the image.
The background is a simple gradient.""",
            'depends_on': 'S'
        },
        
        'E': {
            'prompt': """Create a standing character, facing East (looking right, showing right side profile).
The character maintains the same appearance as the character in the first reference image (appearance reference).
Use the second image (front view) to understand the character's details.
Use the third image for the exact facing direction and angle (right side reference).
The character is in the center of the image.
The background is a simple gradient.""",
            'depends_on': 'S'
        },
        
        'W': {
            'prompt': """Create a standing character, facing West (looking left, showing left side profile).
The character maintains the same appearance as the character in the first reference image (appearance reference).
Use the second image (front view) to understand the character's details.
Use the third image for the exact facing direction and angle (left side reference).
The character is in the center of the image.
The background is a simple gradient.""",
            'depends_on': 'S'
        },
        
        'SE': {
            'prompt': """Create a standing character, facing Southeast (we see the front-right at a three-quarter angle).
The character maintains the same appearance as the character in the first reference image (appearance reference).
Use the third image for base reference.
The character is in the center of the image.
The background is a simple gradient.""",
            'depends_on': ['S']
        },
        
        'SW': {
            'prompt': """Create a standing character, facing Southwest (we see the front-left at a three-quarter angle).
The character maintains the same appearance as the character in the first reference image (appearance reference).
Use the third image for base reference.
The character is in the center of the image.
The background is a simple gradient.""",
            'depends_on': ['S']
        },
        
        'NE': {
            'prompt': """Create a standing character, looking the rear of character with three quarter angle to the right.
The character maintains the same appearance as the character in the first reference image (appearance reference).
Use the third image for base reference.
The character is in the center of the image.
The background is a simple gradient.""",
            'depends_on': ['N']
        },
        
        'NW': {
            'prompt': """Create a standing character, looking the rear of character with three quarter angle to the left.
The character maintains the same appearance as the character in the first reference image (appearance reference).
Use the third image for base reference.
The character is in the center of the image.
The background is a simple gradient.""",
            'depends_on': ['N']
        }
    }
    
    # Generation order based on dependencies
    GENERATION_ORDER = ['S', 'N', 'E', 'W', 'SE', 'SW', 'NE', 'NW']
    
    def __init__(
        self,
        generator,
        output_dir: Path
    ):
        """
        Initialize 8-direction V3 experiment.
        
        Args:
            generator: GeminiImageGenerator instance
            output_dir: Directory to save outputs
        """
        self.generator = generator
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.directions = self.GENERATION_ORDER
    
    def run_experiment(
        self,
        config: PromptConfig,
        input_image_path: str,
        direction_images: Dict[str, str] = None,
        camera_style: str = "artistic"
    ) -> Dict[str, Any]:
        """
        Run 8-direction progressive generation experiment.
        
        Args:
            config: PromptConfig for the character
            input_image_path: Path to input image (appearance reference)
            direction_images: Optional dictionary mapping direction names to reference image paths.
                             If None, will automatically use {direction}.png from data directory
            camera_style: Camera style to use (default: artistic)
            
        Returns:
            Dictionary with experiment results and metadata
        """
        print(f"\n{'='*60}")
        print(f"Starting 8-Direction Experiment V3: {config.name}")
        print(f"Progressive generation with dependencies")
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
        
        print(f"\nGeneration order: {' -> '.join(valid_directions)}")
        print(f"Total directions: {len(valid_directions)}\n")
        
        # Save prompts to file
        prompts_file = self.output_dir / "prompts.txt"
        with open(prompts_file, 'w') as f:
            f.write(f"=== 8-Direction V3: Progressive Generation ===\n\n")
            f.write(f"=== Reference Images ===\n")
            f.write(f"Input Image (Appearance): {input_image_path}\n")
            f.write(f"Direction References:\n")
            for direction in valid_directions:
                f.write(f"  {direction}: {direction_images[direction]}\n")
            f.write(f"\n=== Generation Order and Dependencies ===\n\n")
            for direction in valid_directions:
                depends_on = self.DIRECTION_PROMPTS[direction]['depends_on']
                if depends_on is None:
                    f.write(f"{direction}: Base generation (no dependencies)\n")
                elif isinstance(depends_on, list):
                    f.write(f"{direction}: Depends on {', '.join(depends_on)}\n")
                else:
                    f.write(f"{direction}: Depends on {depends_on}\n")
            f.write(f"\n=== Direction-Specific Prompts ===\n\n")
            for direction in valid_directions:
                f.write(f"--- {direction} ---\n")
                f.write(f"{self.DIRECTION_PROMPTS[direction]['prompt']}\n\n")
        
        print(f"Prompts saved to: {prompts_file}")
        
        # Generate images progressively
        generated_images = {}
        generation_metadata = []
        
        start_time = time.time()
        
        for i, direction in enumerate(valid_directions):
            print(f"\n[{i+1}/{len(valid_directions)}] Generating direction: {direction}")
            
            # Check dependencies
            depends_on = self.DIRECTION_PROMPTS[direction]['depends_on']
            if depends_on is not None:
                if isinstance(depends_on, list):
                    deps = depends_on
                else:
                    deps = [depends_on]
                
                # Verify all dependencies are generated
                missing_deps = [d for d in deps if d not in generated_images]
                if missing_deps:
                    print(f"ERROR: Missing dependencies {missing_deps} for direction '{direction}'")
                    generation_metadata.append({
                        "direction": direction,
                        "error": f"Missing dependencies: {missing_deps}",
                        "timestamp": datetime.now().isoformat()
                    })
                    continue
                
                print(f"Dependencies: {', '.join(deps)}")
            
            # Load direction reference image
            direction_ref_path = direction_images[direction]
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
            
            # Get direction-specific prompt
            direction_prompt = self.DIRECTION_PROMPTS[direction]['prompt']
            
            # Prepare context images: input image + dependencies (if any) + direction reference
            context_images = [input_img]
            
            if depends_on is not None:
                if isinstance(depends_on, list):
                    for dep in depends_on:
                        context_images.append(generated_images[dep])
                else:
                    context_images.append(generated_images[depends_on])
            
            context_images.append(direction_img)
            
            print(f"Using {len(context_images)} context images (1 appearance + {len(context_images)-2} generated + 1 direction ref)")
            
            # Generate image
            gen_start_time = time.time()
            try:
                images = self.generator.generate_with_retry(
                    prompt=direction_prompt,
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
                
                # Store for future references
                generated_images[direction] = generated_image
                
                # Save metadata
                metadata_entry = {
                    "direction": direction,
                    "filename": image_filename,
                    "generation_time_seconds": generation_time,
                    "prompt": direction_prompt,
                    "context_images_used": len(context_images),
                    "input_reference": input_image_path,
                    "direction_reference": direction_ref_path,
                    "timestamp": datetime.now().isoformat()
                }
                
                if depends_on is not None:
                    if isinstance(depends_on, list):
                        metadata_entry["depends_on"] = depends_on
                    else:
                        metadata_entry["depends_on"] = [depends_on]
                
                generation_metadata.append(metadata_entry)
                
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
        print(f"8-Direction Experiment V3 Complete!")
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
        Save 8-direction V3 experiment metadata to JSON file.
        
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
            "experiment_type": "eight_direction_v3",
            "experiment_name": config.name,
            "description": "Progressive generation with dependencies between directions",
            "generation_order": self.GENERATION_ORDER,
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
