using System;using System.Diagnostics;using System.IO;using System.Windows.Forms;
static class P{[STAThread]static void Main(){string a=AppDomain.CurrentDomain.BaseDirectory;string y=Path.Combine(a,"python","pythonw.exe"),s=Path.Combine(a,"ferramentas","telinha","abrir.pyw");
if(!File.Exists(y)||!File.Exists(s)){MessageBox.Show("Falta uma parte do Elefante Y. Instale de novo.","Elefante Y");return;}
var i=new ProcessStartInfo(y,"-X utf8 \""+s+"\""){UseShellExecute=false,WorkingDirectory=a};i.EnvironmentVariables["PYTHONHOME"]="";i.EnvironmentVariables["PYTHONPATH"]="";Process.Start(i);}}
