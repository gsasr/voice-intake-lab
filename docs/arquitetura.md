# Arquitetura do Voice Intake Lab

```mermaid
flowchart LR
    A[Áudio sintético versionado] --> B[Reprodução no navegador]
    R[Transcrição e rascunho de referência] --> E[Editor de JSON]
    E --> V[Validador JSON Schema]
    C[Contrato draft-07] --> V
    V -->|Inválido| E
    V -->|Válido| H[Confirmação humana da versão]
    H --> D[Download do JSON]
    E -->|Edição ou troca de cenário| X[Confirmação revogada]
```

O GitHub Pages serve a interface, os cinco WAVs, os textos e o validador compilado. Os áudios foram produzidos com Piper a partir dos textos fictícios versionados. Na demo, transcrição e rascunho acompanham cada amostra. A validação ocorre a cada edição. A confirmação guarda uma cópia serializada em memória e o download usa essa cópia. Editar, restaurar ou trocar de cenário revoga a confirmação.

```mermaid
flowchart LR
    S[Arquivo existente ou microfone explícito] --> W[Whisper local ou API optativa]
    W --> T[Transcrição]
    T --> L[Ollama local ou API optativa]
    L --> J[StructuredExtractor e JSON Schema]
    J -->|Saída inválida dentro do limite| L
    J -->|Sem saída válida| Q[Encerra sem registro]
    J -->|Válido| R[Revisão em texto ou gTTS optativo]
    R -->|Aprovado| P[Arquivo JSON local]
    R -->|Negado| Q
```

A interface Python é agnóstica de domínio e recebe o schema por caminho. Whisper e Ollama executam inferência real local. A instalação de pesos é uma operação separada de enviar um áudio. Os adaptadores remotos permanecem disponíveis via consentimento explícito no CLI.
