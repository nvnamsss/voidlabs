"""Create a simple test mesh for demonstration purposes."""
import trimesh
import numpy as np
from pathlib import Path

# Create output directory
data_dir = Path(__file__).parent.parent / "data"
data_dir.mkdir(exist_ok=True)

# Create a simple torus mesh
torus = trimesh.creation.torus(major_radius=2.0, minor_radius=0.8)

# Apply a simple color (optional)
torus.visual.vertex_colors = np.array([100, 150, 200, 255])

# Save the mesh
output_path = data_dir / "test_torus.obj"
torus.export(output_path)

print(f"Created test mesh: {output_path}")
print(f"Vertices: {len(torus.vertices)}")
print(f"Faces: {len(torus.faces)}")
