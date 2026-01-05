"""
Image Splitter Tool.
Randomly distributes images from a source folder into train and test folders.
"""

import os
import random
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List, Optional, Tuple


# Supported image extensions
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp'}


def get_image_files(folder_path: str) -> List[str]:
    """
    Get all image files from a folder.
    
    Args:
        folder_path: Path to the folder to scan
        
    Returns:
        List of image file names
    """
    if not os.path.isdir(folder_path):
        return []
    
    image_files = []
    for filename in os.listdir(folder_path):
        ext = os.path.splitext(filename)[1].lower()
        if ext in IMAGE_EXTENSIONS:
            image_files.append(filename)
    
    return sorted(image_files)


def split_images(source_folder: str, train_folder: str, test_folder: str,
                 progress_callback=None) -> Tuple[int, int]:
    """
    Split images from source folder into train and test folders.
    
    Logic:
    - If >= 130 images: 100 for train, 30 for test
    - If < 130 images: 70% for train, 30% for test
    
    Args:
        source_folder: Path to source folder containing images
        train_folder: Path to destination train folder
        test_folder: Path to destination test folder
        progress_callback: Optional callback function(current, total) for progress
        
    Returns:
        Tuple of (train_count, test_count)
    """
    # Get all image files
    image_files = get_image_files(source_folder)
    total_images = len(image_files)
    
    if total_images == 0:
        return (0, 0)
    
    # Shuffle for randomness
    random.shuffle(image_files)
    
    # Calculate split
    if total_images >= 130:
        train_count = 100
        test_count = 30
    else:
        train_count = int(total_images * 0.7)
        test_count = total_images - train_count
    
    # Split the files
    train_files = image_files[:train_count]
    test_files = image_files[train_count:train_count + test_count]
    
    # Create destination folders if they don't exist
    os.makedirs(train_folder, exist_ok=True)
    os.makedirs(test_folder, exist_ok=True)
    
    # Copy files to train folder
    for i, filename in enumerate(train_files):
        src = os.path.join(source_folder, filename)
        dst = os.path.join(train_folder, filename)
        shutil.copy2(src, dst)
        if progress_callback:
            progress_callback(i + 1, train_count + len(test_files))
    
    # Copy files to test folder
    for i, filename in enumerate(test_files):
        src = os.path.join(source_folder, filename)
        dst = os.path.join(test_folder, filename)
        shutil.copy2(src, dst)
        if progress_callback:
            progress_callback(train_count + i + 1, train_count + len(test_files))
    
    return (len(train_files), len(test_files))


