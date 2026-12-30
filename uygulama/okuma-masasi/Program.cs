using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Diagnostics;
using System.Text.Json;

namespace Ilim;

internal static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        if (args.Length != 1 || !ushort.TryParse(args[0], out var port) || port == 0) return;
        ApplicationConfiguration.Initialize();
        Application.Run(new Desk(port));
    }
}

sealed class Desk : Form
{
    const string Library = "https://islamarsivi.com/kutuphane/";
    readonly string local;
    readonly WebView2 books = new() { Dock = DockStyle.Fill };
    readonly WebView2 notes = new() { Dock = DockStyle.Fill };
    readonly SplitContainer split = new() { Dock = DockStyle.Fill, SplitterWidth = 5 };
    readonly ToolStrip bar = new() {
        Dock = DockStyle.Top, GripStyle = ToolStripGripStyle.Hidden,
        BackColor = Color.FromArgb(241, 245, 250), ForeColor = Color.FromArgb(26, 76, 137),
        Padding = new Padding(8, 6, 8, 6), Enabled = false, Renderer = new ToolStripSystemRenderer()
    };

    public Desk(ushort port)
    {
        local = $"http://127.0.0.1:{port}";
        Text = "İlim  ·  İslam Arşivi  —  Okuma masası";
        MinimumSize = new Size(830, 560);
        Size = new Size(1440, 910);
        StartPosition = FormStartPosition.CenterScreen;
        WindowState = FormWindowState.Maximized;
        split.Panel1.Controls.Add(books);
        split.Panel2.Controls.Add(notes);
        Controls.Add(split);
        Controls.Add(bar);
        Add("←", () => { if (books.CanGoBack) books.GoBack(); });
        Add("→", () => { if (books.CanGoForward) books.GoForward(); });
        Add("Kitaplar", () => books.Source = new Uri(Library + "?tab=kitaplar"));
        Add("Müellifler", () => books.Source = new Uri(Library + "?tab=muellifler"));
        Add("Tam metin ara", () => books.Source = new Uri(Library + "ara/"));
        bar.Items.Add(new ToolStripSeparator());
        Add("Kitabı nota ekle", () => SendBook(books.Source, books.CoreWebView2.DocumentTitle, ""));
        Add("Notlara dön", () => notes.Source = new Uri(local + "/#kutuphane/masa"));
        Shown += Open;
    }

    void Add(string label, Action command)
    {
        var item = new ToolStripButton(label) { Padding = new Padding(6, 4, 6, 4) };
        item.Click += (_, _) => command();
        bar.Items.Add(item);
    }

    bool IsLocal(Uri? address) => address?.GetLeftPart(UriPartial.Authority) == local;
    static bool IsLibrary(Uri address) => address.GetLeftPart(UriPartial.Authority) == "https://islamarsivi.com";

    void SendBook(Uri page, string title, string selection)
    {
        if (!IsLibrary(page) || !page.AbsolutePath.StartsWith("/kutuphane/kitap/")) {
            MessageBox.Show(this, "Önce soldaki katalogdan bir kitap açın.");
            return;
        }
        if (!IsLocal(notes.Source) || !notes.Source.Fragment.StartsWith("#kutuphane")) {
            MessageBox.Show(this, "Önce İlim’de İslam Arşivi paneline dönün.");
            return;
        }
        if (selection.Length > 8000 || page.AbsoluteUri.Length > 350) {
            MessageBox.Show(this, "Seçim 8.000, bağlantı 350 karakteri geçemez.");
            return;
        }
        notes.CoreWebView2.PostWebMessageAsJson(JsonSerializer.Serialize(new {
            type = "book", url = page.AbsoluteUri, title, selection
        }));
    }

    async void Open(object? sender, EventArgs e)
    {
        split.SplitterDistance = (int)(ClientSize.Width * .6);
        split.Panel1MinSize = 360;
        split.Panel2MinSize = 350;
        try {
            var profile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                       "Ilim", "OkumaMasasi");
            // Two independent top-level browsers. The catalogue gets no local host objects or note access.
            await Task.WhenAll(Initialize(books, Path.Combine(profile, "Katalog")),
                               Initialize(notes, Path.Combine(profile, "Notlar")));
            books.Source = new Uri(Library);
            notes.Source = new Uri(local + "/#kutuphane/masa");
            bar.Enabled = true;
        } catch (Exception ex) {
            MessageBox.Show(this, "Okuma masası açılamadı.\n" + ex.Message);
            Close();
        }
    }

    async Task Initialize(WebView2 view, string userData)
    {
        var env = await CoreWebView2Environment.CreateAsync(userDataFolder: userData);
        await view.EnsureCoreWebView2Async(env);
        var core = view.CoreWebView2;
        core.Settings.AreHostObjectsAllowed = false;
        core.Settings.IsWebMessageEnabled = view == notes;
        if (view == books) core.ContextMenuRequested += (_, e) => {
            var target = e.ContextMenuTarget;
            if (!target.HasSelection || target.IsEditable || books.Source is not Uri page ||
                !page.AbsolutePath.StartsWith("/kutuphane/kitap/")) return;
            var title = core.DocumentTitle;
            var selection = target.SelectionText;
            var item = env.CreateContextMenuItem("İlim’e alıntı ekle", null, CoreWebView2ContextMenuItemKind.Command);
            item.CustomItemSelected += (_, _) => BeginInvoke(() => SendBook(page, title, selection));
            e.MenuItems.Insert(0, item);
        };
        core.PermissionRequested += (_, e) => e.State = CoreWebView2PermissionState.Deny;
        core.NavigationStarting += (_, e) => {
            if (!Uri.TryCreate(e.Uri, UriKind.Absolute, out var u) ||
                !(view == notes ? IsLocal(u) : IsLibrary(u))) e.Cancel = true;
        };
        core.NewWindowRequested += (_, e) => {
            e.Handled = true;
            if (!e.IsUserInitiated || !Uri.TryCreate(e.Uri, UriKind.Absolute, out var url)) return;
            if (IsLibrary(url)) books.Source = url;
            else if (view == notes && url.Scheme == "https")
                Process.Start(new ProcessStartInfo(url.AbsoluteUri) { UseShellExecute = true });
        };
    }
}
