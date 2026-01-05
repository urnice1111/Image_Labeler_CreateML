"""
Image Labeler Tool for CreateML.
GUI application for annotating images with bounding boxes.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, simpledialog
from typing import List, Optional, Tuple, Dict
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from annotation_manager import (
    AnnotationManager, 
    convert_corners_to_center, 
    convert_center_to_corners
)


# Supported image extensions
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp'}

# Canvas size
CANVAS_WIDTH = 700
CANVAS_HEIGHT = 500


def get_image_files(folder_path: str) -> List[str]:
    """Get all image files from a folder, sorted by name."""
    if not os.path.isdir(folder_path):
        return []
    
    image_files = []
    for filename in os.listdir(folder_path):
        ext = os.path.splitext(filename)[1].lower()
        if ext in IMAGE_EXTENSIONS:
            image_files.append(filename)
    
    return sorted(image_files)


class ImageLabelerWindow:
    """GUI window for the image labeler tool."""
    
    def __init__(self, parent: Optional[tk.Tk] = None):
        """Initialize the labeler window."""
        if parent:
            self.window = tk.Toplevel(parent)
        else:
            self.window = tk.Tk()
        
        self.window.title("Image Labeler - CreateML")
        self.window.geometry("1100x800")
        self.window.minsize(1000, 700)
        
        # Data
        self.folder_path: str = ""
        self.image_files: List[str] = []
        self.current_index: int = 0
        self.annotation_manager: Optional[AnnotationManager] = None
        
        # Label classes (stored in memory during session)
        self.label_classes: List[str] = []
        self.selected_class: Optional[str] = None
        
        # Current image data
        self.current_image: Optional[Image.Image] = None
        self.display_image: Optional[ImageTk.PhotoImage] = None
        self.scale_factor: float = 1.0
        self.offset_x: int = 0
        self.offset_y: int = 0
        
        # Drawing state
        self.drawing: bool = False
        self.start_x: int = 0
        self.start_y: int = 0
        self.current_rect: Optional[int] = None
        self.pending_box: Optional[Tuple[float, float, float, float]] = None
        
        # Current image annotations (in display coordinates)
        self.current_annotations: List[Dict] = []
        self.annotation_rects: List[int] = []  # Canvas rectangle IDs
        
        self._setup_ui()
        self._bind_events()
    
    def _setup_ui(self) -> None:
        """Set up the user interface."""
        # Main container
        main_container = ttk.Frame(self.window)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Top toolbar
        self._setup_toolbar(main_container)
        
        # Main content area (canvas + side panel)
        content_frame = ttk.Frame(main_container)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Left side: Canvas
        self._setup_canvas(content_frame)
        
        # Right side: Controls and info
        self._setup_side_panel(content_frame)
        
        # Bottom: Pie chart
        self._setup_chart(main_container)
    
    def _setup_toolbar(self, parent: ttk.Frame) -> None:
        """Set up the top toolbar."""
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X)
        
        # Open folder button
        open_btn = ttk.Button(toolbar, text="Open Folder", command=self._open_folder)
        open_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Navigation
        self.prev_btn = ttk.Button(toolbar, text="◀ Prev", command=self._prev_image, 
                                   state=tk.DISABLED)
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.next_btn = ttk.Button(toolbar, text="Next ▶", command=self._next_image,
                                   state=tk.DISABLED)
        self.next_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Save button
        self.save_btn = ttk.Button(toolbar, text="Save", command=self._save_annotations,
                                   state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT, padx=(0, 20))
        
        # Image counter
        self.counter_label = ttk.Label(toolbar, text="No folder loaded")
        self.counter_label.pack(side=tk.LEFT)
        
        # Current file name
        self.filename_label = ttk.Label(toolbar, text="", font=('Helvetica', 10, 'bold'))
        self.filename_label.pack(side=tk.RIGHT)
    
    def _setup_canvas(self, parent: ttk.Frame) -> None:
        """Set up the image canvas."""
        canvas_frame = ttk.LabelFrame(parent, text="Image Canvas", padding="5")
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, width=CANVAS_WIDTH, height=CANVAS_HEIGHT,
                                bg='#2d2d2d', cursor='crosshair')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Instructions
        self.instructions_label = ttk.Label(
            canvas_frame, 
            text="Click and drag to draw bounding boxes. Select a class before drawing.",
            foreground='gray'
        )
        self.instructions_label.pack(pady=(5, 0))
    
    def _setup_side_panel(self, parent: ttk.Frame) -> None:
        """Set up the right side panel with controls."""
        side_panel = ttk.Frame(parent, width=280)
        side_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        side_panel.pack_propagate(False)
        
        # Label Classes section
        classes_frame = ttk.LabelFrame(side_panel, text="Label Classes", padding="5")
        classes_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Add class button
        add_class_frame = ttk.Frame(classes_frame)
        add_class_frame.pack(fill=tk.X, pady=(0, 5))
        
        add_class_btn = ttk.Button(add_class_frame, text="+ Add Class", 
                                   command=self._add_class)
        add_class_btn.pack(side=tk.LEFT)
        
        delete_class_btn = ttk.Button(add_class_frame, text="Delete Selected",
                                      command=self._delete_class)
        delete_class_btn.pack(side=tk.RIGHT)
        
        # Class listbox
        self.class_listbox = tk.Listbox(classes_frame, height=6, exportselection=False)
        self.class_listbox.pack(fill=tk.X, pady=(5, 0))
        self.class_listbox.bind('<<ListboxSelect>>', self._on_class_select)
        
        # Selected class indicator
        self.selected_class_label = ttk.Label(classes_frame, text="Selected: None",
                                              font=('Helvetica', 9, 'italic'))
        self.selected_class_label.pack(fill=tk.X, pady=(5, 0))
        
        # Annotations section
        annotations_frame = ttk.LabelFrame(side_panel, text="Current Image Annotations", 
                                           padding="5")
        annotations_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Annotations listbox with scrollbar
        ann_list_frame = ttk.Frame(annotations_frame)
        ann_list_frame.pack(fill=tk.BOTH, expand=True)
        
        ann_scrollbar = ttk.Scrollbar(ann_list_frame)
        ann_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.annotations_listbox = tk.Listbox(ann_list_frame, height=8,
                                              yscrollcommand=ann_scrollbar.set)
        self.annotations_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ann_scrollbar.config(command=self.annotations_listbox.yview)
        
        # Delete annotation button
        delete_ann_btn = ttk.Button(annotations_frame, text="Delete Selected Annotation",
                                    command=self._delete_annotation)
        delete_ann_btn.pack(fill=tk.X, pady=(5, 0))
        
        # Stats section
        stats_frame = ttk.LabelFrame(side_panel, text="Statistics", padding="5")
        stats_frame.pack(fill=tk.X)
        
        self.stats_label = ttk.Label(stats_frame, text="Total annotations: 0")
        self.stats_label.pack(fill=tk.X)
    
    def _setup_chart(self, parent: ttk.Frame) -> None:
        """Set up the pie chart at the bottom."""
        chart_frame = ttk.LabelFrame(parent, text="Label Distribution", padding="5")
        chart_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Create matplotlib figure
        self.fig = Figure(figsize=(10, 2.5), dpi=100)
        self.fig.patch.set_facecolor('#f0f0f0')
        self.ax = self.fig.add_subplot(111)
        
        # Embed in Tkinter
        self.chart_canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.chart_canvas.get_tk_widget().pack(fill=tk.X)
        
        self._update_chart()
    
    def _bind_events(self) -> None:
        """Bind mouse events for drawing."""
        self.canvas.bind('<ButtonPress-1>', self._on_mouse_down)
        self.canvas.bind('<B1-Motion>', self._on_mouse_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_mouse_up)
        
        # Keyboard shortcuts
        self.window.bind('<Left>', lambda e: self._prev_image())
        self.window.bind('<Right>', lambda e: self._next_image())
        self.window.bind('<Control-s>', lambda e: self._save_annotations())
    
    def _open_folder(self) -> None:
        """Open a folder containing images."""
        folder = filedialog.askdirectory(title="Select Image Folder")
        if not folder:
            return
        
        # Save current annotations before switching
        if self.annotation_manager:
            self._save_annotations()
        
        self.folder_path = folder
        self.image_files = get_image_files(folder)
        
        if not self.image_files:
            messagebox.showwarning("Warning", "No images found in the selected folder")
            return
        
        # Initialize annotation manager
        self.annotation_manager = AnnotationManager(folder)
        
        # Reset to first image
        self.current_index = 0
        self._load_current_image()
        self._update_navigation_state()
        self._update_chart()
    
    def _load_current_image(self) -> None:
        """Load and display the current image."""
        if not self.image_files or self.current_index >= len(self.image_files):
            return
        
        filename = self.image_files[self.current_index]
        filepath = os.path.join(self.folder_path, filename)
        
        try:
            # Load image
            self.current_image = Image.open(filepath)
            
            # Calculate scaling to fit canvas
            canvas_width = self.canvas.winfo_width() or CANVAS_WIDTH
            canvas_height = self.canvas.winfo_height() or CANVAS_HEIGHT
            
            img_width, img_height = self.current_image.size
            
            # Calculate scale to fit while maintaining aspect ratio
            scale_x = canvas_width / img_width
            scale_y = canvas_height / img_height
            self.scale_factor = min(scale_x, scale_y, 1.0)  # Don't upscale
            
            # Calculate display size
            display_width = int(img_width * self.scale_factor)
            display_height = int(img_height * self.scale_factor)
            
            # Calculate offset to center image
            self.offset_x = (canvas_width - display_width) // 2
            self.offset_y = (canvas_height - display_height) // 2
            
            # Create display image
            display_img = self.current_image.resize((display_width, display_height), 
                                                     Image.Resampling.LANCZOS)
            self.display_image = ImageTk.PhotoImage(display_img)
            
            # Clear canvas and draw image
            self.canvas.delete('all')
            self.canvas.create_image(self.offset_x, self.offset_y, 
                                     anchor=tk.NW, image=self.display_image)
            
            # Load annotations for this image
            self._load_image_annotations()
            
            # Update UI
            self.counter_label.config(
                text=f"Image {self.current_index + 1} of {len(self.image_files)}"
            )
            self.filename_label.config(text=filename)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image:\n{str(e)}")
    
    def _load_image_annotations(self) -> None:
        """Load and display annotations for the current image."""
        if not self.annotation_manager or not self.image_files:
            return
        
        filename = self.image_files[self.current_index]
        self.current_annotations = self.annotation_manager.get_image_annotations(filename)
        
        # Clear existing rectangles
        for rect_id in self.annotation_rects:
            self.canvas.delete(rect_id)
        self.annotation_rects = []
        
        # Draw annotations
        for ann in self.current_annotations:
            self._draw_annotation(ann)
        
        # Update annotations listbox
        self._update_annotations_listbox()
    
    def _draw_annotation(self, annotation: Dict) -> int:
        """Draw an annotation rectangle on the canvas."""
        coords = annotation.get('coordinates', {})
        label = annotation.get('label', '')
        
        # Convert from center coordinates to corners
        x1, y1, x2, y2 = convert_center_to_corners(
            coords.get('x', 0),
            coords.get('y', 0),
            coords.get('width', 0),
            coords.get('height', 0)
        )
        
        # Scale to display coordinates
        x1_display = x1 * self.scale_factor + self.offset_x
        y1_display = y1 * self.scale_factor + self.offset_y
        x2_display = x2 * self.scale_factor + self.offset_x
        y2_display = y2 * self.scale_factor + self.offset_y
        
        # Choose color based on label
        color = self._get_label_color(label)
        
        # Draw rectangle
        rect_id = self.canvas.create_rectangle(
            x1_display, y1_display, x2_display, y2_display,
            outline=color, width=2
        )
        self.annotation_rects.append(rect_id)
        
        # Draw label text
        self.canvas.create_text(
            x1_display, y1_display - 5,
            text=label, anchor=tk.SW, fill=color, font=('Helvetica', 9, 'bold')
        )
        
        return rect_id
    
    def _get_label_color(self, label: str) -> str:
        """Get a consistent color for a label."""
        colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', 
                  '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9']
        
        if label in self.label_classes:
            index = self.label_classes.index(label) % len(colors)
            return colors[index]
        return '#FFFFFF'
    
    def _update_annotations_listbox(self) -> None:
        """Update the annotations listbox."""
        self.annotations_listbox.delete(0, tk.END)
        
        for i, ann in enumerate(self.current_annotations):
            label = ann.get('label', 'unknown')
            coords = ann.get('coordinates', {})
            x = coords.get('x', 0)
            y = coords.get('y', 0)
            w = coords.get('width', 0)
            h = coords.get('height', 0)
            text = f"{i+1}. {label} @ ({x:.0f}, {y:.0f}) {w:.0f}x{h:.0f}"
            self.annotations_listbox.insert(tk.END, text)
    
    def _update_navigation_state(self) -> None:
        """Update navigation button states."""
        has_images = len(self.image_files) > 0
        
        self.prev_btn.config(state=tk.NORMAL if has_images and self.current_index > 0 
                            else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if has_images and 
                            self.current_index < len(self.image_files) - 1 
                            else tk.DISABLED)
        self.save_btn.config(state=tk.NORMAL if has_images else tk.DISABLED)
    
    def _prev_image(self) -> None:
        """Go to previous image."""
        if self.current_index > 0:
            self._save_current_image_annotations()
            self.current_index -= 1
            self._load_current_image()
            self._update_navigation_state()
    
    def _next_image(self) -> None:
        """Go to next image."""
        if self.current_index < len(self.image_files) - 1:
            self._save_current_image_annotations()
            self.current_index += 1
            self._load_current_image()
            self._update_navigation_state()
    
    def _save_current_image_annotations(self) -> None:
        """Save annotations for the current image."""
        if not self.annotation_manager or not self.image_files:
            return
        
        filename = self.image_files[self.current_index]
        self.annotation_manager.set_image_annotations(filename, self.current_annotations)
    
    def _save_annotations(self) -> None:
        """Save all annotations to file."""
        if not self.annotation_manager:
            return
        
        self._save_current_image_annotations()
        self.annotation_manager.save_annotations()
        self._update_stats()
        
    # ==================== Drawing Methods ====================
    
    def _on_mouse_down(self, event) -> None:
        """Handle mouse button press - start drawing."""
        if not self.current_image:
            return
        
        # Check if click is within image bounds
        if not self._is_within_image(event.x, event.y):
            return
        
        self.drawing = True
        self.start_x = event.x
        self.start_y = event.y
        
        # Create temporary rectangle
        self.current_rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y,
            outline='#00FF00', width=2, dash=(4, 4)
        )
    
    def _on_mouse_drag(self, event) -> None:
        """Handle mouse drag - update rectangle."""
        if not self.drawing or not self.current_rect:
            return
        
        # Clamp to image bounds
        x = max(self.offset_x, min(event.x, self.offset_x + 
                int(self.current_image.size[0] * self.scale_factor)))
        y = max(self.offset_y, min(event.y, self.offset_y + 
                int(self.current_image.size[1] * self.scale_factor)))
        
        self.canvas.coords(self.current_rect, self.start_x, self.start_y, x, y)
    
    def _on_mouse_up(self, event) -> None:
        """Handle mouse release - finish drawing."""
        if not self.drawing:
            return
        
        self.drawing = False
        
        # Get final coordinates
        x = max(self.offset_x, min(event.x, self.offset_x + 
                int(self.current_image.size[0] * self.scale_factor)))
        y = max(self.offset_y, min(event.y, self.offset_y + 
                int(self.current_image.size[1] * self.scale_factor)))
        
        # Check if box is big enough
        width = abs(x - self.start_x)
        height = abs(y - self.start_y)
        
        if width < 10 or height < 10:
            # Too small, delete
            if self.current_rect:
                self.canvas.delete(self.current_rect)
                self.current_rect = None
            return
        
        # Convert display coordinates to image coordinates
        x1_img = (min(self.start_x, x) - self.offset_x) / self.scale_factor
        y1_img = (min(self.start_y, y) - self.offset_y) / self.scale_factor
        x2_img = (max(self.start_x, x) - self.offset_x) / self.scale_factor
        y2_img = (max(self.start_y, y) - self.offset_y) / self.scale_factor
        
        # Convert to center format
        center_x, center_y, box_width, box_height = convert_corners_to_center(
            x1_img, y1_img, x2_img, y2_img
        )
        
        # Store pending box
        self.pending_box = (center_x, center_y, box_width, box_height)
        
        # Check if a class is selected
        if self.selected_class:
            self._add_pending_annotation()
        else:
            # Prompt user to select a class
            messagebox.showinfo(
                "Select Class",
                "Please select a label class from the list, then the box will be added."
            )
    
    def _add_pending_annotation(self) -> None:
        """Add the pending annotation with the selected class."""
        if not self.pending_box or not self.selected_class:
            return
        
        center_x, center_y, box_width, box_height = self.pending_box
        
        # Create annotation
        annotation = {
            "label": self.selected_class,
            "coordinates": {
                "x": round(center_x, 1),
                "y": round(center_y, 1),
                "width": round(box_width, 1),
                "height": round(box_height, 1)
            }
        }
        
        # Add to current annotations
        self.current_annotations.append(annotation)
        
        # Clear temporary rectangle
        if self.current_rect:
            self.canvas.delete(self.current_rect)
            self.current_rect = None
        
        # Draw permanent annotation
        self._draw_annotation(annotation)
        
        # Update listbox
        self._update_annotations_listbox()
        
        # Clear pending box
        self.pending_box = None
        
        # Update chart
        self._save_current_image_annotations()
        self._update_chart()
        self._update_stats()
    
    def _is_within_image(self, x: int, y: int) -> bool:
        """Check if coordinates are within the displayed image."""
        if not self.current_image:
            return False
        
        img_width = int(self.current_image.size[0] * self.scale_factor)
        img_height = int(self.current_image.size[1] * self.scale_factor)
        
        return (self.offset_x <= x <= self.offset_x + img_width and
                self.offset_y <= y <= self.offset_y + img_height)
    
    # ==================== Class Management Methods ====================
    
    def _add_class(self) -> None:
        """Add a new label class."""
        class_name = simpledialog.askstring(
            "Add Class",
            "Enter the name for the new label class:",
            parent=self.window
        )
        
        if class_name:
            class_name = class_name.strip()
            if class_name and class_name not in self.label_classes:
                self.label_classes.append(class_name)
                self._update_class_listbox()
    
    def _delete_class(self) -> None:
        """Delete the selected label class."""
        selection = self.class_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a class to delete")
            return
        
        index = selection[0]
        class_name = self.label_classes[index]
        
        result = messagebox.askyesno(
            "Confirm Delete",
            f"Delete class '{class_name}'?\n\n"
            "Note: Existing annotations with this class will not be deleted."
        )
        
        if result:
            self.label_classes.pop(index)
            if self.selected_class == class_name:
                self.selected_class = None
                self.selected_class_label.config(text="Selected: None")
            self._update_class_listbox()
    
    def _update_class_listbox(self) -> None:
        """Update the class listbox."""
        self.class_listbox.delete(0, tk.END)
        for cls in self.label_classes:
            self.class_listbox.insert(tk.END, cls)
    
    def _on_class_select(self, event) -> None:
        """Handle class selection."""
        selection = self.class_listbox.curselection()
        if selection:
            index = selection[0]
            self.selected_class = self.label_classes[index]
            self.selected_class_label.config(text=f"Selected: {self.selected_class}")
            
            # If there's a pending box, add it now
            if self.pending_box:
                self._add_pending_annotation()
    
    def _delete_annotation(self) -> None:
        """Delete the selected annotation."""
        selection = self.annotations_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an annotation to delete")
            return
        
        index = selection[0]
        
        if 0 <= index < len(self.current_annotations):
            # Remove from list
            self.current_annotations.pop(index)
            
            # Redraw all annotations
            self._redraw_annotations()
            
            # Update listbox
            self._update_annotations_listbox()
            
            # Update chart
            self._save_current_image_annotations()
            self._update_chart()
            self._update_stats()
    
    def _redraw_annotations(self) -> None:
        """Redraw all annotations on the canvas."""
        # Clear existing rectangles
        for rect_id in self.annotation_rects:
            self.canvas.delete(rect_id)
        self.annotation_rects = []
        
        # Redraw image first
        if self.display_image:
            self.canvas.delete('all')
            self.canvas.create_image(self.offset_x, self.offset_y,
                                     anchor=tk.NW, image=self.display_image)
        
        # Draw all annotations
        for ann in self.current_annotations:
            self._draw_annotation(ann)
    
    # ==================== Chart Methods ====================
    
    def _update_chart(self) -> None:
        """Update the pie chart with current label distribution."""
        self.ax.clear()
        
        if not self.annotation_manager:
            self.ax.text(0.5, 0.5, 'No data', ha='center', va='center',
                        fontsize=12, color='gray')
            self.ax.axis('off')
            self.chart_canvas.draw()
            return
        
        label_counts = self.annotation_manager.get_all_labels()
        
        if not label_counts:
            self.ax.text(0.5, 0.5, 'No annotations yet', ha='center', va='center',
                        fontsize=12, color='gray')
            self.ax.axis('off')
            self.chart_canvas.draw()
            return
        
        # Create pie chart
        labels = list(label_counts.keys())
        sizes = list(label_counts.values())
        colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7',
                  '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9']
        
        # Use consistent colors
        chart_colors = [colors[i % len(colors)] for i in range(len(labels))]
        
        wedges, texts, autotexts = self.ax.pie(
            sizes, labels=labels, autopct='%1.1f%%',
            colors=chart_colors, startangle=90
        )
        
        # Style the chart
        for autotext in autotexts:
            autotext.set_fontsize(8)
        for text in texts:
            text.set_fontsize(9)
        
        self.ax.axis('equal')
        self.fig.tight_layout()
        self.chart_canvas.draw()
    
    def _update_stats(self) -> None:
        """Update statistics display."""
        if self.annotation_manager:
            total = self.annotation_manager.get_total_annotations()
            self.stats_label.config(text=f"Total annotations: {total}")
        else:
            self.stats_label.config(text="Total annotations: 0")
    
    def run(self) -> None:
        """Run the window's main loop."""
        self.window.mainloop()


def run_labeler(parent: Optional[tk.Tk] = None) -> None:
    """
    Run the image labeler as a standalone window or as a child window.
    
    Args:
        parent: Optional parent Tk window
    """
    labeler = ImageLabelerWindow(parent)
    if parent is None:
        labeler.run()


if __name__ == "__main__":
    run_labeler()

