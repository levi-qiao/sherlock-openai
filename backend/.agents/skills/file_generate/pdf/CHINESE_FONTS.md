# Chinese Font Support in PDFs

## Problem

When using ReportLab to create PDFs with Chinese (or other CJK) text, you may encounter garbled characters or boxes instead of proper text display. This is because ReportLab's default built-in fonts (Helvetica, Times-Roman, Courier) only support Latin characters and do not include Chinese glyphs.

**IMPORTANT:** Font files are local files stored on disk. ReportLab reads them directly - **NO internet connection is required**.

## Root Cause

The issue occurs when:
1. Using default fonts like `Helvetica`, `Helvetica-Bold`, or `Times-Roman`
2. Attempting to render Chinese, Japanese, Korean, or other non-Latin characters
3. Not registering a TrueType font (.ttf or .ttc) that contains the required glyphs

## Solution

To display Chinese text correctly in ReportLab PDFs, you must:

1. **Register a Chinese-capable TrueType font**
2. **Use that font for all Chinese text**

### Step-by-Step Implementation

```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

def register_chinese_font():
    """Register a Chinese font. Returns the font name to use."""
    # Common Chinese font paths on different systems
    font_paths = [
        # Linux
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
        '/usr/share/fonts/truetype/arphic/uming.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
        # macOS
        '/System/Library/Fonts/STHeiti Light.ttc',
        '/System/Library/Fonts/PingFang.ttc',
        '/Library/Fonts/Arial Unicode.ttf',
        # Windows
        'C:/Windows/Fonts/msyh.ttc',  # Microsoft YaHei
        'C:/Windows/Fonts/simsun.ttc',  # SimSun
    ]

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                return 'ChineseFont'
            except Exception as e:
                continue

    raise Exception(
        "No Chinese font found. Please install a Chinese font package:\n"
        "Linux: sudo apt-get install fonts-wqy-zenhei\n"
        "macOS: System fonts should be available by default\n"
        "Windows: System fonts should be available by default"
    )

# Register the font once at the start
chinese_font = register_chinese_font()

# Use the Chinese font for text
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

c = canvas.Canvas("output.pdf", pagesize=A4)
width, height = A4

# Set the Chinese font before drawing text
c.setFont(chinese_font, 16)
c.drawString(100, height - 100, "你好世界")  # Hello World in Chinese

c.save()
```

### Using Platypus (SimpleDocTemplate)

```python
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register font
chinese_font = register_chinese_font()

# Create document
doc = SimpleDocTemplate("output.pdf", pagesize=A4)
styles = getSampleStyleSheet()

# Create a custom style with Chinese font
chinese_style = ParagraphStyle(
    'ChineseStyle',
    parent=styles['Normal'],
    fontName=chinese_font,
    fontSize=12,
)

# Build content
story = []
story.append(Paragraph("这是中文标题", chinese_style))
story.append(Spacer(1, 12))
story.append(Paragraph("这是正文内容...", chinese_style))

doc.build(story)
```

### Mixed English and Chinese Text

For documents with both English and Chinese text:

```python
# English text - can use default fonts
c.setFont('Helvetica', 12)
c.drawString(100, 200, "Hello")

# Chinese text - must use Chinese font
c.setFont(chinese_font, 12)
c.drawString(150, 200, "你好")
```

## Installing Chinese Fonts

**Note:** Font installation requires internet only during installation. Once installed, font files are stored locally and ReportLab reads them offline.

### Linux (Debian/Ubuntu)
```bash
sudo apt-get install fonts-wqy-zenhei fonts-wqy-microhei
# or
sudo apt-get install fonts-noto-cjk
```

### Linux (RHEL/CentOS/Fedora)
```bash
sudo yum install wqy-zenhei-fonts
# or
sudo dnf install google-noto-sans-cjk-fonts
```

### macOS
System fonts (STHeiti, PingFang) should work out of the box. If not:
```bash
# Install via Homebrew
brew tap homebrew/cask-fonts
brew install font-noto-sans-cjk
```

### Windows
Windows 10/11 includes Microsoft YaHei (msyh.ttc) and SimSun (simsun.ttc) by default. No additional installation needed.

### Offline Installation (Production Environments)

For production environments without internet access, see `/ops/docker/fonts/README.md` for:
- Bundling font files into Docker images
- Mounting font files at runtime
- Offline font installation methods

## Testing Font Availability

```python
import os

def check_chinese_fonts():
    """Print available Chinese font paths."""
    font_paths = [
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/System/Library/Fonts/STHeiti Light.ttc',
        'C:/Windows/Fonts/msyh.ttc',
    ]

    print("Available Chinese fonts:")
    for path in font_paths:
        if os.path.exists(path):
            print(f"  ✓ {path}")
        else:
            print(f"  ✗ {path}")

check_chinese_fonts()
```

## Best Practices

1. **Always register fonts at the start** of your script, before creating any PDFs
2. **Use try-except blocks** when registering fonts to handle missing font files gracefully
3. **Provide fallback options** by checking multiple font paths
4. **Document font requirements** in your project README
5. **Test on target platform** to ensure fonts are available

## Common Mistakes to Avoid

❌ **Wrong:** Using default fonts for Chinese text
```python
c.setFont('Helvetica', 12)
c.drawString(100, 100, "中文")  # Will show garbled text
```

✓ **Correct:** Register and use Chinese font
```python
chinese_font = register_chinese_font()
c.setFont(chinese_font, 12)
c.drawString(100, 100, "中文")  # Will display correctly
```

❌ **Wrong:** Not checking if font file exists
```python
pdfmetrics.registerFont(TTFont('Chinese', '/path/to/font.ttf'))  # May crash
```

✓ **Correct:** Check file existence first
```python
if os.path.exists('/path/to/font.ttf'):
    pdfmetrics.registerFont(TTFont('Chinese', '/path/to/font.ttf'))
```

## References

- [ReportLab User Guide - Fonts](https://www.reportlab.com/docs/reportlab-userguide.pdf) (Chapter 3)
- [WenQuanYi Fonts](http://wenq.org/wqy2/index.cgi?Home)
- [Google Noto CJK Fonts](https://github.com/googlefonts/noto-cjk)
