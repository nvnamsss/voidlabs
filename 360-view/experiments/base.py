"""
Base experiment class for 360-degree view generation.
"""

import os
import time
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from PIL import Image

from prompt import PromptConfig, get_all_angle_prompts
from cores.gemini_generator import GeminiImageGenerator


class View360Experiment:
    """Orchestrates 360-degree view generation experiments."""
    
    def __init__(
        self,
        generator: GeminiImageGenerator,
        output_dir: Path,
        angles: Optional[List[int]] = None
    ):
        """
        Initialize experiment.
        
        Args:
            generator: GeminiImageGenerator instance
            output_dir: Directory to save outputs
            angles: List of angles to generate (default: 8 standard angles)
        """
        self.generator = generator
        self.output_dir = output_dir
        self.angles = angles or [0, 45, 90, 135, 180, 225, 270, 315]
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def run_experiment(
        self,
        config: PromptConfig,
        camera_style: str = "architectural",
        reference_image_path: Optional[str] = None,
        use_previous_images: bool = True,
        max_context_images: int = 3
    ) -> Dict[str, Any]:
        """
        Run a 360-view generation experiment.
        
        Args:
            config: PromptConfig for the building
            camera_style: Camera style to use
            reference_image_path: Optional initial reference image
            use_previous_images: Whether to use previous angles for consistency
            max_context_images: Maximum number of previous images to include
            
        Returns:
            Dictionary with experiment results and metadata
        """
        print(f"\n{'='*60}")
        print(f"Starting 360° View Experiment: {config.name}")
        print(f"{'='*60}\n")
        
        # Generate all prompts
        angle_prompts = get_all_angle_prompts(config, self.angles, camera_style)
        
        # Save prompts to file
        prompts_file = self.output_dir / "prompts.txt"
        with open(prompts_file, 'w') as f:
            for angle, prompt in angle_prompts.items():
                f.write(f"=== Angle {angle}° ===\n")
                f.write(f"{prompt}\n\n")
        
        print(f"Prompts saved to: {prompts_file}")
        
        # Load reference image if provided
        reference_images = []
        if reference_image_path and os.path.exists(reference_image_path):
            try:
                ref_img = Image.open(reference_image_path)
                reference_images.append(ref_img)
                print(f"Loaded reference image: {reference_image_path}")
            except Exception as e:
                print(f"Warning: Could not load reference image: {e}")
        
        # Generate images for each angle
        generated_images = {}
        generation_metadata = []
        
        for i, angle in enumerate(self.angles):
            print(f"\n[{i+1}/{len(self.angles)}] Generating angle {angle}°...")
            
            prompt = angle_prompts[angle]
            print(f"Prompt: {prompt[:150]}...")
            
            # Prepare context images (reference + previous generations)
            context_images = reference_images.copy()
            
            if use_previous_images and generated_images:
                # Add most recent generated images for consistency
                recent_angles = list(generated_images.keys())[-max_context_images:]
                for prev_angle in recent_angles:
                    context_images.append(generated_images[prev_angle])
            
            # Generate image
            start_time = time.time()
            try:
                images = self.generator.generate_with_retry(
                    prompt=prompt,
                    reference_images=context_images if context_images else None,
                    num_images=1
                )
                
                if not images:
                    print(f"ERROR: No image generated for angle {angle}°")
                    continue
                
                generated_image = images[0]
                generation_time = time.time() - start_time
                
                # Save image
                image_filename = f"angle_{angle:03d}.png"
                image_path = self.output_dir / image_filename
                generated_image.save(image_path, quality=95)
                
                print(f"✓ Saved: {image_filename} ({generation_time:.2f}s)")
                
                # Store for next iteration
                generated_images[angle] = generated_image
                
                # Save metadata
                generation_metadata.append({
                    "angle": angle,
                    "filename": image_filename,
                    "generation_time_seconds": generation_time,
                    "prompt": prompt,
                    "context_images_used": len(context_images),
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                print(f"ERROR generating angle {angle}°: {e}")
                generation_metadata.append({
                    "angle": angle,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                })
        
        # Save experiment metadata
        metadata = self._save_metadata(
            config=config,
            camera_style=camera_style,
            reference_image_path=reference_image_path,
            use_previous_images=use_previous_images,
            max_context_images=max_context_images,
            generated_images=generated_images,
            generation_metadata=generation_metadata
        )
        
        print(f"\n{'='*60}")
        print(f"Experiment Complete!")
        print(f"Generated: {len(generated_images)}/{len(self.angles)} images")
        print(f"Output directory: {self.output_dir}")
        print(f"Metadata saved to: {self.output_dir / 'metadata.json'}")
        print(f"{'='*60}\n")
        
        return metadata
    
    def _save_metadata(
        self,
        config: PromptConfig,
        camera_style: str,
        reference_image_path: Optional[str],
        use_previous_images: bool,
        max_context_images: int,
        generated_images: Dict[int, Image.Image],
        generation_metadata: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Save experiment metadata to JSON file.
        
        Args:
            config: PromptConfig used
            camera_style: Camera style used
            reference_image_path: Path to reference image
            use_previous_images: Whether previous images were used
            max_context_images: Max context images setting
            generated_images: Dictionary of generated images
            generation_metadata: List of generation metadata entries
            
        Returns:
            Metadata dictionary
        """
        import json
        
        metadata = {
            "experiment_name": config.name,
            "timestamp": datetime.now().isoformat(),
            "config": config.to_dict(),
            "camera_style": camera_style,
            "angles": self.angles,
            "use_previous_images": use_previous_images,
            "max_context_images": max_context_images,
            "reference_image": reference_image_path,
            "model": self.generator.model_name,
            "generations": generation_metadata,
            "total_images_generated": len(generated_images),
            "success_rate": f"{len(generated_images)/len(self.angles)*100:.1f}%"
        }
        
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return metadata
