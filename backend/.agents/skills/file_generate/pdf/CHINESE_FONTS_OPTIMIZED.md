# Chinese Font Support - Quick Reference

## The Problem

ReportLab's default fonts (Helvetica, Times-Roman) **do NOT support Chinese**. Using them for Chinese text results in garbled characters or boxes (□□□).

## The Solution (3 Steps)

### 1. Check if font exists (Docker environment)

```python
import os
font_path = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
print(f"Font exists: {os.path.exists(font_path)}")
```

### 2. Register the font (do ONCE at script start)

```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register Chinese font
pdfmetrics.registerFont(TTFont('Chinese', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))
```

### 3. Use the font for Chinese text

```python
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

c = canvas.Canvas("output.pdf", pagesize=A4)
width, height = A4

# Set Chinese font before drawing Chinese text
c.setFont('Chinese', 16)
c.drawString(100, height - 100, "你好世界")

c.save()
```

## Complete Example

```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

# Step 1: Register font (do this ONCE)
pdfmetrics.registerFont(TTFont('Chinese', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))

# Step 2: Create PDF
c = canvas.Canvas("output.pdf", pagesize=A4)
width, height = A4

# Step 3: Use Chinese font for Chinese text
c.setFont('Chinese', 16)
c.drawString(100, height - 100, "这是中文标题")

# Can mix with English (use default font)
c.setFont('Helvetica', 12)
c.drawString(100, height - 130, "English text")

c.save()
```

## Using Platypus (for complex documents)

```python
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register font
pdfmetrics.registerFont(TTFont('Chinese', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))

# Create document
doc = SimpleDocTemplate("output.pdf", pagesize=A4)
styles = getSampleStyleSheet()

# Create Chinese style
chinese_style = ParagraphStyle(
    'ChineseStyle',
    parent=styles['Normal'],
    fontName='Chinese',
    fontSize=12,
)

# Build content
story = []
story.append(Paragraph("这是中文段落", chinese_style))
story.append(Spacer(1, 12))
story.append(Paragraph("更多中文内容...", chinese_style))

doc.build(story)
```

## Font Paths

| Environment | Font Path |
|-------------|-----------|
| Docker (Linux) | `/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc` |
| Windows | `C:/Windows/Fonts/msyh.ttc` (Microsoft YaHei) |
| macOS | `/System/Library/Fonts/PingFang.ttc` |

## Auto-Detection Pattern

```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

def get_chinese_font():
    """Returns the name of a registered Chinese font."""
    font_paths = [
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',  # Docker/Linux
        'C:/Windows/Fonts/msyh.ttc',  # Windows
        '/System/Library/Fonts/PingFang.ttc',  # macOS
    ]

    for path in font_paths:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont('Chinese', path))
            return 'Chinese'

    raise Exception("No Chinese font found! Font must be installed in Docker image.")

# Use it
chinese_font = get_chinese_font()
c.setFont(chinese_font, 16)
c.drawString(100, 100, "中文")
```

## Common Mistakes

❌ **Wrong:** Using default font for Chinese
```python
c.setFont('Helvetica', 12)
c.drawString(100, 100, "中文")  # Shows □□□
```

✅ **Correct:** Register and use Chinese font
```python
pdfmetrics.registerFont(TTFont('Chinese', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))
c.setFont('Chinese', 12)
c.drawString(100, 100, "中文")  # Shows correctly
```

## Troubleshooting

### "Font file not found"
```bash
# Check if font exists in Docker container
ls -la /usr/share/fonts/truetype/wqy/wqy-zenhei.ttc

# Should see: 17MB file
```

If missing, the Docker image wasn't built correctly. Font should be installed during image build.

### "Still shows boxes"
Make sure you:
1. Registered the font BEFORE creating the canvas
2. Used `c.setFont('Chinese', size)` BEFORE `drawString`
3. Used the correct font name ('Chinese' in our examples)

### "Mixed English/Chinese layout issues"
You can switch fonts mid-document:
```python
c.setFont('Helvetica', 12)
c.drawString(100, 100, "Hello ")

c.setFont('Chinese', 12)
c.drawString(150, 100, "你好")
```

## Font Information

**wqy-zenhei.ttc** (文泉驿正黑)
- Size: 17 MB
- Type: TrueType Collection (3 font variants)
- License: GPLv2 (commercial use OK)
- Coverage: Chinese (Simplified/Traditional), Japanese, Korean
- Path in Docker: `/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc`

This font is pre-installed in the Docker image. No installation needed at runtime.
