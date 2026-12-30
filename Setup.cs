using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Reflection;
using System.Windows.Forms;
using Microsoft.Win32;
using System.Threading;
using System.Security.Cryptography;
[assembly: AssemblyTitle("密笺 for Win")]
[assembly: AssemblyProduct("密笺 for Win")]
class Setup {
    const string Title="密笺 for Win";
    const string SubKey=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\MiJianWin";
    static string Folder(Environment.SpecialFolder f) {return Environment.GetFolderPath(f);}
    static string home=Path.Combine(Folder(Environment.SpecialFolder.LocalApplicationData),@"Programs\MiJian");
    static string app=Path.Combine(home,"MiJian.exe");
    static string remove=Path.Combine(home,"Uninstall.exe");
    static string desktop=Path.Combine(Folder(Environment.SpecialFolder.DesktopDirectory),Title+".lnk");
    static string menu=Path.Combine(Folder(Environment.SpecialFolder.Programs),Title+".lnk");
    static Stream resource(string n){return Assembly.GetExecutingAssembly().GetManifestResourceStream(n);}
    static void write(string name,string path){
        string part=path+"."+Guid.NewGuid().ToString("N")+".new";
        using(var input=resource(name))using(var output=new FileStream(part,FileMode.CreateNew)) input.CopyTo(output);
        if(File.Exists(path))File.Replace(part,path,null);else File.Move(part,path);
    }
    static void link(string path){
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic shortcut=shell.CreateShortcut(path);
        shortcut.TargetPath=app;shortcut.WorkingDirectory=home;shortcut.IconLocation=app+",0";shortcut.Save();
    }
    static bool running(){
        Mutex mutex;
        if(!Mutex.TryOpenExisting(@"Local\MiJianDesktop",out mutex))return false;
        mutex.Dispose();MessageBox.Show("请先在密笺主界面点击「退出密笺」，再重试。",Title);return true;
    }
#if UNINSTALL
    static CheckBox DataChoice(){
        return new CheckBox{Text="同时删除本机个人数据（不可撤销）",Checked=false,
            AutoSize=true,ForeColor=Color.Firebrick,Margin=new Padding(0,16,0,6)};
    }
    static bool AskRemoval(out bool erase){
        erase=false;
        using(var f=new Form{Text="卸载 "+Title,StartPosition=FormStartPosition.CenterScreen,
            FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,MinimizeBox=false,
            AutoSize=true,AutoSizeMode=AutoSizeMode.GrowAndShrink,Font=new Font("Microsoft YaHei UI",10)}){
            var body=new FlowLayoutPanel{AutoSize=true,FlowDirection=FlowDirection.TopDown,
                WrapContents=false,Padding=new Padding(20)};
            var check=DataChoice();
            var hint=new Label{AutoSize=true,MaximumSize=new Size(460,0)};
            Action refresh=delegate{
                hint.Text=check.Checked?
                    "将删除当前和历史私钥、通讯录、群名单、本机设置和登录信息。没有备份可能永久无法解密旧消息。":
                    "默认保留密钥、通讯录、群名单、设置和登录信息，重新安装后可继续使用。";
            };
            check.CheckedChanged+=delegate{refresh();};refresh();
            var ok=new Button{Text="卸载",AutoSize=true,DialogResult=DialogResult.OK};
            var cancel=new Button{Text="取消",AutoSize=true,DialogResult=DialogResult.Cancel};
            var row=new FlowLayoutPanel{AutoSize=true,Margin=new Padding(0,14,0,0)};
            row.Controls.AddRange(new Control[]{cancel,ok});
            body.Controls.AddRange(new Control[]{
                new Label{Text="卸载密笺并移除快捷方式？",AutoSize=true},check,hint,
                new Label{Text="不会删除云端备份、公开公钥或另行导出的文件。",AutoSize=true},row});
            f.Controls.Add(body);f.AcceptButton=cancel;f.CancelButton=cancel;
            if(f.ShowDialog()!=DialogResult.OK)return false;
            erase=check.Checked;
            return !erase || MessageBox.Show("请确认已备份需要的密钥。永久删除本机个人数据并卸载？",
                Title,MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)==DialogResult.Yes;
        }
    }
    static void RemoveAccount(string directory,bool erase){
        if(!erase)return;
        try{
            if((File.GetAttributes(directory)&FileAttributes.ReparsePoint)!=0)
                throw new IOException("账户目录是链接，已取消删除。");
        }catch(DirectoryNotFoundException){return;}catch(FileNotFoundException){return;}
        foreach(string name in new[]{"account.tmp","account.dpapi"}){
            string file=Path.Combine(directory,name);
            File.Delete(file);
        }
    }
#endif
    [STAThread]static int Main(string[] args){
        try{
#if UNINSTALL
            if(running())return 1;
            Application.EnableVisualStyles();
            bool erase;
            if(!AskRemoval(out erase))return 0;
            bool created;
            using(var guard=new Mutex(true,@"Local\MiJianDesktop",out created)){
            if(!created){MessageBox.Show("请退出密笺后重试。",Title);return 1;}
            string local=Folder(Environment.SpecialFolder.LocalApplicationData);
            if(!Path.IsPathRooted(local))throw new IOException("无法确定本机数据位置。");
            RemoveAccount(Path.Combine(local,"MiJian"),erase);
            using(var run=Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run",true)){
                if(run!=null && String.Equals(run.GetValue("MiJianForWin") as string,"\""+app+"\" --startup",StringComparison.OrdinalIgnoreCase))
                    run.DeleteValue("MiJianForWin",false);
            }
            foreach(string file in new string[]{desktop,menu,app,Path.Combine(home,"NOTICE.txt")})if(File.Exists(file))File.Delete(file);
            Registry.CurrentUser.DeleteSubKeyTree(SubKey,false);
            }
            MessageBox.Show(erase?"已卸载并清除本机账户文件。":"已卸载，本机个人数据已保留。",Title);
#else
            if(args.Length==1 && args[0]=="--check"){
                using(var sha=SHA256.Create())using(var s=resource("program"))
                using(var r=new StreamReader(resource("digest"))){
                    if(BitConverter.ToString(sha.ComputeHash(s)).Replace("-","")!=r.ReadToEnd().Trim())return 3;
                }
                return resource("remove")!=null && resource("logo")!=null && resource("notice")!=null ? 0:4;
            }
            Application.EnableVisualStyles();
            Form f=new Form{Text="安装 "+Title,StartPosition=FormStartPosition.CenterScreen,
                FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,ClientSize=new Size(510,410),
                BackColor=Color.White,Font=new Font("Microsoft YaHei UI",10),Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath)};
            f.Controls.Add(new PictureBox{Image=Image.FromStream(resource("logo")),SizeMode=PictureBoxSizeMode.Zoom,Bounds=new Rectangle(32,32,74,74)});
            f.Controls.Add(new Label{Text=Title,Bounds=new Rectangle(125,33,350,40),Font=new Font(f.Font.FontFamily,19,FontStyle.Bold),ForeColor=Color.MidnightBlue});
            f.Controls.Add(new Label{Text="Windows 64 位    /    "+Build.Version+" 测试版",Bounds=new Rectangle(129,79,340,24),ForeColor=Color.SlateGray});
            f.Controls.Add(new Label{Text="仅为当前用户安装，添加开始菜单入口。",Bounds=new Rectangle(32,135,450,23)});
            f.Controls.Add(new Label{Text=home,AutoEllipsis=true,Bounds=new Rectangle(32,164,448,28),ForeColor=Color.SlateGray});
            var box=new CheckBox{Text="在桌面创建快捷方式",Checked=true,Bounds=new Rectangle(32,207,310,30)};f.Controls.Add(box);
            f.Controls.Add(new Label{Text="安装前请阅读以下文件。稍后可在「设置与更新」中查看。",Bounds=new Rectangle(32,245,450,26)});
            var documents=new FlowLayoutPanel{Bounds=new Rectangle(29,273,450,37),WrapContents=false};
            foreach(var item in new[]{Tuple.Create("用户协议","terms/"),Tuple.Create("隐私政策","privacy/"),Tuple.Create("法律文件","legal/")}){
                var link=new LinkLabel{Text=item.Item1+" ↗",AutoSize=true,Margin=new Padding(3,3,20,3)};
                link.LinkClicked+=delegate{
                    try{Process.Start("https://mijian.fun/"+item.Item2);}
                    catch(Exception){MessageBox.Show("请在浏览器打开 https://mijian.fun/"+item.Item2,Title);}
                };
                documents.Controls.Add(link);
            }
            f.Controls.Add(documents);
            var install=new Button{Text="安装并打开",Bounds=new Rectangle(310,333,164,46),FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(37,39,186),ForeColor=Color.White};
            f.Controls.Add(install);f.AcceptButton=install;
            install.Click+=delegate{
                if(running())return;
                try{
                    install.Enabled=false;
                    Directory.CreateDirectory(home);
                    write("program",app);write("remove",remove);write("notice",Path.Combine(home,"NOTICE.txt"));
                    link(menu);if(box.Checked)link(desktop);
                    using(var key=Registry.CurrentUser.CreateSubKey(SubKey)){
                        key.SetValue("DisplayName",Title);key.SetValue("DisplayVersion",Build.Version);
                        key.SetValue("UninstallString","\""+remove+"\"");key.SetValue("DisplayIcon",app);
                    }
                    Process.Start(app,"--documents-shown");f.Close();
                }catch(Exception ex){MessageBox.Show(ex.Message,Title);install.Enabled=true;}
            };
            Application.Run(f);
#endif
            return 0;
        }catch(Exception ex){if(args.Length==0)MessageBox.Show(ex.Message,Title);return 2;}
    }
}
