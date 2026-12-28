using System;using System.Collections.Generic;using System.Diagnostics;using System.Drawing;using System.IO;using System.IO.Compression;using System.Reflection;using System.Text.RegularExpressions;using System.Threading;using System.Windows.Forms;
// Instala so para a pessoa atual, sem senha de administrador. A pasta "bancos" (textos, conversas e escolhas) nunca e trocada nem apagada.
// Uso normal: abrir. Pelo programa: /atualizar PASTA PID. Teste: /teste PASTA [zero|so]. so: sem ligar O Anacoreta
static class P{
const string NOME="Elefante Y";const bool COM_IA=true;const string VERSAO="0.0.0";
static void Atalho(string onde,string alvo,string pasta){dynamic w=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));dynamic l=w.CreateShortcut(onde);l.TargetPath=alvo;l.WorkingDirectory=pasta;l.IconLocation=Path.Combine(pasta,"elefante-y.ico");l.Save();}
static string Campo(string d,string c){try{return Regex.Match(File.ReadAllText(Path.Combine(d,"versao.json")),"\""+c+"\":\\s*\"([^\"]*)\"").Groups[1].Value;}catch(Exception){return "";}}
static bool Tem(string d){return File.Exists(Path.Combine(d,"versao.json"))&&File.Exists(Path.Combine(d,NOME+".exe"));}
// ---------- o PC aguenta qual IA? as mesmas contas de iapronta.py ----------
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]struct Mem{public uint n,uso;public ulong total,b,c,d,e,f,g;}
[System.Runtime.InteropServices.DllImport("kernel32.dll")]static extern bool GlobalMemoryStatusEx(ref Mem m);
static double Ram(){var m=new Mem();m.n=(uint)System.Runtime.InteropServices.Marshal.SizeOf(typeof(Mem));GlobalMemoryStatusEx(ref m);return m.total/1073741824.0;}
static double Placa(){double v=0;for(int i=0;i<12;i++)try{using(var k=Microsoft.Win32.Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\"+i.ToString("0000")))if(k!=null){object o=k.GetValue("HardwareInformation.qwMemorySize");if(o!=null)v=Math.Max(v,Convert.ToDouble(o)/1073741824.0);}}catch(Exception){}return v;}
static int Nota(double g,double ram,double placa){ram+=0.3;placa+=0.3;if(placa>=g+0.4)return Math.Min(10,8+(int)((placa-g)/placa*5));if(ram>=g+4)return 4+(int)(3*Math.Min(1,Math.Max(0,placa-0.5)/g));return ram>=g+2.5?3:ram>=g+1?2:0;}
// nome, GB que ocupa, GB para baixar. "" quando o PC e fraco para IA local
static string Indicada(double ram,double placa){
  string[] n={"Gemma 4 média","Gemma 4 pequena"};double[] g={5.3,3.6},t={6.2,4.3};
  foreach(int minimo in new[]{8,4})for(int i=0;i<2;i++){int x=Nota(g[i],ram,placa);if(x>=minimo)return n[i]+" ("+t[i].ToString("0.0").Replace('.',',')+" GB para baixar). "+(x>7?"Deve rodar bem.":"Deve rodar devagar.");}
  return "";
}
// fecha so os programas que rodam de dentro desta pasta
static void Fecha(string d){string raiz=Path.GetFullPath(d).TrimEnd('\\')+"\\";foreach(string n in new[]{"python","pythonw"})foreach(var p in Process.GetProcessesByName(n))try{if(p.MainModule.FileName.StartsWith(raiz,StringComparison.OrdinalIgnoreCase)){p.Kill();p.WaitForExit(5000);}}catch(Exception){}}
// ---------- instalar sem deixar metade nova e metade velha ----------
// 1. tudo e extraido e conferido em PASTA\temp-instalar\n; 2. cada arquivo antigo vai para temp-instalar\a e o novo entra; 3. se algo falha, os antigos voltam.
// Se faltar luz no meio, temp-instalar\a continua la, e a proxima instalacao comeca devolvendo os antigos.
const string BANCOS="bancos\\";
// antivirus ou outro programa segurando o arquivo: insiste por uns 5 segundos
static void Insiste(Action faz){
  for(int k=0;;k++){
    try{faz();return;}
    catch(IOException){if(k>9)throw;}
    catch(UnauthorizedAccessException){if(k>9)throw;}
    Thread.Sleep(500);
  }
}
static bool Dentro(string pasta,string caminho){return caminho.StartsWith(pasta,StringComparison.OrdinalIgnoreCase);}
static void Apaga(string pasta){
  if(!Directory.Exists(pasta))return;
  foreach(string f in Directory.GetFiles(pasta,"*",SearchOption.AllDirectories))File.SetAttributes(f,FileAttributes.Normal);
  Directory.Delete(pasta,true);
}
static void TentaApagar(string pasta){try{Apaga(pasta);}catch(IOException){}catch(UnauthorizedAccessException){}}
static bool Igual(ZipArchiveEntry e,string f){
  if(new FileInfo(f).Length!=e.Length)return false;
  using(var a=new BufferedStream(e.Open(),1<<16))using(var b=new BufferedStream(File.OpenRead(f),1<<16)){
    int x;do{x=a.ReadByte();if(x!=b.ReadByte())return false;}while(x>=0);
  }
  return true;
}
// devolve os caminhos dos arquivos novos, relativos a pasta do programa
static List<string> Extrai(string raiz,string novos,Action<int> anda){
  var lista=new List<string>();bool temBanco=File.Exists(raiz+BANCOS+"demonstracao.banco");
  using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream("pacote.zip"))using(var z=new ZipArchive(s,ZipArchiveMode.Read)){
    int n=0;
    foreach(var e in z.Entries){
      anda(++n*70/z.Entries.Count);
      string f=Path.GetFullPath(Path.Combine(novos,e.FullName));
      if(!Dentro(novos,f))throw new IOException("Arquivo fora da pasta.");
      if(e.Name=="")continue;
      string rel=f.Substring(novos.Length);
      if(Dentro(BANCOS,rel)&&(temBanco||File.Exists(raiz+rel)))continue; // o que e da pessoa nunca e trocado
      Directory.CreateDirectory(Path.GetDirectoryName(f));
      Insiste(()=>e.ExtractToFile(f,true));
      Insiste(()=>{if(!Igual(e,f))throw new IOException("O arquivo "+rel+" saiu diferente do original.");});
      lista.Add(rel);
    }
  }
  return lista;
}
static void Troca(string raiz,string novos,string antigos,List<string> lista,List<string> postos,Action<int> anda){
  foreach(string rel in lista){
    string f=raiz+rel,guardado=antigos+rel;
    Directory.CreateDirectory(Path.GetDirectoryName(f));
    if(File.Exists(f)){Directory.CreateDirectory(Path.GetDirectoryName(guardado));Insiste(()=>File.Move(f,guardado));}
    Insiste(()=>File.Move(novos+rel,f));
    postos.Add(rel);anda(70+postos.Count*30/lista.Count);
  }
}
// desfaz: tira o que entrou e devolve cada arquivo antigo ao lugar dele
static void Volta(string raiz,string antigos,List<string> postos){
  foreach(string rel in postos){string f=raiz+rel;if(File.Exists(f))Insiste(()=>File.Delete(f));}
  if(!Directory.Exists(antigos))return;
  foreach(string guardado in Directory.GetFiles(antigos,"*",SearchOption.AllDirectories)){
    string f=raiz+guardado.Substring(antigos.Length);
    Directory.CreateDirectory(Path.GetDirectoryName(f));
    if(File.Exists(f))Insiste(()=>{File.SetAttributes(f,FileAttributes.Normal);File.Delete(f);});
    Insiste(()=>File.Move(guardado,f));
  }
  TentaApagar(antigos);
}
static void Instala(string d,bool zero,bool anacoreta,Action<int> anda){
  string raiz=Path.GetFullPath(d).TrimEnd('\\')+"\\",temp=raiz+"temp-instalar\\",novos=temp+"n\\",antigos=temp+"a\\",velhos=temp+"x"+DateTime.Now.Ticks;
  bool tinha=Tem(d);string modo=Campo(d,"modo");
  Directory.CreateDirectory(temp);
  // so um instalador por vez: o segundo para aqui, sem mexer em nada
  using(new FileStream(temp+"trava",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose)){
    if(Directory.Exists(antigos)){Fecha(d);Volta(raiz,antigos,new List<string>());tinha=Tem(d);modo=Campo(d,"modo");}
    Apaga(novos);foreach(string x in Directory.GetDirectories(temp,"x*"))TentaApagar(x);Directory.CreateDirectory(novos);
    var postos=new List<string>();
    try{
      var lista=Extrai(raiz,novos,anda);
      // quem ja tinha juntado O Eremita continua com ele
      // instalacao nova: vale a caixinha. Atualizacao: fica como a pessoa deixou
      string quer=anacoreta||tinha&&modo!="guardador"?"junto":"guardador";
      if(COM_IA){string v=novos+"versao.json";File.WriteAllText(v,Regex.Replace(File.ReadAllText(v),"\"modo\":\\s*\"[^\"]*\"","\"modo\": \""+quer+"\""));}
      if(lista.Remove("versao.json"))lista.Add("versao.json"); // por ultimo: a versao so muda quando o resto ja entrou
      if(tinha){Fecha(d);Thread.Sleep(400);}
      Directory.CreateDirectory(antigos);
      if(tinha&&zero)foreach(string s in new[]{"python","ferramentas","pecas"}){string x=raiz+s;if(Directory.Exists(x))Insiste(()=>Directory.Move(x,antigos+s));}
      Troca(raiz,novos,antigos,lista,postos,anda);
      Insiste(()=>Directory.Move(antigos,velhos)); // daqui em diante a versao nova vale, mesmo se faltar luz
    }catch(Exception e){
      try{Volta(raiz,antigos,postos);}
      catch(Exception x){throw new IOException("Nem tudo voltou ao lugar. Instale de novo antes de usar. "+x.Message,e);}
      TentaApagar(novos);
      throw new IOException((tinha?"O que já estava instalado continua como era. ":"")+e.Message,e);
    }
    TentaApagar(velhos);TentaApagar(novos);
  }
  try{Directory.Delete(temp);}catch(IOException){}catch(UnauthorizedAccessException){}
}
static void Atalhos(string d){string m=Path.Combine(d,NOME+".exe");Atalho(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),NOME+".lnk"),m,d);Atalho(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),NOME+".lnk"),m,d);}
// argumento desconhecido nunca abre janela: um teste mal chamado ja mostrou o instalador na tela da pessoa
static bool Conhece(string[] a){
  if(a.Length==0)return true;
  if(a[0]=="/teste")return a.Length==2||a.Length==3&&(a[2]=="zero"||a[2]=="so");
  if(a[0]=="/atualizar")return a.Length==2||a.Length==3;
  return a[0]=="/foto"&&(a.Length==2||a.Length==3&&a[2]=="nova");
}
[STAThread]static int Main(string[] a){if(!Conhece(a))return 2;
string d=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs",NOME);
if(a.Length>=2&&a[0]=="/teste"){try{Instala(a[1],a.Length>2&&a[2]=="zero",a.Length>2&&a[2]=="so"?false:!Tem(a[1])||Campo(a[1],"modo")!="guardador",x=>{});return 0;}catch(Exception e){File.WriteAllText(a[1]+"-erro.txt",e.ToString());return 1;}}
bool direto=a.Length>=2&&a[0]=="/atualizar"&&Tem(a[1]);if(direto){d=a[1];int id;if(a.Length>2&&int.TryParse(a[2],out id))try{Process.GetProcessById(id).WaitForExit(15000);}catch(Exception){}}
Application.EnableVisualStyles();bool tem=Tem(d)&&!(a.Length==3&&a[2]=="nova");string antes=Campo(d,"versao");
double ram=Ram(),placa=Placa();string ind=COM_IA?Indicada(ram,placa):"";bool nova=COM_IA&&!direto&&(!tem||Campo(d,"modo")=="guardador");int H=nova?392:262;
SetProcessDPIAware(); // sem isto o Windows estica a janela e as letras ficam borradas em 125% e 150%
bool foto=a.Length>=2&&a[0]=="/foto";
// so na foto: ELEFANTE_FOTO escolhe o estado e ELEFANTE_ESCALA imita a escala do Windows
string cena=foto?","+Environment.GetEnvironmentVariable("ELEFANTE_FOTO")+",":"";
Func<string,bool> pede=x=>cena.Contains(","+x+",");
if(pede("novo")||pede("junta")||pede("atualiza")){
  tem=!pede("novo");nova=!pede("atualiza");antes="1.2.0";
  bool fraco=pede("fraco");ram=fraco?4:16;placa=fraco?0:6;ind=Indicada(ram,placa);
}
double escala;using(var tela=Graphics.FromHwnd(IntPtr.Zero))escala=tela.DpiX/96.0;
double pedida;if(foto&&double.TryParse(Environment.GetEnvironmentVariable("ELEFANTE_ESCALA"),System.Globalization.NumberStyles.Float,System.Globalization.CultureInfo.InvariantCulture,out pedida))escala=pedida;
H=nova?436:304;
if(!foto)escala=Math.Min(escala,(Screen.PrimaryScreen.WorkingArea.Height-40)/(double)(H+40)); // tela baixa: encolhe em vez de esconder o botao
Tema.Prepara(escala);
Func<int,int> e_=Tema.Px;
Func<int,int,int,int,Rectangle> area=(x,y,w,h)=>new Rectangle(e_(x),e_(y),e_(w),e_(h));

string versoes="Já está instalado"+(antes==""?"":" (versão "+antes+")")+". Esta é a versão "+VERSAO+".";
var j=new Janela{Text="Instalar "+NOME,ClientSize=new Size(e_(560),e_(H)),Font=Tema.Letra(14,false),Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath)};
var t=new Texto{Text=NOME,Font=Tema.Letra(26,true),ForeColor=Tema.Claro,Bounds=area(112,24,420,36)};
var l=new Texto{Bounds=area(113,61,420,44),ForeColor=Tema.Suave,Text=tem&&nova?versoes+"\nOs seus textos e conversas ficam.":tem?versoes:"Versão "+VERSAO+", de teste.\nInstala só para você, sem senha de administrador."};
var pc=new Cartao{Bounds=area(28,118,504,76),Destaque=ind!=""?1:-1,Visible=nova,Text="O seu PC: "+Math.Round(ram)+" GB de memória"+(placa>=1?" e placa de vídeo de "+Math.Round(placa)+" GB.":", sem placa de vídeo própria.")+"\n"+(ind!=""?"IA indicada: "+ind:"É fraco para uma IA local. Dá para usar uma da internet.")};
var g=new Cartao{Bounds=area(28,118,504,104),Destaque=-1,Visible=!nova&&tem,Text="Atualizar: troca só o programa.\nInstalar do zero: põe o programa de novo, sem as ferramentas extras.\nNos dois casos, os seus textos e conversas ficam."};
var o1=new Chave{Text="O Anacoreta: conversar e pesquisar com IA",AccessibleDescription="Sem ele, o programa guarda, procura e mostra os seus textos.\nDá para ligar depois, na aba Ferramentas.",Bounds=area(28,204,504,88),Checked=!tem,Visible=nova,TabIndex=0};
var c=new Chave{Text="Baixar já a IA grátis indicada",Bounds=area(28,302,504,52),Checked=nova&&!tem&&ind!="",Enabled=!tem&&ind!="",Visible=nova,TabIndex=1};
o1.CheckedChanged+=(o,e)=>{c.Enabled=o1.Checked&&ind!="";if(!o1.Checked)c.Checked=false;};
var falha=new Cartao{Bounds=area(28,104,504,nova?122:132),Font=Tema.Letra(13,false),Erro=true,Destaque=-1,Visible=false};var inteiro=new ToolTip();
var p=new Barra{AccessibleName="Andamento",Visible=false};
var z=new Botao{Text="Instalar do zero",Bounds=area(222,H-62,150,40),Visible=tem&&!direto,TabIndex=2};
var b=new Botao{Text=tem?"Atualizar":"Instalar",Principal=true,Bounds=area(388,H-62,144,40),TabIndex=3};
j.Controls.AddRange(new Control[]{t,l,g,pc,o1,c,falha,p,z,b});j.AcceptButton=b;j.ActiveControl=b;bool ok=false;

