using System.Drawing;
using System.Windows.Forms;

namespace Herness.ComputerControl.WinFormsFixture;

public sealed class FixtureForm : Form
{
    private readonly TextBox _primaryInput;
    private readonly TextBox _passwordInput;
    private readonly CheckBox _enabled;
    private readonly ComboBox _mode;
    private readonly ListBox _items;
    private readonly Label _status;
    private readonly DataGridView _grid;

    public FixtureForm()
    {
        Text = "Herness Computer Control WinForms Fixture";
        Name = "cc.window.root";
        AccessibleName = "Herness WinForms fixture";
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(920, 680);
        MinimumSize = new Size(760, 560);

        var root = new TableLayoutPanel
        {
            Name = "cc.layout.root",
            Dock = DockStyle.Fill,
            Padding = new Padding(18),
            ColumnCount = 1,
            RowCount = 5,
        };
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 48));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 54));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 54));
        root.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 42));
        Controls.Add(root);

        _status = new Label
        {
            Name = "cc.text.status",
            AccessibleName = "Status",
            Text = "READY",
            Dock = DockStyle.Fill,
            Font = new Font(Font, FontStyle.Bold),
            TextAlign = ContentAlignment.MiddleLeft,
        };
        root.Controls.Add(_status, 0, 0);

        var inputRow = new FlowLayoutPanel { Name = "cc.layout.inputs", Dock = DockStyle.Fill };
        _primaryInput = new TextBox
        {
            Name = "cc.edit.primary",
            AccessibleName = "Primary input",
            Width = 400,
        };
        var clear = new Button
        {
            Name = "cc.button.clear",
            AccessibleName = "Clear",
            Text = "Clear",
            AutoSize = true,
        };
        clear.Click += (_, _) =>
        {
            _primaryInput.Clear();
            _status.Text = "CLEARED";
        };
        inputRow.Controls.Add(new Label { Text = "Primary input", AutoSize = true, Padding = new Padding(0, 8, 8, 0) });
        inputRow.Controls.Add(_primaryInput);
        inputRow.Controls.Add(clear);
        root.Controls.Add(inputRow, 0, 1);

        var optionsRow = new FlowLayoutPanel { Name = "cc.layout.options", Dock = DockStyle.Fill };
        _passwordInput = new TextBox
        {
            Name = "cc.password.sentinel",
            AccessibleName = "Password sentinel",
            UseSystemPasswordChar = true,
            Width = 220,
        };
        _passwordInput.Text = "CC_FIXTURE_PASSWORD_SENTINEL_DO_NOT_LOG";
        _enabled = new CheckBox
        {
            Name = "cc.check.enabled",
            AccessibleName = "Enabled",
            Text = "Enabled",
            Checked = true,
            AutoSize = true,
        };
        _mode = new ComboBox
        {
            Name = "cc.combo.mode",
            AccessibleName = "Mode",
            DropDownStyle = ComboBoxStyle.DropDownList,
            Width = 140,
        };
        _mode.Items.AddRange(["Safe", "Read only", "Test mode"]);
        _mode.SelectedIndex = 0;
        optionsRow.Controls.Add(new Label { Text = "Password", AutoSize = true, Padding = new Padding(0, 8, 8, 0) });
        optionsRow.Controls.Add(_passwordInput);
        optionsRow.Controls.Add(_enabled);
        optionsRow.Controls.Add(_mode);
        root.Controls.Add(optionsRow, 0, 2);

        var content = new TableLayoutPanel
        {
            Name = "cc.layout.content",
            Dock = DockStyle.Fill,
            ColumnCount = 2,
            RowCount = 1,
        };
        content.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 35));
        content.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 65));
        root.Controls.Add(content, 0, 3);

        _items = new ListBox
        {
            Name = "cc.list.items",
            AccessibleName = "Fixture items",
            Dock = DockStyle.Fill,
        };
        _items.Items.AddRange(["Item Alpha", "Item Beta", "Item Gamma", "Item Delta", "Item Epsilon"]);
        content.Controls.Add(_items, 0, 0);

        var right = new TableLayoutPanel
        {
            Name = "cc.layout.right",
            Dock = DockStyle.Fill,
            ColumnCount = 1,
            RowCount = 2,
        };
        right.RowStyles.Add(new RowStyle(SizeType.Percent, 65));
        right.RowStyles.Add(new RowStyle(SizeType.Percent, 35));

        _grid = new DataGridView
        {
            Name = "cc.grid.rows",
            AccessibleName = "Fixture rows",
            Dock = DockStyle.Fill,
            ReadOnly = true,
            AllowUserToAddRows = false,
            RowHeadersVisible = false,
            AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill,
        };
        _grid.Columns.Add("key", "Key");
        _grid.Columns.Add("value", "Value");
        _grid.Rows.Add("alpha", "one");
        _grid.Rows.Add("beta", "two");
        _grid.Rows.Add("gamma", "three");
        right.Controls.Add(_grid, 0, 0);

        right.Controls.Add(new OpaqueDrawingPanel
        {
            Name = "cc.canvas.opaque",
            AccessibleName = "Owner drawn OCR test region",
            Dock = DockStyle.Fill,
            Margin = new Padding(0, 10, 0, 0),
        }, 0, 1);
        content.Controls.Add(right, 1, 0);

        var actions = new FlowLayoutPanel { Name = "cc.layout.actions", Dock = DockStyle.Fill };
        var save = new Button
        {
            Name = "cc.button.save",
            AccessibleName = "Save",
            Text = "Save",
            AutoSize = true,
        };
        save.Click += (_, _) => _status.Text = "SAVED";
        var reset = new Button
        {
            Name = "cc.button.reset",
            AccessibleName = "Reset",
            Text = "Reset",
            AutoSize = true,
        };
        reset.Click += (_, _) =>
        {
            _primaryInput.Clear();
            _enabled.Checked = true;
            _mode.SelectedIndex = 0;
            _items.ClearSelected();
            _status.Text = "READY";
        };
        actions.Controls.Add(save);
        actions.Controls.Add(reset);
        root.Controls.Add(actions, 0, 4);
    }
}
