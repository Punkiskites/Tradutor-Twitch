# Tradutor ao vivo para Twitch

Legendas em português, em tempo real, do áudio da live que sai do PC.

## Instalar
Windows 10 ou 11. Não precisa instalar mais nada.

1. Baixe o **[TradutorTwitch-Setup.exe](https://github.com/Punkiskites/Tradutor-Twitch/releases/latest/download/TradutorTwitch-Setup.exe)** (cerca de 1,2 GB).
2. Dê dois cliques nele e clique em **Instalar**.
3. Se aparecer "O Windows protegeu o computador", clique em **Mais informações → Executar assim mesmo**
   (o instalador não tem assinatura digital paga).

## Como usar
1. Abra o **Tradutor Twitch** pelo ícone da área de trabalho. Na primeira vez ele baixa os modelos da internet e
   demora alguns minutos; espere a mensagem "carregando modelos" sumir.
2. Abra a live. As legendas aparecem na janela translúcida.
3. Arraste pela barra de cima; redimensione pelo canto ◢.
4. Menu **≡** (canto da janela) tem todas as opções; atalhos abaixo.

Placa de vídeo NVIDIA deixa as legendas rápidas; sem ela o programa funciona, com mais atraso.

## Ajustes
Em `config.py`: `whisper_model` (`small`, `medium`), `hotkey_interact`, `hotkey_top`, `hotkey_borders`, `hotkey_type`, `hotkey_mic`. Opacidade, tamanho do texto, posição e bordas ficam salvos em `settings.json`.

## Idiomas da live
Menu **≡ → Idioma da live**: Inglês (padrão), Espanhol, Russo, Francês, Alemão e Japonês. A escolha vale para as
legendas e para o chat lateral e fica salva. A tradução passa pelo inglês (ex.: espanhol → inglês → português), então
frases muito coloquiais podem sair menos naturais. O idioma não é detectado sozinho: escolha o da live. Na primeira vez que você escolhe um idioma, o programa baixa o pacote de tradução dele.

## Falar em português (microfone)
Clique no botão **🎤** ao lado da caixa de digitação, ou use **Ctrl+Alt+M** (funciona de qualquer programa), e fale.
A gravação para sozinha numa pausa de ~1 s (ou clique de novo / Ctrl+Alt+M para parar, máx. 20 s). O texto aparece na
caixa, a tradução em inglês aparece embaixo e a caixa se abre mesmo sem bordas; use **Copiar** ou **Enviar**.
Usa o microfone padrão do Windows e só grava depois que você aciona; o áudio não é salvo.

## Escrever no chat (português → inglês)
Na caixa de baixo da janela, escreva em português e tecle Enter. O inglês aparece para você conferir.
- **Copiar** põe o inglês na área de transferência; cole no chat da Twitch.
- **Enviar** (opcional) posta direto no chat pela sua conta. Só aparece se existir `chat_config.json`
  (copie `chat_config.example.json`, preencha `username`, `channel` e `token`). O token é um token OAuth
  da sua conta com o escopo `chat:edit`; gere você mesmo e nunca compartilhe. O arquivo fica fora do Git.

## Música
Trechos de música sem fala não são traduzidos; a barra mostra "♪ música — não traduzindo".
Fala por cima de música de fundo continua sendo traduzida. O modelo fica em `models/yamnet`.

## Chat traduzido na lateral
Clique em **chat ▸** na barra da janela. Escreva o nome do canal e clique **Conectar**: as mensagens do chat
aparecem traduzidas (EN → PT-BR), com o original em cinza embaixo. A leitura é anônima (só leitura, sem login
nem token). Mensagens muito curtas, só emotes e comandos com `!` são ignoradas. Em chats muito rápidos, as
mensagens mais antigas da fila são puladas para o painel não atrasar. O último canal fica salvo em `ultimo_canal.txt`.

## Copiar
Ao clicar em **Copiar**, o texto vai para a área de transferência e a caixa é esvaziada para você digitar a próxima.

## Janela (modelo do Twitch Chat Overlay)
- **≡** abre o menu: bordas, interativo, trazer para frente, opacidade do fundo, opacidade das letras, tamanho do texto.
- **⊘** faz as bordas sumirem quando o mouse sai da janela e voltarem quando ele entra.
- **—** minimiza, **▢** maximiza/restaura, **✕** fecha.
- **Ctrl+Alt+F10 — Interativo**: desligado, todos os cliques passam para a live atrás da janela. Ligue de novo pelo atalho.
- **Ctrl+Alt+F11 — Trazer para frente**: devolve a janela ao topo, acima de jogos/players.
- **Ctrl+Alt+F12 — Bordas**: oculta ou mostra a barra, o campo de escrever e a alça.
- A roda do mouse rola o histórico em qualquer ponto da janela (no chat lateral, sobre o painel). O histórico e o chat
  descem sozinhos; se você subir para ler, param, e voltam a seguir quando você chega ao fim.
- Por padrão as letras ficam direto sobre a tela, sem fundo. Se ficarem difíceis de ler, ligue no menu **≡** a opção
  "Fundo escuro atrás das letras" (uma tira escura só atrás do texto).
- Não há barras de rolagem: use a roda do mouse.
- **Ctrl+Alt+Enter** (ou **Enter** quando a janela já está em foco) leva o foco para a caixa de digitação, mesmo sem
  bordas: só a caixa aparece, as bordas não voltam. **Esc** fecha a caixa e devolve o foco ao programa anterior; se você
  clicar em outro programa ela também fecha. Funciona até no modo Interativo desligado.
- Fundo e letras têm opacidade separada. Tudo que você ajusta é lembrado na próxima vez.

## Para quem programa
Python 3.11: `py -3.11 -m venv .venv`, `.venv\Scripts\pip install -r requirements.txt`,
`.venv\Scripts\python scripts\download_yamnet.py`, `.venv\Scripts\python main.py`.
O instalador é gerado com PyInstaller e Inno Setup 6: `.venv\Scripts\python packaging\build.py`.
