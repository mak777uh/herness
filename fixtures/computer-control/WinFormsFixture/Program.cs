namespace Herness.ComputerControl.WinFormsFixture;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        ApplicationConfiguration.Initialize();
        Application.Run(new FixtureForm());
    }
}
