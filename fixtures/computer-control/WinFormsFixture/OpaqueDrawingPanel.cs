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
        const string english = "OCR-ONLY REGION 42";
        const string russian = "РУССКИЙ ТЕКСТ 42";
        var englishSize = e.Graphics.MeasureString(english, font);
        var russianSize = e.Graphics.MeasureString(russian, font);
        e.Graphics.DrawString(english, font, brush,
            Math.Max(8, (Width - englishSize.Width) / 2), 18);
        e.Graphics.DrawString(russian, font, brush,
            Math.Max(8, (Width - russianSize.Width) / 2), 56);
    }
}