class ImageSplitterWindow:
    """GUI window for the image splitter tool."""
    
    def __init__(self, parent: Optional[tk.Tk] = None):
        """
        Initialize the splitter window.
        
        Args:
            parent: Optional parent window
        """
        if parent:
            self.window = tk.Toplevel(parent)
        else:
            self.window = tk.Tk()
        
        self.window.title("Image Splitter")
        self.window.geometry("550x400")
        self.window.resizable(False, False)
        
        # Variables for folder paths
        self.source_path = tk.StringVar()
        self.train_path = tk.StringVar()
        self.test_path = tk.StringVar()
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Set up the user interface."""
        # Main frame with padding
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Image Splitter", 
                                font=('Helvetica', 16, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Description
        desc_text = ("Split images from a source folder into train and test folders.\n"
                     "• If ≥130 images: 100 train, 30 test\n"
                     "• If <130 images: 70% train, 30% test")
        desc_label = ttk.Label(main_frame, text=desc_text, justify=tk.LEFT)
        desc_label.pack(pady=(0, 20))
        
        # Folder selection frame
        folder_frame = ttk.LabelFrame(main_frame, text="Folder Selection", padding="10")
        folder_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Source folder
        self._create_folder_row(folder_frame, "Source Folder:", self.source_path, 0)
        
        # Train folder
        self._create_folder_row(folder_frame, "Train Folder:", self.train_path, 1)
        
        # Test folder
        self._create_folder_row(folder_frame, "Test Folder:", self.test_path, 2)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, 
                                            maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Select folders and click Split Images")
        self.status_label.pack(pady=(0, 15))
        
        # Buttons frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        # Split button
        self.split_button = ttk.Button(button_frame, text="Split Images", 
                                        command=self._do_split)
        self.split_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Close button
        close_button = ttk.Button(button_frame, text="Close", 
                                  command=self.window.destroy)
        close_button.pack(side=tk.RIGHT)
    
    def _create_folder_row(self, parent: ttk.Frame, label_text: str, 
                           var: tk.StringVar, row: int) -> None:
        """Create a folder selection row."""
        label = ttk.Label(parent, text=label_text, width=15)
        label.grid(row=row, column=0, sticky=tk.W, pady=5)
        
        entry = ttk.Entry(parent, textvariable=var, width=35)
        entry.grid(row=row, column=1, padx=(0, 10), pady=5)
        
        browse_btn = ttk.Button(parent, text="Browse...", 
                                command=lambda: self._browse_folder(var))
        browse_btn.grid(row=row, column=2, pady=5)
    
    def _browse_folder(self, var: tk.StringVar) -> None:
        """Open folder browser dialog."""
        folder = filedialog.askdirectory(title="Select Folder")
        if folder:
            var.set(folder)
            self._update_source_info()
    
    def _update_source_info(self) -> None:
        """Update status with source folder information."""
        source = self.source_path.get()
        if source and os.path.isdir(source):
            images = get_image_files(source)
            count = len(images)
            if count >= 130:
                info = f"Found {count} images. Will split: 100 train, 30 test"
            elif count > 0:
                train_n = int(count * 0.7)
                test_n = count - train_n
                info = f"Found {count} images. Will split: {train_n} train, {test_n} test"
            else:
                info = "No images found in source folder"
            self.status_label.config(text=info)
    
    def _update_progress(self, current: int, total: int) -> None:
        """Update progress bar."""
        if total > 0:
            self.progress_var.set((current / total) * 100)
        self.window.update_idletasks()
    
    def _do_split(self) -> None:
        """Execute the image splitting."""
        source = self.source_path.get()
        train = self.train_path.get()
        test = self.test_path.get()
        
        # Validate paths
        if not source:
            messagebox.showerror("Error", "Please select a source folder")
            return
        if not train:
            messagebox.showerror("Error", "Please select a train folder")
            return
        if not test:
            messagebox.showerror("Error", "Please select a test folder")
            return
        
        if not os.path.isdir(source):
            messagebox.showerror("Error", "Source folder does not exist")
            return
        
        # Check for images
        images = get_image_files(source)
        if not images:
            messagebox.showerror("Error", "No images found in source folder")
            return
        
        # Confirm if train/test folders already have files
        existing_train = get_image_files(train) if os.path.isdir(train) else []
        existing_test = get_image_files(test) if os.path.isdir(test) else []
        
        if existing_train or existing_test:
            result = messagebox.askyesno(
                "Warning",
                f"Train folder has {len(existing_train)} images.\n"
                f"Test folder has {len(existing_test)} images.\n\n"
                "Continue and add more images?"
            )
            if not result:
                return
        
        # Disable button during operation
        self.split_button.config(state=tk.DISABLED)
        self.status_label.config(text="Splitting images...")
        self.progress_var.set(0)
        
        try:
            train_count, test_count = split_images(
                source, train, test, 
                progress_callback=self._update_progress
            )
            
            self.progress_var.set(100)
            self.status_label.config(
                text=f"Done! Copied {train_count} to train, {test_count} to test"
            )
            messagebox.showinfo(
                "Success",
                f"Successfully split images!\n\n"
                f"Train: {train_count} images\n"
                f"Test: {test_count} images"
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to split images:\n{str(e)}")
            self.status_label.config(text="Error occurred during split")
        finally:
            self.split_button.config(state=tk.NORMAL)
    
    def run(self) -> None:
        """Run the window's main loop."""
        self.window.mainloop()


def run_splitter(parent: Optional[tk.Tk] = None) -> None:
    """
    Run the image splitter as a standalone window or as a child window.
    
    Args:
        parent: Optional parent Tk window
    """
    splitter = ImageSplitterWindow(parent)
    if parent is None:
        splitter.run()


if __name__ == "__main__":
    run_splitter()

