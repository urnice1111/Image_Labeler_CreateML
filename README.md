![Python tool for preparing image datasets for Apple's CreateML object detection training.](image.png)
# CreateML Image Labeler

## Features

### 1. Image Splitter
Randomly distributes images from a source folder into train and test folders:
- If >= 130 images: 100 for train, 30 for test
- If < 130 images: 70% for train, 30% for test

### 2. Image Labeler
A GUI tool to annotate images with bounding boxes:
- Draw bounding boxes by clicking and dragging
- Manage label classes (add/delete)
- View annotation statistics with pie chart
- Exports in CreateML JSON format

## Installation

```bash
pip install -r requirements.txt
```

## Usage

Run the main application:

```bash
python main.py
```

### Image Splitter
1. Select "Image Splitter" from the main menu
2. Choose source folder containing images
3. Choose destination train folder
4. Choose destination test folder
5. Click "Split Images"

### Image Labeler
1. Select "Image Labeler" from the main menu
2. Choose folder containing images to annotate
3. Add label classes using the "Add Class" button
4. Draw bounding boxes by clicking and dragging on the image
5. Select a label class to assign to the drawn box
6. Navigate between images with Prev/Next buttons
7. Annotations are auto-saved to `annotations.json`

## Output Format

The labeler outputs annotations in CreateML format:

```json
[
  {
    "image": "image_filename.jpg",
    "annotations": [
      {
        "label": "class_name",
        "coordinates": {
          "x": 100,
          "y": 100,
          "width": 50,
          "height": 50
        }
      }
    ]
  }
]
```

Note: Coordinates use center-point format (x, y are the center of the bounding box).

## Supported Image Formats

- JPEG (.jpg, .jpeg)
- PNG (.png)
- GIF (.gif)
- BMP (.bmp)

