"""
Annotation Manager for CreateML JSON format.
Handles reading and writing annotations in the CreateML object detection format.
"""

import json
import os
from typing import Dict, List, Optional


class AnnotationManager:
    """Manages annotations in CreateML JSON format."""
    
    def __init__(self, folder_path: str):
        """
        Initialize the annotation manager.
        
        Args:
            folder_path: Path to the folder containing images
        """
        self.folder_path = folder_path
        self.annotations_file = os.path.join(folder_path, "annotations.json")
        self.annotations: List[Dict] = []
        self._load_annotations()
    
    def _load_annotations(self) -> None:
        """Load existing annotations from file if it exists."""
        if os.path.exists(self.annotations_file):
            try:
                with open(self.annotations_file, 'r') as f:
                    self.annotations = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.annotations = []
        else:
            self.annotations = []
    
    def save_annotations(self) -> None:
        """Save all annotations to the JSON file."""
        with open(self.annotations_file, 'w') as f:
            json.dump(self.annotations, f, indent=4)
    
    def get_image_annotations(self, image_name: str) -> List[Dict]:
        """
        Get annotations for a specific image.
        
        Args:
            image_name: Name of the image file (e.g., "image.jpg")
            
        Returns:
            List of annotation dictionaries for the image
        """
        for entry in self.annotations:
            if entry.get("imagefilename") == image_name:
                return entry.get("annotation", [])
        return []
    
    def set_image_annotations(self, image_name: str, annotations: List[Dict]) -> None:
        """
        Set annotations for a specific image.
        
        Args:
            image_name: Name of the image file
            annotations: List of annotation dictionaries
        """
        # Find existing entry and update it
        for entry in self.annotations:
            if entry.get("imagefilename") == image_name:
                entry["annotation"] = annotations
                return
        
        # If no existing entry, create new one
        self.annotations.append({
            "imagefilename": image_name,
            "annotation": annotations
        })
    
    def add_annotation(self, image_name: str, label: str, 
                       x: float, y: float, width: float, height: float) -> None:
        """
        Add a single annotation to an image.
        
        Args:
            image_name: Name of the image file
            label: Class label for the annotation
            x: X coordinate of bounding box center
            y: Y coordinate of bounding box center
            width: Width of bounding box
            height: Height of bounding box
        """
        annotation = {
            "label": label,
            "coordinates": {
                "x": x,
                "y": y,
                "width": width,
                "height": height
            }
        }
        
        # Find existing entry
        for entry in self.annotations:
            if entry.get("imagefilename") == image_name:
                entry["annotation"].append(annotation)
                return
        
        # Create new entry if image doesn't exist
        self.annotations.append({
            "imagefilename": image_name,
            "annotation": [annotation]
        })
    
    def remove_annotation(self, image_name: str, index: int) -> bool:
        """
        Remove an annotation from an image by index.
        
        Args:
            image_name: Name of the image file
            index: Index of the annotation to remove
            
        Returns:
            True if annotation was removed, False otherwise
        """
        for entry in self.annotations:
            if entry.get("imagefilename") == image_name:
                annotations = entry.get("annotation", [])
                if 0 <= index < len(annotations):
                    annotations.pop(index)
                    return True
        return False
    
    def get_all_labels(self) -> Dict[str, int]:
        """
        Get count of all labels across all images.
        
        Returns:
            Dictionary mapping label names to their counts
        """
        label_counts: Dict[str, int] = {}
        for entry in self.annotations:
            for annotation in entry.get("annotation", []):
                label = annotation.get("label", "")
                if label:
                    label_counts[label] = label_counts.get(label, 0) + 1
        return label_counts
    
    def get_total_annotations(self) -> int:
        """Get total number of annotations across all images."""
        total = 0
        for entry in self.annotations:
            total += len(entry.get("annotation", []))
        return total


def create_annotation(label: str, x: float, y: float, 
                      width: float, height: float) -> Dict:
    """
    Create a single annotation dictionary.
    
    Args:
        label: Class label
        x: X coordinate of center
        y: Y coordinate of center
        width: Width of bounding box
        height: Height of bounding box
        
    Returns:
        Annotation dictionary in CreateML format
    """
    return {
        "label": label,
        "coordinates": {
            "x": x,
            "y": y,
            "width": width,
            "height": height
        }
    }


def convert_corners_to_center(x1: float, y1: float, 
                               x2: float, y2: float) -> tuple:
    """
    Convert corner coordinates to center format.
    
    Args:
        x1, y1: Top-left corner
        x2, y2: Bottom-right corner
        
    Returns:
        Tuple of (center_x, center_y, width, height)
    """
    # Ensure x1 < x2 and y1 < y2
    if x1 > x2:
        x1, x2 = x2, x1
    if y1 > y2:
        y1, y2 = y2, y1
    
    width = x2 - x1
    height = y2 - y1
    center_x = x1 + width / 2
    center_y = y1 + height / 2
    
    return (center_x, center_y, width, height)


def convert_center_to_corners(x: float, y: float, 
                               width: float, height: float) -> tuple:
    """
    Convert center format to corner coordinates.
    
    Args:
        x, y: Center coordinates
        width, height: Dimensions
        
    Returns:
        Tuple of (x1, y1, x2, y2) - top-left and bottom-right corners
    """
    x1 = x - width / 2
    y1 = y - height / 2
    x2 = x + width / 2
    y2 = y + height / 2
    
    return (x1, y1, x2, y2)
