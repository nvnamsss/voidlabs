"""
Simple mesh renderer using trimesh's built-in rendering.
Fallback renderer when pyrender/OpenGL is not available.
"""

import numpy as np
import trimesh
from PIL import Image
from typing import Tuple, Optional, Union
from pathlib import Path


class SimpleMeshRenderer:
    """Simple renderer for 3D meshes using trimesh built-in capabilities."""
    
    def __init__(
        self,
        mesh_path: Optional[str] = None,
        resolution: Tuple[int, int] = (512, 512),
        background_color: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
    ):
        """
        Initialize mesh renderer.
        
        Args:
            mesh_path: Path to mesh file (obj, ply, stl, etc.)
            resolution: Output image resolution (width, height)
            background_color: RGBA background color (0-1 range)
        """
        self.resolution = resolution
        self.background_color = tuple(int(c * 255) for c in background_color)
        self.mesh = None
        self.mesh_path = mesh_path
        
        if mesh_path:
            self.load_mesh(mesh_path)
    
    def load_mesh(self, mesh_path: str) -> trimesh.Trimesh:
        """
        Load a mesh from file.
        
        Args:
            mesh_path: Path to mesh file
            
        Returns:
            Loaded trimesh object
        """
        mesh_path = Path(mesh_path)
        if not mesh_path.exists():
            raise FileNotFoundError(f"Mesh file not found: {mesh_path}")
        
        # Load mesh using trimesh
        self.mesh = trimesh.load(str(mesh_path))
        self.mesh_path = str(mesh_path)
        
        # If it's a Scene with multiple meshes, combine them
        if isinstance(self.mesh, trimesh.Scene):
            # Get all geometries from the scene
            geometries = [g for g in self.mesh.geometry.values() if hasattr(g, 'vertices')]
            
            if len(geometries) == 0:
                raise ValueError("Scene contains no valid geometries")
            elif len(geometries) == 1:
                self.mesh = geometries[0]
            else:
                # Dump the scene to a single mesh
                self.mesh = trimesh.util.concatenate(geometries)
        
        print(f"Loaded mesh: {mesh_path.name}")
        print(f"  Vertices: {len(self.mesh.vertices)}")
        print(f"  Faces: {len(self.mesh.faces)}")
        print(f"  Bounds: {self.mesh.bounds}")
        
        return self.mesh
    
    def render_from_angle(
        self,
        azimuth: float,
        elevation: float = 0.0,
        distance: Optional[float] = None,
        **kwargs
    ) -> Image.Image:
        """
        Render mesh from spherical coordinates using trimesh's scene rendering.
        
        Args:
            azimuth: Horizontal angle in degrees (0=front, 90=right, 180=back, 270=left)
            elevation: Vertical angle in degrees (0=horizontal, 90=top, -90=bottom)
            distance: Camera distance from target (auto-calculated if None)
            **kwargs: Additional arguments (ignored for compatibility)
            
        Returns:
            Rendered image as PIL Image
        """
        if self.mesh is None:
            raise ValueError("No mesh loaded. Call load_mesh() first.")
        
        # Calculate target point (mesh center)
        target = self.mesh.centroid
        
        # Calculate distance if not provided
        if distance is None:
            # Use bounding sphere radius with some margin
            bounds_size = np.linalg.norm(self.mesh.bounds[1] - self.mesh.bounds[0])
            distance = bounds_size * 1.5
        
        # Convert spherical to cartesian coordinates
        azimuth_rad = np.radians(azimuth)
        elevation_rad = np.radians(elevation)
        
        # Calculate camera position
        camera_position = np.array([
            distance * np.cos(elevation_rad) * np.sin(azimuth_rad),
            distance * np.sin(elevation_rad),
            distance * np.cos(elevation_rad) * np.cos(azimuth_rad)
        ]) + target
        
        # Create a scene
        scene = self.mesh.scene()
        
        # Try trimesh's built-in rendering first
        try:
            # Set resolution
            scene.camera.resolution = self.resolution
            scene.camera.fov = [60, 60]  # Default FOV
            
            # Calculate camera transform matrix manually
            forward = target - camera_position
            forward = forward / np.linalg.norm(forward)
            
            right = np.cross(forward, [0, 1, 0])
            right = right / np.linalg.norm(right)
            
            up_corrected = np.cross(right, forward)
            
            # Create transformation matrix
            camera_transform = np.eye(4)
            camera_transform[0, :3] = right
            camera_transform[1, :3] = up_corrected
            camera_transform[2, :3] = -forward
            camera_transform[:3, 3] = camera_position
            
            scene.camera_transform = camera_transform
            
            # Render to PNG bytes
            png_bytes = scene.save_image(resolution=self.resolution, visible=True)
            
            # Convert bytes to PIL Image
            from io import BytesIO
            image = Image.open(BytesIO(png_bytes))
            
            # Convert RGBA to RGB if needed and apply background color
            if image.mode == 'RGBA':
                # Create background
                background = Image.new('RGB', image.size, self.background_color[:3])
                background.paste(image, mask=image.split()[3])  # Use alpha channel as mask
                image = background
            
            return image
        except Exception as e:
            # Fallback: create a simple orthographic projection
            print(f"  Warning: Advanced rendering failed ({e}), using matplotlib fallback")
            return self._simple_render(azimuth, elevation, distance)
    
    def _simple_render(self, azimuth: float, elevation: float, distance: float) -> Image.Image:
        """Simple fallback renderer using matplotlib."""
        try:
            import matplotlib
            matplotlib.use('Agg')  # Use non-interactive backend
            import matplotlib.pyplot as plt
            from mpl_toolkits.mplot3d import Axes3D
            from io import BytesIO
            
            # Create figure
            fig = plt.figure(figsize=(self.resolution[0]/100, self.resolution[1]/100), dpi=100)
            ax = fig.add_subplot(111, projection='3d')
            
            # Plot mesh
            ax.plot_trisurf(
                self.mesh.vertices[:, 0],
                self.mesh.vertices[:, 1],
                self.mesh.vertices[:, 2],
                triangles=self.mesh.faces,
                color='lightblue',
                edgecolor='none',
                alpha=0.9
            )
            
            # Set view angle
            ax.view_init(elev=elevation, azim=azimuth)
            
            # Set equal aspect ratio
            ax.set_box_aspect([1,1,1])
            
            # Remove axes
            ax.set_axis_off()
            ax.set_facecolor(tuple(c/255 for c in self.background_color[:3]))
            fig.patch.set_facecolor(tuple(c/255 for c in self.background_color[:3]))
            
            # Save to bytes
            buf = BytesIO()
            plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0, 
                       facecolor=fig.get_facecolor(), dpi=100)
            plt.close(fig)
            
            buf.seek(0)
            image = Image.open(buf)
            
            # Resize to exact resolution
            image = image.resize(self.resolution, Image.Resampling.LANCZOS)
            
            return image
            
        except Exception as e:
            print(f"  Error in fallback renderer: {e}")
            # Last resort: return a blank image with text
            image = Image.new('RGB', self.resolution, self.background_color[:3])
            return image
    
    def get_mesh_info(self) -> dict:
        """
        Get information about the loaded mesh.
        
        Returns:
            Dictionary with mesh information
        """
        if self.mesh is None:
            return {"loaded": False}
        
        return {
            "loaded": True,
            "path": self.mesh_path,
            "vertices": len(self.mesh.vertices),
            "faces": len(self.mesh.faces),
            "bounds": self.mesh.bounds.tolist(),
            "centroid": self.mesh.centroid.tolist(),
            "volume": self.mesh.volume,
            "is_watertight": self.mesh.is_watertight,
            "is_winding_consistent": self.mesh.is_winding_consistent
        }
