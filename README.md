# claude2ghcp

Claude Code 스킬을 GitHub Copilot 스킬로 변환하는 도구(`convert.py`)와,
두 스킬 시스템의 **동작 원리·구조·차이**를 정리한 문서.

---

## TL;DR

두 시스템은 사실상 같은 표준([Agent Skills](https://agentskills.io/specification))을 따른다.
스킬 = `SKILL.md`(YAML frontmatter + 마크다운 본문) + 보조 파일(스크립트/레퍼런스)이 든 폴더.
차이는 **어떻게 배포·발견하느냐**와 **frontmatter 필드·라이선스**뿐이라,
변환은 frontmatter만 손보면 끝난다(`convert.py`가 하는 일).

---

## 1. 공통 동작 원리 — Progressive Disclosure

두 에이전트 모두 스킬을 3단계로 "점진적 공개"한다. 컨텍스트를 아끼는 핵심 메커니즘이다.

| 단계 | 로드되는 것 | 시점 |
|------|-------------|------|
| 1. 메타데이터 | frontmatter의 `name` + `description`만 | 항상(세션 시작 시) |
| 2. 본문 | `SKILL.md` 마크다운 전체 | 스킬이 트리거될 때 |
| 3. 리소스 | `reference.md`, `scripts/*` 등 | 본문이 "필요하면 읽어라"고 지시할 때 |

에이전트는 매 요청마다 모든 스킬의 `description`을 보고, 관련되면 해당 스킬 본문을
컨텍스트로 끌어온다. → 스킬 수백 개가 있어도 토큰은 `description`들만 상시 소모.

**설계 함의:** `description`이 곧 라우터다. "언제 이 스킬을 쓰는지"를 구체적으로 써야
잘 트리거된다. (예: Claude pdf 스킬 description은 merge/split/OCR/form 등 트리거 키워드를 나열)

---

## 2. 구조 (동일)

```
<skill-name>/
├── SKILL.md          # 필수: frontmatter + 지침 본문
├── reference.md      # 선택: 상세 레퍼런스 (본문에서 링크)
├── forms.md          # 선택: 하위 절차 문서
└── scripts/          # 선택: 실행 스크립트/헬퍼
```

`SKILL.md` 형식:

```markdown
---
name: pdf
description: Use this skill whenever the user wants to do anything with PDF files...
---

# PDF Processing Guide
## Overview
... 본문: 무엇을/어떻게 할지, 언제 reference.md를 읽을지 ...
```

---

## 3. Claude Code 스킬

| 항목 | 내용 |
|------|------|
| 파일 | `SKILL.md` (YAML frontmatter + 마크다운) |
| Frontmatter | `name`, `description` (필수) / `allowed-tools`, `license` 등 (선택) |
| 발견 경로 | `.claude/skills/<name>/` (프로젝트) 또는 `~/.claude/skills/` (개인) |
| 배포 | **Plugin marketplace** (`/plugin marketplace add <repo>`), Claude.ai 업로드, API |
| 사용면 | Claude Code(CLI), Claude.ai, Claude API 모두 동일 스킬 재사용 |
| 라이선스 | 예제는 Apache-2.0, 문서 스킬(docx/pdf/pptx/xlsx)은 **독점(source-available)** |

배포 단위가 **Plugin**이다. 하나의 plugin이 여러 스킬을 묶어 marketplace로 유통된다
(예: `document-skills`, `example-skills`).

---

## 4. GitHub Copilot 스킬

| 항목 | 내용 |
|------|------|
| 파일 | `SKILL.md` (YAML frontmatter + 마크다운) — Claude와 동일 |
| Frontmatter | `name`, `description` (필수) / `license` 등 |
| 발견 경로 | `.github/skills/<name>/` (레포) 또는 `~/.copilot/skills/` (Copilot CLI, 개인) |
| 배포 | `gh skill install <owner/repo> <skill>` (marketplace: `github/awesome-copilot`) |
| 사용면 | Copilot CLI, Copilot Chat/Coding Agent |
| 라이선스 | awesome-copilot 스킬 대다수 MIT |

레포의 `.github/skills/`에 두면 그 레포에서 Copilot이 자동 발견하고,
`gh skill install`로 개인 `~/.copilot/skills/`에 설치하면 어디서나 쓸 수 있다.

---

## 5. 나란히 비교

| 기준 | Claude Code | GitHub Copilot |
|------|-------------|----------------|
| 스킬 파일 | `SKILL.md` | `SKILL.md` |
| Frontmatter 필수 | `name`, `description` | `name`, `description` |
| 추가 필드 | `allowed-tools`, `license` 등 | `license` 등 (제한적) |
| 점진적 공개 | ✅ | ✅ |
| 개인 설치 경로 | `~/.claude/skills/` | `~/.copilot/skills/` |
| 레포 경로 | `.claude/skills/` | `.github/skills/` |
| 배포 단위 | Plugin (marketplace) | 스킬 단위 (`gh skill install`) |
| 기본 마켓플레이스 | `anthropics/skills` | `github/awesome-copilot` |
| 라이선스 관행 | Apache-2.0 / 일부 독점 | 대부분 MIT |
| 실행면 | Claude Code · Claude.ai · API | Copilot CLI · Chat · Coding Agent |

---

## 6. 변환이 왜 쉬운가 (`convert.py`)

구조·본문·점진적 공개가 동일하므로 변환은 **frontmatter 정리**로 끝난다:

1. `name`, `description`(+ `context`, `compatibility`)만 남기고 나머지 frontmatter 제거
2. 보조 파일(`scripts/`, `reference.md` 등)은 그대로 복사
3. `description`이 1024자 초과 시 경고

```bash
python3 convert.py <src_dir|github_url> <out_dir>   # 변환
python3 convert.py --test                            # 자체 검증
```

> ⚠️ 라이선스 주의: Claude 문서 스킬(docx/pdf/pptx/xlsx)은 독점이라 변환물 재배포 금지.
> Apache-2.0/MIT 스킬만 출처 표기 후 배포한다.

---

## 7. 레포 구조 & 사용법

```
claudecode/skills/{name}/   # 원본 Claude 스킬 (vendoring)
ghcp/skills/{name}/         # 변환된 Copilot 스킬 (커밋 대상)
verify/{name}/scenario.md   # 자동 생성 테스트 시나리오
verify/{name}/result.md     # 검증 결과 (PASS/FAIL)
convert.py / verify.py / common.py
```

```bash
python3 convert.py            # claudecode/skills -> ghcp/skills 전체 변환
python3 convert.py <name>     # 특정 스킬만 변환
python3 verify.py             # 시나리오 생성 + 전체 검증 (실패 시 non-zero)
python3 verify.py <name>      # 특정 스킬 검증
python3 convert.py --test     # 자체 테스트
python3 verify.py --test
```

## 8. 공개(커밋) 기준

변환은 라이선스와 무관하게 **로컬에서는 모든 스킬**에 대해 동작한다.
단, **레포에 커밋·공개하는 대상**은 아래 기준을 따른다:

- ✅ **Apache-2.0 / MIT** 원본 스킬 → 원본·변환본 모두 커밋 (출처 표기)
- ❌ **Anthropic 독점 스킬** (`docx`·`pdf`·`pptx`·`xlsx`, "All rights reserved") →
  파생물 재배포 금지이므로 **커밋하지 않음**. `.gitignore`로 `claudecode/`·`ghcp/`
  양쪽에서 제외. 필요한 사람은 로컬에서 직접 변환해 사용.

즉, 이 레포에 올라오는 `ghcp/skills/*`는 전부 재배포 가능한 라이선스의 스킬만 포함한다.

## 참고

- Claude 스킬: <https://anthropics.github.io/skills> · `anthropics/skills`
- Agent Skills 표준: <https://agentskills.io/specification>
- Copilot 스킬 마켓플레이스: `github/awesome-copilot`
