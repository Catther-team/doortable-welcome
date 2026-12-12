# Boas-vindas (KDE Plasma)

> **Esse projeto é mantido pela Catther development.** O projeto foi escrito para o [projeto Doortable](https://github.com/Catther-team/Doortable).

> **Este projeto foi feito por IA.** O código, a documentação e este README foram
> escritos pelo Claude (IA da Anthropic), a partir de pedidos e revisões de uma pessoa.
> Foi testado só de forma limitada (veja "Estado" no fim) e pode ter erros: leia e teste
> antes de usar em produção ou de distribuir.

Janela de primeiros passos para o KDE Plasma, inspirada no *Welcome* do Linux Mint.
Ela aparece no login, ajuda a pessoa a deixar o sistema com a sua cara e **substitui o
Boas-vindas do KDE** (`plasma-welcome`).

É inspirado no Mint, não é cópia: não usa imagens nem ícones dele.

## O que ele faz

A janela tem uma barra lateral com cinco seções:

| Seção | O que faz |
|---|---|
| **Boas-vindas** | Apresenta o sistema (nome, ambiente, kernel), cumprimenta a pessoa pelo nome e leva às outras seções. |
| **Primeiros passos** | Escolher a **foto do perfil** e o **tema** (claro, escuro, crepúsculo) e a **cor de destaque**. A mudança é aplicada na hora. |
| **Baixar apps** | Apresenta o **Discover**, abre direto em programas sugeridos e deixa ativar o **Flathub** para o usuário. |
| **Configure seu sistema** | Apresenta o **Painel de Controle**, explica como ele funciona e tem atalhos para cada categoria. |
| **Instalar drivers** | Procura **placa de vídeo e de rede** e sugere os pacotes que valem instalar. |

No rodapé, a caixa **"Mostrar esta janela ao iniciar"** liga e desliga a abertura automática no login.

### Primeiros passos

- **Foto:** a imagem é recortada no centro (quadrado), reduzida para 256×256 e salva em
  `~/.face.icon`, que o KDE e o SDDM leem. Também tenta avisar o AccountsService
  (via `busctl`) para aparecer na tela de login; se isso falhar, não atrapalha.
- **Tema:** usa `plasma-apply-lookandfeel` com os temas Breeze (claro), Breeze Dark (escuro) e
  Breeze Twilight (crepúsculo). Só aparecem os que existem no sistema.
- **Cor de destaque:** usa `plasma-apply-colorscheme --accent-color`. Se a sua versão do Plasma
  não aceitar, a tela avisa e indica Aparência > Cores.
- Link para **mais opções de aparência** no Painel de Controle.

### Baixar apps

- Botão para abrir a catther store, mais atalhos para "Programas instalados" e "Atualizações".
- Sugestões (LibreOffice, GIMP, Kdenlive, OBS Studio, Discord, Steam e outros) que abrem 
  a catther storedireto no programa (`appstream://`). Se o programa não estiver nas fontes ativas,
  a catther-store não vai achá-lo.
- Se o Flatpak estiver instalado e o Flathub não estiver ativo, há um botão para ativá-lo
  **só para o seu usuário** (`flatpak remote-add --user`).

### Instalar drivers

A busca só **lê** o hardware e sugere. Nada é instalado sozinho.

1. Lê os dispositivos PCI em `/sys/bus/pci/devices` (usa o `lspci -mm` só para os nomes, se existir).
2. Aplica regras simples:
   - **NVIDIA:** sugere o pacote indicado pelo `nvidia-detect` (se instalado) ou `nvidia-driver`.
   - **AMD:** sugere `firmware-amd-graphics` se faltar.
   - **Placas de rede sem driver carregado:** sugere o firmware do fabricante
     (`firmware-iwlwifi`, `firmware-realtek`, `firmware-brcm80211`, `firmware-atheros`,
     `firmware-misc-nonfree`).
   - Se o `isenkram-lookup` existir, soma as sugestões dele.
3. Confere cada pacote com `dpkg-query` e `apt-cache policy`. Se o pacote não estiver nos
   repositórios ativos, a tela explica que é preciso ativar `contrib`, `non-free` e `non-free-firmware`
   (em vez de mostrar um botão que não funcionaria).
4. O botão **Instalar** pede confirmação e roda:
   `pkexec env DEBIAN_FRONTEND=noninteractive apt-get install -y <pacotes>`
   (com a saída ao vivo na própria janela). Depois, busca de novo.

## Como ele acompanha o KDE

- Qt puro, sem estilo próprio: usa o estilo, a paleta (claro/escuro) e o **tema de ícones** do Plasma.
  Títulos, links e fundos saem das cores do tema.
- Reaproveita o visual do **Painel de Controle** (`painel_controle.theme` e `painel_controle.widgets`),
  por isso o pacote `boas-vindas` **depende do `painel-controle`**.

## Como ele substitui o Boas-vindas do KDE

O pacote `boas-vindas` usa `dpkg-divert` para desviar dois arquivos do `plasma-welcome`:

- `/etc/xdg/autostart/org.kde.plasma-welcome.desktop` (abertura no login)
- `/usr/share/applications/org.kde.plasma-welcome.desktop` (entrada no menu)

No lugar entram entradas escondidas (`Hidden=true`). Ao **remover** o pacote, os arquivos originais voltam.
Se o `plasma-welcome` não estiver instalado, nada quebra.

A abertura no login é `/etc/xdg/autostart/boas-vindas.desktop` (`boas-vindas --autostart`, só no KDE).
Com a caixa desmarcada, esse modo sai na hora, sem abrir janela.

## Instalar (Debian 13 / Plasma 6)

    sudo apt install ./painel-controle_0.1.0-1_all.deb ./boas-vindas_0.1.0-1_all.deb

O `apt` instala as dependências sozinho. Remover: `sudo apt remove boas-vindas`.

**Depende de:** `python3`, `python3-pyqt6` e `painel-controle`.
**Recomenda:** `plasma-workspace` (comandos de tema), `plasma-discover`, `pkexec | policykit-1`, `pciutils`.
**Sugere:** `nvidia-detect`, `isenkram-cli`, `flatpak`, `plasma-discover-backend-flatpak`.

Para gerar os `.deb` você mesmo (precisa só do `dpkg-deb`):

    ./build-deb.sh
    MAINTAINER="Seu Nome <voce@email>" ./build-deb.sh   # troca o campo de mantenedor

## Usar

    boas-vindas                          # abre na primeira seção
    boas-vindas --page drivers           # abre em outra seção
    boas-vindas --autostart              # modo de login: só abre se "Mostrar ao iniciar" estiver marcado

Seções: `boas-vindas`, `primeiros-passos`, `apps`, `sistema`, `drivers`.
Atalhos: `Ctrl+1` a `Ctrl+5` trocam de seção.

Rodando direto da pasta do projeto (sem instalar): `./boas-vindas`.

### Ver as telas fora do KDE

    ./boas-vindas --demo --page drivers
    ./boas-vindas --page primeiros-passos --shot captura.png

`--demo` usa dados de exemplo (drivers e tema) e **não muda nada no sistema**.
`--shot` salva uma captura da janela e sai.

## Configuração

**Do usuário** (`~/.config/boas-vindas/boas-vindas.conf`):

    [Geral]
    mostrar_ao_iniciar = true

**Da distribuição** (`/etc/boas-vindas/boas-vindas.conf`, arquivo de configuração do pacote):
troque `nome`, `texto`, `logo` (nome de ícone do tema), `site` e `site_texto` sem mexer no código.
O que ficar em branco usa os dados do sistema (`/etc/os-release`).

    [Boas-vindas]
    nome = Minha Distro
    texto = Texto de apresentação da primeira tela.
    site = https://exemplo.org
    site_texto = Visite o nosso site

## Privacidade e segurança

- Nada é instalado sem clique e confirmação; a senha de administrador é pedida pelo `pkexec`.
- O Boas-vindas não envia dados para lugar nenhum. A única rede usada é a que a pessoa aciona:
  o `apt` ao instalar um driver e o `flatpak` ao ativar o Flathub.
- A foto do perfil fica só no computador (`~/.face.icon`).

## Testes

    python3 -m unittest tests.test_boas_vindas

São 19 testes, sem precisar de KDE (Qt offscreen e comandos de mentira). Cobrem a configuração,
o tema, a foto, as regras de drivers (com um sysfs de mentira) e a janela.

## Estrutura

    boas_vindas/app.py       janela, barra lateral e rodapé
    boas_vindas/pages.py     as cinco seções
    boas_vindas/drivers.py   busca de drivers e comandos de instalação
    boas_vindas/kde.py       tema e cor de destaque (ferramentas do Plasma)
    boas_vindas/avatar.py    foto do perfil
    boas_vindas/config.py    configuração do usuário e identidade da distro
    boas_vindas/util.py      rodar e abrir comandos
    data/                    entradas .desktop, configuração de exemplo e entrada escondida do KDE
    tests/                   testes
    build-deb.sh             gera os pacotes .deb

## Estado

Primeira versão. Testada com testes automáticos, em modo demonstração (Qt offscreen, estilo
Fusion e ícones Breeze) e instalando, removendo e purgando o `.deb` com um `plasma-welcome`
simulado. **Ainda não foi testada num Plasma 6 real nem num Debian real.** Pontos que merecem
atenção de quem testar:

- a aplicação de tema e de cor de destaque (depende da versão do Plasma);
- os atalhos do Discover por `appstream://`;
- as regras de drivers (são heurísticas de PCI) e a instalação via `pkexec`;
- o desvio dos arquivos do `plasma-welcome` (o nome do arquivo foi tomado como
  `org.kde.plasma-welcome.desktop`; confira se bate com o do seu sistema).

O `lintian` acusa um erro de propósito: o arquivo que esconde o Boas-vindas do KDE fica em `/etc`
sem ser marcado como conffile, senão a remoção do pacote não conseguiria restaurar o original.

## Autoria

Escrito por IA (Claude, Anthropic) sob direção e revisão humana. Quem publicar ou
redistribuir este projeto deve manter este aviso. Licença ainda não definida pelo autor.
