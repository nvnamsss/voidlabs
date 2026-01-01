"""
Pose Reference Experiment V3 for 360-degree view generation.
Tests the ability to generate complex poses based on reference images.
"""

import os
import time
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from PIL import Image

from prompt import PromptConfig, get_all_angle_prompts
from cores.gemini_generator import GeminiImageGenerator
from experiments.base import View360Experiment


class PoseReferenceExperimentV3(View360Experiment):
    """
    Experiment that tests generation with appearance, base pose, and expected pose reference images.
    Uses three images: 
    - Appearance image: The building/object to render
    - Base pose image: Shows the current/origin camera angle of the appearance image
    - Expected pose image: Shows the target camera angle for the novel view
    
    Generates novel view by transforming from base pose to expected pose while maintaining appearance.
    """
    
    def __init__(
        self,
        generator: GeminiImageGenerator,
        output_dir: Path,
        angles: Optional[List[int]] = None
    ):
        """
        Initialize pose reference experiment with specific angles.
        
        Args:
            generator: GeminiImageGenerator instance
            output_dir: Directory to save outputs
            angles: List of angles to generate (default: [45, 270])
        """
        # Override default angles for pose experiment
        if angles is None:
            angles = [45, 270]
        super().__init__(generator, output_dir, angles)
    
    def run_experiment(
        self,
        config: PromptConfig,
        appearance_image_path: str,
        base_pose_image_path: str,
        expected_pose_image_path: str,
        camera_style: str = "architectural",
        use_previous_images: bool = False,
        max_context_images: int = 2
    ) -> Dict[str, Any]:
        """
        Run a 360-view generation experiment with appearance, base pose, and expected pose references.
        
        Args:
            config: PromptConfig for the building
            appearance_image_path: Path to reference image for appearance/style
            base_pose_image_path: Path to image showing current/base pose of appearance image
            expected_pose_image_path: Path to image showing target pose for the novel view
            camera_style: Camera style to use
            use_previous_images: Whether to use previous angles for consistency
            max_context_images: Maximum number of previous images to include
            
        Returns:
            Dictionary with experiment results and metadata
        """
        print(f"\n{'='*60}")
        print(f"Starting Pose Reference Experiment V3: {config.name}")
        print(f"{'='*60}\n")
        
        # Validate appearance image exists
        if not os.path.exists(appearance_image_path):
            raise FileNotFoundError(f"Appearance reference image not found: {appearance_image_path}")
        
        # Validate base pose image exists
        if not os.path.exists(base_pose_image_path):
            raise FileNotFoundError(f"Base pose reference image not found: {base_pose_image_path}")
        
        # Validate expected pose image exists
        if not os.path.exists(expected_pose_image_path):
            raise FileNotFoundError(f"Expected pose reference image not found: {expected_pose_image_path}")
        
        # Load reference images
        try:
            appearance_img = Image.open(appearance_image_path)
            base_pose_img = Image.open(base_pose_image_path)
            expected_pose_img = Image.open(expected_pose_image_path)
            print(f"Loaded appearance reference: {appearance_image_path}")
            print(f"Loaded base pose reference: {base_pose_image_path}")
            print(f"Loaded expected pose reference: {expected_pose_image_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to load reference images: {e}")
        
        # Use the provided expected pose image for generation
        print(f"Generating single view using expected pose reference")
        
        # Create prompt for 3-image pose transformation - using exact descriptors from Gemini's understanding
        # simple_prompt = """A photo of the building from first image. 
        # It is looked from 315 degrees clockwise (Diagonally-right) of the given image."""
        simple_prompt = """A photo of the building from first image, in photo looking from oblique left side view.""" # -> left side view
        simple_prompt = """A photo of the building from first image, Profile view, right side."""
        
        # Save prompts to file
        prompts_file = self.output_dir / "prompts.txt"
        with open(prompts_file, 'w') as f:
            f.write(f"=== Reference Images ===\n")
            f.write(f"Appearance Reference: {appearance_image_path}\n")
            f.write(f"Base Pose Reference (Origin): {base_pose_image_path}\n")
            f.write(f"Expected Pose Reference (Target): {expected_pose_image_path}\n\n")
            f.write(f"=== Generation Prompt ===\n")
            f.write(f"{simple_prompt}\n\n")
        
        print(f"Prompts saved to: {prompts_file}")
        
        # Generate image using the 3-image context
        generated_images = {}
        generation_metadata = []
        
        print(f"\nGenerating novel view...")
        print(f"Prompt: {simple_prompt}")
        
        # Prepare context images: appearance + base pose + expected pose
        # context_images = [appearance_img, base_pose_img, expected_pose_img]
        context_images = [appearance_img]
        
        print(f"Using {len(context_images)} context images (1 appearance + 1 base pose + 1 expected pose)")
        
        # Generate image
        start_time = time.time()
        try:
            images = self.generator.generate_with_retry(                prompt=simple_prompt,
                reference_images=context_images,
                num_images=1
            )
            
            if not images:
                print(f"ERROR: No image generated")
                raise RuntimeError("No image generated")
            
            generated_image = images[0]
            generation_time = time.time() - start_time
            
            # Save image
            image_filename = f"novel_view.png"
            image_path = self.output_dir / image_filename
            generated_image.save(image_path, quality=95)
            
            print(f"✓ Saved: {image_filename} ({generation_time:.2f}s)")
            
            # Store result
            generated_images["novel_view"] = generated_image
            
            # Save metadata
            generation_metadata.append({
                "filename": image_filename,
                "generation_time_seconds": generation_time,
                "prompt": simple_prompt,
                "context_images_used": len(context_images),
                "appearance_reference": appearance_image_path,
                "base_pose_reference": base_pose_image_path,
                "expected_pose_reference": expected_pose_image_path,
                "timestamp": datetime.now().isoformat()
            })
            
        except Exception as e:
            print(f"ERROR generating image: {e}")
            generation_metadata.append({
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
        
        # Save experiment metadata
        metadata = self._save_pose_metadata(
            config=config,
            camera_style=camera_style,
            appearance_image_path=appearance_image_path,
            base_pose_image_path=base_pose_image_path,
            expected_pose_image_path=expected_pose_image_path,
            use_previous_images=use_previous_images,
            max_context_images=max_context_images,
            generated_images=generated_images,
            generation_metadata=generation_metadata
        )
        
        print(f"\n{'='*60}")
        print(f"Pose Reference Experiment V3 Complete!")
        print(f"Generated: {len(generated_images)} image(s)")
        print(f"Output directory: {self.output_dir}")
        print(f"Metadata saved to: {self.output_dir / 'metadata.json'}")
        print(f"{'='*60}")
        
        return metadata
    
    def _save_pose_metadata(
        self,
        config: PromptConfig,
        camera_style: str,
        appearance_image_path: str,
        base_pose_image_path: str,
        expected_pose_image_path: str,
        use_previous_images: bool,
        max_context_images: int,
        generated_images: Dict[str, Image.Image],
        generation_metadata: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Save pose experiment V3 metadata to JSON file.
        
        Args:
            config: PromptConfig used
            camera_style: Camera style used
            appearance_image_path: Path to appearance reference
            base_pose_image_path: Path to base pose reference (origin)
            expected_pose_image_path: Path to expected pose reference (target)
            use_previous_images: Whether previous images were used
            max_context_images: Max context images setting
            generated_images: Dictionary of generated images
            generation_metadata: List of generation metadata entries
            
        Returns:
            Metadata dictionary
        """
        import json
        
        metadata = {
            "experiment_type": "pose_reference_v3",
            "experiment_name": config.name,
            "timestamp": datetime.now().isoformat(),
            "config": config.to_dict(),
            "camera_style": camera_style,
            "use_previous_images": use_previous_images,
            "max_context_images": max_context_images,
            "appearance_reference": appearance_image_path,
            "base_pose_reference": base_pose_image_path,
            "expected_pose_reference": expected_pose_image_path,
            "model": self.generator.model_name,
            "generations": generation_metadata,
            "total_images_generated": len(generated_images),
            "success": len(generated_images) > 0
        }
        
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return metadata
