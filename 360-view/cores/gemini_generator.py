"""
Gemini API wrapper for image generation.
"""

import time
from typing import List, Optional
from PIL import Image
import io
import google.generativeai as genai


class GeminiImageGenerator:
    """Wrapper for Gemini API image generation."""
    
    def __init__(self, api_key: str, model: str = "gemini-2.0-flash-image"):
        """
        Initialize Gemini image generator.
        
        Args:
            api_key: Google API key for Gemini
            model: Model name to use
        """
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required")
        
        genai.configure(api_key=api_key)
        self.model_name = model
        self.model = genai.GenerativeModel(model)
    
    def generate_image(
        self,
        prompt: str,
        reference_images: Optional[List[Image.Image]] = None,
        num_images: int = 1,
        quality: str = "high",
        seed: Optional[int] = None
    ) -> List[Image.Image]:
        """
        Generate images using Gemini.
        
        Args:
            prompt: Text prompt for generation
            reference_images: Previous images for consistency
            num_images: Number of images to generate
            quality: Image quality setting
            seed: Random seed for reproducibility
            
        Returns:
            List of generated PIL Images
        """
        # Build content parts
        parts = []
        
        # Add reference images if provided
        if reference_images:
            for img in reference_images:
                parts.append(img)
        
        # Add text prompt
        parts.append(prompt)
        
        # Configure generation
        # generation_config = {
        #     "temperature": 0.4,
        #     "top_p": 0.95,
        #     "top_k": 40,
        #     "max_output_tokens": 8192,
        # }
        
        # if seed is not None:
        #     generation_config["seed"] = seed
        
        # Generate content
        try:
            response = self.model.generate_content(
                contents=parts,
                # generation_config=generation_config,
                safety_settings={
                    "HARASSMENT": "block_none",
                    "HATE": "block_none",
                    "SEXUAL": "block_none",
                    "DANGEROUS": "block_none"
                }
            )
            
            for part in response.parts:
                if part.text is not None:
                    print(part.text) 
            # Extract images from response
            images = []
            if hasattr(response, 'candidates') and response.candidates:
                for candidate in response.candidates:
                    if hasattr(candidate, 'content') and candidate.content:
                        for part in candidate.content.parts:
                            # Check for inline_data with image
                            if part.text is not None:
                                print(part.text)
                            if part.inline_data is not None:
                                image_bytes = part.inline_data.data
                                image = Image.open(io.BytesIO(image_bytes))
                                images.append(image)
                                
                                if len(images) >= num_images:
                                    break
                    
                    if len(images) >= num_images:
                        break
            
            if not images:
                print(f"Warning: No images generated. Response: {response}")
                return []
            
            return images
            
        except Exception as e:
            print(f"Error generating image: {e}")
            raise
    
    def generate_with_retry(
        self,
        prompt: str,
        reference_images: Optional[List[Image.Image]] = None,
        num_images: int = 1,
        max_retries: int = 3,
        retry_delay: int = 2
    ) -> List[Image.Image]:
        """
        Generate images with retry logic.
        
        Args:
            prompt: Text prompt
            reference_images: Previous images
            num_images: Number of images to generate
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds
            
        Returns:
            List of generated images
        """
        for attempt in range(max_retries):
            try:
                images = self.generate_image(
                    prompt=prompt,
                    reference_images=reference_images,
                    num_images=num_images
                )
                
                if images:
                    return images
                
                print(f"Attempt {attempt + 1}/{max_retries}: No images generated, retrying...")
                
            except Exception as e:
                print(f"Attempt {attempt + 1}/{max_retries} failed: {e}")
                
                if attempt < max_retries - 1:
                    print(f"Waiting {retry_delay} seconds before retry...")
                    time.sleep(retry_delay)
                else:
                    raise
        
        raise RuntimeError(f"Failed to generate images after {max_retries} attempts")
