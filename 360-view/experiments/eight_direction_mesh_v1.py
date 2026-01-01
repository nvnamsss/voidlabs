"""
8 Direction Mesh Experiment V1
Renders 8 directional views of a 3D mesh using the mesh renderer.
"""

import os
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from PIL import Image

from prompt import PromptConfig
from experiments.base import View360Experiment

# Use simple renderer since pyrender requires OpenGL/EGL
from cores.simple_mesh_renderer import SimpleMeshRenderer
RENDERER_CLASS = SimpleMeshRenderer
RENDERER_TYPE = "simple"


class EightDirectionMeshV1(View360Experiment):
    """
    Experiment that generates 8 directional views of a 3D mesh.
    Uses MeshViewRenderer to render mesh from different camera angles.
    
    Generation order (8 cardinal/ordinal directions):
    S (Front) -> SE -> E -> NE -> N -> NW -> W -> SW
    """
    
    # Direction-specific camera angles
    DIRECTION_ANGLES = {
        'S': {'azimuth': 0, 'elevation': 0, 'name': 'South (Front)'},
        'SE': {'azimuth': 45, 'elevation': 0, 'name': 'Southeast'},
        'E': {'azimuth': 90, 'elevation': 0, 'name': 'East (Right)'},
        'NE': {'azimuth': 135, 'elevation': 0, 'name': 'Northeast'},
        'N': {'azimuth': 180, 'elevation': 0, 'name': 'North (Back)'},
        'NW': {'azimuth': 225, 'elevation': 0, 'name': 'Northwest'},
        'W': {'azimuth': 270, 'elevation': 0, 'name': 'West (Left)'},
        'SW': {'azimuth': 315, 'elevation': 0, 'name': 'Southwest'}
    }
    
    # Generation order
    GENERATION_ORDER = ['S', 'SE', 'E', 'NE', 'N', 'NW', 'W', 'SW']
    
    def __init__(
        self,
        output_dir: Path,
        resolution: tuple = (512, 512),
        background_color: tuple = (1.0, 1.0, 1.0, 1.0)
    ):
        """
        Initialize 8-direction mesh experiment.
        
        Args:
            output_dir: Directory to save outputs
            resolution: Output image resolution (width, height)
            background_color: RGBA background color (0-1 range)
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.directions = self.GENERATION_ORDER
        self.resolution = resolution
        self.background_color = background_color
        self.renderer = None
    
    def run_experiment(
        self,
        config: PromptConfig,
        mesh_path: str,
        elevation: float = 0.0,
        distance: Optional[float] = None,
        fov: float = 60.0,
        ambient_light: float = 0.3,
        directional_light: bool = True
    ) -> Dict[str, Any]:
        """
        Run 8-direction mesh rendering experiment.
        
        Args:
            config: PromptConfig for the experiment
            mesh_path: Path to mesh file (obj, ply, stl, etc.)
            elevation: Camera elevation angle in degrees (0=horizontal)
            distance: Camera distance from mesh (auto if None)
            fov: Field of view in degrees
            ambient_light: Ambient light intensity (0-1)
            directional_light: Whether to add directional light
            
        Returns:
            Dictionary with experiment results and metadata
        """
        print(f"\n{'='*60}")
        print(f"Starting 8-Direction Mesh Experiment V1: {config.name}")
        print(f"Rendering 3D mesh from 8 directions")
        print(f"{'='*60}\n")
        
        # Validate mesh file exists
        if not os.path.exists(mesh_path):
            raise FileNotFoundError(f"Mesh file not found: {mesh_path}")
        
        # Initialize mesh renderer
        print(f"Initializing mesh renderer (using {RENDERER_TYPE})...")
        self.renderer = RENDERER_CLASS(
            mesh_path=mesh_path,
            resolution=self.resolution,
            background_color=self.background_color
        )
        
        # Get mesh info
        mesh_info = self.renderer.get_mesh_info()
        print(f"\nMesh Information:")
        print(f"  Vertices: {mesh_info['vertices']}")
        print(f"  Faces: {mesh_info['faces']}")
        print(f"  Bounds: {mesh_info['bounds']}")
        print(f"  Centroid: {mesh_info['centroid']}")
        
        print(f"\nGeneration order: {' -> '.join(self.directions)}")
        print(f"Total directions: {len(self.directions)}")
        print(f"Camera settings:")
        print(f"  Elevation: {elevation}°")
        print(f"  Distance: {'auto' if distance is None else f'{distance}'}")
        print(f"  FOV: {fov}°")
        print(f"  Ambient light: {ambient_light}")
        print(f"  Directional light: {directional_light}\n")
        
        # Save experiment info to file
        info_file = self.output_dir / "experiment_info.txt"
        with open(info_file, 'w') as f:
            f.write(f"=== 8-Direction Mesh Experiment V1 ===\n\n")
            f.write(f"=== Mesh Information ===\n")
            f.write(f"Mesh File: {mesh_path}\n")
            f.write(f"Vertices: {mesh_info['vertices']}\n")
            f.write(f"Faces: {mesh_info['faces']}\n")
            f.write(f"Bounds: {mesh_info['bounds']}\n")
            f.write(f"Centroid: {mesh_info['centroid']}\n")
            f.write(f"Watertight: {mesh_info['is_watertight']}\n")
            f.write(f"Winding Consistent: {mesh_info['is_winding_consistent']}\n")
            f.write(f"\n=== Camera Settings ===\n")
            f.write(f"Resolution: {self.resolution}\n")
            f.write(f"Background: {self.background_color}\n")
            f.write(f"Elevation: {elevation}°\n")
            f.write(f"Distance: {'auto' if distance is None else distance}\n")
            f.write(f"FOV: {fov}°\n")
            f.write(f"Ambient Light: {ambient_light}\n")
            f.write(f"Directional Light: {directional_light}\n")
            f.write(f"\n=== Generation Order ===\n\n")
            for i, direction in enumerate(self.directions):
                angle_info = self.DIRECTION_ANGLES[direction]
                f.write(f"{i+1}. {direction} - {angle_info['name']} ")
                f.write(f"(azimuth={angle_info['azimuth']}°, elevation={elevation}°)\n")
        
        print(f"Experiment info saved to: {info_file}")
        
        # Render images for each direction
        rendered_images = {}
        generation_metadata = []
        
        start_time = time.time()
        
        for i, direction in enumerate(self.directions):
            print(f"\n[{i+1}/{len(self.directions)}] Rendering direction: {direction}")
            
            angle_info = self.DIRECTION_ANGLES[direction]
            azimuth = angle_info['azimuth']
            
            print(f"  {angle_info['name']}")
            print(f"  Camera: azimuth={azimuth}°, elevation={elevation}°")
            
            # Render view
            gen_start_time = time.time()
            try:
                image = self.renderer.render_from_angle(
                    azimuth=azimuth,
                    elevation=elevation,
                    distance=distance,
                    fov=fov,
                    ambient_light=ambient_light,
                    directional_light=directional_light
                )
                
                generation_time = time.time() - gen_start_time
                
                # Save image
                image_filename = f"direction_{direction}.png"
                image_path = self.output_dir / image_filename
                image.save(image_path, quality=95)
                
                print(f"  ✓ Saved: {image_filename} ({generation_time:.2f}s)")
                
                # Store result
                rendered_images[direction] = image
                
                # Save metadata
                metadata_entry = {
                    "direction": direction,
                    "direction_name": angle_info['name'],
                    "filename": image_filename,
                    "render_time_seconds": generation_time,
                    "camera": {
                        "azimuth": azimuth,
                        "elevation": elevation,
                        "distance": "auto" if distance is None else distance,
                        "fov": fov
                    },
                    "lighting": {
                        "ambient": ambient_light,
                        "directional": directional_light
                    },
                    "timestamp": datetime.now().isoformat()
                }
                
                generation_metadata.append(metadata_entry)
                
            except Exception as e:
                import traceback
                print(f"  ERROR rendering direction '{direction}': {e}")
                print(f"  Traceback: {traceback.format_exc()}")
                generation_metadata.append({
                    "direction": direction,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                })
        
        total_time = time.time() - start_time
        
        # Save experiment metadata
        metadata = self._save_direction_metadata(
            config=config,
            mesh_path=mesh_path,
            mesh_info=mesh_info,
            rendered_images=rendered_images,
            generation_metadata=generation_metadata,
            total_time=total_time,
            render_settings={
                "resolution": self.resolution,
                "background_color": self.background_color,
                "elevation": elevation,
                "distance": distance,
                "fov": fov,
                "ambient_light": ambient_light,
                "directional_light": directional_light
            }
        )
        
        print(f"\n{'='*60}")
        print(f"8-Direction Mesh Experiment V1 Complete!")
        print(f"Rendered: {len(rendered_images)}/{len(self.directions)} images")
        print(f"Total time: {total_time:.2f}s")
        print(f"Average time per view: {total_time/max(len(rendered_images), 1):.2f}s")
        print(f"Output directory: {self.output_dir}")
        print(f"Metadata saved to: {self.output_dir / 'metadata.json'}")
        print(f"{'='*60}\n")
        
        return metadata
    
    def _save_direction_metadata(
        self,
        config: PromptConfig,
        mesh_path: str,
        mesh_info: Dict[str, Any],
        rendered_images: Dict[str, Image.Image],
        generation_metadata: List[Dict[str, Any]],
        total_time: float,
        render_settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Save 8-direction mesh experiment metadata to JSON file.
        
        Args:
            config: PromptConfig used
            mesh_path: Path to mesh file
            mesh_info: Mesh information
            rendered_images: Dictionary of rendered images
            generation_metadata: List of generation metadata entries
            total_time: Total experiment time
            render_settings: Render settings used
            
        Returns:
            Metadata dictionary
        """
        import json
        
        metadata = {
            "experiment_type": "eight_direction_mesh_v1",
            "experiment_name": config.name,
            "description": "8 directional views of 3D mesh using mesh renderer",
            "generation_order": self.GENERATION_ORDER,
            "timestamp": datetime.now().isoformat(),
            "config": config.to_dict(),
            "mesh": {
                "path": mesh_path,
                "vertices": mesh_info.get("vertices"),
                "faces": mesh_info.get("faces"),
                "bounds": mesh_info.get("bounds"),
                "centroid": mesh_info.get("centroid"),
                "is_watertight": mesh_info.get("is_watertight"),
                "is_winding_consistent": mesh_info.get("is_winding_consistent")
            },
            "render_settings": render_settings,
            "directions": list(rendered_images.keys()),
            "renders": generation_metadata,
            "total_images_rendered": len(rendered_images),
            "total_time_seconds": total_time,
            "average_time_per_view": total_time / max(len(rendered_images), 1),
            "success_rate": f"{len(rendered_images)/len(self.GENERATION_ORDER)*100:.1f}%"
        }
        
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return metadata
