using System;
using System.Windows.Forms;
using System.Drawing;
class FixtureForm : Form {
    public FixtureForm() {
        this.Text = "AV-FIXTURE-WINFORMS";
        this.Size = new Size(400, 300);
        var label = new Label { Text = "Name:", Location = new Point(10, 20), AutoSize = true };
        var edit = new TextBox { Name = "NameBox", Location = new Point(60, 18), Width = 200 };
        var btn = new Button { Text = "Save", Name = "SaveBtn", Location = new Point(60, 50), Width = 80 };
        var chk = new CheckBox { Text = "Agree", Name = "AgreeChk", Location = new Point(60, 85) };
        this.Controls.AddRange(new Control[] { label, edit, btn, chk });
    }
    [STAThread]
    static void Main(string[] args) {
        int wait = 10;
        if (args.Length > 0) int.TryParse(args[0], out wait);
        Application.Run(new FixtureForm());
    }
}