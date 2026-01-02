"""
360-View Image Generation Experiment
Generates 360-degree views of buildings using Gemini's iterative image generation.
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime

try:
    from dotenv import load_dotenv
except ImportError as e:
    print(f"Error: Missing required package - {e}")
    print("Please install dependencies: pip install google-generativeai pillow python-dotenv")
    sys.exit(1)

from prompt import (
    PromptConfig,
    get_prompt_config,
    list_available_prompts
)
from cores.gemini_generator import GeminiImageGenerator
from experiments import View360Experiment, PoseReferenceExperiment, PoseReferenceExperimentV2, PoseReferenceExperimentV3, PoseReferenceExperimentV4, EightDirectionV1, EightDirectionV2, EightDirectionV3, EightDirectionV4, EightDirectionMeshV1, FourDirectionV1, FourDiagonalDirectionV1, FourDiagonalDirectionV2


def main():
    """Main entry point for the experiment."""
    parser = argparse.ArgumentParser(
        description="Generate 360-degree views of buildings using Gemini",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Available prompts:
{chr(10).join(f"  - {name}" for name in list_available_prompts())}

Example usage:
  python main.py modern_skyscraper --test-name skyscraper_test_01
  python main.py victorian_mansion --camera-style cinematic
  python main.py custom --description "a gothic cathedral with flying buttresses"
  
  # Pose reference experiment
  python main.py modern_skyscraper --experiment-type pose_reference \
    --appearance-image building_style.jpg --pose-image building_pose.jpg \
    --test-name pose_test_01
  
  # Eight direction experiment
  python main.py custom --experiment-type eight_direction \
    --appearance-image necro.png --description "necromancer sprite" \
    --test-name necro_directions
  
  # Four direction experiment
  python main.py custom --experiment-type four_direction \
    --appearance-image necro.png --description "pixel art character" \
    --test-name necro_four_dirs
  
  # Eight direction V2 experiment
  python main.py custom --experiment-type eight_direction_v2 \
    --appearance-image necro.png --description "pixel art character" \
    --test-name necro_eight_dirs_v2
  
  # Four diagonal direction experiment
  python main.py custom --experiment-type four_diagonal_direction \
    --appearance-image necro.png --description "pixel art character" \
    --test-name necro_diagonal_dirs
  
  # Four diagonal direction V2 (progressive generation)
  python main.py custom --experiment-type four_diagonal_direction_v2 \
    --appearance-image necro.png --description "pixel art character" \
    --test-name necro_diagonal_dirs_v2
  
  # Eight direction mesh rendering
  python main.py custom --experiment-type eight_direction_mesh \
    --mesh-file model.obj --description "3D model" \
    --test-name mesh_8dirs
        """
    )
    
    parser.add_argument(
        "prompt_name",
        help="Name of the prompt from library, or 'custom' to provide custom description"
    )
    
    parser.add_argument(
        "--test-name",
        help="Name for this test run (default: prompt_name + timestamp)",
        default=None
    )
    
    parser.add_argument(
        "--description",
        help="Custom building description (required if prompt_name is 'custom')",
        default=None
    )
    
    parser.add_argument(
        "--style",
        help="Style modifiers for custom prompt",
        default=""
    )
    
    parser.add_argument(
        "--camera-style",
        choices=["architectural", "cinematic", "photographic", "artistic"],
        default="architectural",
        help="Camera and lighting style (default: architectural)"
    )
    
    parser.add_argument(
        "--angles",
        help="Comma-separated list of angles (default: 0,45,90,135,180,225,270,315)",
        default="0,45,90,135,180,225,270,315"
    )
    
    parser.add_argument(
        "--reference-image",
        help="Path to reference image in data/ folder",
        default=None
    )
    
    parser.add_argument(
        "--appearance-image",
        help="Path to appearance reference image (for pose experiment)",
        default=None
    )
    
    parser.add_argument(
        "--pose-image",
        help="Path to pose reference image (for pose experiment)",
        default=None
    )
    
    parser.add_argument(
        "--base-pose-image",
        help="Path to base pose reference image (for pose_reference_v3 experiment)",
        default=None
    )
    
    parser.add_argument(
        "--mesh-file",
        help="Path to 3D mesh file (for mesh experiments)",
        default=None
    )
    
    parser.add_argument(
        "--experiment-type",
        choices=["standard", "pose_reference", "pose_reference_v2", "pose_reference_v3", "pose_reference_v4", "eight_direction", "eight_direction_v2", "eight_direction_v3", "eight_direction_v4", "eight_direction_mesh", "four_direction", "four_diagonal_direction", "four_diagonal_direction_v2"],
        default="standard",
        help="Type of experiment to run (default: standard)"
    )
    
    parser.add_argument(
        "--no-context",
        action="store_true",
        help="Don't use previous images for consistency"
    )
    
    parser.add_argument(
        "--max-context-images",
        type=int,
        default=3,
        help="Maximum number of previous images to use as context (default: 3)"
    )
    
    parser.add_argument(
        "--api-key",
        help="Gemini API key (default: from GEMINI_API_KEY env var)",
        default=None
    )
    
    parser.add_argument(
        "--model",
        help="Gemini model to use (default: gemini-2.0-flash-image)",
        default="gemini-2.0-flash-image"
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
    
    # Get or create prompt config
    if args.prompt_name == "custom":
        if not args.description:
            print("ERROR: --description is required when using 'custom' prompt")
            sys.exit(1)
        
        config = PromptConfig(
            name="custom",
            base_description=args.description,
            style_modifiers=args.style
        )
    else:
        config = get_prompt_config(args.prompt_name)
        if not config:
            print(f"ERROR: Prompt '{args.prompt_name}' not found!")
            print(f"Available prompts: {', '.join(list_available_prompts())}")
            sys.exit(1)
    
    # Parse angles
    angles = [int(a.strip()) for a in args.angles.split(",")]
    
    # Create test name
    if args.test_name:
        test_name = args.test_name
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        test_name = f"{config.name}_{timestamp}"
    
    # Setup output directory
    output_dir = Path(__file__).parent.parent / "outputs" / "360-view" / test_name
    
    # Handle reference image path
    reference_image_path = None
    if args.reference_image:
        ref_path = Path(args.reference_image)
        if not ref_path.is_absolute():
            # Try relative to data folder
            ref_path = Path(__file__).parent.parent / "data" / args.reference_image
        
        if ref_path.exists():
            reference_image_path = str(ref_path)
        else:
            print(f"WARNING: Reference image not found: {ref_path}")
    
    # Initialize generator
    print("Initializing Gemini image generator...")
    generator = GeminiImageGenerator(api_key=api_key, model=args.model)
    
    # Create experiment based on type
    if args.experiment_type == "eight_direction":
        # Eight direction experiment
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for eight_direction experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # Parse directions (default to all 8 directions)
        if args.angles:
            # Convert angle names to direction names if provided
            # For simplicity, use as-is or default
            directions = None  # Will use default ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
        else:
            directions = None
        
        # Create eight direction experiment
        experiment = EightDirectionV1(
            generator=generator,
            output_dir=output_dir,
            directions=directions
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                input_image_path=str(appearance_path),
                camera_style=args.camera_style
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type == "eight_direction_v2":
        # Eight direction V2 experiment
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for eight_direction_v2 experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # Create eight direction V2 experiment
        experiment = EightDirectionV2(
            generator=generator,
            output_dir=output_dir
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                input_image_path=str(appearance_path),
                camera_style=args.camera_style
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type == "eight_direction_v3":
        # Eight direction V3 experiment (progressive generation)
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for eight_direction_v3 experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # Create eight direction V3 experiment
        experiment = EightDirectionV3(
            generator=generator,
            output_dir=output_dir
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                input_image_path=str(appearance_path),
                camera_style=args.camera_style
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type == "eight_direction_v4":
        # Eight direction V4 experiment (multi-turn image editing)
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for eight_direction_v4 experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # Create eight direction V4 experiment
        experiment = EightDirectionV4(
            generator=generator,
            output_dir=output_dir
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                input_image_path=str(appearance_path),
                camera_style=args.camera_style
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type == "eight_direction_mesh":
        # Eight direction mesh experiment
        if not args.mesh_file:
            print("ERROR: --mesh-file is required for eight_direction_mesh experiment")
            sys.exit(1)
        
        # Resolve mesh file path
        mesh_path = Path(args.mesh_file)
        if not mesh_path.is_absolute():
            mesh_path = Path(__file__).parent.parent / "data" / args.mesh_file
        
        if not mesh_path.exists():
            print(f"ERROR: Mesh file not found: {mesh_path}")
            sys.exit(1)
        
        # Create eight direction mesh experiment
        experiment = EightDirectionMeshV1(
            output_dir=output_dir,
            resolution=(512, 512),
            background_color=(0.95, 0.95, 0.95, 1.0)
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                mesh_path=str(mesh_path),
                elevation=0.0,
                fov=60.0,
                ambient_light=0.3,
                directional_light=True
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type == "four_direction":
        # Four direction experiment
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for four_direction experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # Create four direction experiment
        experiment = FourDirectionV1(
            generator=generator,
            output_dir=output_dir
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                input_image_path=str(appearance_path),
                camera_style=args.camera_style
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type == "four_diagonal_direction":
        # Four diagonal direction experiment
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for four_diagonal_direction experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # Create four diagonal direction experiment
        experiment = FourDiagonalDirectionV1(
            generator=generator,
            output_dir=output_dir
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                input_image_path=str(appearance_path),
                camera_style=args.camera_style
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type == "four_diagonal_direction_v2":
        # Four diagonal direction V2 experiment (progressive generation)
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for four_diagonal_direction_v2 experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # Create four diagonal direction V2 experiment
        experiment = FourDiagonalDirectionV2(
            generator=generator,
            output_dir=output_dir
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                input_image_path=str(appearance_path),
                camera_style=args.camera_style
            )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    elif args.experiment_type in ["pose_reference", "pose_reference_v2", "pose_reference_v3", "pose_reference_v4"]:
        # Validate pose reference experiment requirements
        if not args.appearance_image:
            print("ERROR: --appearance-image is required for pose_reference experiment")
            sys.exit(1)
        
        # Resolve appearance image path
        appearance_path = Path(args.appearance_image)
        if not appearance_path.is_absolute():
            appearance_path = Path(__file__).parent.parent / "data" / args.appearance_image
        
        if not appearance_path.exists():
            print(f"ERROR: Appearance image not found: {appearance_path}")
            sys.exit(1)
        
        # For V3, validate and resolve base pose image
        if args.experiment_type == "pose_reference_v3":
            if not args.base_pose_image:
                print("ERROR: --base-pose-image is required for pose_reference_v3 experiment")
                sys.exit(1)
            
            base_pose_path = Path(args.base_pose_image)
            if not base_pose_path.is_absolute():
                base_pose_path = Path(__file__).parent.parent / "data" / args.base_pose_image
            
            if not base_pose_path.exists():
                print(f"ERROR: Base pose image not found: {base_pose_path}")
                sys.exit(1)
        
        # Create pose reference experiment (pose images will be loaded per angle)
        if args.experiment_type == "pose_reference_v4":
            experiment = PoseReferenceExperimentV4(
                generator=generator,
                output_dir=output_dir,
                angles=angles
            )
        elif args.experiment_type == "pose_reference_v3":
            experiment = PoseReferenceExperimentV3(
                generator=generator,
                output_dir=output_dir,
                angles=angles
            )
        elif args.experiment_type == "pose_reference_v2":
            experiment = PoseReferenceExperimentV2(
                generator=generator,
                output_dir=output_dir,
                angles=angles
            )
        else:
            experiment = PoseReferenceExperiment(
                generator=generator,
                output_dir=output_dir,
                angles=angles
            )
        
        # Run experiment
        try:
            if args.experiment_type == "pose_reference_v4":
                # V4 requires pose_image parameter
                if not args.pose_image:
                    print("ERROR: --pose-image is required for pose_reference_v4 experiment")
                    sys.exit(1)
                
                pose_path = Path(args.pose_image)
                if not pose_path.is_absolute():
                    pose_path = Path(__file__).parent.parent / "data" / args.pose_image
                
                if not pose_path.exists():
                    print(f"ERROR: Pose image not found: {pose_path}")
                    sys.exit(1)
                
                experiment.run_experiment(
                    config=config,
                    appearance_image_path=str(appearance_path),
                    pose_image_path=str(pose_path),
                    camera_style=args.camera_style,
                    use_previous_images=not args.no_context,
                    max_context_images=args.max_context_images
                )
            elif args.experiment_type == "pose_reference_v3":
                experiment.run_experiment(
                    config=config,
                    appearance_image_path=str(appearance_path),
                    base_pose_image_path=str(base_pose_path),
                    camera_style=args.camera_style,
                    use_previous_images=not args.no_context,
                    max_context_images=args.max_context_images
                )
            else:
                experiment.run_experiment(
                    config=config,
                    appearance_image_path=str(appearance_path),
                    pose_image_path="",  # Not used, angle-specific images loaded internally
                    camera_style=args.camera_style,
                    use_previous_images=not args.no_context,
                    max_context_images=args.max_context_images
                )
        except KeyboardInterrupt:
            print("\n\nExperiment interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nExperiment failed with error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    else:
        # Standard experiment
        # Create experiment
        experiment = View360Experiment(
            generator=generator,
            output_dir=output_dir,
            angles=angles
        )
        
        # Run experiment
        try:
            experiment.run_experiment(
                config=config,
                camera_style=args.camera_style,
                reference_image_path=reference_image_path,
                use_previous_images=not args.no_context,
                max_context_images=args.max_context_images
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
