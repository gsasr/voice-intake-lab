# Segurança, privacidade e propriedade intelectual

A demo é estática. Ela carrega os arquivos da própria origem e não solicita microfone, upload ou cadastro. Não usa cookies, analítica, armazenamento local nem serviços de inferência. O navegador mantém apenas o caso em edição e a cópia confirmada em memória. O visitante pode baixar o JSON validado e confirmado. A política de conteúdo limita scripts, conexões e mídia à própria origem e bloqueia submissão de formulários e objetos.

Os arquivos são gerados a partir de textos fictícios com Piper 1.9.0, voz pt-BR Faber medium. Nenhum participante, cliente, candidato ou colaborador foi gravado. A demo oferece transformação de conteúdo em registros fictícios e confirmação humana. Não há biometria, análise emocional ou avaliação de trabalhadores. O código do Piper e os pesos de voz ficam fora da distribuição. A voz está no repositório de modelos MIT e seu cartão identifica dados de treinamento CC0. [Cartão da voz](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/pt/pt_BR/faber/medium/MODEL_CARD)

O CLI usa Whisper local para transcrição e Ollama restrito a loopback para extração, por padrão. Os serviços de API e gTTS exigem seleção explícita e `--allow-network`. O processamento pode adquirir pesos públicos na primeira rodada. Isso não transmite áudio ou texto do visitante. Em uma execução offline com cache local, habilite `HF_HUB_OFFLINE=1`. Arquivos recebidos por `intake file` são preservados. A limpeza de áudio se aplica às capturas temporárias produzidas pela fonte. A confirmação em lote explícita fica bloqueada quando o extrator declara incerteza. A persistência revalida o conteúdo antes de gravar e usa substituição atômica em arquivo local.

Registros e transcrições do CLI são texto claro no disco após confirmação. O conteúdo do laboratório deve continuar fictício. Um schema confirma estrutura, tipos e formatos. A fidelidade do conteúdo ao relato depende de revisão humana. Campos marcados pelo modelo são alertas, e o campo de confiança legado não é medida calibrada.

## Posicionamento

As páginas públicas da ValoraLab mostram iniciativas de escuta organizacional e automação de workflows. A sobreposição é temática. O Voice Intake Lab é um motor pessoal e genérico de passagem de áudio para dados, ilustrado com situações fictícias de RH e operações. O projeto mantém identidade do portfólio pessoal e utiliza contratos e amostras próprios. [Laboratório público da ValoraLab](https://valoralab.com.br/laboratorio)
