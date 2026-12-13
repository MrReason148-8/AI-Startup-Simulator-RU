# Публикация релиза

Один раз настраиваем репозиторий, дальше каждый выпуск — две команды.

## Первый раз

1. Создайте на GitHub пустой репозиторий, например `AI-Startup-Simulator-RU`
   (без README и лицензии — они уже есть в папке).
2. В папке `repo` выполните:

```powershell
git init
git add .
git commit -m "Русская локализация AI Startup Simulator: словарь и инструменты"
git branch -M main
git remote add origin https://github.com/MrReason148-8/AI-Startup-Simulator-RU.git
git push -u origin main
```

3. В `README.md` и `docs/guide.bbcode` замените `MrReason148-8/AI-Startup-Simulator-RU`
   на свой репозиторий (поиск и замена).

## Каждый выпуск

```powershell
# пересобрать патч (нужна установленная игра)
python tools\full_patch.py
python tools\build_dist.py
python tools\build_scripts.py

# собрать архив и опубликовать релиз
powershell -File scripts\release.ps1 -Version 1.1.0 -Github -Notes "Правки перевода"
```

Если `gh` (GitHub CLI) не установлен — соберите архив без `-Github`
и загрузите его вручную: **Releases → Draft a new release → тег `v1.1.0` →
прикрепить `dist\AI_Startup_Simulator_RU.zip`**.

Имя файла в релизе постоянное (`AI_Startup_Simulator_RU.zip`), поэтому ссылка
вида `releases/latest/download/AI_Startup_Simulator_RU.zip` не меняется —
в гайде на Steam её достаточно указать один раз.

## Почему не GitHub Actions

Патч — бинарная дельта: чтобы её собрать, нужен файл `resources.assets`
установленной игры (4,27 ГБ), а его нельзя ни коммитить, ни качать в CI.
Поэтому сборка идёт локально, а GitHub отвечает за хранение, версии и раздачу.

Если захочется полностью автоматических сборок, нужно переписать установщик
на C#-патчер, который применяет только словарь переводов (`translation/overrides.json`).
Тогда CI сможет собирать релиз из репозитория без игры.
