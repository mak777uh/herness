using System.Collections.ObjectModel;
using System.Windows;

namespace Herness.ComputerControl.WpfFixture;

public partial class MainWindow : Window
{
    private readonly ObservableCollection<FixtureRow> _rows = new()
    {
        new("alpha", "one"),
        new("beta", "two"),
        new("gamma", "three"),
    };

    public MainWindow()
    {
        InitializeComponent();
        RowsGrid.ItemsSource = _rows;
        PasswordInput.Password = "CC_FIXTURE_PASSWORD_SENTINEL_DO_NOT_LOG";
        StatusText.Text = "READY";
    }

    private void Save_Click(object sender, RoutedEventArgs e)
    {
        // Deterministic postcondition. The password sentinel is never read or logged.
        StatusText.Text = "SAVED";
    }

    private void Clear_Click(object sender, RoutedEventArgs e)
    {
        PrimaryInput.Clear();
        StatusText.Text = "CLEARED";
    }

    private void Reset_Click(object sender, RoutedEventArgs e)
    {
        PrimaryInput.Clear();
        EnabledCheck.IsChecked = true;
        ModeCombo.SelectedIndex = 0;
        ItemsList.SelectedIndex = -1;
        StatusText.Text = "READY";
    }
}

public sealed record FixtureRow(string Key, string Value);
