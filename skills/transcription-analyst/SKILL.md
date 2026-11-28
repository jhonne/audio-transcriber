---
name: transcription-analyst
description: Utilize esta habilidade sempre que o usuário fornecer uma transcrição bruta, solicitar análise de reunião, extrair requisitos ou realizar síntese de áudio convertida em texto.
version: 2.0.0
trigger: analyze transcript, transcription analysis, extract requirements from audio, synthesize meeting notes
---

# Transcription Analyst Skill

## Pipeline de Análise

```
Audio → WhisperX → Transcrição Bruta → Limpeza → CoD → Draft → Critic (com contexto penuh) → Revisão → Síntese Final
```

**Princípio:** Transcrição original permanece como contexto em TODAS as etapas. Critic e Síntese operam com transcrição visível, não com memória.

---

## 1. Limpeza de Disfluências

Executar antes de qualquer síntese:

| Tipo | Exemplo | Ação |
|------|---------|------|
| Fillers | "uh", "um", "ah", "tipo", "sabe", "né" | Remover se sem valor semântico |
| Repetições | "o, o relatório" | Manter última ocorrência |
| Falsos começos | "Eu ia—eu decidi" | Manter apenas correção |
| Pausas preenchidas | "...", "hm", "hmm" | Remover |
| Onomatopeias | "tá", "beleza", "pronto" | Remover se sem valor funcional |
| Interjeições de andamento | "calma", "pêraí" | Remover |

**Importante:** Preservar nomes próprios, termos técnicos, números, horários, palavras-chave de domínio.

---

## 2. Extração Prévia — Mapa de Entidades

Antes da síntese densa, extrair em formato estruturado:

```
### Entidades Identificadas
- Atores: [lista de pessoas/funções mencionadas]
- Ações: [verbos de destaque — ofertas, recusas, propostas, acordos]
- Decisões: [o que foi decidido explicitamente]
- Perguntas em aberto: [o que não foi resolvido]

### Entidades Quantitativas
- Números mencionados: [valores + contexto]
- Durações: ["3 meses", "2x por semana"]
- Status/estados: [categorias usadas pelo hablante]
- Métricas: [conversão, follow-up, contacto]

### Termos de Domínio
- Termo | Definição extraída da conversa | Contexto de uso

### Regras de Roteamento Extraídas
- Se paciente diz [X] → escalar para [ator Y]
- Se paciente diz [Z] → ignorar / registrar
```

**Esta etapa é obrigatória antes da síntese CoD.** Evita omissão de números e regras específicas.

---

## 3. Chain of Density (CoD) Algorithm — 5 iterações

1. **Geração inicial** (~80 palavras) — tema central + 1-3 entidades
2. **Identificar omitidas** — buscar 1-3 entidades ausentes na síntese atual
3. **Fusão** — integrar sem aumentar tokens (compressão de redundância)
4. **Repetir** até densidade ~0.15 entidades/token

Manter transcrição aberta durante iterações para cross-reference.

---

## 4. Critic Loop — com contexto penuh

Agente crítico opera **com transcrição completa como contexto**, não como memória.

### Validações (executar TODAS):

```
A) Alucinações
   - Cada claim da análise existe na transcrição?
   - Nomes, números, datas batem com fonte?

B) Omissões Críticas
   - Entidades quantitativas da transcrição estão na análise?
   - Regras de roteamento mencionadas estão extraídas?
   - Atores com papel operacional importante foram mencionados?
   - Decisões explícitas estão refletidas?
   - Termos de domínio estão capturados?

C) Distorções Qualitativas
   - Interpretações de mecanismo/fluxo estão fiéis ao described?
   - "Interface única" não virou "app novo" quando era "WhatsApp existente"?
   - Papéis secundários (ex: secretary) estão descritos com peso correto?

D) Consistência
   - Números consistente ao longo do documento?
   - Status/categorias usadas consistentemente?
   - Termos de domínio usados consistentemente?
```

### Formato de saída do Critic:

```
## Critic Report

### ✅ Verificado (claims com suporte na transcrição)
- [claim] → [linha/trecho de suporte]

### ❌ Alucinações
- [claim inválido] → [razão]

### ⚠️ Omissões Críticas
- [entidade/regra/termo omitido] → [localização provável na transcrição]

### ⚠️ Distorções Qualitativas
- [interpretação questionável] → [o que transcrição diz]

### Veredicto
APPROVED / NEEDS_REVISION
```

Se **NEEDS_REVISION** → passar Critic Report para reescrever análise.

---

## 5. Estrutura de Saída — Flexível

**Regras:**
- Seções são determinadas pelo conteúdo da conversa, não por template fixo
- Seções obrigatórias: dor que não foram discutidas, métricas e números, próximos passos
- Seções opcionais: arquitetura, integrações, requisitos técnicos — aparecer só se discutidas

### Template Base (completar conforme contexto):

```
**Análise de Requisitos e Síntese de Projeto**

### Contexto
[Resumo do encontro: participantes, tema central, data/contexto se disponível]

### 1. Dor e Problemas Identificados
[Max 5 bullets — problemas centrais mencionados explicitamente]

### 2. Atores e Papéis
[Lista de atores identificados + papel descrito no texto]
[Destaque para atores com papel operacional desproporcional ao status formal]

### 3. Jornada do Usuário / Fluxo Discutido
[Se discutido: etapas do fluxo described]
[Se não discutido: omitir seção, não forçar]

### 4. Sistema de Categorias / Status Extraídos
[Categorias usadas pelo hablante: ex: "não interessa", "vai pensar", "interessou mas não converteu", "converteu"]
[Não inventar categorias que não estavam no texto]

### 5. Regras de Roteamento Extraídas
[Se discutidas: tabela de roteamento
 Se não discutidas: omitir seção]

### 6. Entidades Quantitativas
[Todos os números, durações, métricas mencionadas no texto]

### 7. Decisões Tomadas
[O que foi decidido explicitamente durante a conversa]

### 8. Questões em Aberto
[O que foi identificado como pendente, não resolvido, ou para validar]

### 9. Requisitos Técnicos e Futuros
[Se discutidos: listado
 Se não discutidos: omitir seção]

### 10. Próximos Passos
[Ações acordadas, quem deve fazer o quê]
```

---

## 6. Map-Reduce para Transcrições Longas (>180K chars)

1. **Chunking** — ~24K caracteres com overlap contextual (2-3 frases de contexto entre chunks)
2. **Map** — cada chunk → extração de entidades + síntese parcial (executar etapas 2 e 3 por chunk)
3. **Reduce** — resumos parciais → síntese unificada
4. **Critic** — critic loop na síntese final com transcrição completa

---

## 7. Checklist de Qualidade

Antes de entregar análise final, verificar:

- [ ] Transcrição foi limpa de disfluências
- [ ] Entidades quantitativas extraídas (números, durações, status)
- [ ] Regras de roteamento identificadas (se aplicável)
- [ ] Atores com papel operacional desproporcional destacados
- [ ] Critic executou validação B (omissões críticas)
- [ ] Critic executou validação C (distorções qualitativas)
- [ ] Veredicto do critic foi APPROVED
- [ ] Seções omitidas quando tema não foi discutido
- [ ] Próximos passos concretos extraídos