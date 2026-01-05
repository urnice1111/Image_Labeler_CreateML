"""
CreateML Image Labeler - Main Application
A tool for preparing image datasets for Apple's CreateML object detection training.
"""

import tkinter as tk
from tkinter import ttk
import sys


class MainMenu:
    """Main menu window for the application."""
    
    def __init__(self):
        """Initialize the main menu."""
        self.root = tk.Tk()
        self.root.title("CreateML Image Tool")
        self.root.geometry("400x350")
        self.root.resizable(False, False)
        
        # Center the window
        self.root.eval('tk::PlaceWindow . center')
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Set up the user interface."""
        # Main frame with padding
        main_frame = ttk.Frame(self.root, padding="30")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame, 
            text="CreateML Image Tool",
            font=('Helvetica', 20, 'bold')
        )
        title_label.pack(pady=(0, 10))
        
        # Subtitle
        subtitle_label = ttk.Label(
            main_frame,
            text="Prepare image datasets for object detection",
            font=('Helvetica', 11),
            foreground='gray'
        )
        subtitle_label.pack(pady=(0, 30))
        
        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill=tk.X)
        
        # Image Splitter button
        splitter_frame = ttk.Frame(buttons_frame)
        splitter_frame.pack(fill=tk.X, pady=(0, 15))
        
        splitter_btn = ttk.Button(
            splitter_frame,
            text="Image Splitter",
            command=self._open_splitter,
            width=25
        )
        splitter_btn.pack()
        
        splitter_desc = ttk.Label(
            splitter_frame,
            text="Split images into train/test folders",
            font=('Helvetica', 9),
            foreground='gray'
        )
        splitter_desc.pack(pady=(5, 0))
        
        # Image Labeler button
        labeler_frame = ttk.Frame(buttons_frame)
        labeler_frame.pack(fill=tk.X, pady=(0, 15))
        
        labeler_btn = ttk.Button(
            labeler_frame,
            text="Image Labeler",
            command=self._open_labeler,
            width=25
        )
        labeler_btn.pack()
        
        labeler_desc = ttk.Label(
            labeler_frame,
            text="Annotate images with bounding boxes",
            font=('Helvetica', 9),
            foreground='gray'
        )
        labeler_desc.pack(pady=(5, 0))
        
        # Spacer
        ttk.Frame(buttons_frame).pack(fill=tk.X, pady=10)
        
        # Exit button
        exit_btn = ttk.Button(
            buttons_frame,
            text="Exit",
            command=self.root.quit,
            width=15
        )
        exit_btn.pack()
        
        # Version info
        version_label = ttk.Label(
            main_frame,
            text="v1.0",
            font=('Helvetica', 9),
            foreground='lightgray'
        )
        version_label.pack(side=tk.BOTTOM, pady=(20, 0))
    
    def _open_splitter(self) -> None:
        """Open the image splitter window."""
        from splitter import run_splitter
        run_splitter(self.root)
    
    def _open_labeler(self) -> None:
        """Open the image labeler window."""
        from labeler import run_labeler
        run_labeler(self.root)
    
    def run(self) -> None:
        """Run the application."""
        self.root.mainloop()


def main():
    """Main entry point."""
    app = MainMenu()
    app.run()


if __name__ == "__main__":
    main()

