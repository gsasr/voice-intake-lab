# Voice Intake Lab · Applied AI Portfolio

[Demo pública / Public demo](https://gsasr.github.io/voice-intake-lab/) · [Português](#português) · [English](#english) · [Avaliação / Evaluation](docs/avaliacao.md)

[Captura desktop / Desktop screenshot](https://gsasr.github.io/voice-intake-lab/demo/evidence/desktop-reuniao.jpg) · [Captura mobile / Mobile screenshot](https://gsasr.github.io/voice-intake-lab/demo/evidence/mobile-bloqueio.jpg) · [Vídeo / Demo video](https://gsasr.github.io/voice-intake-lab/demo/evidence/voice-intake-demo.webm) · [Todas as evidências / All evidence](demo/evidence/README.md)

[![Testes Python](https://github.com/gsasr/voice-intake-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/gsasr/voice-intake-lab/actions/workflows/tests.yml)

## Português

O Voice Intake Lab é um motor genérico de transformação de áudio em registros estruturados. É um projeto pessoal de Gabriel Santa Rosa, executivo de RH e AI Builder, com exemplos fictícios para explorar a qualidade de um registro antes de enviá-lo a um processo de negócio.

A demonstração oferece cinco casos. Ouça uma amostra, leia a transcrição de referência, confira os campos do rascunho preparado, edite o JSON e confirme a versão revisada antes de baixar. A demo usa áudio sintético e rascunhos de referência. A validação JSON Schema, as edições, a confirmação e a exportação são executadas no navegador. O acesso dispensa cadastro, chave de API e instalação.

| Caso | O que observar |
| --- | --- |
| Reunião de RH | Decisão, equipe responsável e prazo |
| Solicitação operacional | Relato convertido em registro com quantidade |
| Informação ambígua | Duas equipes e dois prazos, aguardando resolução |
| Informação incompleta | Prazo ausente bloqueia a confirmação |
| Falha de validação | Quantidade em texto precisa virar inteiro |

### O que o teste local mostrou

Na [avaliação com cinco áudios sintéticos](docs/avaliacao.md), os cinco rascunhos passaram na verificação de formato. A extração acertou **2 dos 10 campos previstos** (precisão de 20%) e recuperou **2 dos 19 valores esperados** (recall de 10,5%). A revisão humana é necessária. Esses números descrevem o teste local, separado dos exemplos preparados da página.

### Execução local

Use Python 3.10 ou superior e Ollama instalado e em execução. Em um ambiente virtual:

```bash
python -m pip install -e ".[local,dev]"
ollama pull qwen2.5:0.5b
intake file demo/audio/reuniao.wav --schema registro_acao
```

O padrão do CLI é Whisper local para transcrição e Ollama para extração. Os pesos do Whisper são baixados na primeira execução. Para empregar o mesmo modelo da avaliação em PowerShell, use `$env:VOICE_INTAKE_WHISPER_LOCAL_MODEL='tiny'` antes do comando. Com os pesos em cache, `HF_HUB_OFFLINE=1` permite transcrição offline. `intake schemas` lista os contratos disponíveis. O arquivo de entrada é preservado.

`intake mic` exige o extra `.[mic]` e a escolha explícita do comando. Para os adaptadores remotos já existentes, use `--backend api`, `--extractor api` ou `--speak`, sempre com `--allow-network`. Configure a credencial local apenas para a API escolhida. O notebook histórico usa serviços remotos de forma explícita e pode gerar cobrança.

Para abrir a demo localmente, rode `python -m http.server 8000 --bind 127.0.0.1` na raiz e abra `http://127.0.0.1:8000/`.

## English

Voice Intake Lab is Gabriel Santa Rosa’s independent educational project for turning speech into structured records. It demonstrates how an HR or operations workflow can make the contract, uncertainty and human approval visible before a record is exported.

The public demo offers five fictional cases, with playable synthetic audio, reference transcripts and prepared JSON drafts. Schema validation, editing, confirmation and export run in the browser. The separate Python CLI runs real transcription with faster-whisper and real local extraction with Ollama. The public demo requires no sign-up, API key or installation.

In the [five-clip local test](docs/avaliacao.md), all drafts passed schema validation. Exact field precision was 2/10 and recall was 2/19. The prepared browser examples do not measure extraction accuracy.

## Documentação / Documentation

- [Arquitetura / Architecture](docs/arquitetura.md)
- [Contratos de dados / Data contracts](docs/contrato.md)
- [Avaliação técnica / Technical evaluation](docs/avaliacao.md)
- [Privacidade, segurança e licenças / Privacy, security and licenses](docs/privacidade.md)
- [Licença MIT / MIT license](LICENSE)

<details>
<summary>Documentação histórica do laboratório original</summary>

O texto abaixo registra o comportamento anterior. Use as instruções acima para o fluxo atual.

# voice-intake-lab

[![testes](https://github.com/gsasr/voice-intake-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/gsasr/voice-intake-lab/actions/workflows/tests.yml)

O fluxo original produzia um rascunho sujeito à validação de formato e à revisão de conteúdo.

O fluxo é: áudio, transcrição (Whisper), extração para JSON validado contra um JSON Schema, confirmação falada, persistência. O motor é agnóstico de domínio: o schema entra como parâmetro, não está escrito no código.

## Exemplo: um registro de reunião de RH

**Transcrição fictícia:** “Na reunião de planejamento de 7 de dezembro de 2026 estavam Ana e Caio. Decidimos testar o roteiro de boas-vindas em uma turma fictícia de onboarding. Caio ficou de revisar o roteiro. Não ficou claro se o prazo era dia 10 ou dia 11.”

**Saída ilustrativa** para o [schema de reunião de equipe](schemas/reuniao_equipe.json). O prazo fica em aberto para confirmação. O valor de confiança é apenas um exemplo.

```json
{
  "tipo_registro": "planejamento",
  "data_referencia": "2026-12-07",
  "participantes": [
    "Ana",
    "Caio"
  ],
  "decisoes": [
    "Testar o roteiro de boas-vindas em uma turma fictícia de onboarding."
  ],
  "pendencias": [
    {
      "descricao": "Revisar o roteiro",
      "responsavel": "Caio",
      "prazo": null
    }
  ],
  "campos_incertos": [
    "pendencias"
  ],
  "confianca": 0.7
}
```

Para experimentar o fluxo completo, use o [notebook](notebooks/voice_intake_colab.ipynb) com uma gravação própria do texto fictício. O notebook requer uma chave de API. A [suíte de testes automatizados](#testes) roda sem chave.

## O problema que resolve

Ditar é rápido, mas o resultado é texto solto. Transformar esse texto em dado utilizável costuma ser feito pedindo a um modelo de linguagem que "extraia os campos", e é aí que a coisa quebra em silêncio: falta um campo obrigatório, um número vira string, uma data aparece em três formatos diferentes, um valor é inventado. Nada disso levanta erro na hora. O problema só aparece muito depois, quando alguém tenta usar o dado.

Este projeto trata a extração como um contrato. Toda saída do modelo passa por `jsonschema.validate`. Se falhar, o erro de validação volta para o modelo em uma nova tentativa. Se não passar dentro do limite de tentativas, o processo levanta exceção em vez de entregar dado ruim.

## Fluxo

```
  microfone ou arquivo
          |
          v
  +----------------+
  |  AudioSource   |  captura, corte automático por silêncio (RMS)
  +----------------+
          |  arquivo de áudio
          v
  +----------------+
  |  Transcription |  Whisper via API  ou  faster-whisper local
  +----------------+
          |  transcrição em texto
          |
          +--> áudio de entrada descartado aqui
          v
  +----------------+      inválido       +-----------------+
  |   Extractor    | ------------------> |  retry com o    |
  |  prompt +      | <------------------ |  erro em anexo  |
  |  JSON Schema   |   até 3 tentativas  +-----------------+
  +----------------+
          |  payload válido
          v
  +----------------+
  |   Confirmação  |  gTTS lê o resumo em voz alta, com destaque
  |     falada     |  para os campos incertos
  +----------------+
          |  aprovado por você
          v
       out/intake_*.json
```

## Por que validação com retry importa

Duas fontes de ruído se somam neste fluxo. A transcrição erra nomes próprios, números e datas. A extração inventa estrutura quando o pedido é vago. Sem um contrato, os dois erros passam adiante sem sinal nenhum.

O JSON Schema é o contrato, e ele é injetado literalmente no prompt. Quando a saída não bate, a mensagem de erro do validador (que diz exatamente qual campo e qual regra falharam) volta para o modelo, que corrige de forma dirigida em vez de tentar de novo às cegas. O teste publicado não mediu a taxa de recuperação por tentativa. Um registro válido ainda pode conter valores incorretos.

O payload também carrega `campos_incertos` e `confianca`. Esses campos sinalizam dúvidas declaradas pelo modelo. Podem omitir erros e não representam probabilidades calibradas.

## Por que existe um backend local

Dado de voz é dado pessoal. A gravação carrega bem mais do que as palavras: carrega quem estava na sala, o tom, o que foi dito sem querer.

Por isso a transcrição tem duas implementações atrás da mesma interface. O backend `api` envia o arquivo para o Whisper hospedado, é rápido e não precisa de máquina boa. O backend `local` roda `faster-whisper` na sua própria máquina: quando o conteúdo é sensível, o áudio simplesmente não sai dali. Trocar entre os dois é uma flag na linha de comando, não uma reescrita.

## Escolha de modelos

Padrões atuais: `gpt-transcribe` na transcrição e `gpt-5.5` na extração, ambos trocáveis por variável de ambiente (`VOICE_INTAKE_WHISPER_API_MODEL` e `VOICE_INTAKE_EXTRACTION_MODEL`).

Esses padrões saíram de uma medição, não de preferência. O mesmo áudio de teste passou por três modelos de transcrição e dois de extração, e o resultado foi menos óbvio do que "o modelo maior erra menos":

- Na transcrição, o ganho é real e direto. Onde o `whisper-1` escreveu "apresentacal", o `gpt-transcribe` entendeu "apresentação". O `gpt-4o-transcribe`, no meio do caminho, corrigiu acentuação mas manteve os dois erros difíceis.
- Na extração, o modelo mais forte não errou menos, ele **relatou melhor**. Diante da mesma transcrição ruim, o `gpt-4o-mini` copiou "apresentacal" para o payload sem sinalizar nada. O modelo mais forte consertou para "apresentação", o que parece ótimo até você notar que ele consertou em silêncio, com a confiança mais alta do que antes. Correção silenciosa é pior do que erro visível, porque some com o rastro.

Daí a regra explícita no prompt (`src/voice_intake/extraction/prompts.py`): trecho ininteligível pode ser corrigido, mas o campo afetado tem que entrar em `campos_incertos` e derrubar a `confianca`. Com essa regra, os dois modelos passaram a sinalizar, e a diferença ficou em acertar o alvo: o modelo mais forte apontou o campo certo (`pendencias`, onde o ruído de fato estava), enquanto o mais barato apontou um campo que não tinha problema nenhum.

Vale o aviso de método: isso é uma amostra de um áudio sintético, útil para orientar o padrão, não para virar benchmark. Se o seu áudio é de fala humana com ruído de sala, meça no seu próprio material.

Duas notas práticas:

- A API de transcrição aceita um parâmetro `prompt` com termos para enviesar o vocabulário. Para nomes próprios e jargão, ele costuma render mais do que trocar de modelo.
- Modelos de raciocínio recusam `temperature` diferente do padrão. O cliente detecta a recusa e repete a chamada sem o parâmetro, então trocar o modelo de extração não quebra nada.

## Instalação

Requer Python 3.10 ou superior (testado em 3.12).

```bash
git clone https://github.com/gsasr/voice-intake-lab.git
cd voice-intake-lab

python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux e macOS
source .venv/bin/activate

pip install -e .
```

Extras opcionais, instale conforme o uso:

```bash
pip install -e ".[local]"   # transcrição local com faster-whisper
pip install -e ".[mic]"     # captura por microfone
pip install -e ".[dev]"     # testes
```

Configuração:

```bash
cp .env.example .env
```

Preencha `OPENAI_API_KEY` no `.env`, ou exporte a variável no ambiente. A chave nunca é lida de argumento de linha de comando nem de arquivo versionado, e o `.env` está no `.gitignore`.

## Uso

Listar os schemas disponíveis:

```bash
intake schemas
```

Capturar a partir de um arquivo de áudio:

```bash
intake file gravacao.m4a --schema reuniao_equipe
intake file gravacao.m4a --schema schemas/reuniao_equipe.json --backend local
```

Capturar pelo microfone (a gravação encerra sozinha após dois segundos de silêncio):

```bash
intake mic --schema reuniao_equipe
intake mic --schema reuniao_equipe --backend local --seconds 60
```

Flags úteis:

- `--backend api|local`: onde a transcrição roda (padrão `api`)
- `--yes`: confirma sem perguntar e sem falar, para uso não interativo
- `--keep-audio`: mantém o áudio de entrada em vez de descartá-lo
- `--seconds N`: duração máxima da gravação pelo microfone
- `--verbose`: log detalhado, incluindo cada tentativa de extração

Sem `--yes`, o motor gera um mp3 com o resumo do que entendeu, toca esse áudio e pergunta no terminal se pode gravar. O registro só vai para `out/` se você aprovar.

### Uso como biblioteca

```python
import json
from pathlib import Path

from voice_intake.audio import FileAudioSource
from voice_intake.config import Settings
from voice_intake.extraction import OpenAILLMClient, StructuredExtractor
from voice_intake.pipeline import VoiceIntakePipeline
from voice_intake.transcription import WhisperLocalBackend

settings = Settings.from_env()
schema = json.loads(Path("schemas/reuniao_equipe.json").read_text(encoding="utf-8"))

pipeline = VoiceIntakePipeline(
    source=FileAudioSource("gravacao.wav"),
    backend=WhisperLocalBackend(settings=settings),
    extractor=StructuredExtractor(OpenAILLMClient(settings), settings),
    schema=schema,
    settings=settings,
)

resultado = pipeline.run(auto_confirm=True)
print(resultado.payload, resultado.attempts)
```

### Notebook

[`notebooks/voice_intake_colab.ipynb`](notebooks/voice_intake_colab.ipynb) roda o fluxo inteiro no Colab: instalação, chave via `getpass`, upload do áudio, execução do pipeline e reprodução do mp3 de confirmação.

## Schemas

`schemas/reuniao_equipe.json` é um exemplo fictício e genérico (registro de reunião de equipe), presente só para demonstrar o mecanismo. Para capturar outro tipo de dado, escreva um JSON Schema draft-07 e aponte `--schema` para ele. Recomendações que fazem diferença na qualidade da extração:

- use `title` e `description` em cada propriedade, porque o modelo lê o schema inteiro
- marque `additionalProperties: false` para barrar campo inventado
- inclua `campos_incertos` e `confianca` para que o modelo declare onde chutou

## Testes

```bash
pytest -q
```

Nenhum teste faz chamada de rede: o modelo de linguagem, a fonte de áudio e o backend de transcrição são dublados. Por isso a suíte roda no CI sem nenhum secret configurado.

A mesma suíte roda no GitHub Actions a cada push em `main` e em cada pull request, no Linux com Python 3.10, 3.11 e 3.12, e no Windows com 3.12 (o projeto é desenvolvido no Windows).

## Privacidade e escopo

- Não use este projeto com áudio de terceiros sem consentimento explícito de quem está falando.
- O áudio de entrada é descartado logo após a transcrição (`discard_audio=True` por padrão). Isso vale também para o arquivo passado em `intake file`, ou seja, o arquivo original é apagado. Use `--keep-audio` se quiser preservá-lo.
- Com o backend `api`, o áudio e o texto saem da sua máquina. Com o backend `local`, o áudio permanece na máquina e apenas a transcrição é enviada ao modelo de extração. Para um fluxo inteiramente offline, seria necessário também trocar o cliente de extração por um modelo local, o que a interface `LLMClient` já permite.
- Chave de API só via variável de ambiente. `.env` e arquivos de áudio estão no `.gitignore`, e `samples/` não versiona gravação nenhuma.
- O diretório `out/` guarda transcrições e registros em texto claro. Ele é ignorado pelo git, mas continua no seu disco.

## Autoria e licença

Gabriel Santa Rosa. Projeto pessoal, laboratório de estudo, sem vínculo com trabalho de clientes. Licença MIT (veja [LICENSE](LICENSE)).

</details>
