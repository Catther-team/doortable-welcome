"""Catálogo: categorias → itens (applets) → tarefas.

Cada tarefa abre um módulo real do KDE (kcmshell6 <id>) ou um programa.
Os ids em `kcm` são candidatos: vale o primeiro que existir no sistema. Tarefas
sem nenhum candidato instalado são escondidas (nada de link morto).
"""
import unicodedata
from dataclasses import dataclass, field


@dataclass
class Task:
    label: str
    kcm: tuple = ()          # ids de módulos para o kcmshell6, em ordem de preferência
    cmd: tuple = ()          # comandos alternativos: (("kinfocenter",), ("prog", "--arg"))
    page: str = ""           # página interna do painel (ex.: "system")
    kw: str = ""             # palavras-chave extras para a busca
    home: bool = False       # candidata a aparecer na página inicial


@dataclass
class Applet:
    id: str
    label: str
    icons: tuple
    tasks: list = field(default_factory=list)


@dataclass
class Category:
    id: str
    label: str
    icons: tuple
    applets: list = field(default_factory=list)


def T(label, kcm=(), cmd=(), page="", kw="", home=False):
    if isinstance(kcm, str):
        kcm = (kcm,)
    return Task(label, tuple(kcm), tuple(cmd), page, kw, home)


CATEGORIES = [
    Category("sistema", "Sistema e Segurança",
             ("security-high", "preferences-system-security", "preferences-system"), [
        Applet("sistema", "Sistema", ("computer", "preferences-system-details", "help-about"), [
            T("Verificar o status do computador", page="system", home=True,
              kw="sobre informacoes about kernel memoria ram processador versao"),
            T("Central de informações", cmd=(("kinfocenter",),),
              kw="kinfocenter hardware dispositivos gerenciador de dispositivos"),
            T("Serviços em segundo plano", kcm="kcm_kded", kw="daemon kded servicos"),
            T("Programas que iniciam com o sistema", kcm="kcm_autostart",
              kw="autostart inicializacao automatica"),
        ]),
        Applet("atualizacao", "Atualização de software",
               ("system-software-update", "update-high", "view-refresh"), [
            T("Verificar se há atualizações", kcm=("kcm_updates",),
              cmd=(("plasma-discover", "--mode", "update"),), home=True,
              kw="update discover atualizar"),
        ]),
        Applet("backup", "Backup e restauração",
               ("document-save", "drive-harddisk", "backup"), [
            T("Fazer backup e restaurar o sistema",
              cmd=(("timeshift-launcher",), ("timeshift-gtk",)), home=True,
              kw="timeshift snapshot restaurar"),
            T("Backup de pastas", kcm=("kcm_kup",), cmd=(("kup",),), kw="kup"),
        ]),
        Applet("firewall", "Firewall", ("security-high", "preferences-security-firewall",
                                        "network-firewall"), [
            T("Verificar o status do firewall", kcm=("kcm_firewall",),
              cmd=(("gufw",),), home=True, kw="ufw gufw seguranca"),
        ]),
        Applet("privacidade", "Segurança e privacidade",
               ("preferences-system-privacy", "security-medium", "preferences-desktop-user-password"), [
            T("Alterar o bloqueio de tela", kcm="kcm_screenlocker", kw="screen lock senha"),
            T("Gerenciar a carteira de senhas", kcm=("kcm_kwallet5", "kcm_kwallet"),
              cmd=(("kwalletmanager6",), ("kwalletmanager5",)), kw="kwallet senhas"),
            T("Arquivos recentes e histórico", kcm="kcm_recentFiles", kw="recent history"),
            T("Atividades", kcm="kcm_activities", kw="activities"),
        ]),
        Applet("admin", "Ferramentas administrativas",
               ("utilities-system-monitor", "applications-system"), [
            T("Monitor do sistema", cmd=(("plasma-systemmonitor",),), kw="processos cpu memoria"),
            T("Registros do sistema", cmd=(("ksystemlog",),), kw="logs journal"),
            T("Gerenciador de partições", cmd=(("partitionmanager",),), kw="discos particoes"),
        ]),
    ]),

    Category("rede", "Rede e Internet",
             ("preferences-system-network", "network-workgroup", "network-wired"), [
        Applet("central-rede", "Central de Rede", ("network-wired", "preferences-system-network",
                                                  "network-wireless"), [
            T("Exibir o status e as tarefas da rede", kcm="kcm_networkmanagement", home=True,
              kw="wifi wi-fi ethernet conexao vpn network"),
        ]),
        Applet("compartilhamento", "Compartilhamento",
               ("folder-publicshare", "folder-remote", "network-server"), [
            T("Escolher opções de compartilhamento", kcm=("kcm_sambashare",), home=True,
              kw="samba pastas compartilhadas share"),
            T("Compartilhar a área de trabalho", kcm=("kcm_krfb",), kw="remote desktop vnc"),
        ]),
        Applet("opcoes-internet", "Opções da Internet",
               ("preferences-system-network-proxy", "internet-web-browser", "applications-internet"), [
            T("Configurar proxy", kcm=("kcm_proxy",), kw="proxy"),
            T("Atalhos da web", kcm=("kcm_webshortcuts",), kw="web shortcuts krunner busca"),
            T("Preferências de conexão", kcm=("kcm_netpref",), kw="timeout"),
        ]),
        Applet("dispositivos-conectados", "Outros dispositivos",
               ("kdeconnect", "phone", "smartphone"), [
            T("Conectar ao celular (KDE Connect)", kcm=("kcm_kdeconnect",), kw="kdeconnect phone android"),
        ]),
    ]),

    Category("hardware", "Hardware e Sons",
             ("preferences-desktop-peripherals", "audio-card", "computer"), [
        Applet("impressoras", "Dispositivos e Impressoras",
               ("printer", "preferences-desktop-printer"), [
            T("Exibir impressoras e dispositivos", kcm="kcm_printer_manager", home=True,
              kw="printer impressora cups"),
        ]),
        Applet("bluetooth", "Bluetooth", ("preferences-system-bluetooth", "bluetooth"), [
            T("Adicionar um dispositivo", kcm="kcm_bluetooth", home=True, kw="bluetooth pareamento"),
        ]),
        Applet("mouse", "Mouse e touchpad", ("input-mouse", "preferences-desktop-peripherals"), [
            T("Alterar como o mouse funciona", kcm="kcm_mouse", kw="mouse ponteiro velocidade"),
            T("Alterar como o touchpad funciona", kcm="kcm_touchpad", kw="touchpad toque"),
        ]),
        Applet("teclado", "Teclado", ("input-keyboard", "preferences-desktop-keyboard"), [
            T("Alterar o layout e as opções do teclado", kcm="kcm_keyboard", kw="layout abnt2 keyboard"),
            T("Atalhos de teclado", kcm="kcm_keys", kw="shortcuts hotkeys"),
        ]),
        Applet("entrada", "Outros dispositivos de entrada",
               ("input-tablet", "input-gaming", "preferences-desktop-peripherals"), [
            T("Mesa digitalizadora", kcm="kcm_tablet", kw="tablet wacom"),
            T("Controles de jogos", kcm="kcm_gamecontroller", kw="joystick gamepad"),
            T("Tela de toque", kcm="kcm_touchscreen", kw="touchscreen"),
        ]),
        Applet("som", "Som", ("preferences-desktop-sound", "audio-card", "audio-volume-high"), [
            T("Gerenciar dispositivos de áudio", kcm="kcm_pulseaudio", home=False,
              kw="audio som volume microfone saida pipewire"),
            T("Alterar sons e notificações do sistema", kcm="kcm_notifications",
              kw="alertas notifications"),
        ]),
        Applet("energia", "Opções de Energia",
               ("preferences-system-power-management", "battery", "preferences-system-power"), [
            T("Alterar as configurações de energia", kcm="kcm_powerdevilprofilesconfig",
              kw="bateria repouso suspender power"),
            T("Exibir informações de energia", kcm="kcm_energyinfo", kw="battery"),
        ]),
        Applet("removiveis", "Dispositivos removíveis",
               ("drive-removable-media", "media-removable"), [
            T("Ações para dispositivos", kcm="kcm_solid_actions", kw="autoplay reproducao automatica"),
            T("Armazenamento removível", kcm="kcm_removable_devices", kw="usb pendrive"),
        ]),
    ]),

    Category("programas", "Programas",
             ("applications-other", "preferences-desktop-default-applications", "applications-all"), [
        Applet("programas-recursos", "Programas e Recursos",
               ("system-software-install", "applications-other", "plasmadiscover"), [
            T("Desinstalar um programa", cmd=(("plasma-discover", "--mode", "installed"),), home=True,
              kw="remover uninstall apps"),
            T("Instalar novos programas", cmd=(("plasma-discover",),), kw="discover loja flatpak apt"),
            T("Permissões de aplicativos Flatpak", kcm="kcm_flatpak", kw="flatpak sandbox"),
        ]),
        Applet("padrao", "Programas Padrão",
               ("preferences-desktop-default-applications", "applications-other"), [
            T("Alterar os programas padrão", kcm="kcm_componentchooser", home=False,
              kw="navegador email terminal default"),
            T("Associações de arquivos", kcm=("kcm_filetypes", "filetypes"), kw="mime tipos de arquivo"),
        ]),
    ]),

    Category("contas", "Contas de Usuário",
             ("system-users", "preferences-system-users", "user-identity"), [
        Applet("contas", "Contas de Usuário", ("system-users", "preferences-desktop-user"), [
            T("Adicionar ou remover contas de usuário", kcm="kcm_users", home=True,
              kw="usuario senha foto avatar account"),
            T("Alterar a senha ou a foto da conta", kcm="kcm_users", kw="avatar"),
        ]),
        Applet("carteira", "Carteira de senhas",
               ("kwalletmanager", "preferences-desktop-user-password", "wallet-open"), [
            T("Gerenciar a carteira de senhas", kcm=("kcm_kwallet5", "kcm_kwallet"),
              cmd=(("kwalletmanager6",), ("kwalletmanager5",)), home=True, kw="kwallet"),
        ]),
    ]),

    Category("aparencia", "Aparência e Personalização",
             ("preferences-desktop-theme", "preferences-desktop-color", "preferences-desktop-wallpaper"), [
        Applet("personalizacao", "Personalização",
               ("preferences-desktop-theme", "preferences-desktop-theme-global"), [
            T("Alterar o tema", kcm="kcm_lookandfeel", home=True, kw="tema global look and feel"),
            T("Alterar o plano de fundo da área de trabalho", kcm="kcm_wallpaper", home=True,
              kw="wallpaper papel de parede fundo"),
            T("Alterar as cores", kcm="kcm_colors", kw="colors esquema claro escuro"),
            T("Alterar o estilo do Plasma", kcm="kcm_desktoptheme", kw="plasma style painel"),
            T("Alterar os ícones", kcm="kcm_icons", kw="icons"),
            T("Alterar os cursores do mouse", kcm="kcm_cursortheme", kw="cursor ponteiro"),
            T("Tela de abertura", kcm="kcm_splashscreen", kw="splash"),
            T("Tela de login", kcm="kcm_sddm", kw="sddm login entrada"),
        ]),
        Applet("video", "Vídeo", ("preferences-desktop-display", "video-display"), [
            T("Ajustar a resolução da tela", kcm="kcm_kscreen", home=True,
              kw="monitor display escala taxa de atualizacao"),
            T("Luz noturna", kcm=("kcm_nightlight", "kcm_nightcolor"), kw="night light cor"),
        ]),
        Applet("fontes", "Fontes", ("preferences-desktop-font", "font"), [
            T("Alterar as fontes e a suavização", kcm="kcm_fonts", kw="fonts texto tamanho"),
        ]),
        Applet("janelas", "Janelas e Efeitos",
               ("preferences-system-windows", "preferences-desktop-effects"), [
            T("Estilo de aplicativos", kcm="kcm_style", kw="breeze widgets"),
            T("Decorações das janelas", kcm="kcm_kwindecoration", kw="barra de titulo botoes"),
            T("Efeitos da área de trabalho", kcm="kcm_kwin_effects", kw="compositor efeitos"),
            T("Comportamento das janelas", kcm="kcm_kwinoptions", kw="foco mover"),
            T("Alternador de tarefas", kcm="kcm_kwintabbox", kw="alt tab"),
            T("Áreas de trabalho virtuais", kcm="kcm_kwin_virtualdesktops", kw="workspaces"),
            T("Cantos e bordas ativos", kcm="kcm_kwinscreenedges", kw="hot corners"),
            T("Animações", kcm="kcm_animations", kw="velocidade"),
            T("Regras de janela", kcm="kcm_kwinrules", kw="rules"),
        ]),
        Applet("comportamento", "Comportamento da área de trabalho",
               ("preferences-desktop", "preferences-system-windows"), [
            T("Comportamento geral", kcm="kcm_workspace", kw="clique unico duplo tooltips"),
        ]),
    ]),

    Category("relogio", "Relógio, Idioma e Região",
             ("preferences-system-time", "preferences-desktop-locale", "preferences-desktop-language"), [
        Applet("data-hora", "Data e Hora", ("preferences-system-time", "clock"), [
            T("Definir a data e a hora", kcm=("kcm_clock", "kcm_datetime"), kw="fuso horario ntp relogio time zone"),
        ]),
        Applet("regiao", "Região e Idioma",
               ("preferences-desktop-locale", "preferences-desktop-language"), [
            T("Alterar o idioma de exibição", kcm="kcm_regionandlang", home=True,
              kw="language idioma portugues"),
            T("Alterar formatos de data, número e moeda", kcm="kcm_regionandlang", kw="formatos locale"),
        ]),
        Applet("teclado-entrada", "Teclados e métodos de entrada",
               ("input-keyboard", "preferences-desktop-keyboard"), [
            T("Alterar os teclados ou outros métodos de entrada", kcm="kcm_keyboard", home=True,
              kw="layout teclado til acentos"),
        ]),
        Applet("ortografia", "Verificação ortográfica",
               ("tools-check-spelling", "preferences-desktop-text-to-speech"), [
            T("Configurar a verificação ortográfica", kcm="kcm_spellchecking", kw="spell corretor"),
        ]),
    ]),

    Category("acesso", "Facilidade de Acesso",
             ("preferences-desktop-accessibility", "accessibility"), [
        Applet("central-acesso", "Central de Facilidade de Acesso",
               ("preferences-desktop-accessibility",), [
            T("Configurar recursos de acessibilidade", kcm="kcm_access", home=True,
              kw="acessibilidade teclas de aderencia leitor"),
            T("Otimizar a exibição visual", kcm="kcm_colors", home=True, kw="contraste cores"),
            T("Aumentar o tamanho do texto", kcm="kcm_fonts", kw="fonte grande dpi"),
        ]),
    ]),
]

# Atalhos em "Consulte também" nas barras laterais.
EXTRAS = [
    T("Configurações do Sistema (KDE)", cmd=(("systemsettings",), ("systemsettings6",))),
    T("Central de informações", cmd=(("kinfocenter",),)),
    T("Monitor do sistema", cmd=(("plasma-systemmonitor",),)),
]


def normalize(text: str) -> str:
    """Minúsculas e sem acentos, para a busca ignorar til e acentuação."""
    nfd = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in nfd if not unicodedata.combining(ch))
