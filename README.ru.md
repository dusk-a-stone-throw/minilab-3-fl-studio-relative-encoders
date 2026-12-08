[English](README.md) · **Русский**

# Arturia MiniLab 3 в FL Studio — относительные энкодеры без скачков

MIDI-скрипт для **Arturia MiniLab 3** в **FL Studio**. Он позволяет привязать восемь бесконечных энкодеров через **Link to controller** и менять параметр небольшими шагами от его текущего значения. Если вы переставите ручку мышью, следующий шаг энкодера начнётся с нового положения. Скрипт ставится в `Settings\Hardware`. Для установки достаточно распаковать ZIP.

## Какую версию скачать

| Сборка | Когда выбрать | Как узнать по журналу |
| --- | --- | --- |
| [MiniLab 3 Relative Encoders — два `.py`](install/MiniLab-3-Relative-Encoders.zip) | Начните с этой версии. В ней работают все восемь энкодеров, их привязки и журнал. | `mouse_guard='burst-only: …'` и `burst_guard_ms=180` |
| [MiniLab 3 Relative Encoders — отладочная Windows x64 с `.pyd`](install/MiniLab-3-Relative-Encoders-Debug-Win64.zip) | Если параметр скачет после вращения энкодера с зажатой кнопкой мыши, как в Vital. Сборка читает состояние основной кнопки напрямую. | `mouse_guard='win32'` и `burst_guard_ms=0` |

Подтверждённая конфигурация проекта — **Windows 11 и FL Studio 26.1.4 build 5589, MIDI Scripting API 45**. Аппаратные прогоны включали Fruity Balance Volume и Vital Oscillator 1 Pan. Пользователь сообщил, что оба пакета работали в его конфигурации. Все восемь CC проверены по журналу и с имитацией API. Совместимость с другими сборками FL Studio, записью автоматизации и глобальными привязками требует отдельных замеров. Модуль `.pyd` собран для 64-битного Windows с CPython 3.12–3.15. FL Studio использует собственный интерпретатор Python.

## Установка

### 1. Настройте пользовательскую программу MiniLab 3

1. Подключите MiniLab 3 по USB. Откройте **Arturia MIDI Control Center** и выберите устройство **MiniLab 3**.
2. Создайте локальный шаблон или скопируйте свой пользовательский профиль. Можно назвать его `Relative`. Если будете перезаписывать используемый слот, сохраните его шаблон заранее.
3. Для восьми малых ручек **K1–K8** задайте тип **CC**, MIDI-канал **1** и относительную кодировку. Скрипт принимает `65` для шага увеличения и `63` для шага уменьшения. В MCC начните с **Relative #1** и подтвердите байты по инструкции ниже, если привязка скачет или не двигается.

   | Ручка | K1 | K2 | K3 | K4 | K5 | K6 | K7 | K8 |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | CC | 102 | 103 | 104 | 105 | 106 | 107 | 108 | 109 |

4. Сохраните шаблон в свободный **User**-слот через **Store To** или перетащите шаблон на слот. При необходимости включите этот слот в **Device Settings**. На MiniLab 3 удерживайте **Shift** и нажимайте **Pad 3**, пока на дисплее не появится нужная пользовательская программа. Закройте MIDI Control Center перед открытием FL Studio.

