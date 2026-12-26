using System.Drawing;
using System.Windows.Forms;

namespace Herness.ComputerControl.WinFormsFixture;

/// <summary>Owner-drawn panel with no semantic child controls; intended for OCR comparison.</summary>
public sealed class OpaqueDrawingPanel : Panel
{
    public OpaqueDrawingPanel()
    {
        Name = "cc.canvas.opaque";
        AccessibleName = "Owner drawn test region";
        DoubleBuffered = true;
        Height = 110;
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);
        e.Graphics.Clear(Color.FromArgb(244, 244, 244));
        using var pen = new Pen(Color.DarkSlateGray, 2);
        e.Graphics.DrawRectangle(pen, 5, 5, Math.Max(0, Width - 11), Math.Max(0, Height - 11));
        using var font = new Font("Segoe UI", 18, FontStyle.Regular);
        using var brush = new SolidBrush(Color.Black);
        const string label = "OCR-ONLY REGION 42";
        var size = e.Graphics.MeasureString(label, font);
        e.Graphics.DrawString(label, font, brush,
            Math.Max(8, (Width - size.Width) / 2),
            Math.Max(8, (Height - size.Height) / 2));
    }
}
