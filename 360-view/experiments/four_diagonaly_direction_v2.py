"""
4 Diagonal Direction Pixel Character Experiment V2
Generates 4 diagonal directional views of a pixel character using progressive generation.
First generates N and S views, then uses them as additional references for NE, NW, SE, SW.
"""

import os
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
from PIL import Image

from prompt import PromptConfig
from experiments.base import View360Experiment


class FourDiagonalDirectionV2(View360Experiment):
    """
    Experiment that generates 4 diagonal directional views of a pixel character.
    Uses progressive generation: N->NE/NW, S->SE/SW
    """
    
    # Direction-specific prompts
    DIRECTION_PROMPTS = {
        'N': """A character is standing, facing North (viewed from behind, we see the back of the character).
The character maintains the same appearance as shown in the first reference image.
The character is in the center of the image.
The background is a simple gradient.
Refer to the second image for the exact facing direction and angle.
Refer to the first image for the character's appearance, style, colors, and details.""",
        
        'S': """A character is standing, facing South (viewed from front, we see the front of the character).
The character maintains the same appearance as shown in the first reference image.
The character is in the center of the image.
The background is a simple gradient.
Refer to the second image for the exact facing direction and angle.
Refer to the first image for the character's appearance, style, colors, and details.""",
        
        'NE': """A character is standing, facing Northeast (we see the back-right at a three-quarter angle).
The character maintains the same appearance as shown in the first reference image.
The character maintains the same pose and angle blend between the second image (North back view) and third image (reference direction).
The character is in the center of the image.
The background is a simple gradient.
Refer to the third image for the exact facing direction and angle.
Refer to the first image for the character's appearance, style, colors, and details.
Refer to the second image for the North-facing pose to help blend toward the Northeast angle.""",
        
        'NW': """A character is standing, facing Northwest (we see the back-left at a three-quarter angle).
The character maintains the same appearance as shown in the first reference image.
The character maintains the same pose and angle blend between the second image (North back view) and third image (reference direction).
The character is in the center of the image.
The background is a simple gradient.
Refer to the third image for the exact facing direction and angle.
Refer to the first image for the character's appearance, style, colors, and details.
Refer to the second image for the North-facing pose to help blend toward the Northwest angle.""",
        
        'SE': """A character is standing, facing Southeast (we see the front-right at a three-quarter angle).
The character maintains the same appearance as shown in the first reference image.
The character maintains the same pose and angle blend between the second image (South front view) and third image (reference direction).
The character is in the center of the image.
The background is a simple gradient.
Refer to the third image for the exact facing direction and angle.
Refer to the first image for the character's appearance, style, colors, and details.
Refer to the second image for the South-facing pose to help blend toward the Southeast angle.""",
        
        'SW': """A character is standing, facing Southwest (we see the front-left at a three-quarter angle).
The character maintains the same appearance as shown in the first reference image.
The character maintains the same pose and angle blend between the second image (South front view) and third image (reference direction).
The character is in the center of the image.
The background is a simple gradient.
Refer to the third image for the exact facing direction and angle.
Refer to the first image for the character's appearance, style, colors, and details.
Refer to the second image for the South-facing pose to help blend toward the Southwest angle."""
    }
    
    def __init__(
        self,
        generator,
        output_dir: Path
    ):
        """
        Initialize 4-diagonal-direction V2 experiment.
        
        Args:
            generator: GeminiImageGenerator instance
            output_dir: Directory to save outputs
        """
        self.generator = generator
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generation order: First N and S, then diagonals
        self.cardinal_directions = ['N', 'S']
        self.diagonal_directions = ['NE', 'NW', 'SE', 'SW']
        self.all_directions = self.cardinal_directions + self.diagonal_directions
    
    def run_experiment(
        self,
        config: PromptConfig,
        input_image_path: str,
        direction_images: Dict[str, str] = None,
        camera_style: str = "artistic"
    ) -> Dict[str, Any]:
        """
        Run 4-diagonal-direction V2 generation experiment with progressive generation.
        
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
        print(f"Starting 4-Diagonal-Direction Experiment V2: {config.name}")
        print(f"Progressive Generation: N/S first, then diagonals")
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
            for direction in self.all_directions:
                direction_file = data_dir / f"{direction}.png"
                if direction_file.exists():
                    direction_images[direction] = str(direction_file)
                    print(f"Found direction reference: {direction} -> {direction_file.name}")
                else:
                    print(f"WARNING: Direction reference not found: {direction_file}")
            
            if not direction_images:
                raise FileNotFoundError(f"No direction reference images found in {data_dir}")
        
        # Save prompts to file
        prompts_file = self.output_dir / "prompts.txt"
        with open(prompts_file, 'w') as f:
            f.write(f"=== Progressive Generation Strategy ===\n")
            f.write(f"Step 1: Generate N and S (cardinal directions)\n")
            f.write(f"Step 2: Generate NE, NW using N as additional reference\n")
            f.write(f"Step 3: Generate SE, SW using S as additional reference\n\n")
            f.write(f"=== Reference Images ===\n")
            f.write(f"Input Image (Appearance): {input_image_path}\n")
            f.write(f"Direction References:\n")
            for direction in self.all_directions:
                if direction in direction_images:
                    f.write(f"  {direction}: {direction_images[direction]}\n")
            f.write(f"\n=== Direction-Specific Prompts ===\n\n")
            for direction in self.all_directions:
                f.write(f"--- {direction} ---\n")
                f.write(f"{self.DIRECTION_PROMPTS[direction]}\n\n")
        
        print(f"Prompts saved to: {prompts_file}")
        
        # Generate images
        generated_images = {}
        generation_metadata = []
        start_time = time.time()
        
        # Step 1: Generate cardinal directions (N and S)
        print(f"\n{'='*60}")
        print(f"STEP 1: Generating Cardinal Directions (N, S)")
        print(f"{'='*60}\n")
        
        for direction in self.cardinal_directions:
            if direction not in direction_images:
                print(f"WARNING: No reference for '{direction}', skipping...")
                continue
                
            generated_img = self._generate_direction(
                direction=direction,
                input_img=input_img,
                direction_ref_path=direction_images[direction],
                additional_reference=None,
                input_image_path=input_image_path,
                generation_metadata=generation_metadata
            )
            
            if generated_img:
                generated_images[direction] = generated_img
        
        # Step 2: Generate diagonal directions using cardinal as additional reference
        print(f"\n{'='*60}")
        print(f"STEP 2: Generating Diagonal Directions (NE, NW, SE, SW)")
        print(f"{'='*60}\n")
        
        # Map diagonals to their base cardinal direction
        diagonal_to_cardinal = {
            'NE': 'N',
            'NW': 'N',
            'SE': 'S',
            'SW': 'S'
        }
        
        for direction in self.diagonal_directions:
            if direction not in direction_images:
                print(f"WARNING: No reference for '{direction}', skipping...")
                continue
            
            # Get the cardinal direction to use as additional reference
            cardinal = diagonal_to_cardinal[direction]
            additional_ref = generated_images.get(cardinal)
            
            if not additional_ref:
                print(f"WARNING: Cardinal direction '{cardinal}' not generated, skipping '{direction}'...")
                continue
            
            generated_img = self._generate_direction(
                direction=direction,
                input_img=input_img,
                direction_ref_path=direction_images[direction],
                additional_reference=additional_ref,
                input_image_path=input_image_path,
                generation_metadata=generation_metadata,
                cardinal_reference=cardinal
            )
            
            if generated_img:
                generated_images[direction] = generated_img
        
        total_time = time.time() - start_time
        
        # Save experiment metadata
        metadata = self._save_direction_metadata(
            config=config,
            camera_style=camera_style,
            input_image_path=input_image_path,
            direction_images=direction_images,
            generated_images=generated_images,
            generation_metadata=generation_metadata,
            directions_generated=list(generated_images.keys()),
            total_time=total_time
        )
        
        print(f"\n{'='*60}")
        print(f"4-Diagonal-Direction Experiment V2 Complete!")
        print(f"Generated: {len(generated_images)}/{len(self.all_directions)} images")
        print(f"Cardinals: {sum(1 for d in self.cardinal_directions if d in generated_images)}/2")
        print(f"Diagonals: {sum(1 for d in self.diagonal_directions if d in generated_images)}/4")
        print(f"Total time: {total_time:.2f}s")
        print(f"Output directory: {self.output_dir}")
        print(f"Metadata saved to: {self.output_dir / 'metadata.json'}")
        print(f"{'='*60}\n")
        
        return metadata
    
    def _generate_direction(
        self,
        direction: str,
        input_img: Image.Image,
        direction_ref_path: str,
        additional_reference: Image.Image,
        input_image_path: str,
        generation_metadata: List[Dict[str, Any]],
        cardinal_reference: str = None
    ) -> Image.Image:
        """
        Generate a single direction image.
        
        Args:
            direction: Direction name
            input_img: Input appearance image
            direction_ref_path: Path to direction reference
            additional_reference: Additional generated reference image (for diagonals)
            input_image_path: Path to input image
            generation_metadata: List to append metadata to
            cardinal_reference: Name of cardinal direction used as reference
            
        Returns:
            Generated image or None if failed
        """
        print(f"\nGenerating direction: {direction}")
        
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
            return None
        
        # Get direction-specific prompt
        direction_prompt = self.DIRECTION_PROMPTS[direction]
        
        # Prepare context images
        if additional_reference:
            # For diagonals: input + cardinal + direction reference
            context_images = [input_img, additional_reference, direction_img]
            print(f"Using 3 context images (1 input + 1 {cardinal_reference} + 1 direction)")
        else:
            # For cardinals: input + direction reference
            context_images = [input_img, direction_img]
            print(f"Using 2 context images (1 input + 1 direction)")
        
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
                return None
            
            generated_image = images[0]
            generation_time = time.time() - gen_start_time
            
            # Save image
            image_filename = f"direction_{direction}.png"
            image_path = self.output_dir / image_filename
            generated_image.save(image_path, quality=95)
            
            print(f"✓ Saved: {image_filename} ({generation_time:.2f}s)")
            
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
            
            if additional_reference:
                metadata_entry["cardinal_reference"] = cardinal_reference
                metadata_entry["progressive_generation"] = True
            
            generation_metadata.append(metadata_entry)
            
            return generated_image
            
        except Exception as e:
            print(f"ERROR generating direction '{direction}': {e}")
            generation_metadata.append({
                "direction": direction,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return None
    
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
        Save experiment metadata to JSON file.
        """
        import json
        
        metadata = {
            "experiment_type": "four_diagonal_direction_v2",
            "experiment_name": config.name,
            "timestamp": datetime.now().isoformat(),
            "generation_strategy": "progressive",
            "generation_order": {
                "step_1_cardinals": self.cardinal_directions,
                "step_2_diagonals": self.diagonal_directions
            },
            "config": config.to_dict(),
            "camera_style": camera_style,
            "directions": directions_generated,
            "input_reference": input_image_path,
            "direction_references": {d: direction_images[d] for d in self.all_directions if d in direction_images},
            "model": self.generator.model_name,
            "generations": generation_metadata,
            "total_images_generated": len(generated_images),
            "total_time_seconds": total_time,
            "success_rate": f"{len(generated_images)/len(self.all_directions)*100:.1f}%"
        }
        
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return metadata
