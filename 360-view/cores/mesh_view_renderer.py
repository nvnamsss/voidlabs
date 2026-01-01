"""
Mesh view renderer using trimesh and pyrender.
Renders 3D meshes from specified camera positions and directions.
"""

import numpy as np
import trimesh
import pyrender
from PIL import Image
from typing import Tuple, Optional, Union
from pathlib import Path


class MeshViewRenderer:
    """Renderer for 3D meshes with configurable camera views."""
    
    def __init__(
        self,
        mesh_path: Optional[str] = None,
        resolution: Tuple[int, int] = (512, 512),
        background_color: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
    ):
        """
        Initialize mesh view renderer.
        
        Args:
            mesh_path: Path to mesh file (obj, ply, stl, etc.)
            resolution: Output image resolution (width, height)
            background_color: RGBA background color (0-1 range)
        """
        self.resolution = resolution
        self.background_color = np.array(background_color)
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
    
    def render_view(
        self,
        camera_position: Union[np.ndarray, Tuple[float, float, float]],
        camera_target: Union[np.ndarray, Tuple[float, float, float]],
        up_vector: Union[np.ndarray, Tuple[float, float, float]] = (0, 1, 0),
        fov: float = 60.0,
        ambient_light: float = 0.3,
        directional_light: bool = True
    ) -> Image.Image:
        """
        Render mesh from specified camera view.
        
        Args:
            camera_position: Camera position in 3D space (x, y, z)
            camera_target: Point the camera is looking at (x, y, z)
            up_vector: Camera up direction (default: y-up)
            fov: Field of view in degrees
            ambient_light: Ambient light intensity (0-1)
            directional_light: Whether to add directional light
            
        Returns:
            Rendered image as PIL Image
        """
        if self.mesh is None:
            raise ValueError("No mesh loaded. Call load_mesh() first.")
        
        # Convert to numpy arrays
        camera_position = np.array(camera_position, dtype=np.float32)
        camera_target = np.array(camera_target, dtype=np.float32)
        up_vector = np.array(up_vector, dtype=np.float32)
        
        # Create pyrender scene
        scene = pyrender.Scene(
            bg_color=self.background_color,
            ambient_light=np.ones(3) * ambient_light
        )
        
        # Add mesh to scene
        mesh_pr = pyrender.Mesh.from_trimesh(self.mesh, smooth=True)
        scene.add(mesh_pr)
        
        # Calculate camera transform (look-at matrix)
        camera_transform = self._create_look_at_matrix(
            camera_position, camera_target, up_vector
        )
        
        # Create camera
        camera = pyrender.PerspectiveCamera(
            yfov=np.radians(fov),
            aspectRatio=self.resolution[0] / self.resolution[1]
        )
        scene.add(camera, pose=camera_transform)
        
        # Add directional light if requested
        if directional_light:
            # Add light from camera direction
            light = pyrender.DirectionalLight(color=np.ones(3), intensity=3.0)
            scene.add(light, pose=camera_transform)
            
            # Add fill light from opposite side
            fill_light = pyrender.DirectionalLight(color=np.ones(3), intensity=1.0)
            fill_transform = self._create_look_at_matrix(
                -camera_position * 0.5, camera_target, up_vector
            )
            scene.add(fill_light, pose=fill_transform)
        
        # Render
        renderer = pyrender.OffscreenRenderer(
            viewport_width=self.resolution[0],
            viewport_height=self.resolution[1]
        )
        
        color, depth = renderer.render(scene)
        renderer.delete()
        
        # Convert to PIL Image
        image = Image.fromarray(color)
        
        return image
    
    def render_from_angle(
        self,
        azimuth: float,
        elevation: float = 0.0,
        distance: Optional[float] = None,
        target: Optional[Union[np.ndarray, Tuple[float, float, float]]] = None,
        **kwargs
    ) -> Image.Image:
        """
        Render mesh from spherical coordinates (azimuth/elevation).
        
        Args:
            azimuth: Horizontal angle in degrees (0=front, 90=right, 180=back, 270=left)
            elevation: Vertical angle in degrees (0=horizontal, 90=top, -90=bottom)
            distance: Camera distance from target (auto-calculated if None)
            target: Point to look at (mesh center if None)
            **kwargs: Additional arguments passed to render_view()
            
        Returns:
            Rendered image as PIL Image
        """
        if self.mesh is None:
            raise ValueError("No mesh loaded. Call load_mesh() first.")
        
        # Calculate target point (mesh center)
        if target is None:
            target = self.mesh.centroid
        else:
            target = np.array(target, dtype=np.float32)
        
        # Calculate distance if not provided
        if distance is None:
            # Use bounding sphere radius with some margin
            bounds_size = np.linalg.norm(self.mesh.bounds[1] - self.mesh.bounds[0])
            distance = bounds_size * 1.5
        
        # Convert spherical to cartesian coordinates
        # Azimuth: 0=front (looking at -Z), 90=right (+X), 180=back (+Z), 270=left (-X)
        # Elevation: 0=horizontal, positive=above, negative=below
        azimuth_rad = np.radians(azimuth)
        elevation_rad = np.radians(elevation)
        
        # Calculate camera position
        camera_position = np.array([
            distance * np.cos(elevation_rad) * np.sin(azimuth_rad),
            distance * np.sin(elevation_rad),
            distance * np.cos(elevation_rad) * np.cos(azimuth_rad)
        ]) + target
        
        return self.render_view(
            camera_position=camera_position,
            camera_target=target,
            **kwargs
        )
    
    def render_turntable(
        self,
        num_views: int = 8,
        elevation: float = 0.0,
        **kwargs
    ) -> list[Image.Image]:
        """
        Render turntable animation (multiple views around the mesh).
        
        Args:
            num_views: Number of views to render
            elevation: Camera elevation angle
            **kwargs: Additional arguments passed to render_from_angle()
            
        Returns:
            List of rendered images
        """
        images = []
        for i in range(num_views):
            azimuth = (360.0 / num_views) * i
            image = self.render_from_angle(
                azimuth=azimuth,
                elevation=elevation,
                **kwargs
            )
            images.append(image)
        
        return images
    
    def _create_look_at_matrix(
        self,
        eye: np.ndarray,
        target: np.ndarray,
        up: np.ndarray
    ) -> np.ndarray:
        """
        Create a look-at transformation matrix.
        
        Args:
            eye: Camera position
            target: Point to look at
            up: Up direction
            
        Returns:
            4x4 transformation matrix
        """
        # Calculate forward direction (from eye to target)
        forward = target - eye
        forward = forward / np.linalg.norm(forward)
        
        # Calculate right direction
        right = np.cross(forward, up)
        right = right / np.linalg.norm(right)
        
        # Recalculate up direction
        up_corrected = np.cross(right, forward)
        
        # Create rotation matrix (camera looks down -Z axis in OpenGL)
        rotation = np.eye(4)
        rotation[0, :3] = right
        rotation[1, :3] = up_corrected
        rotation[2, :3] = -forward
        
        # Create translation matrix
        translation = np.eye(4)
        translation[:3, 3] = eye
        
        # Combine rotation and translation
        transform = translation @ rotation
        
        return transform
    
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