// telas do meio: so o elefante, uma frase e a barra (ou o botao Abrir)
int topo=(H-304)/2;Rectangle tFica=t.Bounds,lFica=l.Bounds;string lEra=l.Text;
Action<string,string> centro=(titulo,resto)=>{
  g.Visible=pc.Visible=o1.Visible=c.Visible=falha.Visible=z.Visible=false;
  j.NoCentro=true;j.Topo=topo+24;t.Bounds=area(28,topo+118,504,38);l.Bounds=area(56,topo+160,448,nova?108:60);
  t.TextAlign=l.TextAlign=ContentAlignment.TopCenter;t.Text=titulo;l.Text=resto;j.Invalidate(true);
};
Action escolhas=()=>{
  j.NoCentro=false;t.Bounds=tFica;l.Bounds=lFica;t.TextAlign=l.TextAlign=ContentAlignment.TopLeft;t.Text=NOME;l.Text=lEra;
  pc.Visible=o1.Visible=c.Visible=nova;g.Visible=!nova&&tem;j.Invalidate(true);
};
Action<bool> instalando=zero=>{
  centro(tem&&!zero?"Atualizando.":"Instalando.",tem&&!zero?"Os seus textos ficam.":"");
  p.Bounds=area(110,topo+204,340,10);p.Poe(0);p.Visible=true;b.Visible=false;j.Ocupada=true;
};
Action<bool> pronto=ia=>{
  p.Visible=false;j.Ocupada=false;j.Pronta=true;
  centro("Pronto!","O ícone está na área de trabalho."+(ia?"\n\nAo abrir, a IA começa a baixar sozinha. Pode demorar, e dá para acompanhar na tela.":""));
  b.Text="Abrir";b.AccessibleDescription=t.Text+" "+l.Text;b.Bounds=area(208,H-62,144,40);b.Visible=true;b.Focus();
};
Action<string> naoDeu=erro=>{
  p.Visible=false;j.Ocupada=false;escolhas();pc.Visible=g.Visible=l.Visible=false;
  falha.Text="Não deu certo: "+erro+"\nFeche o programa e tente de novo.";falha.Visible=true;falha.Avisa();inteiro.SetToolTip(falha,falha.Text);
  if(nova){o1.Bounds=area(28,234,504,80);c.Bounds=area(28,322,504,44);}
  o1.Enabled=true;c.Enabled=o1.Checked&&ind!="";b.AccessibleDescription=falha.Text;b.Visible=true;b.Focus();
};

