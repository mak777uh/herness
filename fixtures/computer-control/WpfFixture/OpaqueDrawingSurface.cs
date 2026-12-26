using System.Globalization;
using System.Windows;
using System.Windows.Media;

namespace Herness.ComputerControl.WpfFixture;

/// <summary>
/// Deliberately owner-drawn test surface with no custom AutomationPeer.
/// UIA coverage is expected to be partial; OCR may observe the rendered label.
/// </summary>
public sealed class OpaqueDrawingSurface : FrameworkElement
{
    public Brush Background { get; set; } = Brushes.White;

    protected override void OnRender(DrawingContext drawingContext)
    {
        base.OnRender(drawingContext);

        drawingContext.DrawRectangle(Background, null, new Rect(0, 0, ActualWidth, ActualHeight));
        var dpi = VisualTreeHelper.GetDpi(this);
        var text = new FormattedText(
            "OCR-ONLY REGION 42\\nРУССКИЙ ТЕКСТ 42",
            CultureInfo.InvariantCulture,
            FlowDirection.LeftToRight,
            new Typeface("Segoe UI"),
            18,
            Brushes.Black,
            dpi.PixelsPerDip);

        drawingContext.DrawText(
            text,
            new Point(Math.Max(8, (ActualWidth - text.Width) / 2),
                      Math.Max(8, (ActualHeight - text.Height) / 2)));
        drawingContext.DrawRoundedRectangle(
            null,
            new Pen(Brushes.DarkSlateGray, 2),
            new Rect(5, 5, Math.Max(0, ActualWidth - 10), Math.Max(0, ActualHeight - 10)),
            4,
            4);
    }
}