[Руководство Arturia MiniLab 3 и загрузки](https://www.arturia.com/products/hybrid-synths/minilab-3/resources) · [Настройка пользовательских шаблонов в MIDI Control Center](https://support.arturia.com/hc/en-us/articles/6104313005340-MIDI-Control-Center-MCC-General-Questions)

### 2. Скопируйте скрипт в папку FL Studio

1. В FL Studio откройте **Options → File settings**. Посмотрите путь **User data folder**. Стандартный путь в Windows — `Документы\Image-Line\FL Studio`, но используйте тот, который показывает ваша установка.
2. Скачайте выбранный ZIP на GitHub, нажав **Download raw file** на странице архива. Распакуйте его и скопируйте папку `MiniLab 3 Relative Encoders` целиком в `Settings\Hardware` внутри **User data folder**. Итоговый путь должен выглядеть так.

   ```text
   <User data folder>\Settings\Hardware\MiniLab 3 Relative Encoders\
       device_MiniLab3Relative.py
       MiniLab3RelativeSettings.py
   ```

3. В сборке Windows файлы `_minilab3_mouse.*.pyd` должны лежать рядом с двумя `.py`. При смене сборки сначала переместите старую папку за пределы `Settings\Hardware`, чтобы сохранить настройки и исключить загрузку оставшегося `.pyd`. Перезапустите FL Studio после копирования.

[Расположение MIDI-скриптов в FL Studio](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm#script_files)

### 3. Выберите MIDI controller type

1. Откройте **Options → MIDI settings** (`F10`). В секции **Input** выберите основной вход `Minilab3 MIDI` и нажмите **Enable**, если вход выключен.
2. В поле **Controller type** выберите **MiniLab 3 Relative Encoders (user)**.
3. Сохраните назначенный ранее порт, чтобы существующие привязки продолжили использовать тот же вход. Если порт пуст, назначьте свободный номер от `0` до `255`. В проверенной конфигурации использовался `236`. Скрипт берёт номер из настроек FL Studio. Для этой задачи достаточно включённого MIDI-входа.
4. Откройте **View → Script output**. Строка `ML3REL init` показывает имя входа, порт и выбранную защиту мыши. В строке ожидается `missing_api=[]`.

### 4. Привяжите ручки через Link to controller

1. Для первого теста добавьте **Fruity Balance** в свободный слот микшера. Щёлкните правой кнопкой по **Volume** и выберите **Link to controller**.
2. В **Remote control settings** оставьте **Mapping formula → Default** и включите **Auto Detect**. Поверните K1. FL Studio должна запомнить порт, канал 1 и CC 102. Если автоопределение не сработало, задайте поля **Port**, **Chan** и **Ctrl** вручную по вашей карте.
3. Поверните K1 в обе стороны. Затем мышью поставьте Volume примерно на 25% и сделайте один шаг энкодером. Повторите с 75%. В обоих случаях значение должно сдвинуться немного от точки, заданной мышью.
4. Так же привяжите K2–K8 к нужным параметрам. У VST-плагинов вроде **Vital** сначала сдвиньте нужную ручку мышью и откройте **Tools → Last tweaked → Link to controller**. Если хост не поймал параметр, в меню Plugin Wrapper выберите **Browse parameters**, найдите параметр в браузере FL Studio и привяжите его оттуда.

[Привязка MIDI-контроллеров к параметрам FL Studio и VST](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/automation_linking.htm)

## Почему энкодеры скачут и как работает исправление

Абсолютный CC сообщает FL Studio положение ручки от 0 до 127. Относительный CC сообщает шаг. В данном профиле MiniLab 3 `65` означает `+1`, а `63` — `−1`. Если FL Studio применяет эти байты как положения, параметр перескакивает примерно на 51% или 50%, даже если перед этим вы поставили его мышью возле края.

Скрипт находит текущую привязку через `device.findEventID`, читает значение через `device.getLinkedValue`, рассчитывает шаг средствами `channels.incEventValue` и применяет результат через `general.processRECEvent`. Флаг `REC_UpdateControl` обновляет положение ручки в интерфейсе. При достижении края шаг наружу пропускается. События без найденной привязки проходят в FL Studio для **Auto Detect**. Для установки и работы подходят проектные привязки с формулой **Default**. [Справочник MIDI Scripting API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm)

### Скачок после одновременной работы мышью и энкодером

В одном из прогонов Vital показывал `−100%` на зажатой ручке Pan, а значение, которое читал FL Studio MIDI API, продолжало расти от шагов энкодера. После отпускания мыши ручка перескакивала к накопленному значению.

- **Два `.py`** отслеживают перезапись параметра во время серии. Если значение меняется против предыдущего шага, оставшиеся шаги пропускаются до паузы в 180 мс. Это срабатывает, когда FL Studio показывает скрипту перезапись. При её отсутствии описанный скачок может повториться.
- **Сборка с `.pyd`** считывает основную кнопку мыши из Windows. Пока кнопка нажата, шаги уже привязанных энкодеров отбрасываются. После отпускания первый шаг применяется сразу от текущего значения. Модуль работает внутри FL Studio. [Windows GetAsyncKeyState](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getasynckeystate)

## Настройки и диагностика

В `MiniLab3RelativeSettings.py` можно изменить чувствительность `STEP_RESOLUTION` (по умолчанию `1 / 127`). Для ускорения задайте целый множитель `FAST_STEP_MULTIPLIER`, например `2` или `3`. Значение `1` выключает ускорение. `FAST_INTERVAL_MS` задаёт интервал между шагами одной ручки, по умолчанию 25 мс. `LOG_EVENTS = True` включает журнал шагов `ML3REL` с номером CC, именем параметра и значениями до и после поворота. После правок перезапустите FL Studio.

| Симптом | Что проверить |
| --- | --- |
| Скрипта нет в **Controller type** | Проверьте текущий **User data folder**, вложенность папок и наличие `device_MiniLab3Relative.py` непосредственно в папке скрипта. Перезапустите FL Studio. |
| Поворот уводит значение к центру или не двигает ручку | Проверьте **Relative** на дисплее MiniLab 3, MIDI-канал 1, CC 102–109, порт и формулу **Default**. `ML3REL no link` означает, что скрипт не нашёл подходящую привязку для этого CC. |
| Нужно проверить байты и канал | Временно установите отдельный [Raw MIDI Diagnostic](install/MiniLab-3-Raw-MIDI-Diagnostic.zip) и выберите **MiniLab 3 Raw MIDI Diagnostic (user)**. В **Script output** при вращении ищите `ch=1`, ожидаемый `cc` и `value=63` или `value=65`. После замера верните рабочий **Controller type**. |
| Параметр перескакивает после отпускания мыши | Попробуйте сборку Windows x64. Проверьте `mouse_guard='win32'` при запуске и `skipped=mouse-held` во время вращения с зажатой кнопкой мыши. Если вместо этого виден `burst-only`, скопируйте строку запуска целиком. |
| Вместо ручки срабатывает транспорт | Проверьте **Controller type** и программу **Relative**. CC 102–109 пересекаются с транспортными командами штатной DAW-интеграции Arturia. |

Для отката закройте FL Studio, уберите папку `MiniLab 3 Relative Encoders` из `Settings\Hardware` и восстановите прежний **Controller type** и пользовательскую программу контроллера. Для возврата к штатному DAW-управлению выберите **DAW** на MiniLab 3 и прежний скрипт Arturia в FL Studio.

Для штатного DAW-управления скачайте оригинальный **MiniLab 3 FL Studio DAW Integration Script 1.0.1** с сайта производителя. Сборки Relative Encoders устанавливаются отдельно. [Скачать официальный ZIP Arturia](https://www.arturia.com/api/download/products/minilab-3/daw-integration-script/MiniLab_3_FL_Studio_Daw_Integration_Script_1_0_1.zip) · [Ресурсы Arturia MiniLab 3](https://www.arturia.com/products/hybrid-synths/minilab-3/resources)

Подробности измерений и известных ограничений описаны в [RESEARCH.md](RESEARCH.md). Исходники скрипта находятся в `relative/`, исходник Windows-модуля — в `native/mouse_guard.c`.