Action abre=()=>{Process.Start(Path.Combine(d,NOME+".exe"));j.Close();};
Action<bool> vai=zero=>{bool ia=c.Visible&&c.Checked,an=nova?o1.Checked:Campo(d,"modo")!="guardador";instalando(zero);
new Thread(()=>{string erro=null;try{Instala(d,zero,an,x=>j.BeginInvoke((Action)(()=>p.Poe(Math.Min(100,x)))));if(ia){Directory.CreateDirectory(Path.Combine(d,"bancos"));File.WriteAllText(Path.Combine(d,"bancos","baixar-ia.txt"),"sim");}}catch(Exception x){erro=x.Message;}
j.BeginInvoke((Action)(()=>{if(erro==null&&!direto)try{Atalhos(d);}catch(Exception x){erro=x.Message;}
if(erro==null){ok=true;pronto(ia);if(direto)abre();}else naoDeu(erro);}));}){IsBackground=true}.Start();};
b.Click+=(o,e)=>{if(ok)abre();else vai(false);};z.Click+=(o,e)=>vai(true);if(direto)j.Shown+=(o,e)=>vai(false);
if(foto){
  j.StartPosition=FormStartPosition.Manual;j.Location=new Point(-3000,-3000);j.ShowInTaskbar=false;j.Show();
  if(pede("desmarcado"))o1.Checked=false;
  if(pede("andando")){instalando(false);p.Poe(62);}
  if(pede("pronto"))pronto(nova&&c.Checked);
  if(pede("erro"))naoDeu((tem?"O que já estava instalado continua como era. ":"")+"O processo não pode acessar o arquivo 'C:\\Users\\Pessoa\\AppData\\Local\\Programs\\Elefante Y\\python\\python311.dll' porque ele está sendo usado por outro processo.");
  if(pede("teclado")){Tema.MostraFoco=true;(nova?(Control)o1:z).Focus();j.Invalidate(true);}
  Application.DoEvents();
  using(var m=new Bitmap(j.Width,j.Height)){j.DrawToBitmap(m,new Rectangle(0,0,j.Width,j.Height));m.Save(a[1]);}
  if(pede("lista"))File.WriteAllText(a[1]+".txt",Lista(j));
  return 0;
}
Application.Run(j);return 0;}

