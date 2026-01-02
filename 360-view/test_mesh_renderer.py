"""
Test script for MeshViewRenderer.
Demonstrates rendering a 3D mesh from different camera angles.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from cores.mesh_view_renderer import MeshViewRenderer


def test_mesh_renderer(mesh_path: str, output_dir: str = "outputs/mesh_renders"):
    """
    Test the mesh renderer with a given mesh file.
    
    Args:
        mesh_path: Path to mesh file
        output_dir: Directory to save rendered images
    """
    print(f"Testing MeshViewRenderer with: {mesh_path}\n")
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Initialize renderer
    renderer = MeshViewRenderer(
        mesh_path=mesh_path,
        resolution=(512, 512),
        background_color=(0.95, 0.95, 0.95, 1.0)
    )
    
    # Print mesh info
    info = renderer.get_mesh_info()
    print("Mesh Information:")
    for key, value in info.items():
        print(f"  {key}: {value}")
    print()
    
    # Test 1: Render from specific angles
    print("Rendering 8 directional views...")
    directions = {
        'front': (0, 0),      # South
        'front_right': (45, 0),  # SE
        'right': (90, 0),     # East
        'back_right': (135, 0),  # NE
        'back': (180, 0),     # North
        'back_left': (225, 0),   # NW
        'left': (270, 0),     # West
        'front_left': (315, 0)   # SW
    }
    
    for name, (azimuth, elevation) in directions.items():
        print(f"  Rendering {name} view (azimuth={azimuth}°, elevation={elevation}°)")
        image = renderer.render_from_angle(
            azimuth=azimuth,
            elevation=elevation,
            fov=60.0,
            ambient_light=0.3,
            directional_light=True
        )
        
        output_file = output_path / f"view_{name}.png"
        image.save(output_file)
        print(f"    Saved: {output_file}")
    
    print()
    
    # Test 2: Render turntable
    print("Rendering turntable sequence (8 views)...")
    turntable_images = renderer.render_turntable(
        num_views=8,
        elevation=15.0,
        fov=60.0
    )
    
    for i, image in enumerate(turntable_images):
        output_file = output_path / f"turntable_{i:02d}.png"
        image.save(output_file)
        print(f"  Saved: {output_file}")
    
    print(f"\nAll renders saved to: {output_path}")
    print(f"Total images generated: {len(directions) + len(turntable_images)}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test mesh view renderer")
    parser.add_argument("mesh_path", help="Path to mesh file (obj, ply, stl, etc.)")
    parser.add_argument("--output-dir", default="outputs/mesh_renders", 
                        help="Output directory for rendered images")
    
    args = parser.parse_args()
    
    try:
        test_mesh_renderer(args.mesh_path, args.output_dir)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
