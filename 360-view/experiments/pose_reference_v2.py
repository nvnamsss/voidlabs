"""
Pose Reference Experiment V2 for 360-degree view generation.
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


class PoseReferenceExperimentV2(View360Experiment):
    """
    Experiment that tests generation with both appearance and pose reference images.
    Uses one image for style/appearance consistency and another for pose guidance.
    Only generates 45° and 270° views to test pose transfer capability.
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
        pose_image_path: str,
        camera_style: str = "architectural",
        use_previous_images: bool = False,
        max_context_images: int = 2
    ) -> Dict[str, Any]:
        """
        Run a 360-view generation experiment with pose and appearance references.
        
        Args:
            config: PromptConfig for the building
            appearance_image_path: Path to reference image for appearance/style
            pose_image_path: Path to reference image for pose/structure
            camera_style: Camera style to use
            use_previous_images: Whether to use previous angles for consistency
            max_context_images: Maximum number of previous images to include
            
        Returns:
            Dictionary with experiment results and metadata
        """
        print(f"\n{'='*60}")
        print(f"Starting Pose Reference Experiment V2: {config.name}")
        print(f"{'='*60}\n")
        
        # Validate appearance image exists
        if not os.path.exists(appearance_image_path):
            raise FileNotFoundError(f"Appearance reference image not found: {appearance_image_path}")
        
        # Load reference images
        try:
            appearance_img = Image.open(appearance_image_path)
            print(f"Loaded appearance reference: {appearance_image_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to load appearance image: {e}")
        
        # For each angle, use the corresponding pose reference image
        # Only generate angles that have corresponding pose reference images
        available_pose_images = {
            45: "data/45-degree-view.jpeg",
            270: "data/270-degree-view.jpeg"
        }
        
        # Filter angles to only those with available pose images
        angles_to_generate = [angle for angle in self.angles if angle in available_pose_images]
        
        if not angles_to_generate:
            raise ValueError(f"No pose reference images available for angles: {self.angles}")
        
        print(f"Generating {len(angles_to_generate)} angles with available pose references: {angles_to_generate}")
        
        # Create simple prompt for pose transfer
        # simple_prompt = "You are given two images: Image 1 shows a building, and Image 2 shows a camera viewpoint/angle. Generate a novel view of the building from Image 1 by rotating the camera to match the viewing angle demonstrated in Image 2. Keep the building's exact appearance and architecture from Image 1, only change the camera position."
        simple_prompt = "Generate a novel view of the first image by changing only the camera viewpoint to match the camera angle shown in the second image. Keep the building's appearance, architecture, and surroundings exactly the same, only rotate the camera position around the building."
        
        # Create prompts for each angle (all use the same simple prompt)
        angle_prompts = {angle: simple_prompt for angle in angles_to_generate}
        
        # Save prompts to file
        prompts_file = self.output_dir / "prompts.txt"
        with open(prompts_file, 'w') as f:
            f.write(f"=== Reference Images ===\n")
            f.write(f"Appearance Reference: {appearance_image_path}\n")
            f.write(f"Pose Reference: {pose_image_path}\n\n")
            for angle, prompt in angle_prompts.items():
                f.write(f"=== Angle {angle}° ===\n")
                f.write(f"{prompt}\n\n")
        
        print(f"Prompts saved to: {prompts_file}")
        
        # Generate images for each angle
        generated_images = {}
        generation_metadata = []
        
        for i, angle in enumerate(angles_to_generate):
            print(f"\n[{i+1}/{len(angles_to_generate)}] Generating angle {angle}°...")
            
            # Load the specific pose reference image for this angle
            pose_ref_path = available_pose_images[angle]
            # Convert relative path to absolute
            if not Path(pose_ref_path).is_absolute():
                pose_ref_path = str(Path(__file__).parent.parent.parent / pose_ref_path)
            
            try:
                pose_img = Image.open(pose_ref_path)
                print(f"Loaded pose reference for {angle}°: {pose_ref_path}")
            except Exception as e:
                print(f"ERROR: Failed to load pose image for angle {angle}°: {e}")
                generation_metadata.append({
                    "angle": angle,
                    "error": f"Failed to load pose image: {e}",
                    "timestamp": datetime.now().isoformat()
                })
                continue
            
            prompt = angle_prompts[angle]
            print(f"Prompt: {prompt}")
            
            # Prepare context images: appearance image + specific pose image for this angle
            context_images = [appearance_img, pose_img]
            
            # if use_previous_images and generated_images:
            #     # Add most recent generated images for consistency
            #     recent_angles = list(generated_images.keys())[-max_context_images:]
            #     for prev_angle in recent_angles:
            #         context_images.append(generated_images[prev_angle])
            
            print(f"Using {len(context_images)} context images (1 appearance + 1 pose + {len(context_images)-2} previous)")
            
            # Generate image
            start_time = time.time()
            try:
                images = self.generator.generate_with_retry(
                    prompt=prompt,
                    reference_images=context_images,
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
                    "appearance_reference": appearance_image_path,
                    "pose_reference": pose_ref_path,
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
        metadata = self._save_pose_metadata(
            config=config,
            camera_style=camera_style,
            appearance_image_path=appearance_image_path,
            pose_image_path=pose_image_path,
            use_previous_images=use_previous_images,
            max_context_images=max_context_images,
            generated_images=generated_images,
            generation_metadata=generation_metadata,
            angles_generated=angles_to_generate
        )
        
        print(f"\n{'='*60}")
        print(f"Pose Reference Experiment V2 Complete!")
        print(f"Generated: {len(generated_images)}/{len(angles_to_generate)} images")
        print(f"Output directory: {self.output_dir}")
        print(f"Metadata saved to: {self.output_dir / 'metadata.json'}")
        print(f"{'='*60}\n")
        
        return metadata
    
    def _save_pose_metadata(
        self,
        config: PromptConfig,
        camera_style: str,
        appearance_image_path: str,
        pose_image_path: str,
        use_previous_images: bool,
        max_context_images: int,
        generated_images: Dict[int, Image.Image],
        generation_metadata: List[Dict[str, Any]],
        angles_generated: List[int]
    ) -> Dict[str, Any]:
        """
        Save pose experiment metadata to JSON file.
        
        Args:
            config: PromptConfig used
            camera_style: Camera style used
            appearance_image_path: Path to appearance reference
            pose_image_path: Path to pose reference
            use_previous_images: Whether previous images were used
            max_context_images: Max context images setting
            generated_images: Dictionary of generated images
            generation_metadata: List of generation metadata entries
            
        Returns:
            Metadata dictionary
        """
        import json
        
        metadata = {
            "experiment_type": "pose_reference_v2",
            "experiment_name": config.name,
            "timestamp": datetime.now().isoformat(),
            "config": config.to_dict(),
            "camera_style": camera_style,
            "angles": angles_generated,
            "use_previous_images": use_previous_images,
            "max_context_images": max_context_images,
            "appearance_reference": appearance_image_path,
            "pose_reference": pose_image_path,
            "model": self.generator.model_name,
            "generations": generation_metadata,
            "total_images_generated": len(generated_images),
            "success_rate": f"{len(generated_images)/len(angles_generated)*100:.1f}%" if angles_generated else "0%"
        }
        
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return metadata