// ---------- a cara da janela: tudo desenhado aqui, com os controles do Windows por baixo (teclado e leitor de tela continuam) ----------
[System.Runtime.InteropServices.DllImport("user32.dll")]static extern bool SetProcessDPIAware();
[System.Runtime.InteropServices.DllImport("dwmapi.dll")]static extern int DwmSetWindowAttribute(IntPtr janela,int qual,ref int valor,int tamanho);
[System.Runtime.InteropServices.DllImport("user32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode)]static extern uint PrivateExtractIcons(string arquivo,int qual,int largura,int altura,IntPtr[] icones,uint[] ids,uint quantos,uint opcoes);
[System.Runtime.InteropServices.DllImport("user32.dll")]static extern bool DestroyIcon(IntPtr icone);

// o que o leitor de tela encontra, na ordem do Tab
static string Lista(Form j){
  var linhas=new List<string>();
  foreach(Control x in j.Controls)if(x.Visible)linhas.Add(x.AccessibilityObject.Role+" | "+x.AccessibilityObject.Name+" | "+x.AccessibilityObject.Description+" | "+x.AccessibilityObject.State+" | tab "+(x.TabStop?x.TabIndex.ToString():"nao"));
  return string.Join("\r\n",linhas.ToArray());
}

static class Tema{
  static double escala=1;
  public static bool MostraFoco;
  // contraste alto do Windows: vale a escolha da pessoa, nao a nossa
  static readonly bool alto=SystemInformation.HighContrast;
  public static readonly Color Fundo=alto?SystemColors.Window:Color.FromArgb(10,12,17),Folha=alto?SystemColors.Window:Color.FromArgb(24,28,37),Borda=alto?SystemColors.WindowText:Color.FromArgb(46,53,68);
  public static readonly Color Claro=alto?SystemColors.WindowText:Color.FromArgb(245,247,250),Suave=alto?SystemColors.WindowText:Color.FromArgb(173,181,196),Apagado=alto?SystemColors.GrayText:Color.FromArgb(124,132,148);
  public static readonly Color Azul=alto?SystemColors.Highlight:Color.FromArgb(90,162,248),NoAzul=alto?SystemColors.HighlightText:Color.FromArgb(4,16,31),Cinza=alto?SystemColors.Window:Color.FromArgb(40,46,59);
  public static readonly Color Vermelho=alto?SystemColors.WindowText:Color.FromArgb(255,140,132),FolhaErro=alto?SystemColors.Window:Color.FromArgb(48,24,28);
  public const TextFormatFlags Linha=TextFormatFlags.NoPadding|TextFormatFlags.NoPrefix;
  public static bool Alto{get{return alto;}}
  public static void Prepara(double quanto){escala=quanto;}
  public static int Px(int v){return (int)Math.Round(v*escala);}
  public static Font Letra(int px,bool forte){return new Font(forte?"Segoe UI Semibold":"Segoe UI",(float)(px*escala),GraphicsUnit.Pixel);}
  public static System.Drawing.Drawing2D.GraphicsPath Redondo(RectangleF r,float raio){
    float q=Math.Min(raio*2,Math.Min(r.Width,r.Height));var c=new System.Drawing.Drawing2D.GraphicsPath();
    c.AddArc(r.X,r.Y,q,q,180,90);c.AddArc(r.Right-q,r.Y,q,q,270,90);c.AddArc(r.Right-q,r.Bottom-q,q,q,0,90);c.AddArc(r.X,r.Bottom-q,q,q,90,90);c.CloseFigure();return c;
  }
  public static void Pinta(Graphics g,RectangleF r,float raio,Color cor){using(var c=Redondo(r,raio))using(var b=new SolidBrush(cor))g.FillPath(b,c);}
  public static void Contorna(Graphics g,RectangleF r,float raio,Color cor,float grosso){using(var c=Redondo(r,raio))using(var b=new Pen(cor,grosso))g.DrawPath(b,c);}
  public static void Suaviza(Graphics g){g.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;g.PixelOffsetMode=System.Drawing.Drawing2D.PixelOffsetMode.HighQuality;}
  // cada controle pinta atras de si o pedaco do fundo da janela que esta embaixo dele
  public static void Atras(Control quem,Graphics g){
    var j=quem.FindForm() as Janela;if(j==null){g.Clear(Fundo);return;}
    var volta=g.Save();g.TranslateTransform(-quem.Left,-quem.Top);j.PintaFundo(g);g.Restore(volta);
  }
  public static void Foco(Graphics g,Control quem,bool pistas,float raio){
    if(quem.Focused&&pistas||MostraFoco&&quem.Focused)Contorna(g,new RectangleF(Px(1),Px(1),quem.Width-Px(2)-1,quem.Height-Px(2)-1),raio,Claro,Px(2));
  }
}

class Janela:Form{
  public bool NoCentro,Pronta,Ocupada;public int Topo;
  readonly Bitmap elefante;Bitmap brilho;
  public Janela(){
    FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;BackColor=Tema.Fundo;ForeColor=Tema.Claro;
    SetStyle(ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.UserPaint,true);
    elefante=Elefante(256);
  }
  static Bitmap Elefante(int lado){
    var i=new IntPtr[1];
    if(PrivateExtractIcons(Application.ExecutablePath,0,lado,lado,i,new uint[1],1,0)!=1||i[0]==IntPtr.Zero)return null;
    try{using(var x=Icon.FromHandle(i[0]))return x.ToBitmap();}finally{DestroyIcon(i[0]);}
  }
  // barra de titulo escura, onde o Windows aceita
  protected override void OnHandleCreated(EventArgs e){
    base.OnHandleCreated(e);if(Tema.Alto)return;
    try{int sim=1,cor=Tema.Fundo.R|Tema.Fundo.G<<8|Tema.Fundo.B<<16;if(DwmSetWindowAttribute(Handle,20,ref sim,4)!=0)DwmSetWindowAttribute(Handle,19,ref sim,4);DwmSetWindowAttribute(Handle,35,ref cor,4);}
    catch(DllNotFoundException){}catch(EntryPointNotFoundException){}
  }
  protected override bool ProcessDialogKey(Keys k){
    if(k==Keys.Escape&&!Ocupada){Close();return true;}
    return base.ProcessDialogKey(k);
  }
  public void PintaFundo(Graphics g){
    if(brilho==null||brilho.Size!=ClientSize){
      brilho=new Bitmap(ClientSize.Width,ClientSize.Height);
      using(var x=Graphics.FromImage(brilho)){
        x.Clear(Tema.Fundo);
        if(!Tema.Alto){Luz(x,Tema.Px(70),Tema.Px(-20),Tema.Px(400),Color.FromArgb(82,38,98,190));Luz(x,ClientSize.Width,ClientSize.Height,Tema.Px(340),Color.FromArgb(48,34,92,170));}
      }
    }
    g.DrawImageUnscaled(brilho,0,0);
  }
  static void Luz(Graphics g,int x,int y,int raio,Color cor){
    using(var c=new System.Drawing.Drawing2D.GraphicsPath()){
      c.AddEllipse(x-raio,y-raio,raio*2,raio*2);
      using(var b=new System.Drawing.Drawing2D.PathGradientBrush(c)){
        b.CenterPoint=new PointF(x,y);
        b.InterpolationColors=new System.Drawing.Drawing2D.ColorBlend{Positions=new[]{0f,0.35f,0.7f,1f},Colors=new[]{Color.FromArgb(0,cor),Color.FromArgb(cor.A/6,cor),Color.FromArgb(cor.A*6/10,cor),cor}};
        g.FillPath(b,c);
      }
    }
  }
  protected override void OnPaintBackground(PaintEventArgs e){PintaFundo(e.Graphics);}
  protected override void OnPaint(PaintEventArgs e){
    var g=e.Graphics;Tema.Suaviza(g);g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
    int lado=Tema.Px(NoCentro?84:68);var r=NoCentro?new Rectangle((ClientSize.Width-lado)/2,Tema.Px(Topo),lado,lado):new Rectangle(Tema.Px(28),Tema.Px(26),lado,lado);
    if(elefante!=null)g.DrawImage(elefante,r);
    if(!Pronta)return;
    // o certinho verde-azulado no canto do elefante
    float q=Tema.Px(32),x=r.Right-q*0.68f,y=r.Bottom-q*0.68f;
    using(var b=new SolidBrush(Tema.Fundo))g.FillEllipse(b,x-Tema.Px(4),y-Tema.Px(4),q+Tema.Px(8),q+Tema.Px(8));
    using(var b=new SolidBrush(Tema.Azul))g.FillEllipse(b,x,y,q,q);
    using(var l=new Pen(Tema.NoAzul,Tema.Px(3)){StartCap=System.Drawing.Drawing2D.LineCap.Round,EndCap=System.Drawing.Drawing2D.LineCap.Round,LineJoin=System.Drawing.Drawing2D.LineJoin.Round})
      g.DrawLines(l,new[]{new PointF(x+q*0.29f,y+q*0.52f),new PointF(x+q*0.44f,y+q*0.67f),new PointF(x+q*0.72f,y+q*0.36f)});
  }
}

class Texto:Label{
  public Texto(){SetStyle(ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.UserPaint,true);}
  protected override void OnPaintBackground(PaintEventArgs e){Tema.Atras(this,e.Graphics);}
  protected override void OnPaint(PaintEventArgs e){TextRenderer.DrawText(e.Graphics,Text,Font,ClientRectangle,ForeColor,Tema.Linha|TextFormatFlags.WordBreak|(TextAlign==ContentAlignment.TopCenter?TextFormatFlags.HorizontalCenter:0));}
  protected override void OnTextChanged(EventArgs e){base.OnTextChanged(e);if(IsHandleCreated)AccessibilityNotifyClients(AccessibleEvents.NameChange,-1);}
}

// cartao de texto: em cada linha, o que vem antes dos dois pontos fica forte
class Cartao:Label{
  public int Destaque=-1;public bool Erro;
  public Cartao(){SetStyle(ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.UserPaint,true);}
  public void Avisa(){AccessibilityNotifyClients(AccessibleEvents.SystemAlert,-1);}
  protected override void OnPaintBackground(PaintEventArgs e){Tema.Atras(this,e.Graphics);}
  protected override void OnPaint(PaintEventArgs e){
    var g=e.Graphics;Tema.Suaviza(g);var r=new RectangleF(0.5f,0.5f,Width-1.5f,Height-1.5f);float raio=Tema.Px(14);
    Tema.Pinta(g,r,raio,Erro?Tema.FolhaErro:Tema.Folha);Tema.Contorna(g,r,raio,Erro?Tema.Vermelho:Tema.Borda,1);
    int x=Tema.Px(18),largo=Width-Tema.Px(34);string[] linhas=Text.Split('\n');
    using(var forte=Tema.Letra(Erro?13:14,true)){
      var alturas=new int[linhas.Length];int soma=0,vao=Tema.Px(6);
      for(int i=0;i<linhas.Length;i++){alturas[i]=TextRenderer.MeasureText(g,linhas[i],Font,new Size(largo,9999),Tema.Linha|TextFormatFlags.WordBreak).Height;soma+=alturas[i]+(i>0?vao:0);}
      int y=Math.Max(Tema.Px(8),(Height-soma)/2);
      for(int i=0;i<linhas.Length;i++){
        if(i==Destaque&&!Tema.Alto)Tema.Pinta(g,new RectangleF(Tema.Px(8),y+Tema.Px(1),Tema.Px(3),alturas[i]-Tema.Px(2)),Tema.Px(2),Tema.Azul);
        Linha(g,linhas[i],forte,new Rectangle(x,y,largo,Math.Min(alturas[i],Height-y-Tema.Px(6))),i==Destaque);y+=alturas[i]+vao;
      }
    }
  }
  void Linha(Graphics g,string s,Font forte,Rectangle r,bool destaque){
    int corte=s.IndexOf(": ");Color cor=destaque||Erro?Tema.Claro:Tema.Suave,corForte=Erro?Tema.Vermelho:destaque?Tema.Azul:Tema.Claro;
    string antes=corte<0?"":s.Substring(0,corte+2);int recuo=antes==""?0:TextRenderer.MeasureText(g,antes,forte,Size.Empty,Tema.Linha).Width;
    bool cabe=recuo+TextRenderer.MeasureText(g,s.Substring(antes.Length),Font,Size.Empty,Tema.Linha).Width<=r.Width;
    if(!cabe){TextRenderer.DrawText(g,s,Font,r,cor,Tema.Linha|TextFormatFlags.WordBreak|TextFormatFlags.EndEllipsis);return;}
    if(antes!="")TextRenderer.DrawText(g,antes,forte,r.Location,corForte,Tema.Linha);
    TextRenderer.DrawText(g,s.Substring(antes.Length),Font,new Point(r.X+recuo,r.Y),cor,Tema.Linha);
  }
}

// a caixinha de sempre, com cara de chave. O cartao inteiro liga e desliga; Espaco tambem
class Chave:CheckBox{
  bool perto;
  public Chave(){SetStyle(ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.UserPaint,true);AutoSize=false;Cursor=Cursors.Hand;}
  protected override void OnMouseEnter(EventArgs e){perto=true;base.OnMouseEnter(e);Invalidate();}
  protected override void OnMouseLeave(EventArgs e){perto=false;base.OnMouseLeave(e);Invalidate();}
  protected override void OnPaintBackground(PaintEventArgs e){Tema.Atras(this,e.Graphics);}
  protected override void OnPaint(PaintEventArgs e){
    Tema.Atras(this,e.Graphics);var g=e.Graphics;Tema.Suaviza(g);var r=new RectangleF(0.5f,0.5f,Width-1.5f,Height-1.5f);float raio=Tema.Px(14);bool liga=Checked&&Enabled;
    Tema.Pinta(g,r,raio,perto&&Enabled&&!Tema.Alto?ControlPaint.Light(Tema.Folha,0.12f):Tema.Folha);Tema.Contorna(g,r,raio,liga?Color.FromArgb(Tema.Alto?255:150,Tema.Azul):Tema.Borda,1);
    int lw=Tema.Px(44),lh=Tema.Px(24),lx=Width-lw-Tema.Px(18),ly=(Height-lh)/2;var trilho=new RectangleF(lx,ly,lw,lh);
    Tema.Pinta(g,trilho,lh,liga?Tema.Azul:Tema.Cinza);Tema.Contorna(g,trilho,lh,liga?Tema.Azul:Tema.Apagado,Enabled?Tema.Px(1)+0.5f:1);
    float bola=lh-Tema.Px(8),bx=Checked?lx+lw-bola-Tema.Px(4):lx+Tema.Px(4);using(var b=new SolidBrush(liga?Tema.NoAzul:Enabled?Tema.Suave:Tema.Apagado))g.FillEllipse(b,bx,ly+Tema.Px(4),bola,bola);
    int x=Tema.Px(18),largo=lx-x-Tema.Px(12);string resto=AccessibleDescription??"";
    using(var forte=Tema.Letra(15,true))using(var fina=Tema.Letra(13,false)){
      int h1=TextRenderer.MeasureText(g,Text,forte,new Size(largo,9999),Tema.Linha|TextFormatFlags.WordBreak).Height,h2=resto==""?0:TextRenderer.MeasureText(g,resto,fina,new Size(largo,9999),Tema.Linha|TextFormatFlags.WordBreak).Height+Tema.Px(3),y=(Height-h1-h2)/2;
      TextRenderer.DrawText(g,Text,forte,new Rectangle(x,y,largo,h1),Enabled?Tema.Claro:Tema.Apagado,Tema.Linha|TextFormatFlags.WordBreak);
      if(resto!="")TextRenderer.DrawText(g,resto,fina,new Rectangle(x,y+h1+Tema.Px(3),largo,h2),Enabled?Tema.Suave:Tema.Apagado,Tema.Linha|TextFormatFlags.WordBreak);
    }
    Tema.Foco(g,this,ShowFocusCues,raio);
  }
}

class Botao:Button{
  public bool Principal;bool perto,aperta;
  public Botao(){SetStyle(ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.UserPaint,true);Cursor=Cursors.Hand;}
  protected override void OnMouseEnter(EventArgs e){perto=true;base.OnMouseEnter(e);Invalidate();}
  protected override void OnMouseLeave(EventArgs e){perto=aperta=false;base.OnMouseLeave(e);Invalidate();}
  protected override void OnMouseDown(MouseEventArgs e){aperta=true;base.OnMouseDown(e);Invalidate();}
  protected override void OnMouseUp(MouseEventArgs e){aperta=false;base.OnMouseUp(e);Invalidate();}
  protected override void OnPaintBackground(PaintEventArgs e){Tema.Atras(this,e.Graphics);}
  protected override void OnPaint(PaintEventArgs e){
    Tema.Atras(this,e.Graphics);var g=e.Graphics;Tema.Suaviza(g);int folga=Tema.Px(3);var r=new RectangleF(folga,folga,Width-folga*2-1,Height-folga*2-1);float raio=r.Height/2;
    Color cor=Principal?Tema.Azul:Tema.Cinza;if(!Tema.Alto)cor=aperta?ControlPaint.Dark(cor,0.02f):perto?ControlPaint.Light(cor,0.25f):cor;
    Tema.Pinta(g,r,raio,cor);if(!Principal)Tema.Contorna(g,r,raio,Tema.Borda,1);
    using(var forte=Tema.Letra(14,true))TextRenderer.DrawText(g,Text,forte,ClientRectangle,Principal?Tema.NoAzul:Tema.Claro,Tema.Linha|TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.SingleLine);
    if(Focused&&ShowFocusCues||Tema.MostraFoco&&Focused)Tema.Contorna(g,new RectangleF(1,1,Width-3,Height-3),Height/2f,Tema.Claro,Tema.Px(2));
  }
}

class Barra:ProgressBar{
  public Barra(){SetStyle(ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.UserPaint,true);}
  // chega um aviso por arquivo: so desenha quando o numero muda
  public void Poe(int v){if(v==Value)return;Value=v;Invalidate();}
  protected override void OnPaintBackground(PaintEventArgs e){Tema.Atras(this,e.Graphics);}
  protected override void OnPaint(PaintEventArgs e){
    var g=e.Graphics;Tema.Suaviza(g);var r=new RectangleF(0.5f,0.5f,Width-1.5f,Height-1.5f);Tema.Pinta(g,r,Height,Tema.Cinza);if(Tema.Alto)Tema.Contorna(g,r,Height,Tema.Borda,1);
    if(Value<=0)return;
    var feito=new RectangleF(r.X,r.Y,Math.Max(r.Height,r.Width*Value/100f),r.Height);
    using(var c=Tema.Redondo(feito,Height))using(var b=new System.Drawing.Drawing2D.LinearGradientBrush(new RectangleF(r.X-1,r.Y,r.Width+2,r.Height),Tema.Alto?Tema.Azul:Color.FromArgb(44,110,214),Tema.Azul,0f))g.FillPath(b,c);
  }
}
}
