# Blender Dev Studio (`Blender 5.3.1`)

Универсальный **шаблон репозитория (Template Repository)** для итеративной AI-разработки любых 3D-моделей (персонажей, пропов, окружения, модульной архитектуры) на базе **Blender 5.3.1** (совместимо с **Blender 5.2 LTS**).

Агент работает в замкнутом цикле **«Генерация → Многоракурсный рендер и аудит геометрии → Визуальный осмотр и критика → Доработка»** полностью в headless-режиме (Cycles CPU + OpenImageDenoise, без GUI, Xvfb и BlenderMCP).

## Запуск новой 3D-модели из шаблона

1. Нажмите **Use this template → Create a new repository** на GitHub (или выполните `gh repo create <owner>/<project-name> --template Dizhuen/blender-dev-studio --clone`).
2. Откройте репозиторий в AI-агенте и отправьте стартовый поэтапный промпт из [`docs/START_NEW_ASSET.md`](docs/START_NEW_ASSET.md).

## Что внутри

- **Движок**: **Blender 5.3.1** (встроенный Python 3.13, `AgX`, `Principled BSDF` 5.x, `Cycles CPU + OIDN`, glTF 2.0 `.glb` экспорт для Godot 4.8 / Unity / Unreal / Web).
- **Мультиагентные инструкции (`AGENTS.md` как Single Source of Truth)**:
  - `AGENTS.md` — канонические правила, команды, инварианты Blender 5.3 и ворота качества.
  - `CLAUDE.md`, `GEMINI.md`, `.gemini/settings.json`, `.github/copilot-instructions.md` — тонкие указатели без дублирования.
- **Движок визуального осмотра и аудита (`tools/render_inspect.py`)**:
  - Автоматически кадрирует любую модель по мировому AABB и рендерит **8-ракурсную контакт-карту `contact_sheet.png`** (`2×4`: `FRONT`, `BACK`, `LEFT`, `RIGHT`, `TOP`, `3/4 HERO`, `3/4 REAR`, `CLAY+WIRE`) на Cycles CPU без внешних зависимостей (композитинг на встроенном `numpy`).
  - Генерирует **`mesh_audit.json`**: количество вершин/рёбер/граней/треугольников, квады/треугольники/n-гоны, non-manifold рёбра, висячие вершины, внутренние грани, вывернутые нормали (проверка знакового объёма), неприменённый/отрицательный масштаб, реальные габариты в метрах, контакт с `Z = 0`, проверка UV-карт, слотов материалов и весов рига (если модель с арматурой).
- **Оффлайн-справочник `bpy` (`tools/bpy_docs.py`)**: мгновенно интроспектирует типы, операторы и сокеты шейдеров прямо из установленного бинарника Blender 5.3.1.
- **Библиотека из 36 скиллов (`.agents/skills/`)**:
  - **5 студийных скиллов**: `router`, `studio-3d-brief`, `studio-iterative-loop`, `studio-blender-quality`, `studio-3d-critic-review`.
  - **28 открытых скиллов (MIT)** из [`EL4CTEO/blender-skills`](https://github.com/EL4CTEO/blender-skills) (Blender 5.2 LTS / 5.3.1, с 45 автономными headless-инструментами).
  - **3 открытых скилла лукдева и визуальной критики (MIT)** из [`digitalkeed/blender-agent-skills`](https://github.com/digitalkeed/blender-agent-skills) (`3d-lighting`, `3d-composition`, `3d-review`, без `gallery/`).
- **Модульная библиотека `blender_kit/`**: `scene`, `mesh`, `placement` (`snap_to_ground`, `stack_on`), `uv`, `materials`, `lighting`, `camera`, `export`.
- **4 рабочих шаблона (`templates/`)**: `hard_surface_prop`, `stylized_character` (с базовым ригом), `environment_asset`, `architectural_piece` — каждый собирается, аудируется и рендерится в GitHub Actions CI.

## Быстрый старт (локально)

```bash
# 1. Скачать официальный Blender 5.3.1 (Linux x86_64)
make setup

# 2. Проверить синтаксис, все 36 скиллов и отсутствие устаревших API 4.x
make check

# 3. Запустить headless юнит-тесты blender_kit и аудитора геометрии
make test

# 4. Собрать и визуально проинспектировать шаблон
make build ASSET=hard_surface_prop
make inspect ASSET=hard_surface_prop

# 5. Проверить живой API Blender 5.3.1 без догадок
python3 tools/bpy_docs.py type ShaderNodeBsdfPrincipled
python3 tools/bpy_docs.py op export_scene.gltf
```

## Лицензии сторонних материалов

Сторонние скиллы в `.agents/skills/` распространяются по лицензии MIT — см. `.agents/skills/THIRD_PARTY_LICENSE` и `.agents/skills/THIRD_PARTY_NOTICE`.
