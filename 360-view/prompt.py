"""
Prompt management for 360-degree view generation.
Provides templates and utilities for generating angle-specific prompts.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class PromptConfig:
    """Configuration for a prompt test."""
    name: str
    base_description: str
    style_modifiers: str = ""
    quality_terms: str = "highly detailed, professional photography, 8k resolution"
    negative_elements: str = ""
    
    def to_dict(self) -> dict:
        """Convert to dictionary for saving metadata."""
        return {
            "name": self.name,
            "base_description": self.base_description,
            "style_modifiers": self.style_modifiers,
            "quality_terms": self.quality_terms,
            "negative_elements": self.negative_elements
        }


# Angle descriptions for 360-degree rotation
ANGLE_DESCRIPTIONS = {
    0: "front view, facing directly toward the camera",
    45: "front-right diagonal view, 45 degrees rotated to the right",
    90: "right side view, profile from the right side",
    135: "back-right diagonal view, 135 degrees rotated",
    180: "back view, rear facade facing the camera",
    225: "back-left diagonal view, 225 degrees rotated",
    270: "left side view, profile from the left side",
    315: "front-left diagonal view, 315 degrees rotated to the left"
}


# Camera and lighting instructions
CAMERA_INSTRUCTIONS = {
    "architectural": "wide-angle shot, eye-level perspective, consistent lighting across all angles",
    "cinematic": "cinematic composition, dramatic lighting, shallow depth of field",
    "photographic": "professional architectural photography, natural daylight, clean composition",
    "artistic": "artistic rendering, creative perspective, atmospheric lighting"
}


# Pre-defined test prompts for easy experimentation
PROMPT_LIBRARY = {
    "modern_skyscraper": PromptConfig(
        name="modern_skyscraper",
        base_description="a modern glass skyscraper with reflective blue-tinted windows, steel frame structure, minimalist design",
        style_modifiers="contemporary architecture, urban setting, clear blue sky background",
        quality_terms="highly detailed, professional architectural photography, 8k resolution, sharp focus"
    ),
    
    "victorian_mansion": PromptConfig(
        name="victorian_mansion",
        base_description="an ornate Victorian mansion with elaborate gingerbread trim, wraparound porch, turret towers, steep gabled roofs",
        style_modifiers="historic architecture, period-accurate details, warm sunset lighting",
        quality_terms="highly detailed, professional photography, intricate architectural details, 8k resolution"
    ),
    
    "japanese_temple": PromptConfig(
        name="japanese_temple",
        base_description="a traditional Japanese temple with curved tiled roofs, red wooden pillars, ornate gold decorations, surrounded by cherry blossom trees",
        style_modifiers="authentic Japanese architecture, serene atmosphere, soft natural lighting",
        quality_terms="highly detailed, professional photography, cultural accuracy, 8k resolution"
    ),
    
    "futuristic_building": PromptConfig(
        name="futuristic_building",
        base_description="a futuristic building with organic curved surfaces, bio-mimetic design, iridescent metallic exterior, floating garden terraces",
        style_modifiers="sci-fi architecture, innovative design, dramatic lighting with neon accents",
        quality_terms="highly detailed, concept art quality, photorealistic rendering, 8k resolution"
    ),
    
    "cottage": PromptConfig(
        name="cottage",
        base_description="a cozy stone cottage with a thatched roof, wooden shutters, climbing ivy on walls, flower garden in front",
        style_modifiers="rustic countryside setting, warm afternoon light, peaceful atmosphere",
        quality_terms="highly detailed, storybook illustration style, charming details, 8k resolution"
    ),
    
    "art_deco_tower": PromptConfig(
        name="art_deco_tower",
        base_description="an Art Deco skyscraper with geometric patterns, stepped setbacks, metallic gold and bronze accents, ornamental details",
        style_modifiers="1920s architectural style, elegant proportions, golden hour lighting",
        quality_terms="highly detailed, professional architectural photography, period-accurate, 8k resolution"
    )
}


def generate_angle_prompt(
    config: PromptConfig,
    angle: int,
    camera_style: str = "architectural",
    include_consistency_note: bool = True
) -> str:
    """
    Generate a prompt for a specific angle.
    
    Args:
        config: PromptConfig with base description and style
        angle: Rotation angle (0, 45, 90, 135, 180, 225, 270, 315)
        camera_style: Camera/lighting style from CAMERA_INSTRUCTIONS
        include_consistency_note: Whether to include consistency instructions
        
    Returns:
        Complete prompt string for the angle
    """
    angle_desc = ANGLE_DESCRIPTIONS.get(angle, "front view")
    camera_instr = CAMERA_INSTRUCTIONS.get(camera_style, CAMERA_INSTRUCTIONS["architectural"])
    
    prompt_parts = [
        f"Generate an image of {config.base_description}.",
        f"View: {angle_desc}.",
        f"{config.style_modifiers}." if config.style_modifiers else "",
        f"Camera: {camera_instr}.",
        f"{config.quality_terms}."
    ]
    
    if include_consistency_note and angle > 0:
        prompt_parts.append(
            "Maintain exact consistency with the previous views: same architectural style, "
            "materials, colors, proportions, and lighting conditions. Only change the viewing angle."
        )
    
    if config.negative_elements:
        prompt_parts.append(f"Avoid: {config.negative_elements}.")
    
    # Clean up empty strings and join
    prompt = " ".join(part for part in prompt_parts if part)
    
    return prompt


def get_all_angle_prompts(
    config: PromptConfig,
    angles: Optional[List[int]] = None,
    camera_style: str = "architectural"
) -> Dict[int, str]:
    """
    Generate prompts for all angles.
    
    Args:
        config: PromptConfig with base description and style
        angles: List of angles to generate (default: 8 standard angles)
        camera_style: Camera/lighting style
        
    Returns:
        Dictionary mapping angle to prompt string
    """
    if angles is None:
        angles = [0, 45, 90, 135, 180, 225, 270, 315]
    
    prompts = {}
    for angle in angles:
        prompts[angle] = generate_angle_prompt(
            config,
            angle,
            camera_style,
            include_consistency_note=(angle > 0)
        )
    
    return prompts


def add_custom_prompt(
    name: str,
    base_description: str,
    style_modifiers: str = "",
    quality_terms: str = "highly detailed, professional photography, 8k resolution",
    negative_elements: str = ""
) -> PromptConfig:
    """
    Create and add a custom prompt configuration.
    
    Args:
        name: Unique identifier for the prompt
        base_description: Main description of the building
        style_modifiers: Additional style information
        quality_terms: Quality and technical terms
        negative_elements: Things to avoid
        
    Returns:
        PromptConfig object
    """
    config = PromptConfig(
        name=name,
        base_description=base_description,
        style_modifiers=style_modifiers,
        quality_terms=quality_terms,
        negative_elements=negative_elements
    )
    
    # Add to library
    PROMPT_LIBRARY[name] = config
    
    return config


def list_available_prompts() -> List[str]:
    """Get list of all available prompt names."""
    return list(PROMPT_LIBRARY.keys())


def get_prompt_config(name: str) -> Optional[PromptConfig]:
    """Get a prompt configuration by name."""
    return PROMPT_LIBRARY.get(name)
